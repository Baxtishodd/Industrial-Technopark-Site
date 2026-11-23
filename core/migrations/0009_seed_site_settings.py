from django.db import migrations


KEY_MAP = {
    'global_site_name': ('site_name_uz', 'site_name_ru', 'site_name_en'),
    'global_address': ('address_uz', 'address_ru', 'address_en'),
}

SIMPLE_MAP = {
    'global_phone': 'phone',
    'global_email': 'email',
    'global_map_embed_url': 'map_embed_url',
    'global_telegram_url': 'telegram_url',
    'global_facebook_url': 'facebook_url',
    'global_linkedin_url': 'linkedin_url',
    'global_instagram_url': 'instagram_url',
    'global_youtube_url': 'youtube_url',
}


def seed_site_settings(apps, schema_editor):
    SiteContent = apps.get_model('core', 'SiteContent')
    SiteSettings = apps.get_model('core', 'SiteSettings')
    settings_object, _ = SiteSettings.objects.get_or_create(pk=1)
    updates = []

    for key, target_fields in KEY_MAP.items():
        item = SiteContent.objects.filter(key=key).first()
        if not item:
            continue
        for language, target_field in zip(('uz', 'ru', 'en'), target_fields):
            value = getattr(item, f'value_{language}', '')
            if value:
                setattr(settings_object, target_field, value)
                updates.append(target_field)

    for key, target_field in SIMPLE_MAP.items():
        item = SiteContent.objects.filter(key=key).first()
        if not item:
            continue
        value = item.value_uz or item.value_ru or item.value_en
        if value:
            setattr(settings_object, target_field, value)
            updates.append(target_field)

    if updates:
        settings_object.save(update_fields=sorted(set(updates)))


def unseed_site_settings(apps, schema_editor):
    apps.get_model('core', 'SiteSettings').objects.filter(pk=1).delete()


class Migration(migrations.Migration):
    dependencies = [('core', '0008_sitesettings_alter_leadership_avatar_and_more')]
    operations = [migrations.RunPython(seed_site_settings, unseed_site_settings)]
