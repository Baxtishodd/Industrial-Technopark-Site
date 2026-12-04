import requests
import hashlib
from urllib.parse import quote
from django.conf import settings
from django.core.cache import cache
from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.templatetags.static import static
from django.urls import NoReverseMatch, reverse
from django.utils.translation import gettext, gettext_lazy as _

from contact.models import ContactSubmission
from contact.forms import ContactInquiryForm
from core.models import InvestmentOpportunity, Leadership, Management, PartnerLogo, ProjectPage, ServicePage
from core.pagination import paginate, result_url
from core.search_analytics import record_search
from core.seo import build_seo
from news.models import Album, Document, News


def _send_telegram(text: str) -> tuple[bool, str]:
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
        return False, "Telegram credentials are not configured"

    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        response = requests.post(
            url,
            data={"chat_id": settings.TELEGRAM_CHAT_ID, "text": text},
            timeout=10,
        )
    except Exception as exc:
        return False, str(exc)

    if response.status_code == 200:
        return True, ""
    return False, f"Telegram returned HTTP {response.status_code}"


def _build_message(name, email, phone, message):
    return (
        "New inquiry\n\n"
        f"Name: {name}\n"
        f"Email: {email or '-'}\n"
        f"Phone: {phone or '-'}\n\n"
        f"Message:\n{message}"
    )


def _handle_submission(request, source, redirect_name, opportunity=None):
    redirect_kwargs = {'pk': opportunity.pk} if opportunity else {}
    form = ContactInquiryForm(request.POST)
    if not form.is_valid():
        for field_errors in form.errors.values():
            for error in field_errors:
                messages.error(request, error)
        return redirect(redirect_name, **redirect_kwargs)

    if opportunity and not (form.cleaned_data.get('email') or form.cleaned_data.get('phone')):
        messages.error(request, 'Please provide an email address or phone number.')
        return redirect(redirect_name, **redirect_kwargs)

    remote_addr = request.META.get('REMOTE_ADDR', 'unknown')
    identity = hashlib.sha256(f'{settings.SECRET_KEY}:{remote_addr}:{source}'.encode()).hexdigest()
    throttle_key = f'contact-rate:{identity}'
    request_count = cache.get(throttle_key, 0)
    if request_count >= 5:
        messages.error(request, 'Too many requests. Please try again in 10 minutes.')
        return redirect(redirect_name, **redirect_kwargs)
    cache.set(throttle_key, request_count + 1, 600)

    name = form.cleaned_data['name']
    email = form.cleaned_data.get('email', '')
    phone = form.cleaned_data.get('phone', '')
    message = form.cleaned_data['message']
    if opportunity:
        message = f"Investment opportunity: {opportunity.title_uz} (ID: {opportunity.pk})\n\n{message}"

    telegram_sent, telegram_error = _send_telegram(_build_message(name, email, phone, message))
    ContactSubmission.objects.create(
        source=source,
        name=name,
        email=email,
        phone=phone,
        message=message,
        telegram_sent=telegram_sent,
        telegram_error=telegram_error,
    )

    if telegram_sent:
        messages.success(request, "Your inquiry has been sent successfully.")
    else:
        messages.warning(
            request,
            "Your inquiry was saved. Telegram notification could not be delivered.",
        )

    return redirect(redirect_name, **redirect_kwargs)


def home(request):
    if request.method == "POST":
        return _handle_submission(request, ContactSubmission.Source.HOME, "home")

    partner_logos = PartnerLogo.objects.filter(is_active=True).order_by('order', 'name')
    opportunities = InvestmentOpportunity.objects.filter(is_active=True, status=InvestmentOpportunity.Status.AVAILABLE)[:3]
    return render(request, 'core/home.html', {'partner_logos': partner_logos, 'featured_opportunities': opportunities})


def investment_list(request):
    from django.utils.translation import get_language
    objects = InvestmentOpportunity.objects.filter(is_active=True)
    pagination = paginate(request, objects, collection_seo=False)
    page_obj = pagination['page_obj']
    titles = {'uz': 'Investitsiya imkoniyatlari', 'ru': 'Инвестиционные возможности', 'en': 'Investment Opportunities'}
    title = titles.get((get_language() or 'en').split('-')[0], titles['en'])
    seo = build_seo(request, title=title, description=title, page_type='CollectionPage',
                    canonical_url=request.build_absolute_uri(request.path + (f'?page={page_obj.number}' if page_obj.number > 1 else '')))
    if page_obj.number > 1:
        seo['alternate_urls'] = {lang: f'{url}?page={page_obj.number}' for lang, url in seo['alternate_urls'].items()}
        seo['x_default_url'] += f'?page={page_obj.number}'
    return render(request, 'investment/list.html', {**pagination, 'seo': seo})


def investment_detail(request, pk):
    from django.utils.translation import gettext as _
    opportunity = get_object_or_404(InvestmentOpportunity, pk=pk, is_active=True)
    if request.method == 'POST' and opportunity.status != InvestmentOpportunity.Status.OCCUPIED:
        return _handle_submission(request, ContactSubmission.Source.FEEDBACK, 'investment_detail', opportunity)
    seo = build_seo(request, title=opportunity.get_title(), description=opportunity.get_description(),
                    image=opportunity.image.url if opportunity.image else '', page_type='ItemPage')
    return render(request, 'investment/detail.html', {'opportunity': opportunity, 'seo': seo})


def _content_page_cta_url(page):
    if not page.cta_url:
        return ''
    if page.cta_url.startswith(('/', 'http://', 'https://', '#')):
        return page.cta_url
    try:
        return reverse(page.cta_url)
    except NoReverseMatch:
        return page.cta_url


def _content_page_context(request, page, page_type):
    active_items = page.items.filter(is_active=True)
    page_sections = list(page.sections.filter(is_active=True).prefetch_related('blocks'))
    for section in page_sections:
        section.visible_blocks = [block for block in section.blocks.all() if block.is_active]
    context = {
        'page': page,
        'page_sections': page_sections,
        'highlights': active_items.filter(section='highlight'),
        'features': active_items.filter(section='feature'),
        'stages': active_items.filter(section='stage'),
        'metrics': active_items.filter(section='metric'),
        'products': active_items.filter(section='product'),
        'partners': active_items.filter(section='partner'),
        'cta_url': _content_page_cta_url(page),
    }
    image = page.image.url if page.image else (static(page.legacy_image) if page.legacy_image else '')
    context['seo'] = build_seo(
        request,
        title=page.get_seo_title(),
        description=page.get_seo_description(),
        image=image,
        page_type='Service' if page_type == 'service' else 'ItemPage',
    )
    return context


def service_detail(request, slug):
    from .slugs import resolve_reserved_page
    page = resolve_reserved_page(ServicePage, 'service', slug, active_only=True)
    if page is None:
        from django.http import Http404
        raise Http404()
    if page.slug != slug:
        return redirect('service_detail', slug=page.slug, permanent=True)
    return render(
        request,
        'services/service_detail.html',
        _content_page_context(request, page, 'service'),
    )


def project_detail(request, slug):
    from .slugs import resolve_reserved_page
    page = resolve_reserved_page(ProjectPage, 'project', slug, active_only=True)
    if page is None:
        from django.http import Http404
        raise Http404()
    if page.slug != slug:
        return redirect('project_detail', slug=page.slug, permanent=True)
    return render(
        request,
        'projects/project_detail.html',
        _content_page_context(request, page, 'project'),
    )


SERVICE_URL_NAMES = {
    'electric-power': 'electric_power', 'security': 'security',
    'hot-water': 'hot_water', 'steam-supply': 'steam_supply', 'gas-supply': 'gas_supply',
}
PROJECT_URL_NAMES = {
    'dyeing-finishing': 'dyeing_finishing', 'flour-production': 'flour_production',
    'power-generation': 'power_generation', 'garment-manufacturing': 'garment_manufacturing',
    'oil-production': 'oil_production',
}


SEARCH_RESULT_LABELS = {
    'news': _('News'),
    'service': _('Service'),
    'project': _('Project'),
    'gallery': _('Gallery'),
    'document': _('Document'),
}


class SearchResults:
    """A sliceable set of grouped querysets; only fetch matching rows on this page."""

    def __init__(self, groups):
        self.groups = groups

    def count(self):
        return sum(count for _, _, _, count in self.groups)

    def __getitem__(self, index):
        start, stop = index.start, index.stop
        results = []
        for kind, queryset, render_item, count in self.groups:
            if start < count and stop > 0:
                for item in queryset[max(0, start):min(stop, count)]:
                    results.append({
                        'type': kind,
                        'label': SEARCH_RESULT_LABELS[kind],
                        **render_item(item),
                    })
            start -= count
            stop -= count
        return results


def search(request):
    query = request.GET.get('q', '').strip()[:100]
    kind_filter = request.GET.get('type', '')
    if kind_filter not in SEARCH_RESULT_LABELS:
        kind_filter = ''
    groups = []
    if len(query) >= 2:
        title_filter = Q(title_uz__icontains=query) | Q(title_ru__icontains=query) | Q(title_en__icontains=query)
        page_filter = title_filter | Q(header_title_uz__icontains=query) | Q(header_title_ru__icontains=query) | Q(header_title_en__icontains=query)
        groups = [
            ('news', News.objects.filter(title_filter).order_by('-published_at', '-pk'),
             lambda item: {'title': item.get_title(), 'url': item.get_absolute_url(), 'excerpt': item.get_body_text()}),
            ('service', ServicePage.objects.filter(page_filter, is_active=True).order_by('order', 'pk'),
             lambda item: {'title': item.get_header_title(), 'url': reverse('service_detail', args=[item.slug]), 'excerpt': item.get_description()}),
            ('project', ProjectPage.objects.filter(page_filter, is_active=True).order_by('order', 'pk'),
             lambda item: {'title': item.get_header_title(), 'url': reverse('project_detail', args=[item.slug]), 'excerpt': item.get_description()}),
            ('gallery', Album.objects.filter(title_filter).order_by('-published_at', '-pk'),
             lambda item: {'title': item.get_title(), 'url': reverse('gallery_detail', args=[item.pk])}),
            ('document', Document.objects.filter(title_filter).exclude(file='').order_by('-published_at', '-pk'),
             lambda item: {'title': item.get_title(), 'url': item.file.url, 'excerpt': item.get_description()}),
        ]
    groups = [(kind, queryset, render_item, queryset.count()) for kind, queryset, render_item in groups]
    all_count = sum(count for _, _, _, count in groups)
    if len(query) >= 2 and request.method == 'GET' and not any(
        key in request.GET for key in ('page', 'type', 'browse')
    ) and request.GET.get('lang_switch') != '1':
        record_search(query, all_count)

    params = {'q': query}
    if kind_filter:
        params['type'] = kind_filter
    else:
        # Navigation back to the unfiltered first page is not a new search.
        params['browse'] = '1'
    pagination = paginate(
        request,
        SearchResults([group for group in groups if not kind_filter or group[0] == kind_filter]),
        params,
        collection_seo=False,
    )
    filters = [
        {'kind': kind, 'label': SEARCH_RESULT_LABELS[kind], 'count': count,
         'url': result_url(request.path, {'q': query, 'type': kind}), 'active': kind == kind_filter}
        for kind, _, _, count in groups if count
    ]
    if filters and (len(filters) > 1 or kind_filter):
        filters.insert(0, {
            'kind': 'all', 'label': _('All'), 'count': all_count,
            'url': result_url(request.path, {'q': query, 'browse': '1'}), 'active': not kind_filter,
        })
    else:
        filters = []
    seo = build_seo(request, title=gettext('Search'), description=gettext('Search results'), robots='noindex,follow')
    search_language_query = f'q={quote(query, safe="")}&lang_switch=1'
    if kind_filter:
        search_language_query += f'&type={kind_filter}'
    if pagination['page_obj'].number > 1:
        search_language_query += f"&page={pagination['page_obj'].number}"
    return render(request, 'core/search_results.html', {
        'query': query,
        'results': pagination['page_obj'].object_list,
        'result_filters': filters,
        'search_language_query': search_language_query,
        'seo': seo,
        **pagination,
    })


def electric_power(request):
    return redirect('service_detail', slug='electric-power', permanent=True)


def security(request):
    return redirect('service_detail', slug='security', permanent=True)


def hot_water(request):
    return redirect('service_detail', slug='hot-water', permanent=True)


def steam_supply(request):
    return redirect('service_detail', slug='steam-supply', permanent=True)


def gas_supply(request):
    return redirect('service_detail', slug='gas-supply', permanent=True)


def dyeing_finishing(request):
    return redirect('project_detail', slug='dyeing-finishing', permanent=True)


def flour_production(request):
    return redirect('project_detail', slug='flour-production', permanent=True)


def power_generation(request):
    return redirect('project_detail', slug='power-generation', permanent=True)


def garment_manufacturing(request):
    return redirect('project_detail', slug='garment-manufacturing', permanent=True)


def oil_production(request):
    return redirect('project_detail', slug='oil-production', permanent=True)


def location(request):
    return render(request, 'contact/location.html')


def feedback_view(request):
    if request.method == "POST":
        return _handle_submission(request, ContactSubmission.Source.FEEDBACK, "feedback")

    return render(request, "contact/feedback.html")


def management_list(request):
    pagination = paginate(request, Management.objects.order_by('order', 'pk'))
    return render(request, 'contact/management.html', {
        'managements': pagination['page_obj'].object_list,
        **pagination,
    })


def leadership_list(request):
    pagination = paginate(request, Leadership.objects.order_by('order', 'pk'))
    return render(request, 'contact/leadership.html', {
        'leaderships': pagination['page_obj'].object_list,
        **pagination,
    })
