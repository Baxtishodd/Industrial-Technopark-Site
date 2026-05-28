from .models import SiteContent


def get_site_content_map(request=None):
    if request is not None and hasattr(request, "_site_content_map"):
        return request._site_content_map

    content = {
        item.key: item.get_value()
        for item in SiteContent.objects.all()
    }

    if request is not None:
        request._site_content_map = content

    return content
