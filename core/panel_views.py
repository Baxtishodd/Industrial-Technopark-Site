from dataclasses import dataclass
from datetime import datetime, time, timedelta
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, Q, Prefetch
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme

from contact.models import ContactSubmission
from core.models import (
    Leadership,
    InvestmentOpportunity,
    Management,
    MenuItem,
    PageSEO,
    PageVisit,
    PartnerLogo,
    ProjectPage,
    SearchQueryLog,
    ServicePage,
    SiteSettings,
    SiteContent,
)
from news.models import Album, Document, News
from .search_analytics import group_searches, normalize_search_query

from .panel_forms import (
    AlbumForm,
    InvestmentOpportunityForm,
    InvestmentImageFormSet,
    AlbumImageFormSet,
    AlbumVideoFormSet,
    ContactSubmissionProcessForm,
    DocumentForm,
    LeadershipForm,
    ManagementForm,
    MenuItemForm,
    NewsForm,
    PartnerLogoForm,
    PageSEOForm,
    ProjectPageForm,
    ProjectPageItemFormSet,
    ProjectPageSectionFormSet,
    SearchAnalyticsFilterForm,
    ServicePageForm,
    ServicePageItemFormSet,
    ServicePageSectionFormSet,
    SiteSettingsForm,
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
    'investment-opportunities': PanelResource(
        slug='investment-opportunities', title='Investitsiya obyektlari', model=InvestmentOpportunity,
        form_class=InvestmentOpportunityForm, list_columns=('title_uz', 'area', 'status', 'is_active'),
        create_label="Yangi obyekt qo'shish", empty_text="Hozircha obyektlar kiritilmagan.",
        ordering=('order', '-pk'),
    ),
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
        title='Boshqaruv jamoasi',
        model=Management,
        form_class=ManagementForm,
        list_columns=('order', 'fullname_uz', 'position_uz', 'phone', 'email'),
        create_label="Boshqaruv a'zosini qo'shish",
        empty_text="Hozircha boshqaruv jamoasi kiritilmagan.",
        ordering=('order', 'fullname_uz'),
    ),
    'leadership': PanelResource(
        slug='leadership',
        title='Rahbariyat',
        model=Leadership,
        form_class=LeadershipForm,
        list_columns=('order', 'fullname_uz', 'position_uz', 'phone', 'email'),
        create_label="Rahbariyat a'zosini qo'shish",
        empty_text="Hozircha rahbariyat ma'lumotlari kiritilmagan.",
        ordering=('order', 'fullname_uz'),
    ),
    'partner-logos': PanelResource(
        slug='partner-logos',
        title='Hamkorlar logotiplari',
        model=PartnerLogo,
        form_class=PartnerLogoForm,
        list_columns=('order', 'name', 'website_url', 'is_active'),
        create_label="Yangi logo qo'shish",
        empty_text="Hozircha hamkorlar logotiplari yo'q.",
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
    'service-pages': PanelResource(
        slug='service-pages',
        title='Xizmat sahifalari',
        model=ServicePage,
        form_class=ServicePageForm,
        list_columns=('order', 'header_title_en', 'slug', 'is_active'),
        create_label="Yangi xizmat qo'shish",
        empty_text="Hozircha xizmat sahifalari yo'q.",
        ordering=('order', 'pk'),
    ),
    'project-pages': PanelResource(
        slug='project-pages',
        title='Loyiha sahifalari',
        model=ProjectPage,
        form_class=ProjectPageForm,
        list_columns=('order', 'header_title_en', 'slug', 'is_active'),
        create_label="Yangi loyiha qo'shish",
        empty_text="Hozircha loyiha sahifalari yo'q.",
        ordering=('order', 'pk'),
    ),
    'albums': PanelResource(
        slug='albums',
        title='Galereya albomlari',
        model=Album,
        form_class=AlbumForm,
        list_columns=('title_uz', 'published_at', 'image_count'),
        create_label="Yangi albom qo'shish",
        empty_text="Hozircha galereya albomlari yo'q.",
        ordering=('-published_at', '-pk'),
    ),
    'documents': PanelResource(
        slug='documents',
        title='Hujjatlar',
        model=Document,
        form_class=DocumentForm,
        list_columns=('title_uz', 'category', 'published_at', 'file_extension'),
        create_label="Yangi hujjat qo'shish",
        empty_text="Hozircha hujjatlar yo'q.",
        ordering=('-published_at', '-pk'),
    ),
    'menu-items': PanelResource(
        slug='menu-items',
        title='Sayt menyulari',
        model=MenuItem,
        form_class=MenuItemForm,
        list_columns=('location', 'order', 'label_en', 'named_url', 'is_active'),
        create_label="Yangi menyu bandi qo'shish",
        empty_text="Hozircha menyu bandlari yo'q.",
        ordering=('location', 'order', 'pk'),
    ),
    'page-seo': PanelResource(
        slug='page-seo',
        title='Sahifalar SEO sozlamalari',
        model=PageSEO,
        form_class=PageSEOForm,
        list_columns=('label', 'route_name', 'is_indexed', 'sitemap_priority'),
        create_label="Yangi SEO sahifa qo'shish",
        empty_text="Hozircha SEO yozuvlari yo'q.",
        ordering=('label',),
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


CONTENT_BLOCK_GUIDES = {
    'service-pages': {
        'list': {
            'label': 'Qisqa afzallik',
            'description': 'Asosiy matn ostida belgi bilan chiqadigan qisqa jumla.',
            'appearance': 'Ikki ustunli ro‘yxat satri',
            'fields': ['title'],
        },
        'cards': {
            'label': 'Xususiyat kartasi',
            'description': 'Alohida kartada ikonka, sarlavha va tushuntirish matni bilan ko‘rinadi.',
            'appearance': 'Uch ustunli kartochka',
            'fields': ['icon', 'title', 'description'],
        },
    },
    'project-pages': {
        'list': {
            'label': 'Qisqa afzallik',
            'description': 'Loyiha tavsifi ostida ikonka va qisqa sarlavha sifatida chiqadi.',
            'appearance': 'Ikki ustunli ro‘yxat satri',
            'fields': ['icon', 'title'],
        },
        'steps': {
            'label': 'Jarayon bosqichi',
            'description': 'Ishlab chiqarish jarayonining ketma-ket bosqichini ko‘rsatadi.',
            'appearance': 'Raqamlangan jarayon kartasi',
            'fields': ['icon', 'title', 'description'],
        },
        'metrics': {
            'label': 'Raqamli ko‘rsatkich',
            'description': 'Quvvat, hajm yoki boshqa muhim raqamni katta ko‘rinishda chiqaradi.',
            'appearance': 'Katta raqam va uning nomi',
            'fields': ['value', 'title'],
        },
        'products': {
            'label': 'Mahsulot kartasi',
            'description': 'Loyiha ishlab chiqaradigan mahsulot nomi va tavsifini ko‘rsatadi.',
            'appearance': 'Sarlavha va tavsifli kartochka',
            'fields': ['title', 'description'],
        },
        'logos': {
            'label': 'Hamkor logotipi',
            'description': 'Hamkor tashkilot logotipini loyihaning pastki qismida ko‘rsatadi.',
            'appearance': 'Logotiplar qatori',
            'fields': ['image', 'title'],
        },
    },
}

CONTENT_BLOCK_GUIDES['service-pages'] = {**CONTENT_BLOCK_GUIDES['project-pages'], **CONTENT_BLOCK_GUIDES['service-pages']}
CONTENT_BLOCK_GUIDES['project-pages'] = {**CONTENT_BLOCK_GUIDES['service-pages'], **CONTENT_BLOCK_GUIDES['project-pages']}
for guides in CONTENT_BLOCK_GUIDES.values():
    guides['gallery'] = {'label': 'Galereya rasmi', 'description': 'Galereyaga rasm va uning nomini qo‘shing.', 'appearance': 'Rasmlar to‘plami', 'fields': ['image', 'title']}

LEGACY_BLOCK_TYPE_MAP = {
    'service-pages': {'list': 'highlight', 'cards': 'feature', 'steps': 'feature', 'metrics': 'feature', 'products': 'feature', 'logos': 'feature', 'gallery': 'feature', 'text': 'feature', 'image_text': 'feature', 'cta': 'feature'},
    'project-pages': {
        'list': 'highlight',
        'cards': 'product',
        'gallery': 'product', 'text': 'product', 'image_text': 'product', 'cta': 'product',
        'steps': 'stage',
        'metrics': 'metric',
        'products': 'product',
        'logos': 'partner',
    },
}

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


def _panel_nav(active=''):
    groups = [
        {
            'title': 'Asosiy',
            'icon': 'bi bi-house-door-fill',
            'items': [
                {'title': 'Boshqaruv markazi', 'icon': 'bi bi-grid-1x2-fill', 'url_name': 'panel_dashboard', 'active_key': 'dashboard'},
                {'title': 'Murojaatlar', 'icon': 'bi bi-envelope-fill', 'url_name': 'panel_submissions', 'active_key': 'submissions'},
                {'title': 'Qidiruv va tashriflar', 'icon': 'bi bi-search', 'url_name': 'panel_search_analytics', 'active_key': 'search-analytics'},
            ],
        },
        {
            'title': 'Sayt kontenti',
            'icon': 'bi bi-file-text-fill',
            'items': [
                {'title': 'Bosh sahifa matnlari', 'icon': 'bi bi-card-text', 'url_name': 'panel_site_content', 'active_key': 'site-content'},
                {'title': 'Yangiliklar', 'icon': 'bi bi-newspaper', 'url_name': 'panel_resource_list', 'slug': 'news', 'active_key': 'news'},
                {'title': 'Xizmatlar', 'icon': 'bi bi-tools', 'url_name': 'panel_resource_list', 'slug': 'service-pages', 'active_key': 'service-pages'},
                {'title': 'Loyihalar', 'icon': 'bi bi-kanban-fill', 'url_name': 'panel_resource_list', 'slug': 'project-pages', 'active_key': 'project-pages'},
                {'title': 'Investitsiya obyektlari', 'icon': 'bi bi-building', 'url_name': 'panel_resource_list', 'slug': 'investment-opportunities', 'active_key': 'investment-opportunities'},
            ],
        },
        {
            'title': 'Tashkilot',
            'icon': 'bi bi-building-fill',
            'items': [
                {'title': 'Rahbariyat', 'icon': 'bi bi-person-badge-fill', 'url_name': 'panel_resource_list', 'slug': 'leadership', 'active_key': 'leadership'},
                {'title': 'Boshqaruv jamoasi', 'icon': 'bi bi-people-fill', 'url_name': 'panel_resource_list', 'slug': 'management', 'active_key': 'management'},
                {'title': 'Hamkorlar', 'icon': 'bi bi-images', 'url_name': 'panel_resource_list', 'slug': 'partner-logos', 'active_key': 'partner-logos'},
            ],
        },
        {
            'title': 'Media va fayllar',
            'icon': 'bi bi-folder-fill',
            'items': [
                {'title': 'Galereya', 'icon': 'bi bi-camera-fill', 'url_name': 'panel_resource_list', 'slug': 'albums', 'active_key': 'albums'},
                {'title': 'Hujjatlar', 'icon': 'bi bi-file-earmark-text-fill', 'url_name': 'panel_resource_list', 'slug': 'documents', 'active_key': 'documents'},
            ],
        },
        {
            'title': 'Sozlamalar',
            'icon': 'bi bi-gear-fill',
            'items': [
                {'title': 'Umumiy sozlamalar', 'icon': 'bi bi-sliders', 'url_name': 'panel_site_settings', 'active_key': 'settings'},
                {'title': 'Sayt menyulari', 'icon': 'bi bi-list-nested', 'url_name': 'panel_resource_list', 'slug': 'menu-items', 'active_key': 'menu-items'},
                {'title': 'SEO sozlamalari', 'icon': 'bi bi-search', 'url_name': 'panel_resource_list', 'slug': 'page-seo', 'active_key': 'page-seo'},
            ],
        },
    ]
    for index, group in enumerate(groups):
        group['is_open'] = (active == 'dashboard' and index == 0) or any(
            item['active_key'] == active for item in group['items']
        )
    return groups


def _panel_base_context(active=None):
    return {
        'panel_nav': _panel_nav(active or ''),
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
        next_url = request.GET.get('next', '')
        if next_url and url_has_allowed_host_and_scheme(
            next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        ):
            return redirect(next_url)
        return redirect('panel_dashboard')

    return render(request, 'panel/login.html', {'form': form})


@panel_access_required
def panel_logout(request):
    logout(request)
    return redirect('panel_login')


@panel_access_required
def panel_dashboard(request):
    today = timezone.localdate()
    today_start = timezone.make_aware(datetime.combine(today, time.min))
    week_start = timezone.make_aware(datetime.combine(today - timedelta(days=6), time.min))
    week_searches = SearchQueryLog.objects.filter(created_at__gte=week_start)
    search_stats = week_searches.aggregate(
        today=Count('pk', filter=Q(created_at__gte=today_start)),
        week=Count('pk'),
        no_results=Count('pk', filter=Q(result_count=0)),
    )
    context = {
        **_panel_base_context('dashboard'),
        'search_stats': search_stats,
        'top_searches': group_searches(week_searches).order_by('-total', 'normalized_query')[:5],
        'quick_actions': [
            {'title': "Yangilik qo'shish", 'description': 'Yangi xabar yoki press-reliz joylang.', 'icon': 'bi bi-plus-circle-fill', 'url': reverse('panel_resource_create', kwargs={'slug': 'news'})},
            {'title': 'Albom yaratish', 'description': 'Galereyaga yangi rasmlar to‘plamini qo‘shing.', 'icon': 'bi bi-images', 'url': reverse('panel_resource_create', kwargs={'slug': 'albums'})},
            {'title': 'Hujjat yuklash', 'description': 'Saytga yangi hujjat yoki hisobot yuklang.', 'icon': 'bi bi-file-earmark-arrow-up-fill', 'url': reverse('panel_resource_create', kwargs={'slug': 'documents'})},
            {'title': 'Sayt matnlarini tahrirlash', 'description': 'Bosh sahifa va umumiy matnlarni yangilang.', 'icon': 'bi bi-pencil-square', 'url': reverse('panel_site_content')},
        ],
        'cards': [
            {
                'title': "Bosh sahifa bo'limlari",
                'value': len(SITE_CONTENT_SECTIONS),
                'description': "Tahrirlash mumkin bo'lgan matn bo'limlari",
                'icon': 'bi bi-card-text',
                'url': reverse('panel_site_content'),
            },
            {
                'title': 'Yangiliklar',
                'value': News.objects.count(),
                'description': 'Saytdagi yangilik va press relizlar',
                'icon': 'bi bi-newspaper',
                'url': reverse('panel_resource_list', kwargs={'slug': 'news'}),
            },
            {
                'title': 'Yangi murojaatlar',
                'value': ContactSubmission.objects.filter(is_processed=False).count(),
                'description': 'Ko‘rib chiqilmagan so‘rovlar',
                'icon': 'bi bi-envelope-exclamation-fill',
                'url': reverse('panel_submissions'),
            },
            {
                'title': 'Jamoa a’zolari',
                'value': Management.objects.count() + Leadership.objects.count(),
                'description': 'Rahbariyat va boshqaruv jamoasi',
                'icon': 'bi bi-people-fill',
                'url': reverse('panel_resource_list', kwargs={'slug': 'leadership'}),
            },
        ],
        'recent_submissions': ContactSubmission.objects.all()[:5],
        'recent_news': News.objects.all()[:5],
    }
    return render(request, 'panel/dashboard.html', context)


@panel_access_required
def search_analytics(request):
    report = request.GET.get('view', 'summary')
    if report not in ('summary', 'history', 'visits'):
        report = 'summary'
    form = SearchAnalyticsFilterForm(request.GET, report=report)
    visits = report == 'visits'
    events = _filter_analytics_events(PageVisit.objects.all() if visits else SearchQueryLog.objects.all(), form)
    path = request.GET.get('path', '')[:500] if visits else ''
    phrase = form.cleaned_data.get('q') if form.is_valid() else ''
    stats = {}
    if visits:
        if phrase:
            events = events.filter(path__icontains=phrase)
        if path:
            rows = events.filter(path=path).select_related('user').order_by('-created_at', '-pk')
        else:
            rows = events.values('path', 'language').annotate(
                views=Count('pk'),
                visitors=Count('visitor_id', distinct=True),
                from_search_count=Count('pk', filter=Q(search_click__isnull=False)),
            ).order_by('-views', 'path')
    else:
        if phrase:
            events = events.filter(normalized_query__contains=normalize_search_query(phrase))
        if report == 'history':
            rows = events.select_related('user').prefetch_related('clicks').order_by('-created_at', '-pk')
        else:
            stats = events.aggregate(
                total=Count('pk'),
                unique=Count('normalized_query', distinct=True),
                no_results=Count('pk', filter=Q(result_count=0)),
            )
            rows = group_searches(events).order_by('-total', 'normalized_query')
            sort = form.cleaned_data.get('sort')
            if sort == 'recent':
                rows = rows.order_by('-last_seen', 'normalized_query')
            elif sort == 'no-results':
                rows = rows.filter(no_results__gt=0).order_by('-no_results', '-total', 'normalized_query')
    query_params = request.GET.copy()
    query_params.pop('page', None)
    return render(request, 'panel/search_analytics.html', {
        **_panel_base_context('search-analytics'),
        'form': form,
        'report': report,
        'path': path,
        'stats': stats,
        'page_obj': Paginator(rows, 25).get_page(request.GET.get('page')),
        'pagination_query': query_params.urlencode(),
    })


def _filter_analytics_events(events, form):
    if not form.is_valid():
        return events.none()
    filters = form.cleaned_data
    if filters['start']:
        start = timezone.make_aware(datetime.combine(filters['start'], time.min))
        events = events.filter(created_at__gte=start)
    if filters['end']:
        end = timezone.make_aware(datetime.combine(filters['end'], time.max))
        events = events.filter(created_at__lte=end)
    if filters['language']:
        events = events.filter(language=filters['language'])
    return events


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


def _page_formset_config(slug):
    if slug == 'investment-opportunities':
        return InvestmentImageFormSet
    if slug == 'service-pages':
        return ServicePageItemFormSet
    if slug == 'project-pages':
        return ProjectPageItemFormSet
    if slug == 'albums':
        return AlbumImageFormSet
    return None


def _page_section_formset_config(slug):
    if slug == 'service-pages':
        return ServicePageSectionFormSet
    if slug == 'project-pages':
        return ProjectPageSectionFormSet
    return None


def _save_section_page_formsets(page, resource_slug, section_formset, block_formset):
    section_formset.instance = page
    block_formset.instance = page
    sections_by_client_key = {}
    deleted_section_ids = set()
    deleted_section_keys = set()

    for section_form in section_formset.forms:
        if not section_form.cleaned_data:
            continue
        if section_form.cleaned_data.get('DELETE'):
            if section_form.instance.pk:
                deleted_section_ids.add(section_form.instance.pk)
            if section_form.cleaned_data.get('client_key'):
                deleted_section_keys.add(section_form.cleaned_data['client_key'])
            continue
        section = section_form.save(commit=False)
        if resource_slug == 'service-pages':
            section.service = page
        else:
            section.project = page
        section.save()
        client_key = section_form.cleaned_data.get('client_key')
        if client_key:
            sections_by_client_key[client_key] = section

    legacy_type_map = LEGACY_BLOCK_TYPE_MAP[resource_slug]
    for block_form in block_formset.forms:
        if not block_form.cleaned_data:
            continue
        block = block_form.instance
        if block_form.cleaned_data.get('DELETE') or block.page_section_id in deleted_section_ids or block_form.cleaned_data.get('section_client_key') in deleted_section_keys:
            if block.pk:
                block.delete()
            continue
        block = block_form.save(commit=False)
        client_key = block_form.cleaned_data.get('section_client_key')
        if client_key:
            block.page_section = sections_by_client_key[client_key]
        block.section = legacy_type_map[block.page_section.section_type]
        if resource_slug == 'service-pages':
            block.service = page
        else:
            block.project = page
        block.save()

    for section_form in section_formset.forms:
        if section_form.cleaned_data and section_form.cleaned_data.get('DELETE') and section_form.instance.pk:
            section_form.instance.delete()


def _content_page_form(request, resource, instance=None):
    instance = instance or resource.model()
    is_existing = bool(instance.pk)
    form = resource.form_class(
        request.POST or None,
        request.FILES or None,
        instance=instance,
    )
    formset_class = _page_formset_config(resource.slug)
    section_formset_class = _page_section_formset_config(resource.slug)
    formset = formset_class(
        request.POST or None,
        request.FILES or None,
        instance=instance,
        prefix='items',
        form_kwargs={'page': instance} if section_formset_class else None,
    )
    section_formset = section_formset_class(
        request.POST or None,
        request.FILES or None,
        instance=instance,
        prefix='sections',
    ) if section_formset_class else None

    video_formset = AlbumVideoFormSet(request.POST or None, request.FILES or None, instance=instance, prefix='videos') if resource.slug == 'albums' else None
    videos_valid = video_formset is None or video_formset.is_valid()
    blocks_valid = formset.is_valid()
    sections_valid = section_formset is None or section_formset.is_valid()
    if blocks_valid and sections_valid and section_formset is not None:
        keys = {section.cleaned_data.get('client_key') for section in section_formset.forms if section.cleaned_data}
        for block in formset.forms:
            if block.cleaned_data and not block.cleaned_data.get('DELETE'):
                key = block.cleaned_data.get('section_client_key')
                if key and key not in keys:
                    block.add_error(None, 'Blok sectioni topilmadi. Sectionni qayta tanlang.')
                    blocks_valid = False
    formsets_are_valid = blocks_valid and sections_valid and videos_valid
    if request.method == 'POST' and form.is_valid() and formsets_are_valid:
        with transaction.atomic():
            page = form.save()
            if section_formset is not None:
                _save_section_page_formsets(page, resource.slug, section_formset, formset)
            else:
                formset.instance = page
                formset.save()
            if video_formset is not None:
                video_formset.instance = page
                video_formset.save()
        action = 'yangilandi' if is_existing else "qo'shildi"
        messages.success(request, f"{resource.title} yozuvi {action}.")
        return redirect('panel_resource_list', slug=resource.slug)

    context = {
        **_panel_base_context(resource.slug),
        'resource': resource,
        'form': form,
        'formset': formset,
        'video_formset': video_formset,
        'section_formset': section_formset,
        'page_title': f"{resource.title}: {'tahrirlash' if instance.pk else 'yangi yozuv'}",
        'submit_label': 'Yangilash' if instance.pk else 'Saqlash',
        'object': instance if instance.pk else None,
        'formset_title': 'Obyekt rasmlari' if resource.slug == 'investment-opportunities' else ('Albom rasmlari' if resource.slug == 'albums' else 'Sahifa ichki bloklari'),
        'formset_help': (
            "Rasmlarni yuklang va ularning tartibini belgilang."
            if resource.slug in ('albums', 'investment-opportunities')
            else "Highlight, feature, jarayon, statistika va mahsulotlarni tartib bilan kiriting."
        ),
        'block_guides': CONTENT_BLOCK_GUIDES.get(resource.slug, {}),
        'is_content_block_formset': resource.slug in CONTENT_BLOCK_GUIDES,
        'legacy_block_type_map': LEGACY_BLOCK_TYPE_MAP.get(resource.slug, {}),
    }
    return render(request, 'panel/resource_form.html', context)


@panel_access_required
def site_settings_edit(request):
    instance = SiteSettings.load()
    form = SiteSettingsForm(request.POST or None, request.FILES or None, instance=instance)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Global sayt sozlamalari yangilandi.')
        return redirect('panel_site_settings')

    context = {
        **_panel_base_context('settings'),
        'form': form,
        'settings_object': instance,
    }
    return render(request, 'panel/site_settings.html', context)


@panel_access_required
def resource_list(request, slug):
    if slug == 'site-content':
        return redirect('panel_site_content')

    resource = _get_resource(slug)
    if slug == 'menu-items':
        location = request.GET.get('location', 'navbar')
        if location not in ('navbar', 'footer'):
            location = 'navbar'
        query = request.GET.get('q', '').strip()[:200]
        roots = MenuItem.objects.filter(location=location, parent__isnull=True)
        if query:
            roots = roots.filter(
                Q(label_uz__icontains=query) | Q(label_ru__icontains=query) | Q(label_en__icontains=query)
                | Q(children__label_uz__icontains=query) | Q(children__label_ru__icontains=query)
                | Q(children__label_en__icontains=query)
            ).distinct()
        roots = roots.order_by('order', 'pk').prefetch_related(Prefetch('children', queryset=MenuItem.objects.order_by('order', 'pk')))
        paginator = Paginator(roots, 10)
        page_obj = paginator.get_page(request.GET.get('page'))
        params = request.GET.copy()
        params['location'] = location
        params.pop('page', None)
        params.pop('q', None)
        if query:
            params['q'] = query
        context = {
            **_panel_base_context(slug), 'resource': resource, 'page_obj': page_obj,
            'menu_location': location, 'menu_query': query,
            'menu_query_string': params.urlencode(),
            'page_range': paginator.get_elided_page_range(page_obj.number, on_each_side=1, on_ends=1),
        }
        return render(request, 'panel/menu_list.html', context)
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
    if _page_formset_config(slug):
        return _content_page_form(request, resource)
    initial = {}
    if slug == 'menu-items' and request.GET.get('location') in ('navbar', 'footer'):
        initial['location'] = request.GET['location']
    form = resource.form_class(request.POST or None, request.FILES or None, initial=initial)

    if request.method == 'POST' and form.is_valid():
        saved = form.save()
        messages.success(request, f"{resource.title} muvaffaqiyatli qo'shildi.")
        if slug == 'menu-items':
            return redirect(f"{reverse('panel_resource_list', kwargs={'slug': slug})}?location={saved.location}")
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
    if _page_formset_config(slug):
        return _content_page_form(request, resource, instance)
    form = resource.form_class(request.POST or None, request.FILES or None, instance=instance)

    if request.method == 'POST' and form.is_valid():
        saved = form.save()
        messages.success(request, f"{resource.title} yangilandi.")
        if slug == 'menu-items':
            return redirect(f"{reverse('panel_resource_list', kwargs={'slug': slug})}?location={saved.location}")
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
        location = instance.location if slug == 'menu-items' else None
        instance.delete()
        messages.success(request, f"{resource.title} yozuvi o'chirildi.")
        if location:
            return redirect(f"{reverse('panel_resource_list', kwargs={'slug': slug})}?location={location}")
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
