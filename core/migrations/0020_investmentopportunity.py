from django.db import migrations, models
import core.models


def connect_menu(apps, schema_editor):
    MenuItem = apps.get_model('core', 'MenuItem')
    db = schema_editor.connection.alias
    existing = MenuItem.objects.using(db).filter(location='navbar', parent__isnull=True, label_en='Investment Opportunities').first()
    if existing:
        existing.named_url = 'investment_list'
        existing.external_url = ''
        existing.save(update_fields=['named_url', 'external_url'], using=db)


class Migration(migrations.Migration):
    dependencies = [('core', '0019_contentslugreservation')]

    operations = [
        migrations.CreateModel(
            name='InvestmentOpportunity',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title_uz', models.CharField(max_length=255)),
                ('title_ru', models.CharField(max_length=255)),
                ('title_en', models.CharField(max_length=255)),
                ('description_uz', models.TextField(blank=True)),
                ('description_ru', models.TextField(blank=True)),
                ('description_en', models.TextField(blank=True)),
                ('location_uz', models.CharField(blank=True, max_length=255)),
                ('location_ru', models.CharField(blank=True, max_length=255)),
                ('location_en', models.CharField(blank=True, max_length=255)),
                ('infrastructure_uz', models.TextField(blank=True)),
                ('infrastructure_ru', models.TextField(blank=True)),
                ('infrastructure_en', models.TextField(blank=True)),
                ('area', models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
                ('image', models.ImageField(blank=True, upload_to='investment/%Y/%m/', validators=core.models.IMAGE_VALIDATORS)),
                ('status', models.CharField(choices=[('available', 'Mavjud'), ('negotiating', 'Muzokarada'), ('occupied', 'Band')], default='available', max_length=20)),
                ('is_active', models.BooleanField(default=False)),
                ('order', models.PositiveIntegerField(default=0)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={'ordering': ['order', '-pk']},
        ),
        migrations.CreateModel(
            name='InvestmentImage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('image', models.ImageField(upload_to='investment/gallery/%Y/%m/', validators=core.models.IMAGE_VALIDATORS)),
                ('order', models.PositiveIntegerField(default=0)),
                ('opportunity', models.ForeignKey(on_delete=models.deletion.CASCADE, related_name='images', to='core.investmentopportunity')),
            ],
            options={'ordering': ['order', 'pk']},
        ),
        migrations.RunPython(connect_menu, migrations.RunPython.noop),
    ]
