from django.db import migrations


SERVICE_IMAGES = {
    'hot-water': 'img/hot-water.webp',
    'steam-supply': 'img/steam-supply.webp',
    'gas-supply': 'img/gas_suply.webp',
    'security': 'img/sec2.webp',
}

PROJECT_IMAGES = {
    'dyeing-finishing': 'img/projects/dyeing1.webp',
    'flour-production': 'img/projects/flour2.webp',
    'power-generation': 'img/electric_zone.webp',
    'garment-manufacturing': 'img/projects/kosonf1.webp',
    'oil-production': 'img/projects/oilp.webp',
}


def forwards(apps, schema_editor):
    ServicePage = apps.get_model('core', 'ServicePage')
    ProjectPage = apps.get_model('core', 'ProjectPage')
    for slug, image in SERVICE_IMAGES.items():
        ServicePage.objects.filter(slug=slug).update(legacy_image=image)
    for slug, image in PROJECT_IMAGES.items():
        ProjectPage.objects.filter(slug=slug).update(legacy_image=image)


def backwards(apps, schema_editor):
    ServicePage = apps.get_model('core', 'ServicePage')
    ProjectPage = apps.get_model('core', 'ProjectPage')
    for slug, image in SERVICE_IMAGES.items():
        ServicePage.objects.filter(slug=slug).update(legacy_image=image.replace('.webp', '.png'))
    for slug, image in PROJECT_IMAGES.items():
        ProjectPage.objects.filter(slug=slug).update(legacy_image=image.replace('.webp', '.png'))


class Migration(migrations.Migration):
    dependencies = [('core', '0012_seed_menus_and_page_seo')]
    operations = [migrations.RunPython(forwards, backwards)]
