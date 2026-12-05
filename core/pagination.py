from urllib.parse import urlencode

from django.core.paginator import Paginator

from core.seo import build_default_seo


PAGE_SIZE = 10


def result_url(path, params, page=1):
    query = dict(params)
    if page > 1:
        query['page'] = page
    return f'{path}?{urlencode(query)}' if query else path


def paginate(request, objects, params=None, *, collection_seo=True):
    params = params or {}
    paginator = Paginator(objects, PAGE_SIZE)
    page = paginator.get_page(request.GET.get('page'))
    links = [
        {
            'number': number,
            'url': result_url(request.path, params, number),
            'current': number == page.number,
        } if isinstance(number, int) else {'ellipsis': True}
        for number in paginator.get_elided_page_range(page.number)
    ]
    context = {
        'page_obj': page,
        'paginator': paginator,
        'page_links': links,
        'previous_url': result_url(request.path, params, page.previous_page_number()) if page.has_previous() else '',
        'next_url': result_url(request.path, params, page.next_page_number()) if page.has_next() else '',
    }
    if collection_seo:
        seo = build_default_seo(request)
        seo['canonical_url'] = request.build_absolute_uri(result_url(request.path, params, page.number))
        seo['alternate_urls'] = {
            language: result_url(url, params, page.number)
            for language, url in seo['alternate_urls'].items()
        }
        seo['x_default_url'] = result_url(seo['x_default_url'], params, page.number)
        context['default_seo'] = seo
    return context
