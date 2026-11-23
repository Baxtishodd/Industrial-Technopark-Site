from django.db import migrations


NAVBAR = [
    ({'label_uz': 'Bosh sahifa', 'label_ru': 'Главная', 'label_en': 'Home', 'named_url': 'home'}, []),
    ({'label_uz': 'Biz haqimizda', 'label_ru': 'О нас', 'label_en': 'About Us', 'named_url': 'home', 'anchor': 'about'}, []),
    ({'label_uz': 'Xizmatlar', 'label_ru': 'Услуги', 'label_en': 'Services'}, [
        {'label_uz': 'Elektr ta’minoti', 'label_ru': 'Электроснабжение', 'label_en': 'Electric Power Supply', 'named_url': 'electric_power'},
        {'label_uz': 'Issiq suv ta’minoti', 'label_ru': 'Горячее водоснабжение', 'label_en': 'Hot Water Supply', 'named_url': 'hot_water'},
        {'label_uz': 'Bug‘ ta’minoti', 'label_ru': 'Пароснабжение', 'label_en': 'Steam Supply', 'named_url': 'steam_supply'},
        {'label_uz': 'Gaz ta’minoti', 'label_ru': 'Газоснабжение', 'label_en': 'Gas Supply', 'named_url': 'gas_supply'},
        {'label_uz': '24/7 xavfsizlik', 'label_ru': 'Охрана 24/7', 'label_en': '24/7 Security Service', 'named_url': 'security'},
    ]),
    ({'label_uz': 'Loyihalar', 'label_ru': 'Проекты', 'label_en': 'Projects'}, [
        {'label_uz': 'Bo‘yash va pardozlash', 'label_ru': 'Крашение и отделка', 'label_en': 'Dyeing & Finishing', 'named_url': 'dyeing_finishing'},
        {'label_uz': 'Un ishlab chiqarish', 'label_ru': 'Производство муки', 'label_en': 'Flour Production', 'named_url': 'flour_production'},
        {'label_uz': 'Elektr energiyasi', 'label_ru': 'Энергетика', 'label_en': 'Power Generation', 'named_url': 'power_generation'},
        {'label_uz': 'Tikuvchilik', 'label_ru': 'Швейное производство', 'label_en': 'Garment Manufacturing', 'named_url': 'garment_manufacturing'},
        {'label_uz': 'Yog‘ ishlab chiqarish', 'label_ru': 'Производство масла', 'label_en': 'Oil Production', 'named_url': 'oil_production'},
    ]),
    ({'label_uz': 'Yangiliklar', 'label_ru': 'Новости', 'label_en': 'News'}, [
        {'label_uz': 'Yangiliklar', 'label_ru': 'Новости', 'label_en': 'News', 'named_url': 'news_list'},
        {'label_uz': 'Tadbirlar', 'label_ru': 'События', 'label_en': 'Events', 'named_url': 'news_list', 'query_string': 'category=events'},
        {'label_uz': 'Press-relizlar', 'label_ru': 'Пресс-релизы', 'label_en': 'Press releases', 'named_url': 'news_list', 'query_string': 'category=press_release'},
        {'label_uz': 'Hisobotlar', 'label_ru': 'Отчёты', 'label_en': 'Reports', 'named_url': 'news_list', 'query_string': 'category=reports'},
        {'label_uz': 'Galereya', 'label_ru': 'Галерея', 'label_en': 'Gallery', 'named_url': 'gallery_list'},
        {'label_uz': 'Hujjatlar', 'label_ru': 'Документы', 'label_en': 'Documents', 'named_url': 'document_list'},
    ]),
    ({'label_uz': 'Aloqa', 'label_ru': 'Контакты', 'label_en': 'Contact'}, [
        {'label_uz': 'Rahbariyat', 'label_ru': 'Руководство', 'label_en': 'Leadership', 'named_url': 'leadership'},
        {'label_uz': 'Boshqaruv', 'label_ru': 'Менеджмент', 'label_en': 'Management', 'named_url': 'management'},
        {'label_uz': 'Qayta aloqa', 'label_ru': 'Обратная связь', 'label_en': 'Feedback', 'named_url': 'feedback'},
        {'label_uz': 'Manzil', 'label_ru': 'Расположение', 'label_en': 'Location', 'named_url': 'location'},
    ]),
]


FOOTER = [
    {'label_uz': 'Bosh sahifa', 'label_ru': 'Главная', 'label_en': 'Home', 'named_url': 'home'},
    {'label_uz': 'Biz haqimizda', 'label_ru': 'О нас', 'label_en': 'About Technopark', 'named_url': 'home', 'anchor': 'about'},
    {'label_uz': 'Yangiliklar', 'label_ru': 'Новости', 'label_en': 'News', 'named_url': 'news_list'},
    {'label_uz': 'Galereya', 'label_ru': 'Галерея', 'label_en': 'Gallery', 'named_url': 'gallery_list'},
    {'label_uz': 'Hujjatlar', 'label_ru': 'Документы', 'label_en': 'Documents', 'named_url': 'document_list'},
    {'label_uz': 'Qayta aloqa', 'label_ru': 'Обратная связь', 'label_en': 'Feedback', 'named_url': 'feedback'},
]


SEO_ROUTES = [
    ('home', 'Bosh sahifa'), ('electric_power', 'Elektr ta’minoti'), ('security', 'Xavfsizlik'),
    ('hot_water', 'Issiq suv'), ('steam_supply', 'Bug‘ ta’minoti'), ('gas_supply', 'Gaz ta’minoti'),
    ('dyeing_finishing', 'Bo‘yash va pardozlash'), ('flour_production', 'Un ishlab chiqarish'),
    ('power_generation', 'Elektr energiyasi'), ('garment_manufacturing', 'Tikuvchilik'),
    ('oil_production', 'Yog‘ ishlab chiqarish'), ('news_list', 'Yangiliklar'),
    ('gallery_list', 'Galereya'), ('document_list', 'Hujjatlar'), ('feedback', 'Qayta aloqa'),
    ('location', 'Manzil'), ('management', 'Boshqaruv'), ('leadership', 'Rahbariyat'),
    ('search', 'Qidiruv'),
]


def seed(apps, schema_editor):
    MenuItem = apps.get_model('core', 'MenuItem')
    PageSEO = apps.get_model('core', 'PageSEO')

    for order, (root_data, children) in enumerate(NAVBAR, 1):
        root = MenuItem.objects.create(location='navbar', order=order, **root_data)
        for child_order, child_data in enumerate(children, 1):
            MenuItem.objects.create(location='navbar', parent=root, order=child_order, **child_data)

    for order, data in enumerate(FOOTER, 1):
        MenuItem.objects.create(location='footer', order=order, **data)

    for route_name, label in SEO_ROUTES:
        PageSEO.objects.create(
            route_name=route_name,
            label=label,
            is_indexed=route_name != 'search',
            sitemap_priority=1.0 if route_name == 'home' else 0.5,
        )


def unseed(apps, schema_editor):
    apps.get_model('core', 'MenuItem').objects.all().delete()
    apps.get_model('core', 'PageSEO').objects.filter(route_name__in=[item[0] for item in SEO_ROUTES]).delete()


class Migration(migrations.Migration):
    dependencies = [('core', '0011_menuitem_query_string')]
    operations = [migrations.RunPython(seed, unseed)]
