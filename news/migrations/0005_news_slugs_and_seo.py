from django.db import migrations, models
from django.utils.text import slugify


def populate_slugs(apps, schema_editor):
    News = apps.get_model('news', 'News')
    queryset = News.objects.using(schema_editor.connection.alias)
    for item in queryset.order_by('pk').iterator():
        base = slugify(item.title_uz or item.title_en or item.title_ru or '', allow_unicode=True).strip('-_')[:180].strip('-_') or 'sahifa'
        if base.isdecimal():
            base = 'sahifa-' + base
        candidate = base
        number = 2
        while candidate.casefold() in {'gallery', 'documents'} or queryset.filter(slug=candidate).exists():
            suffix = f'-{number}'
            candidate = base[:180 - len(suffix)].rstrip('-_') + suffix
            number += 1
        queryset.filter(pk=item.pk).update(slug=candidate)


class Migration(migrations.Migration):
    dependencies = [('news', '0004_alter_album_cover_alter_albumimage_image_and_more')]
    operations = [
        migrations.AddField(model_name='news', name='slug', field=models.SlugField(max_length=180, null=True, allow_unicode=True, editable=False)),
        migrations.AddField(model_name='news', name='seo_title_uz', field=models.CharField(max_length=255, blank=True)),
        migrations.AddField(model_name='news', name='seo_title_ru', field=models.CharField(max_length=255, blank=True)),
        migrations.AddField(model_name='news', name='seo_title_en', field=models.CharField(max_length=255, blank=True)),
        migrations.AddField(model_name='news', name='seo_description_uz', field=models.TextField(blank=True)),
        migrations.AddField(model_name='news', name='seo_description_ru', field=models.TextField(blank=True)),
        migrations.AddField(model_name='news', name='seo_description_en', field=models.TextField(blank=True)),
        migrations.RunPython(populate_slugs, migrations.RunPython.noop),
        migrations.AlterField(model_name='news', name='slug', field=models.SlugField(max_length=180, unique=True, allow_unicode=True, editable=False)),
    ]
