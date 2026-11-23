from .models import SiteContent, SiteSettings


def get_site_settings(request=None):
    if request is not None and hasattr(request, '_site_settings'):
        return request._site_settings
    settings_object = SiteSettings.objects.first()
    if request is not None:
        request._site_settings = settings_object
    return settings_object


def get_site_content_map(request=None):
    if request is not None and hasattr(request, "_site_content_map"):
        return request._site_content_map

    content = {
        item.key: item.get_value()
        for item in SiteContent.objects.all()
    }

    settings_object = get_site_settings(request)
    if settings_object:
        overrides = {
            'global_site_name': settings_object.get_site_name(),
            'global_phone': settings_object.phone,
            'global_email': settings_object.email,
            'global_address': settings_object.get_address(),
            'global_map_embed_url': settings_object.map_embed_url,
            'global_telegram_url': settings_object.telegram_url,
            'global_facebook_url': settings_object.facebook_url,
            'global_linkedin_url': settings_object.linkedin_url,
            'global_instagram_url': settings_object.instagram_url,
            'global_youtube_url': settings_object.youtube_url,
        }
        content.update({key: value for key, value in overrides.items() if value})

    if request is not None:
        request._site_content_map = content

    return content
