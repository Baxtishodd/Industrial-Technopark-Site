from datetime import timedelta
from unittest.mock import patch
from urllib.parse import urlencode, urlsplit

from django.contrib.auth import get_user_model
from django.db import DatabaseError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.utils.translation import override

from .models import InvestmentOpportunity, PageVisit, ProjectPage, SearchQueryLog, SearchResultClick, ServicePage


@override_settings(SECURE_SSL_REDIRECT=False)
class SearchAnalyticsTests(TestCase):
    @patch('core.views.SEARCH_RESULTS_PER_PAGE', 2)
    def test_public_pagination_preserves_filters_search_log_and_result_position(self):
        query = 'Zarqalam pagination'
        for index in range(3):
            ProjectPage.objects.create(header_title_en=f'{query} project {index}')
        ServicePage.objects.create(header_title_en='Example service', description_en=query)

        with override('uz'):
            search_url = reverse('search')
        first = self.client.get(search_url, {'q': query})
        log = SearchQueryLog.objects.get()
        self.assertEqual(log.result_count, 4)
        self.assertEqual(len(first.context['results']), 2)
        self.assertContains(first, 'aria-current="page"')
        self.assertContains(first, 'Keyingi')
        page_two = self.client.get(search_url + first.context['next_url'])
        self.assertEqual(page_two.context['page_obj'].number, 2)
        self.assertEqual({result['type'] for result in page_two.context['results']}, {'project', 'service'})

        project_filter_url = next(
            url for kind, _, _, url in first.context['result_filters'] if kind == 'project'
        )
        filtered = self.client.get(search_url + project_filter_url)
        self.assertEqual(filtered.context['result_count'], 3)
        self.assertContains(filtered, 'data-result-filter="project" aria-current="true"')
        self.assertIn('type=project', filtered.context['next_url'])
        filtered_second = self.client.get(search_url + filtered.context['next_url'])
        self.assertIn('type=project', filtered_second.context['previous_url'])
        result, = filtered_second.context['results']
        self.assertEqual(result['type'], 'project')
        self.client.get(result['click_url'])
        self.assertEqual(SearchQueryLog.objects.count(), 1)
        click = SearchResultClick.objects.get()
        self.assertEqual((click.search, click.position), (log, 3))

    def test_english_title_in_uzbek_search_opens_the_english_page(self):
        with override('uz'):
            search_url = reverse('search')
            uzbek_url = reverse('project_detail', args=['flour-production'])
        with override('en'):
            english_url = reverse('project_detail', args=['flour-production'])
            contact_url = reverse('feedback')

        response = self.client.get(search_url, {'q': 'flour production'})
        result = next(result for result in response.context['results'] if result['url'] == english_url)
        self.assertEqual(result['language'], 'en')
        self.assertIn('Flour Production', result['title'])
        self.assertContains(response, 'lang="en" hreflang="en"')
        arrival = self.client.get(result['click_url'], follow=True)
        self.assertEqual(arrival.status_code, 200)
        self.assertEqual(arrival.wsgi_request.LANGUAGE_CODE, 'en')
        search = SearchQueryLog.objects.get()
        click = SearchResultClick.objects.get()
        self.assertEqual((search.language, click.language, click.destination), ('uz', 'en', english_url))
        self.assertEqual(PageVisit.objects.get().search_click, click)

        response = self.client.get(search_url, {'q': 'Nasaf Gold'})
        result = next(result for result in response.context['results'] if result['url'] == uzbek_url)
        self.assertEqual(result['language'], 'uz')
        response = self.client.get(search_url, {'q': 'contact us'})
        self.assertEqual(response.context['results'][0]['url'], contact_url)

    def test_search_indexes_active_content_beyond_titles(self):
        project = ProjectPage.objects.create(slug='searchable-project', header_title_en='Zarqalam')
        section = project.sections.create(internal_name='Jarayon', section_type='steps')
        section.blocks.create(
            project=project, section='stage', title_uz='Bugʻdoy <b>qabul qilish</b>',
        )
        section.blocks.create(
            project=project, section='stage', title_en='Hidden workflow alpha', is_active=False,
        )
        hidden_section = project.sections.create(internal_name='Yashirin', section_type='text', is_active=False)
        hidden_section.blocks.create(
            project=project, section='stage', title_en='Hidden workflow beta',
        )
        investment = InvestmentOpportunity.objects.create(
            title_uz='Zarqalam obyekt', infrastructure_uz='Maxsus sovutish ombori', is_active=True,
        )
        InvestmentOpportunity.objects.create(
            title_uz='Yashirin obyekt', infrastructure_uz='Maxsus sovutish ombori',
        )
        with override('uz'):
            search_url = reverse('search')
            project_url = reverse('project_detail', args=[project.slug])
            investment_url = investment.get_absolute_url()
        response = self.client.get(search_url, {'q': "qabul   bug'doy"})
        self.assertIn(project_url, [result['url'] for result in response.context['results']])
        response = self.client.get(search_url, {'q': 'sovutish ombori'})
        self.assertEqual([result['url'] for result in response.context['results']], [investment_url])
        response = self.client.get(search_url, {'q': 'hidden workflow'})
        self.assertEqual(response.context['results'], [])
        with override('en'):
            response = self.client.get(reverse('search'), {'q': 'contact us'})
            self.assertIn(reverse('feedback'), [result['url'] for result in response.context['results']])

    def test_click_and_arrival_are_linked_to_the_search_and_account(self):
        user = get_user_model().objects.create_user(username='analytics-reader', is_staff=True)
        self.client.force_login(user)
        service = ServicePage.objects.create(
            slug='tracking-example', header_title_en='Tracking example',
            header_title_uz='Tracking example', header_title_ru='Tracking example',
        )
        url = reverse('service_detail', args=[service.slug])
        response = self.client.get(reverse('search'), {'q': 'Tracking example'})
        result, = response.context['results']
        search = SearchQueryLog.objects.get()
        self.assertEqual((search.user, search.result_count), (user, 1))

        self.client.head(result['click_url'])
        self.client.get(result['click_url'], headers={'Sec-Purpose': 'prefetch'})
        self.assertFalse(SearchResultClick.objects.exists())
        arrival = self.client.get(result['click_url'], follow=True)
        click = SearchResultClick.objects.get()
        self.assertEqual((click.search, click.destination, click.position), (search, url, 1))
        visit = PageVisit.objects.get()
        self.assertEqual((visit.user, visit.visitor_id, visit.path), (user, search.visitor_id, url))
        self.assertTrue(visit.from_search)
        self.client.get(arrival.redirect_chain[-1][0])
        self.client.get(url, {'untracked': 'not stored'})
        self.assertEqual(PageVisit.objects.filter(path=url).count(), 3)

        panel_url = reverse('panel_search_analytics')
        history = self.client.get(panel_url, {'view': 'history'})
        self.assertContains(history, 'analytics-reader')
        self.assertContains(history, url)
        visits = self.client.get(panel_url, {'view': 'visits'})
        row, = list(visits.context['page_obj'])
        self.assertEqual((row['views'], row['visitors'], row['from_search_count']), (3, 1, 1))
        details = self.client.get(panel_url, {'view': 'visits', 'path': url})
        self.assertContains(details, 'analytics-reader')
        self.assertEqual(PageVisit.objects.count(), 3)

    def test_other_browser_can_follow_shared_link_without_attributing_click(self):
        ServicePage.objects.create(slug='shared-search', title_en='Shared search destination')
        response = self.client.get(reverse('search'), {'q': 'Shared search destination'})
        result, = response.context['results']
        self.client.cookies.clear()
        redirect = self.client.get(result['click_url'])
        self.assertRedirects(redirect, result['url'], fetch_redirect_response=False)
        self.assertFalse(SearchResultClick.objects.exists())

        path = urlsplit(result['click_url']).path
        bad_response = self.client.get(path + '?' + urlencode({'result': 'invalid'}))
        self.assertEqual(bad_response.status_code, 404)

    def test_language_switch_preserves_click_attribution_without_a_second_search(self):
        ServicePage.objects.create(
            slug='language-example', header_title_uz='Zarqalam xizmat', header_title_ru='Услуга Zarqalam',
        )
        with override('uz'):
            first = self.client.get(reverse('search'), {'q': 'Zarqalam'})
        log = SearchQueryLog.objects.get()
        self.assertContains(first, f'lang_switch=1&amp;search_id={log.pk}')
        with override('ru'):
            switched = self.client.get(reverse('search'), {
                'q': 'Zarqalam', 'lang_switch': '1', 'search_id': log.pk,
            })
        result, = switched.context['results']
        self.client.get(result['click_url'], follow=True)
        self.assertEqual(SearchQueryLog.objects.count(), 1)
        click = SearchResultClick.objects.get()
        self.assertEqual((click.search, click.language), (log, 'ru'))
        self.assertTrue(PageVisit.objects.get().from_search)

    def test_search_records_shown_results_and_zero_results(self):
        ServicePage.objects.create(title_uz='Qidiruv sinov xizmati', is_active=True)
        url = reverse('search')
        self.client.get(url, {'q': ' Qidiruv sinov xizmati '})
        self.client.get(url, {'q': 'Noma’lum qidiruv iborasi'})
        for query in ('', '  ', 'a'):
            self.client.get(url, {'q': query})
        self.client.head(url, {'q': 'Qidiruv sinov xizmati'})
        logs = list(SearchQueryLog.objects.order_by('pk'))
        self.assertEqual(len(logs), 2)
        self.assertEqual(logs[0].query, 'Qidiruv sinov xizmati')
        self.assertEqual(logs[0].normalized_query, 'qidiruv sinov xizmati')
        self.assertEqual(logs[0].result_count, 1)
        self.assertEqual(logs[1].result_count, 0)

    def test_analytics_write_failure_does_not_break_public_search(self):
        with patch.object(SearchQueryLog.objects, 'create', side_effect=DatabaseError), self.assertLogs('core.search_analytics', level='WARNING'):
            response = self.client.get(reverse('search'), {'q': 'sinov'})
        self.assertEqual(response.status_code, 200)

    def test_language_switch_keeps_search_phrase_without_recording_another_search(self):
        query = 'Zarqalam & sinov'
        with override('uz'):
            response = self.client.get(reverse('search'), {'q': query})
        with override('en'):
            english_url = reverse('search')
        self.assertContains(response, f'{english_url}?q=Zarqalam%20%26%20sinov&amp;lang_switch=1')
        response = self.client.get(english_url, {'q': query, 'lang_switch': '1'})
        self.assertEqual(response.context['query'], query)
        self.assertEqual(SearchQueryLog.objects.count(), 1)
        self.assertContains(response, 'aria-current="true"')

    def test_search_renders_localized_cards_and_only_available_filters(self):
        ServicePage.objects.create(
            title_uz='Zarqalam xizmati', title_ru='Услуга Zarqalam',
            description_uz='<b>Mahalliy xizmat tavsifi.</b>', is_active=True,
        )
        ProjectPage.objects.create(title_uz='Zarqalam loyihasi', title_ru='Проект Zarqalam', is_active=True)

        with override('uz'):
            response = self.client.get(reverse('search'), {'q': 'Zarqalam'})
        self.assertContains(response, '“Zarqalam” bo‘yicha 2 ta natija')
        self.assertContains(response, 'data-result-filter="service"')
        self.assertContains(response, 'data-result-filter="project"')
        self.assertNotContains(response, 'data-result-filter="gallery"')
        self.assertContains(response, '<span class="site-search-result-type">Xizmat</span>', html=True)
        self.assertContains(response, '<p>Mahalliy xizmat tavsifi.</p>', html=True)

        with override('ru'):
            response = self.client.get(reverse('search'), {'q': 'Zarqalam'})
        self.assertContains(response, 'По запросу «Zarqalam» найдено 2 результата')
        self.assertContains(response, '<span class="site-search-result-type">Услуга</span>', html=True)

    def test_search_empty_state_includes_the_escaped_search_phrase(self):
        with override('uz'):
            response = self.client.get(reverse('search'), {'q': 'Zarqalam <b>'})
        self.assertContains(response, '“Zarqalam &lt;b&gt;” bo‘yicha natija topilmadi')
        self.assertContains(response, 'Qisqaroq ibora yoki boshqa yozilish bilan qayta qidiring.')

    def test_panel_requires_staff(self):
        url = reverse('panel_search_analytics')
        self.assertEqual(self.client.get(url).status_code, 302)
        user = get_user_model().objects.create_user(username='search-visitor')
        self.client.force_login(user)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_panel_groups_variants_and_filters_by_phrase_language_and_date(self):
        self.client.force_login(get_user_model().objects.create_user(username='search-staff', is_staff=True))
        with override('uz'):
            search_url = reverse('search')
            for term in ('Zarqalam sinovi', ' ZARQALAM   SINOVI '):
                self.client.get(search_url, {'q': term})
        with override('ru'):
            self.client.get(reverse('search'), {'q': 'zarqalam sinovi'})

        today = timezone.localdate()
        old = SearchQueryLog.objects.create(query='Eski', normalized_query='eski', result_count=1, language='uz')
        SearchQueryLog.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=8))
        url = reverse('panel_search_analytics')
        response = self.client.get(url, {'start': today.isoformat(), 'end': today.isoformat()})
        row, = list(response.context['page_obj'])
        self.assertEqual((row['total'], row['query']), (3, 'zarqalam sinovi'))
        self.assertEqual(response.context['stats']['unique'], 1)

        response = self.client.get(url, {'q': 'ZARQALAM', 'language': 'uz', 'sort': 'no-results'})
        row, = list(response.context['page_obj'])
        self.assertEqual(row['total'], 2)
        self.assertEqual(row['query'], 'ZARQALAM   SINOVI')
        self.assertEqual(row['last_result_count'], 0)

        response = self.client.get(reverse('panel_dashboard'))
        self.assertEqual(response.context['search_stats'], {'today': 3, 'week': 3, 'no_results': 3})
        self.assertContains(response, 'zarqalam sinovi')
