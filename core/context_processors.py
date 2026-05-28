from .seo import build_default_seo
from .site_content import get_site_content_map


def site_content(request):
    return {'site_content': get_site_content_map(request)}


def default_seo(request):
    return {'default_seo': build_default_seo(request)}
