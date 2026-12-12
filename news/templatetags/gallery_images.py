from django import template

from core.gallery_images import WIDTHS, preview_name

register = template.Library()


@register.simple_tag
def gallery_srcset(source):
    candidates = []
    for width in WIDTHS:
        name = preview_name(source.name, width)
        if source.storage.exists(name):
            candidates.append(f'{source.storage.url(name)} {width}w')
    if candidates and not candidates[-1].endswith(f' {WIDTHS[-1]}w'):
        candidates.append(f'{source.url} {WIDTHS[-1]}w')
    return ', '.join(candidates)
