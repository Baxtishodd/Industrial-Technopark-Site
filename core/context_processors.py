from .seo import build_default_seo
from .models import MenuItem
from .site_content import get_site_content_map, get_site_settings


def site_content(request):
    return {
        'site_content': get_site_content_map(request),
        'site_settings': get_site_settings(request),
    }


def default_seo(request):
    return {'default_seo': build_default_seo(request)}


def menus(request):
    children = MenuItem.objects.filter(is_active=True).order_by('order', 'pk')
    from django.db.models import Prefetch
    roots = MenuItem.objects.filter(parent__isnull=True, is_active=True).prefetch_related(
        Prefetch('children', queryset=children),
    )
    return {
        'navbar_menu': roots.filter(location=MenuItem.Location.NAVBAR),
        'footer_menu': roots.filter(location=MenuItem.Location.FOOTER),
    }
