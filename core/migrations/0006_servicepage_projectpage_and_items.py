import core.models
from django.db import migrations, models
import django.db.models.deletion


def page_fields():
    return [
        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
        ('slug', models.SlugField(max_length=80, unique=True)),
        ('order', models.PositiveIntegerField(default=0)),
        ('is_active', models.BooleanField(default=True)),
        ('header_title_uz', models.CharField(blank=True, max_length=255)),
        ('header_title_ru', models.CharField(blank=True, max_length=255)),
        ('header_title_en', models.CharField(max_length=255)),
        ('header_subtitle_uz', models.TextField(blank=True)),
        ('header_subtitle_ru', models.TextField(blank=True)),
        ('header_subtitle_en', models.TextField(blank=True)),
        ('eyebrow_uz', models.CharField(blank=True, max_length=255)),
        ('eyebrow_ru', models.CharField(blank=True, max_length=255)),
        ('eyebrow_en', models.CharField(blank=True, max_length=255)),
        ('title_uz', models.CharField(blank=True, max_length=255)),
        ('title_ru', models.CharField(blank=True, max_length=255)),
        ('title_en', models.CharField(max_length=255)),
        ('description_uz', models.TextField(blank=True)),
        ('description_ru', models.TextField(blank=True)),
        ('description_en', models.TextField(blank=True)),
        ('image', models.ImageField(blank=True, upload_to=core.models.content_page_upload_path)),
        ('legacy_image', models.CharField(blank=True, editable=False, max_length=255)),
        ('header_class', models.CharField(blank=True, max_length=80)),
        ('secondary_badge_uz', models.CharField(blank=True, max_length=255)),
        ('secondary_badge_ru', models.CharField(blank=True, max_length=255)),
        ('secondary_badge_en', models.CharField(blank=True, max_length=255)),
        ('secondary_title_uz', models.CharField(blank=True, max_length=255)),
        ('secondary_title_ru', models.CharField(blank=True, max_length=255)),
        ('secondary_title_en', models.CharField(blank=True, max_length=255)),
        ('cta_title_uz', models.CharField(blank=True, max_length=255)),
        ('cta_title_ru', models.CharField(blank=True, max_length=255)),
        ('cta_title_en', models.CharField(blank=True, max_length=255)),
        ('cta_description_uz', models.TextField(blank=True)),
        ('cta_description_ru', models.TextField(blank=True)),
        ('cta_description_en', models.TextField(blank=True)),
        ('cta_label_uz', models.CharField(blank=True, max_length=120)),
        ('cta_label_ru', models.CharField(blank=True, max_length=120)),
        ('cta_label_en', models.CharField(blank=True, max_length=120)),
        ('cta_url', models.CharField(blank=True, default='/feedback/', max_length=255)),
        ('seo_title_uz', models.CharField(blank=True, max_length=255)),
        ('seo_title_ru', models.CharField(blank=True, max_length=255)),
        ('seo_title_en', models.CharField(blank=True, max_length=255)),
        ('seo_description_uz', models.TextField(blank=True)),
        ('seo_description_ru', models.TextField(blank=True)),
        ('seo_description_en', models.TextField(blank=True)),
    ]


def item_fields(section_choices):
    return [
        ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
        ('icon', models.CharField(blank=True, help_text='Font Awesome klassi, masalan: fa fa-bolt', max_length=80)),
        ('value', models.CharField(blank=True, max_length=120)),
        ('title_uz', models.CharField(blank=True, max_length=255)),
        ('title_ru', models.CharField(blank=True, max_length=255)),
        ('title_en', models.CharField(max_length=255)),
        ('description_uz', models.TextField(blank=True)),
        ('description_ru', models.TextField(blank=True)),
        ('description_en', models.TextField(blank=True)),
        ('image', models.ImageField(blank=True, upload_to=core.models.content_item_upload_path)),
        ('legacy_image', models.CharField(blank=True, editable=False, max_length=255)),
        ('order', models.PositiveIntegerField(default=0)),
        ('is_active', models.BooleanField(default=True)),
        ('section', models.CharField(choices=section_choices, max_length=20)),
    ]


class Migration(migrations.Migration):
    dependencies = [('core', '0005_partnerlogo')]

    operations = [
        migrations.CreateModel(
            name='ProjectPage',
            fields=page_fields(),
            options={'verbose_name': 'Project page', 'verbose_name_plural': 'Project pages', 'ordering': ['order', 'pk']},
        ),
        migrations.CreateModel(
            name='ServicePage',
            fields=page_fields(),
            options={'verbose_name': 'Service page', 'verbose_name_plural': 'Service pages', 'ordering': ['order', 'pk']},
        ),
        migrations.CreateModel(
            name='ProjectPageItem',
            fields=item_fields([
                ('highlight', 'Highlight'), ('stage', 'Workflow stage'), ('metric', 'Metric'),
                ('product', 'Product'), ('partner', 'Partner logo'),
            ]) + [
                ('project', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='core.projectpage')),
            ],
            options={'verbose_name': 'Project content item', 'verbose_name_plural': 'Project content items', 'ordering': ['section', 'order', 'pk']},
        ),
        migrations.CreateModel(
            name='ServicePageItem',
            fields=item_fields([('highlight', 'Highlight'), ('feature', 'Feature')]) + [
                ('service', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='core.servicepage')),
            ],
            options={'verbose_name': 'Service content item', 'verbose_name_plural': 'Service content items', 'ordering': ['section', 'order', 'pk']},
        ),
    ]
