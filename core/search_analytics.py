import logging
from urllib.parse import unquote, urlencode, urlsplit
from uuid import UUID, uuid4

from django.conf import settings
from django.core import signing
from django.db import DatabaseError, transaction
from django.db.models import Count, Max, Min, OuterRef, Q, Subquery
from django.http import Http404
from django.shortcuts import redirect
from django.urls import Resolver404, resolve, reverse
from django.utils.cache import add_never_cache_headers, patch_vary_headers
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import get_language, override
from django.views.decorators.http import require_safe

from .models import PageVisit, SearchQueryLog, SearchResultClick
from .site_search import PUBLIC_ROUTES, normalize_text


logger = logging.getLogger(__name__)
VISITOR_COOKIE = 'site_analytics_visitor'
VISITOR_AGE = 30 * 24 * 60 * 60
RESULT_SALT = 'site-search-result'


def normalize_search_query(query):
    return normalize_text(query)[:300]


def is_navigation(request):
    purpose = ' '.join(request.headers.get(name, '') for name in ('Purpose', 'Sec-Purpose'))
    return request.method == 'GET' and 'prefetch' not in purpose.lower()


def record_search(request, query, result_count):
    try:
        with transaction.atomic():
            return SearchQueryLog.objects.create(
                query=query,
                normalized_query=normalize_search_query(query),
                language=get_language() or '',
                result_count=result_count,
                visitor_id=request.analytics_visitor,
                user_id=request.user.pk,
            )
    except DatabaseError:
        logger.warning('Could not record site search analytics.')


def previous_search(request, query):
    search_id = request.GET.get('search_id', '')
    if not search_id.isascii() or not search_id.isdecimal() or len(search_id) > 18:
        return None
    try:
        return SearchQueryLog.objects.filter(
            pk=search_id, visitor_id=request.analytics_visitor,
            user_id=request.user.pk, normalized_query=normalize_search_query(query),
        ).first()
    except DatabaseError:
        logger.warning('Could not load site search analytics.')
        return None


def result_link(request, search, result, position):
    url = result['url']
    if len(url) > 2048 or not url_has_allowed_host_and_scheme(
        url, allowed_hosts={request.get_host()}, require_https=request.is_secure(),
    ):
        return url
    signed = signing.dumps(
        [search.pk, url, str(result['title'])[:300], position], salt=RESULT_SALT,
    )
    with override(result['language']):
        click_url = reverse('search_result_click')
    return click_url + '?' + urlencode({'result': signed})


def _visit_salt(request):
    return f'site-search-visit:{request.analytics_visitor}'


def _attributed_destination(request, click):
    destination = click.destination
    parts = urlsplit(destination)
    path = unquote(parts.path)
    try:
        route = resolve(path).url_name
    except Resolver404:
        return destination
    if route not in PUBLIC_ROUTES:
        return destination
    attribution = signing.dumps([click.pk, path], salt=_visit_salt(request))
    query = '&'.join(filter(None, (parts.query, urlencode({'search_visit': attribution}))))
    return parts._replace(query=query).geturl()


@require_safe
def follow_result(request):
    try:
        search_id, destination, title, position = signing.loads(
            request.GET.get('result', ''), salt=RESULT_SALT,
        )
    except signing.BadSignature:
        raise Http404 from None
    if not url_has_allowed_host_and_scheme(
        destination, allowed_hosts={request.get_host()}, require_https=request.is_secure(),
    ):
        raise Http404
    if is_navigation(request):
        click = None
        try:
            with transaction.atomic():
                search = SearchQueryLog.objects.filter(
                    pk=search_id, visitor_id=request.analytics_visitor, user_id=request.user.pk,
                ).first()
                if search:
                    click = SearchResultClick.objects.create(
                        search=search, destination=destination, title=title, position=position,
                        language=get_language() or '',
                    )
            if click:
                destination = _attributed_destination(request, click)
        except DatabaseError:
            logger.warning('Could not record search result click.')
    response = redirect(destination)
    add_never_cache_headers(response)
    return response


def _attributed_click_id(request):
    token = request.GET.get('search_visit')
    if not token:
        return None
    try:
        click_id, path = signing.loads(token, salt=_visit_salt(request), max_age=600)
    except signing.BadSignature:
        return None
    return click_id if path == request.path else None


def _record_visit(request, route):
    data = {
        'path': request.path,
        'route': route,
        'language': get_language() or '',
        'visitor_id': request.analytics_visitor,
        'user_id': request.user.pk,
    }
    click_id = _attributed_click_id(request)
    if click_id:
        _, created = PageVisit.objects.get_or_create(search_click_id=click_id, defaults=data)
        if created:
            return
    PageVisit.objects.create(**data)


class PublicAnalyticsMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        cookie = request.get_signed_cookie(VISITOR_COOKIE, default='', max_age=VISITOR_AGE)
        try:
            request.analytics_visitor = UUID(cookie)
        except ValueError:
            cookie = ''
            request.analytics_visitor = uuid4()
        response = self.get_response(request)
        match = request.resolver_match
        if not match or response.status_code != 200 or not is_navigation(request):
            return response

        route = match.url_name
        if route in PUBLIC_ROUTES and len(request.path) <= 500:
            try:
                with transaction.atomic():
                    _record_visit(request, route)
            except DatabaseError:
                logger.warning('Could not record public page visit.')
        if not cookie and (route in PUBLIC_ROUTES or route == 'search'):
            response.set_signed_cookie(
                VISITOR_COOKIE, str(request.analytics_visitor), max_age=VISITOR_AGE,
                httponly=True, secure=request.is_secure() or settings.SESSION_COOKIE_SECURE,
                samesite='Lax',
            )
            patch_vary_headers(response, ('Cookie',))
        return response


def group_searches(searches):
    latest = searches.filter(normalized_query=OuterRef('normalized_query')).order_by('-created_at', '-pk')
    return searches.values('normalized_query').annotate(
        total=Count('pk'),
        no_results=Count('pk', filter=Q(result_count=0)),
        first_seen=Min('created_at'),
        last_seen=Max('created_at'),
        query=Subquery(latest.values('query')[:1]),
        last_result_count=Subquery(latest.values('result_count')[:1]),
    )
