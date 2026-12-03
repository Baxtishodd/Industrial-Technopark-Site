from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('core', '0020_investmentopportunity')]

    operations = [
        migrations.CreateModel(
            name='SearchQueryLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('query', models.CharField(max_length=100)),
                ('normalized_query', models.CharField(db_index=True, max_length=300)),
                ('result_count', models.PositiveIntegerField()),
                ('language', models.CharField(max_length=10)),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
        ),
    ]
