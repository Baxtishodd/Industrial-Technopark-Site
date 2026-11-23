from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0017_adminloginattempt')]
    operations = [
        migrations.AlterField(model_name='servicepage', name='slug', field=models.SlugField(max_length=80, unique=True, allow_unicode=True)),
        migrations.AlterField(model_name='projectpage', name='slug', field=models.SlugField(max_length=80, unique=True, allow_unicode=True)),
    ]
