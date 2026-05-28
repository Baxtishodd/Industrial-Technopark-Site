from .models import SiteContent


def site_content(request):
    content = {
        item.key: item.get_value()
        for item in SiteContent.objects.all()
    }
    return {'site_content': content}
