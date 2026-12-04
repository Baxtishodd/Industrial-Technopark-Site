from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils.translation import gettext, override

from .models import MenuItem, PageSEO, ProjectPage, ServicePage, ServicePageItem, ServicePageSection, SiteSettings
from .panel_forms import ServicePageItemFormSet, ServicePageSectionFormSet, ProjectPageSectionForm, ServicePageSectionForm, MenuItemForm, ServicePageForm, NewsForm
from .panel_views import _save_section_page_formsets
from .validators import MAX_DOCUMENT_SIZE, MAX_IMAGE_SIZE, validate_document_size, validate_image_size


class PublicTranslationCatalogTests(TestCase):
    def test_project_and_service_strings_are_translated(self):
        expected = {
            'uz': {
                'Production Workflow': 'Ishlab chiqarish jarayoni',
                'Project Investment': 'Loyiha investitsiyasi',
                'Looking for Reliable Flour Supply?': 'Ishonchli un ta\'minotini qidiryapsizmi?',
                'Request Service': 'Xizmatga buyurtma berish',
                'Monitoring': 'Kuzatuv',
                'Main navigation': 'Asosiy navigatsiya',
                'tons/year': 'tonna/yil',
            },
            'ru': {
                'Production Workflow': 'Производственный рабочий процесс',
                'Project Investment': 'Инвестиции в проект',
                'Looking for Reliable Flour Supply?': 'Ищете надёжного поставщика муки?',
                'Request Service': 'Заказать услугу',
                'Main navigation': 'Основная навигация',
                'tons/year': 'тонн/год',
            },
        }
        for language, translations in expected.items():
            with self.subTest(language=language), override(language):
                for source, translated in translations.items():
                    self.assertEqual(gettext(source), translated)

        metric = ServicePageItem(value='2000 Tons/year')
        with override('uz'):
            self.assertEqual(metric.get_value(), '2000 tonna/yil')
        with override('ru'):
            self.assertEqual(metric.get_value(), '2000 тонн/год')


class ContentPageModelTests(TestCase):
    def test_slugs_are_generated_unique_and_stable(self):
        first = ServicePage.objects.create(header_title_en='Test service', title_en='Test')
        second = ServicePage.objects.create(header_title_en='Test service', title_en='Test')
        self.assertEqual((first.slug, second.slug), ('test-service', 'test-service-2'))
        first.header_title_en = 'Changed title'
        first.save()
        self.assertEqual(first.slug, 'test-service')

    def test_page_form_fills_empty_seo_fields(self):
        form = ServicePageForm(data={'order': 0, 'is_active': 'on', 'header_title_en': 'Service heading', 'title_en': 'Service', 'description_en': 'Service description', 'cta_url': '/feedback/'})
        self.assertTrue(form.is_valid(), form.errors)
        page = form.save()
        self.assertEqual(page.seo_title_en, 'Service heading')
        self.assertEqual(page.seo_description_en, 'Service description')

    def test_service_uses_english_content_as_fallback(self):
        page = ServicePage.objects.create(
            slug='test-service',
            header_title_en='Test service',
            title_en='Test title',
        )
        with override('uz'):
            self.assertEqual(page.get_header_title(), 'Test service')

    def test_items_are_ordered_inside_section(self):
        page = ServicePage.objects.create(
            slug='ordered-service',
            header_title_en='Ordered service',
            title_en='Ordered title',
        )
        ServicePageItem.objects.create(service=page, section='feature', order=20, title_en='Second')
        ServicePageItem.objects.create(service=page, section='feature', order=10, title_en='First')
        self.assertEqual(list(page.items.values_list('title_en', flat=True)), ['First', 'Second'])


class ContentPageViewTests(TestCase):
    def setUp(self):
        self.service, _ = ServicePage.objects.update_or_create(
            slug='electric-power',
            defaults={
                'header_title_en': 'Database electric title',
                'title_en': 'Database service content',
                'description_en': 'Database description',
                'is_active': True,
            },
        )
        self.project, _ = ProjectPage.objects.update_or_create(
            slug='oil-production',
            defaults={
                'header_title_en': 'Database oil title',
                'title_en': 'Database project content',
                'description_en': 'Database description',
                'is_active': True,
            },
        )

    def test_service_route_renders_database_content(self):
        response = self.client.get(reverse('service_detail', kwargs={'slug': 'electric-power'}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Database electric title')

    def test_project_route_renders_database_content(self):
        response = self.client.get(reverse('project_detail', kwargs={'slug': 'oil-production'}))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Database oil title')

    def test_inactive_page_returns_404(self):
        self.service.is_active = False
        self.service.save(update_fields=['is_active'])
        self.assertEqual(self.client.get(reverse('service_detail', kwargs={'slug': 'electric-power'})).status_code, 404)

    def test_service_renders_blocks_inside_dynamic_section(self):
        section = ServicePageSection.objects.create(
            service=self.service,
            internal_name='Test afzalliklar',
            section_type='list',
            title_en='Section title',
        )
        ServicePageItem.objects.create(
            service=self.service,
            page_section=section,
            section='highlight',
            title_en='Section block title',
        )
        response = self.client.get(reverse('service_detail', kwargs={'slug': 'electric-power'}))
        self.assertContains(response, 'content-section-list')
        self.assertContains(response, 'Section block title')

    def test_new_section_types_render_on_service_and_project_pages(self):
        for page, url in ((self.service, 'service_detail'), (self.project, 'project_detail')):
            for section_type in ('image_text', 'text', 'gallery', 'cta'):
                page.sections.create(internal_name=section_type, section_type=section_type, title_en='Section ' + section_type, button_label_en='Contact', button_url='/feedback/')
            response = self.client.get(reverse(url, kwargs={'slug': page.slug}))
            for section_type in ('image_text', 'text', 'gallery', 'cta'):
                self.assertContains(response, 'content-section-' + section_type)
            self.assertContains(response, 'href="/feedback/"')


class ContentPagePanelTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user(
            username='panel-user',
            password='test-password',
            is_staff=True,
        )

    def test_staff_can_open_service_page_list(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse('panel_resource_list', args=['service-pages']))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'panel-nav-icon')

    def test_non_staff_cannot_open_project_page_list(self):
        user = get_user_model().objects.create_user(username='regular-user', password='test-password')
        self.client.force_login(user)
        response = self.client.get(reverse('panel_resource_list', args=['project-pages']))
        self.assertEqual(response.status_code, 404)

    def test_staff_can_open_package_two_sections(self):
        self.client.force_login(self.staff)
        for slug in ('albums', 'documents'):
            response = self.client.get(reverse('panel_resource_list', args=[slug]))
            self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get(reverse('panel_site_settings')).status_code, 200)

    def test_dashboard_uses_grouped_uzbek_navigation_and_quick_actions(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse('panel_dashboard'))
        self.assertContains(response, 'Boshqaruv markazi')
        self.assertContains(response, 'Sayt kontenti')
        self.assertContains(response, 'Media va fayllar')
        self.assertContains(response, 'href="{}"'.format(reverse('panel_resource_create', args=['news'])))

    def test_multilingual_resource_form_has_readable_language_tabs(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse('panel_resource_create', args=['news']))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'O‘zbekcha')
        self.assertContains(response, 'Русский')
        self.assertContains(response, 'Qo‘shimcha sozlamalar')

        page_response = self.client.get(reverse('panel_resource_create', args=['service-pages']))
        self.assertContains(page_response, 'Sahifa yuqori qismi')
        self.assertContains(page_response, 'Asosiy mazmun')
        self.assertContains(page_response, 'Qidiruv tizimi uchun')
        self.assertContains(page_response, 'Yangi section qo‘shish')
        self.assertContains(page_response, 'Blok qo‘shish')
        self.assertContains(page_response, 'Taxminiy ko‘rinishi')
        self.assertContains(page_response, 'Qisqa afzallik')

    def test_content_block_formset_starts_empty_and_adds_blocks_on_demand(self):
        formset = ServicePageItemFormSet(instance=ServicePage())
        self.assertEqual(formset.extra, 0)
        self.assertEqual(formset.total_form_count(), 0)

    def test_section_can_contain_multiple_blocks(self):
        page = ServicePage.objects.create(slug='section-test', header_title_en='Test', title_en='Test')
        section = ServicePageSection.objects.create(
            service=page,
            internal_name='Afzalliklar',
            section_type='list',
        )
        for order in (10, 20):
            ServicePageItem.objects.create(
                service=page,
                page_section=section,
                section='highlight',
                order=order,
                title_en=f'Block {order}',
            )
        self.assertEqual(section.blocks.count(), 2)

    def test_deleting_section_removes_its_blocks_when_saved(self):
        page = ServicePage.objects.create(slug='delete-section-test', header_title_en='Test', title_en='Test')
        section = page.sections.create(internal_name='Test', section_type='list')
        block = section.blocks.create(service=page, section='highlight', title_en='Block')
        data = {
            'sections-TOTAL_FORMS': '1', 'sections-INITIAL_FORMS': '1',
            'sections-MIN_NUM_FORMS': '0', 'sections-MAX_NUM_FORMS': '1000',
            'sections-0-id': str(section.pk), 'sections-0-DELETE': 'on',
            'items-TOTAL_FORMS': '1', 'items-INITIAL_FORMS': '1',
            'items-MIN_NUM_FORMS': '0', 'items-MAX_NUM_FORMS': '1000',
            'items-0-id': str(block.pk), 'items-0-page_section': str(section.pk),
            'items-0-section': 'highlight', 'items-0-title_en': 'Block', 'items-0-order': '0',
        }
        sections = ServicePageSectionFormSet(data, instance=page, prefix='sections')
        blocks = ServicePageItemFormSet(data, instance=page, prefix='items', form_kwargs={'page': page})
        self.assertTrue(sections.is_valid(), sections.errors)
        self.assertTrue(blocks.is_valid(), blocks.errors)
        _save_section_page_formsets(page, 'service-pages', sections, blocks)
        self.assertFalse(page.sections.filter(pk=section.pk).exists())
        self.assertFalse(ServicePageItem.objects.filter(pk=block.pk).exists())

    def test_all_section_types_are_available_for_both_page_types(self):
        expected = {choice[0] for choice in ServicePageSection.SectionType.choices}
        for form_class in (ServicePageSectionForm, ProjectPageSectionForm):
            self.assertEqual({value for value, _ in form_class().fields['section_type'].choices if value}, expected)

    def test_unsafe_cta_url_is_rejected(self):
        form = ServicePageSectionForm(data={'internal_name': 'Aloqa', 'section_type': 'cta', 'background': 'white', 'columns': 3, 'order': 1, 'button_url': '//evil.example'})
        self.assertFalse(form.is_valid())
        self.assertIn('button_url', form.errors)

    def test_saved_section_with_content_cannot_change_type(self):
        page = ServicePage.objects.create(slug='locked-section', header_title_en='Test', title_en='Test')
        section = page.sections.create(internal_name='Mavjud', section_type='text', title_uz='Ma’lumot')
        form = ServicePageSectionForm(data={'internal_name': 'Mavjud', 'section_type': 'gallery', 'background': 'white', 'columns': 3, 'order': 0, 'title_uz': 'Ma’lumot'}, instance=section)
        self.assertTrue(form.fields['section_type'].disabled)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().section_type, 'text')

    def test_saved_empty_section_allows_type_change_but_blocks_lock_it(self):
        page = ServicePage.objects.create(slug='empty-section', header_title_en='Test', title_en='Test')
        section = page.sections.create(internal_name='Bo‘sh', section_type='list')
        form = ServicePageSectionForm(data={'internal_name': 'Bo‘sh', 'section_type': 'cards', 'background': 'white', 'columns': 3, 'order': 0}, instance=section)
        self.assertFalse(form.fields['section_type'].disabled)
        self.assertTrue(form.is_valid(), form.errors)
        form.save()
        section.blocks.create(service=page, section='feature', title_en='Block')
        self.assertTrue(ServicePageSectionForm(instance=section).fields['section_type'].disabled)

    def test_new_section_and_block_can_be_saved_together(self):
        page = ServicePage.objects.create(slug='nested-save', header_title_en='Test', title_en='Test')
        data = {
            'sections-TOTAL_FORMS': '1', 'sections-INITIAL_FORMS': '0',
            'sections-MIN_NUM_FORMS': '0', 'sections-MAX_NUM_FORMS': '1000',
            'sections-0-client_key': 'new-section-0',
            'sections-0-internal_name': 'Kartalar', 'sections-0-section_type': 'cards',
            'sections-0-background': 'white', 'sections-0-columns': '3',
            'sections-0-order': '10', 'sections-0-is_active': 'on',
            'sections-0-badge_uz': '', 'sections-0-badge_ru': '', 'sections-0-badge_en': '',
            'sections-0-title_uz': '', 'sections-0-title_ru': '', 'sections-0-title_en': '',
            'sections-0-description_uz': '', 'sections-0-description_ru': '', 'sections-0-description_en': '',
            'items-TOTAL_FORMS': '1', 'items-INITIAL_FORMS': '0',
            'items-MIN_NUM_FORMS': '0', 'items-MAX_NUM_FORMS': '1000',
            'items-0-section_client_key': 'new-section-0', 'items-0-page_section': '',
            'items-0-section': 'highlight', 'items-0-title_en': 'New card',
            'items-0-title_uz': '', 'items-0-title_ru': '',
            'items-0-description_uz': '', 'items-0-description_ru': '', 'items-0-description_en': '',
            'items-0-icon': '', 'items-0-value': '', 'items-0-order': '10', 'items-0-is_active': 'on',
        }
        sections = ServicePageSectionFormSet(data, instance=page, prefix='sections')
        blocks = ServicePageItemFormSet(data, instance=page, prefix='items', form_kwargs={'page': page})
        self.assertTrue(sections.is_valid(), sections.errors)
        self.assertTrue(blocks.is_valid(), blocks.errors)
        _save_section_page_formsets(page, 'service-pages', sections, blocks)
        section = page.sections.get(internal_name='Kartalar')
        block = section.blocks.get(title_en='New card')
        self.assertEqual(block.section, 'feature')


class SiteSettingsTests(TestCase):
    def test_global_settings_override_legacy_site_content(self):
        settings_object = SiteSettings.load()
        settings_object.phone = '+998 00 000 00 00'
        settings_object.save(update_fields=['phone'])
        response = self.client.get(reverse('home'))
        self.assertEqual(response.context['site_content']['global_phone'], '+998 00 000 00 00')

    def test_singleton_always_uses_primary_key_one(self):
        settings_object = SiteSettings(site_name_en='Test')
        settings_object.save()
        self.assertEqual(settings_object.pk, 1)


class UploadValidatorTests(TestCase):
    class FakeFile:
        def __init__(self, size):
            self.size = size

    def test_image_size_limit(self):
        validate_image_size(self.FakeFile(MAX_IMAGE_SIZE))
        with self.assertRaisesMessage(ValidationError, '8 MB'):
            validate_image_size(self.FakeFile(MAX_IMAGE_SIZE + 1))

    def test_document_size_limit(self):
        validate_document_size(self.FakeFile(MAX_DOCUMENT_SIZE))
        with self.assertRaisesMessage(ValidationError, '20 MB'):
            validate_document_size(self.FakeFile(MAX_DOCUMENT_SIZE + 1))


class MenuAndSEOTests(TestCase):
    def test_home_menu_marks_the_page_and_leaves_its_section_link_inactive(self):
        with override('uz'):
            home_url = reverse('home')
            response = self.client.get(home_url)
        self.assertContains(response, f'<a href="{home_url}" class="nav-item nav-link active" aria-current="page">Bosh sahifa</a>', html=True)
        self.assertContains(response, f'<a href="{home_url}#about" class="nav-item nav-link">Biz haqimizda</a>', html=True)

    def test_slug_history_redirects_directly_and_menu_follows_current_project(self):
        page = ProjectPage.objects.create(slug='first-address', header_title_en='Project', title_en='Project')
        item = MenuItem.objects.create(location='navbar', label_en='Project', named_url='project:first-address')
        page.slug = 'second-address'
        page.save()
        page.slug = 'third-address'
        page.save()
        target = reverse('project_detail', kwargs={'slug': 'third-address'})
        for old_slug in ('first-address', 'second-address'):
            response = self.client.get(reverse('project_detail', kwargs={'slug': old_slug}))
            self.assertEqual(response.status_code, 301)
            self.assertEqual(response.url, target)
        self.assertEqual(item.get_url(), target)
        page.is_active = False
        page.save(update_fields=['is_active'])
        self.assertEqual(self.client.get(reverse('project_detail', kwargs={'slug': 'first-address'})).status_code, 404)

    def test_history_is_not_reused_by_another_service(self):
        page = ServicePage.objects.create(slug='old-service-url', header_title_en='Test', title_en='Test')
        page.slug = 'new-service-url'
        page.save()
        other = ServicePage.objects.create(header_title_en='Old service url', title_en='Test')
        self.assertEqual(other.slug, 'old-service-url-2')
        form = ServicePageForm(data={'order': 0, 'header_title_en': 'Another', 'title_en': 'Another', 'url_slug': 'old-service-url'})
        self.assertFalse(form.is_valid())
        self.assertIn('url_slug', form.errors)

    def test_news_slug_history_redirect_and_numeric_route(self):
        from news.models import News
        from datetime import date
        item = News.objects.create(title_uz='Birinchi', title_ru='Первый', title_en='First', body_uz='Matn', body_ru='Текст', body_en='Text', image='news/test.jpg', published_at=date(2026, 1, 1))
        old = item.slug
        item.slug = 'yangi-manzil'
        item.save()
        response = self.client.get(reverse('news_detail_slug', kwargs={'slug': old}))
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response.url, item.get_absolute_url())
        self.assertEqual(self.client.get(reverse('news_detail', args=[item.pk])).url, item.get_absolute_url())

    def test_news_form_rejects_reserved_old_url_and_preserves_editable_value(self):
        from news.models import News
        from datetime import date
        values = {'title_uz': 'Birinchi', 'title_ru': 'Первый', 'title_en': 'First', 'body_uz': 'Matn', 'body_ru': 'Текст', 'body_en': 'Text', 'image': 'news/test.jpg', 'published_at': date(2026, 1, 1)}
        item = News.objects.create(**values)
        old_slug = item.slug
        item.slug = 'yangi-url'
        item.save()
        other = News.objects.create(**values)
        post = {**values, 'category': 'news', 'published_at': '2026-01-01', 'url_slug': old_slug}
        import base64
        from django.core.files.uploadedfile import SimpleUploadedFile
        image = SimpleUploadedFile('test.png', base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/aX8AAAAASUVORK5CYII='), content_type='image/png')
        form = NewsForm(data=post, files={'image': image}, instance=other)
        self.assertFalse(form.is_valid())
        self.assertIn('url_slug', form.errors)
        self.assertEqual(NewsForm(instance=item).initial['url_slug'], 'yangi-url')

    def test_news_slug_and_old_numeric_redirect(self):
        from news.models import News
        from datetime import date
        data = {'title_uz': 'Yangi loyiha', 'title_ru': 'Новость', 'title_en': 'News', 'body_uz': 'Batafsil', 'body_ru': 'Текст', 'body_en': 'Text', 'image': 'news/test.jpg', 'published_at': date(2026, 1, 1)}
        first = News.objects.create(**data)
        second = News.objects.create(**data)
        self.assertEqual((first.slug, second.slug), ('yangi-loyiha', 'yangi-loyiha-2'))
        response = self.client.get(reverse('news_detail', args=[first.pk]))
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response.url, first.get_absolute_url())
        first.title_uz = 'Boshqa sarlavha'
        first.save()
        self.assertEqual(first.slug, 'yangi-loyiha')

    def test_legacy_service_url_redirects(self):
        response = self.client.get(reverse('electric_power'))
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response.url, reverse('service_detail', kwargs={'slug': 'electric-power'}))
    def test_panel_menu_tabs_search_and_parent_group_pagination(self):
        staff = get_user_model().objects.create_user(username='menu-staff', password='test-password', is_staff=True)
        self.client.force_login(staff)
        for index in range(12):
            root = MenuItem.objects.create(location='footer', order=100 + index, label_en=f'Test root {index}')
            MenuItem.objects.create(location='footer', parent=root, label_en=f'Needle child {index}', named_url='home')
        url = reverse('panel_resource_list', args=['menu-items'])
        response = self.client.get(url, {'location': 'footer', 'q': 'Needle', 'page': 2})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Needle child')
        self.assertContains(response, 'Test root')
        self.assertContains(response, 'location=footer&amp;q=Needle&amp;page=1')
        self.assertNotContains(response, 'Elektr ta’minoti')

    def test_menu_create_defaults_to_selected_location(self):
        staff = get_user_model().objects.create_user(username='menu-creator', password='test-password', is_staff=True)
        self.client.force_login(staff)
        response = self.client.get(reverse('panel_resource_create', args=['menu-items']), {'location': 'footer'})
        self.assertEqual(response.context['form']['location'].value(), 'footer')

    def test_new_project_can_be_selected_and_opened_in_each_language(self):
        page = ProjectPage.objects.create(slug='new-project-test', header_title_en='New project', title_en='New project')
        form = MenuItemForm(data={'location': 'navbar', 'order': 1, 'is_active': 'on', 'label_en': 'New project', 'link_type': 'page', 'page_target': f'project:{page.slug}'})
        self.assertTrue(form.is_valid(), form.errors)
        item = form.save()
        for language in ('uz', 'ru', 'en'):
            with override(language):
                self.assertEqual(item.get_url(), reverse('project_detail', kwargs={'slug': page.slug}))
                self.assertEqual(self.client.get(item.get_url()).status_code, 200)
        page.is_active = False
        page.save(update_fields=['is_active'])
        self.assertEqual(item.get_url(), '#')

    def test_manual_internal_and_external_links_and_unsafe_url(self):
        for url in ('/uz/feedback/', 'https://example.com/path'):
            form = MenuItemForm(data={'location': 'navbar', 'order': 1, 'label_en': 'Link', 'link_type': 'manual', 'manual_url': url})
            self.assertTrue(form.is_valid(), form.errors)
            self.assertEqual(form.save().get_url(), url)
        form = MenuItemForm(data={'location': 'navbar', 'order': 1, 'label_en': 'Link', 'link_type': 'manual', 'manual_url': '//evil.example'})
        self.assertFalse(form.is_valid())

    def test_existing_query_and_anchor_are_preserved(self):
        item = MenuItem.objects.get(named_url='news_list', query_string='category=events')
        form = MenuItemForm(data={'location': item.location, 'parent': item.parent_id, 'order': item.order, 'is_active': 'on', 'label_en': item.label_en, 'label_uz': item.label_uz, 'label_ru': item.label_ru, 'link_type': 'page', 'page_target': 'news_list'}, instance=item)
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().query_string, 'category=events')
    def test_seeded_menu_is_rendered(self):
        with override('en'):
            response = self.client.get(reverse('home'))
        self.assertContains(response, 'Services')
        self.assertNotContains(response, 'href="#"><i class="bi bi-arrow-right')

    def test_menu_item_builds_query_string(self):
        item = MenuItem.objects.get(named_url='news_list', query_string='category=events')
        self.assertIn('?category=events', item.get_url())

    def test_page_seo_overrides_default_title(self):
        seo = PageSEO.objects.get(route_name='home')
        seo.title_en = 'Custom homepage SEO'
        seo.save(update_fields=['title_en'])
        with override('en'):
            response = self.client.get(reverse('home'))
        self.assertContains(response, '<title>Custom homepage SEO |', html=False)


class SearchTests(TestCase):
    def test_search_finds_service_page(self):
        ServicePage.objects.update_or_create(
            slug='electric-power',
            defaults={'header_title_en': 'Unique transformer service', 'title_en': 'Power', 'is_active': True},
        )
        response = self.client.get(reverse('search'), {'q': 'transformer'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Unique transformer service')

    def test_short_search_is_not_executed(self):
        response = self.client.get(reverse('search'), {'q': 'a'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['query'], 'a')
        self.assertEqual(response.context['results'], [])


class ContactProtectionTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_honeypot_submission_is_rejected(self):
        response = self.client.post(reverse('feedback'), {
            'name': 'Bot', 'email': '', 'phone': '',
            'message': 'This is a sufficiently long message.', 'website': 'spam.example',
        })
        self.assertEqual(response.status_code, 302)
        from contact.models import ContactSubmission
        self.assertEqual(ContactSubmission.objects.count(), 0)

    def test_invalid_email_is_rejected(self):
        self.client.post(reverse('feedback'), {
            'name': 'Person', 'email': 'not-an-email', 'phone': '+998901234567',
            'message': 'This is a sufficiently long message.', 'website': '',
        })
        from contact.models import ContactSubmission
        self.assertEqual(ContactSubmission.objects.count(), 0)


class PanelLoginSecurityTests(TestCase):
    def test_failed_logins_are_shared_between_panel_and_django_admin(self):
        from .models import AdminLoginAttempt
        get_user_model().objects.create_user(username='rate-staff', password='correct-password', is_staff=True)
        for index in range(5):
            url = reverse('panel_login') if index % 2 == 0 else reverse('admin:login')
            response = self.client.post(url, {'username': 'rate-staff', 'password': 'wrong-password'})
            self.assertEqual(response.status_code, 200)
        response = self.client.post(reverse('panel_login'), {'username': 'rate-staff', 'password': 'correct-password'})
        self.assertEqual(response.status_code, 429)
        self.assertIn('Retry-After', response)
        self.assertEqual(AdminLoginAttempt.objects.get().failures, 5)

    def test_successful_login_clears_failed_attempts(self):
        from .models import AdminLoginAttempt
        get_user_model().objects.create_user(username='rate-staff', password='correct-password', is_staff=True)
        self.client.post(reverse('panel_login'), {'username': 'rate-staff', 'password': 'wrong-password'})
        response = self.client.post(reverse('panel_login'), {'username': 'rate-staff', 'password': 'correct-password'})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(AdminLoginAttempt.objects.exists())

    def test_block_expires_and_ip_is_independent(self):
        from datetime import timedelta
        from django.utils import timezone
        from .models import AdminLoginAttempt
        for _ in range(5):
            self.client.post(reverse('panel_login'), {'username': 'missing', 'password': 'wrong'})
        self.assertEqual(self.client.post(reverse('panel_login'), {'username': 'missing', 'password': 'wrong'}, REMOTE_ADDR='192.0.2.1').status_code, 200)
        AdminLoginAttempt.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.client.post(reverse('panel_login'), {'username': 'missing', 'password': 'wrong'}).status_code, 200)

    def test_external_next_url_is_not_used(self):
        get_user_model().objects.create_user(
            username='safe-staff', password='test-password', is_staff=True,
        )
        response = self.client.post(
            f"{reverse('panel_login')}?next=https://evil.example/steal",
            {'username': 'safe-staff', 'password': 'test-password'},
        )
        self.assertRedirects(response, reverse('panel_dashboard'), fetch_redirect_response=False)
