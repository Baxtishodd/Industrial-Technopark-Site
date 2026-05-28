from dataclasses import dataclass
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from contact.models import ContactSubmission
from core.models import Leadership, Management, PartnerLogo, SiteContent
from news.models import News

from .panel_forms import (
    ContactSubmissionProcessForm,
    LeadershipForm,
    ManagementForm,
    NewsForm,
    PartnerLogoForm,
    SiteContentForm,
    SiteContentSectionForm,
)


@dataclass(frozen=True)
class PanelResource:
    slug: str
    title: str
    model: type
    form_class: type
    list_columns: tuple[str, ...]
    create_label: str
    empty_text: str
    ordering: tuple[str, ...] = ('-pk',)


@dataclass(frozen=True)
class SiteContentFieldDefinition:
    key: str
    label: str
    help_text: str = ''
    widget: str = 'text'
    rows: int = 3


@dataclass(frozen=True)
class SiteContentSectionDefinition:
    slug: str
    title: str
    description: str
    group: str
    fields: tuple[SiteContentFieldDefinition, ...]


PANEL_RESOURCES = {
    'site-content': PanelResource(
        slug='site-content',
        title="Sayt matnlari",
        model=SiteContent,
        form_class=SiteContentForm,
        list_columns=('group', 'label', 'key', 'sort_order'),
        create_label="Yangi matn qo'shish",
        empty_text="Hozircha sayt matnlari yo'q.",
        ordering=('group', 'sort_order', 'label'),
    ),
    'management': PanelResource(
        slug='management',
        title='Management',
        model=Management,
        form_class=ManagementForm,
        list_columns=('order', 'fullname_uz', 'position_uz', 'phone', 'email'),
        create_label="Yangi management qo'shish",
        empty_text="Hozircha management ma'lumotlari yo'q.",
        ordering=('order', 'fullname_uz'),
    ),
    'leadership': PanelResource(
        slug='leadership',
        title='Leadership',
        model=Leadership,
        form_class=LeadershipForm,
        list_columns=('order', 'fullname_uz', 'position_uz', 'phone', 'email'),
        create_label="Yangi leadership qo'shish",
        empty_text="Hozircha leadership ma'lumotlari yo'q.",
        ordering=('order', 'fullname_uz'),
    ),
    'partner-logos': PanelResource(
        slug='partner-logos',
        title='Vendor logolari',
        model=PartnerLogo,
        form_class=PartnerLogoForm,
        list_columns=('order', 'name', 'website_url', 'is_active'),
        create_label="Yangi logo qo'shish",
        empty_text="Hozircha vendor logolar yo'q.",
        ordering=('order', 'name'),
    ),
    'news': PanelResource(
        slug='news',
        title='Yangiliklar',
        model=News,
        form_class=NewsForm,
        list_columns=('title_uz', 'category', 'published_at', 'views'),
        create_label="Yangi yangilik qo'shish",
        empty_text="Hozircha yangiliklar yo'q.",
        ordering=('-published_at', '-pk'),
    ),
}


SITE_CONTENT_SECTIONS = (
    SiteContentSectionDefinition(
        slug='global-main',
        title='Asosiy aloqa ma\'lumotlari',
        description='Sayt nomi, telefon, email va manzil shu sectionda boshqariladi.',
        group='global',
        fields=(
            SiteContentFieldDefinition('global_site_name', 'Sayt nomi'),
            SiteContentFieldDefinition('global_phone', 'Asosiy telefon'),
            SiteContentFieldDefinition('global_email', 'Asosiy email'),
            SiteContentFieldDefinition('global_address', 'Manzil', widget='textarea', rows=3),
        ),
    ),
    SiteContentSectionDefinition(
        slug='global-links',
        title='Xarita va ijtimoiy tarmoqlar',
        description='Footer va location sahifasidagi havolalar shu yerda turadi.',
        group='global',
        fields=(
            SiteContentFieldDefinition('global_map_embed_url', 'Google Map embed URL', widget='url'),
            SiteContentFieldDefinition('global_telegram_url', 'Telegram havolasi', widget='url'),
            SiteContentFieldDefinition('global_facebook_url', 'Facebook havolasi', widget='url'),
            SiteContentFieldDefinition('global_linkedin_url', 'LinkedIn havolasi', widget='url'),
            SiteContentFieldDefinition('global_instagram_url', 'Instagram havolasi', widget='url'),
            SiteContentFieldDefinition('global_youtube_url', 'YouTube havolasi', widget='url'),
        ),
    ),
    SiteContentSectionDefinition(
        slug='home-hero',
        title='Bosh sahifa hero bloki',
        description='Sahifaning eng yuqorisidagi asosiy sarlavha va video tugmasi matnlari.',
        group='home',
        fields=(
            SiteContentFieldDefinition('home_hero_badge', 'Yuqori badge'),
            SiteContentFieldDefinition('home_hero_title', 'Asosiy sarlavha', widget='textarea', rows=3),
            SiteContentFieldDefinition('home_hero_video_url', 'Video havolasi', widget='url'),
        ),
    ),
    SiteContentSectionDefinition(
        slug='home-stats',
        title='Bosh sahifa statistika bloki',
        description='Jobs, projects va investment ko\'rsatkichlari shu bo\'limdan o\'zgaradi.',
        group='home',
        fields=(
            SiteContentFieldDefinition('home_facts_jobs', 'Jobs created soni'),
            SiteContentFieldDefinition('home_facts_projects', 'Projects soni'),
            SiteContentFieldDefinition('home_facts_investment', 'Investment soni'),
        ),
    ),
    SiteContentSectionDefinition(
        slug='home-about',
        title='Bosh sahifa About bo\'limi',
        description='Texnopark haqida tavsif, checklist va tugmalar matni.',
        group='home',
        fields=(
            SiteContentFieldDefinition('home_about_badge', 'Bo\'lim badge'),
            SiteContentFieldDefinition('home_about_description', 'Asosiy tavsif', widget='textarea', rows=6),
            SiteContentFieldDefinition('home_about_highlight_1', 'Highlight 1'),
            SiteContentFieldDefinition('home_about_highlight_2', 'Highlight 2'),
            SiteContentFieldDefinition('home_about_highlight_3', 'Highlight 3'),
            SiteContentFieldDefinition('home_about_highlight_4', 'Highlight 4'),
            SiteContentFieldDefinition('home_about_cta_title', 'Telefon bloki sarlavhasi'),
            SiteContentFieldDefinition('home_about_cta_button', 'Tugma matni'),
        ),
    ),
    SiteContentSectionDefinition(
        slug='home-features',
        title='Bosh sahifa Features bo\'limi',
        description='Nega bizni tanlashadi degan blokdagi sarlavha va 4 ta afzallik.',
        group='home',
        fields=(
            SiteContentFieldDefinition('home_features_badge', 'Bo\'lim badge'),
            SiteContentFieldDefinition('home_features_title', 'Bo\'lim sarlavhasi', widget='textarea', rows=3),
            SiteContentFieldDefinition('home_feature_1_title', 'Feature 1 sarlavha'),
            SiteContentFieldDefinition('home_feature_1_body', 'Feature 1 tavsif', widget='textarea', rows=3),
            SiteContentFieldDefinition('home_feature_2_title', 'Feature 2 sarlavha'),
            SiteContentFieldDefinition('home_feature_2_body', 'Feature 2 tavsif', widget='textarea', rows=3),
            SiteContentFieldDefinition('home_feature_3_title', 'Feature 3 sarlavha'),
            SiteContentFieldDefinition('home_feature_3_body', 'Feature 3 tavsif', widget='textarea', rows=3),
            SiteContentFieldDefinition('home_feature_4_title', 'Feature 4 sarlavha'),
            SiteContentFieldDefinition('home_feature_4_body', 'Feature 4 tavsif', widget='textarea', rows=3),
        ),
    ),
    SiteContentSectionDefinition(
        slug='home-services',
        title='Bosh sahifa Services bo\'limi',
        description='Xizmatlar kartochkalaridagi sarlavha va tavsiflar shu sectionda.',
        group='home',
        fields=(
            SiteContentFieldDefinition('home_services_badge', 'Bo\'lim badge'),
            SiteContentFieldDefinition('home_services_title', 'Bo\'lim sarlavhasi', widget='textarea', rows=3),
            SiteContentFieldDefinition('home_service_1_title', 'Service 1 sarlavha'),
            SiteContentFieldDefinition('home_service_1_body', 'Service 1 tavsif', widget='textarea', rows=3),
            SiteContentFieldDefinition('home_service_2_title', 'Service 2 sarlavha'),
            SiteContentFieldDefinition('home_service_2_body', 'Service 2 tavsif', widget='textarea', rows=3),
            SiteContentFieldDefinition('home_service_3_title', 'Service 3 sarlavha'),
            SiteContentFieldDefinition('home_service_3_body', 'Service 3 tavsif', widget='textarea', rows=3),
            SiteContentFieldDefinition('home_service_4_title', 'Service 4 sarlavha'),
            SiteContentFieldDefinition('home_service_4_body', 'Service 4 tavsif', widget='textarea', rows=3),
            SiteContentFieldDefinition('home_service_5_title', 'Service 5 sarlavha'),
            SiteContentFieldDefinition('home_service_5_body', 'Service 5 tavsif', widget='textarea', rows=3),
            SiteContentFieldDefinition('home_service_6_title', 'Service 6 sarlavha'),
            SiteContentFieldDefinition('home_service_6_body', 'Service 6 tavsif', widget='textarea', rows=3),
        ),
    ),
    SiteContentSectionDefinition(
        slug='home-contact',
        title='Bosh sahifa Contact bo\'limi',
        description='Kontaktdagi sarlavhalar, qisqa tavsif va highlightlar.',
        group='home',
        fields=(
            SiteContentFieldDefinition('home_contact_badge', 'Bo\'lim badge'),
            SiteContentFieldDefinition('home_contact_title', 'Bo\'lim sarlavhasi', widget='textarea', rows=3),
            SiteContentFieldDefinition('home_contact_highlight_1', 'Highlight 1'),
            SiteContentFieldDefinition('home_contact_highlight_2', 'Highlight 2'),
            SiteContentFieldDefinition('home_contact_description', 'Qisqa tavsif', widget='textarea', rows=5),
            SiteContentFieldDefinition('home_contact_cta_title', 'Telefon bloki sarlavhasi'),
        ),
    ),
    SiteContentSectionDefinition(
        slug='location',
        title='Location sahifasi',
        description='Location sahifasidagi sarlavha va tavsiflar shu yerda.',
        group='location',
        fields=(
            SiteContentFieldDefinition('location_header_title', 'Page sarlavhasi'),
            SiteContentFieldDefinition('location_header_subtitle', 'Page subtitle'),
            SiteContentFieldDefinition('location_badge', 'Bo\'lim badge'),
            SiteContentFieldDefinition('location_description', 'Asosiy tavsif', widget='textarea', rows=5),
        ),
    ),
    SiteContentSectionDefinition(
        slug='footer',
        title='Footer bo\'limi',
        description='Footer kontakt sarlavhasi, quick links sarlavhasi va copyright.',
        group='footer',
        fields=(
            SiteContentFieldDefinition('footer_contact_title', 'Contact sarlavhasi'),
            SiteContentFieldDefinition('footer_quick_links_title', 'Quick links sarlavhasi'),
            SiteContentFieldDefinition('footer_copyright', 'Copyright matni'),
        ),
    ),
)

SITE_CONTENT_SECTION_MAP = {section.slug: section for section in SITE_CONTENT_SECTIONS}


def panel_access_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"{reverse('panel_login')}?next={request.get_full_path()}")
        if not request.user.is_staff:
            raise Http404()
        return view_func(request, *args, **kwargs)

    return wrapped


def _panel_nav():
    return [
        {'title': 'Dashboard', 'url_name': 'panel_dashboard', 'active_key': 'dashboard'},
        {'title': 'Sayt matnlari', 'url_name': 'panel_site_content', 'active_key': 'site-content'},
        {'title': 'Management', 'url_name': 'panel_resource_list', 'slug': 'management', 'active_key': 'management'},
        {'title': 'Leadership', 'url_name': 'panel_resource_list', 'slug': 'leadership', 'active_key': 'leadership'},
        {'title': 'Vendor logolari', 'url_name': 'panel_resource_list', 'slug': 'partner-logos', 'active_key': 'partner-logos'},
        {'title': 'Yangiliklar', 'url_name': 'panel_resource_list', 'slug': 'news', 'active_key': 'news'},
        {'title': 'Murojaatlar', 'url_name': 'panel_submissions', 'active_key': 'submissions'},
    ]


def _panel_base_context(active=None):
    return {
        'panel_nav': _panel_nav(),
        'panel_active': active or '',
    }


def _get_site_content_section(section_slug):
    section = SITE_CONTENT_SECTION_MAP.get(section_slug)
    if not section:
        raise Http404()
    return section


def _get_or_create_site_content_items(section):
    items = {
        item.key: item
        for item in SiteContent.objects.filter(key__in=[field.key for field in section.fields])
    }

    for order, field in enumerate(section.fields, start=1):
        if field.key not in items:
            items[field.key] = SiteContent.objects.create(
                group=section.group,
                key=field.key,
                label=field.label,
                sort_order=order,
            )

    return items


def _build_site_content_rows(form, section):
    rows = []
    for field in section.fields:
        rows.append({
            'meta': field,
            'field_uz': form[f'{field.key}__uz'],
            'field_ru': form[f'{field.key}__ru'],
            'field_en': form[f'{field.key}__en'],
        })
    return rows


def _site_content_sections_summary():
    all_items = {
        item.key: item
        for item in SiteContent.objects.filter(key__in=[
            field.key
            for section in SITE_CONTENT_SECTIONS
            for field in section.fields
        ])
    }

    sections = []
    for section in SITE_CONTENT_SECTIONS:
        filled_fields = 0
        for field in section.fields:
            item = all_items.get(field.key)
            if item and (item.value_uz or item.value_ru or item.value_en):
                filled_fields += 1

        sections.append({
            'section': section,
            'field_count': len(section.fields),
            'filled_fields': filled_fields,
        })
    return sections


def panel_login(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('panel_dashboard')

    form = AuthenticationForm(request, data=request.POST or None)
    for field in form.fields.values():
        field.widget.attrs['class'] = 'form-control'

    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        return redirect(request.GET.get('next') or 'panel_dashboard')

    return render(request, 'panel/login.html', {'form': form})


@panel_access_required
def panel_logout(request):
    logout(request)
    return redirect('panel_login')


@panel_access_required
def panel_dashboard(request):
    context = {
        **_panel_base_context('dashboard'),
        'cards': [
            {
                'title': "Sayt matnlari",
                'value': len(SITE_CONTENT_SECTIONS),
                'description': "Sectionlar bo'yicha boshqariladigan sayt matnlari",
                'url': reverse('panel_site_content'),
            },
            {
                'title': 'Management',
                'value': Management.objects.count(),
                'description': "Rahbariyat va boshqaruv ma'lumotlari",
                'url': reverse('panel_resource_list', kwargs={'slug': 'management'}),
            },
            {
                'title': 'Leadership',
                'value': Leadership.objects.count(),
                'description': 'Liderlik bo‘limi yozuvlari',
                'url': reverse('panel_resource_list', kwargs={'slug': 'leadership'}),
            },
            {
                'title': 'Yangiliklar',
                'value': News.objects.count(),
                'description': 'Saytdagi yangilik va press relizlar',
                'url': reverse('panel_resource_list', kwargs={'slug': 'news'}),
            },
            {
                'title': 'Yangi murojaatlar',
                'value': ContactSubmission.objects.filter(is_processed=False).count(),
                'description': 'Ko‘rib chiqilmagan so‘rovlar',
                'url': reverse('panel_submissions'),
            },
        ],
        'recent_submissions': ContactSubmission.objects.all()[:5],
        'recent_news': News.objects.all()[:5],
    }
    return render(request, 'panel/dashboard.html', context)


@panel_access_required
def site_content_sections(request):
    context = {
        **_panel_base_context('site-content'),
        'sections': _site_content_sections_summary(),
    }
    return render(request, 'panel/site_content_sections.html', context)


@panel_access_required
def site_content_section_edit(request, section_slug):
    section = _get_site_content_section(section_slug)
    items_by_key = _get_or_create_site_content_items(section)
    form = SiteContentSectionForm(
        request.POST or None,
        field_definitions=section.fields,
        items_by_key=items_by_key,
    )

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f"{section.title} sectioni yangilandi.")
        return redirect('panel_site_content_section', section_slug=section.slug)

    context = {
        **_panel_base_context('site-content'),
        'section': section,
        'sections': _site_content_sections_summary(),
        'rows': _build_site_content_rows(form, section),
        'page_title': section.title,
        'page_subtitle': section.description,
    }
    return render(request, 'panel/site_content_section_form.html', context)


def _get_resource(slug):
    resource = PANEL_RESOURCES.get(slug)
    if not resource:
        raise Http404()
    return resource


@panel_access_required
def resource_list(request, slug):
    if slug == 'site-content':
        return redirect('panel_site_content')

    resource = _get_resource(slug)
    queryset = resource.model.objects.all().order_by(*resource.ordering)
    paginator = Paginator(queryset, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        **_panel_base_context(slug),
        'resource': resource,
        'page_obj': page_obj,
        'list_columns': resource.list_columns,
    }
    return render(request, 'panel/resource_list.html', context)


@panel_access_required
def resource_create(request, slug):
    if slug == 'site-content':
        return redirect('panel_site_content')

    resource = _get_resource(slug)
    form = resource.form_class(request.POST or None, request.FILES or None)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f"{resource.title} muvaffaqiyatli qo'shildi.")
        return redirect('panel_resource_list', slug=slug)

    context = {
        **_panel_base_context(slug),
        'resource': resource,
        'form': form,
        'page_title': resource.create_label,
        'submit_label': "Saqlash",
    }
    return render(request, 'panel/resource_form.html', context)


@panel_access_required
def resource_edit(request, slug, pk):
    if slug == 'site-content':
        return redirect('panel_site_content')

    resource = _get_resource(slug)
    instance = get_object_or_404(resource.model, pk=pk)
    form = resource.form_class(request.POST or None, request.FILES or None, instance=instance)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f"{resource.title} yangilandi.")
        return redirect('panel_resource_list', slug=slug)

    context = {
        **_panel_base_context(slug),
        'resource': resource,
        'form': form,
        'page_title': f"{resource.title} tahrirlash",
        'submit_label': "Yangilash",
        'object': instance,
    }
    return render(request, 'panel/resource_form.html', context)


@panel_access_required
def resource_delete(request, slug, pk):
    if slug == 'site-content':
        return redirect('panel_site_content')

    resource = _get_resource(slug)
    instance = get_object_or_404(resource.model, pk=pk)

    if request.method == 'POST':
        instance.delete()
        messages.success(request, f"{resource.title} yozuvi o'chirildi.")
        return redirect('panel_resource_list', slug=slug)

    context = {
        **_panel_base_context(slug),
        'resource': resource,
        'object': instance,
    }
    return render(request, 'panel/resource_delete.html', context)


@panel_access_required
def submission_list(request):
    queryset = ContactSubmission.objects.all()
    paginator = Paginator(queryset, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    context = {
        **_panel_base_context('submissions'),
        'page_obj': page_obj,
    }
    return render(request, 'panel/submission_list.html', context)


@panel_access_required
def submission_detail(request, pk):
    submission = get_object_or_404(ContactSubmission, pk=pk)
    form = ContactSubmissionProcessForm(request.POST or None, instance=submission)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Murojaat holati yangilandi.")
        return redirect('panel_submission_detail', pk=pk)

    context = {
        **_panel_base_context('submissions'),
        'submission': submission,
        'form': form,
    }
    return render(request, 'panel/submission_detail.html', context)
