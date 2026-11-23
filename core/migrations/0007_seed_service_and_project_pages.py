from django.db import migrations


SERVICES = [
    {
        'slug': 'electric-power', 'order': 1, 'header_title_en': 'Electric Power Supply',
        'eyebrow_en': 'Energy Infrastructure', 'title_en': 'Reliable Electric Power Supply for Industrial Needs',
        'description_en': 'The Bunyodkor Industrial Technopark provides stable and uninterrupted electric power supply to all resident companies operating within the zone.\nOur infrastructure is designed to support large-scale industrial production, ensuring high efficiency and reliability.\nPower is generated and distributed through modern systems that meet international standards.',
        'header_class': 'power-header', 'cta_title_en': 'Powering Industrial Growth',
        'cta_description_en': 'Our electric power supply system plays a key role in ensuring uninterrupted production and operational stability for all enterprises within the technopark.',
        'items': [
            ('feature', '24/7 Continuous Supply', 'Uninterrupted electricity availability for all production processes.', 'fa fa-bolt'),
            ('feature', 'Modern Equipment', 'High-performance transformers and distribution systems.', 'fa fa-cogs'),
            ('feature', 'Scalable Capacity', 'Flexible power capacity to support business growth.', 'fa fa-chart-line'),
            ('feature', 'Energy Efficiency', 'Optimized systems to reduce energy loss and costs.', 'fa fa-leaf'),
        ],
    },
    {
        'slug': 'hot-water', 'order': 2, 'header_title_en': 'Hot Water Supply',
        'eyebrow_en': 'Service Overview', 'title_en': 'Reliable Hot Water Supply System',
        'description_en': 'Our technopark provides continuous and efficient hot water supply for industrial and residential needs. The system is designed to ensure stability, energy efficiency, and safety.',
        'legacy_image': 'img/hot-water.png', 'header_class': 'water-header',
        'secondary_badge_en': 'Features', 'secondary_title_en': 'Why Choose Our System',
        'cta_title_en': 'Need Hot Water Supply for Your Business?', 'cta_label_en': 'Contact Us', 'cta_url': 'feedback',
        'items': [
            ('highlight', '24/7 Availability', '', ''), ('highlight', 'Energy Efficient System', '', ''),
            ('highlight', 'Centralized Heating', '', ''), ('highlight', 'Industrial Capacity', '', ''),
            ('feature', 'High Temperature Stability', 'Consistent hot water temperature across all facilities.', 'fa fa-temperature-high'),
            ('feature', 'Industrial Scale', 'Designed for factories and large-scale production.', 'fa fa-industry'),
            ('feature', 'Safe Operation', 'Advanced safety systems and monitoring.', 'fa fa-shield-alt'),
        ],
    },
    {
        'slug': 'steam-supply', 'order': 3, 'header_title_en': 'Steam Supply',
        'eyebrow_en': 'Service Overview', 'title_en': 'Industrial Steam Supply System',
        'description_en': 'Our technopark provides high-quality steam supply for industrial processes including textile production, dyeing, and manufacturing. The system ensures stable pressure, efficiency, and continuous operation.',
        'legacy_image': 'img/steam-supply.png', 'header_class': 'steam-header',
        'secondary_badge_en': 'Features', 'secondary_title_en': 'Why Our Steam System',
        'cta_title_en': 'Need Steam Supply for Production?', 'cta_label_en': 'Contact Us', 'cta_url': 'feedback',
        'items': [
            ('highlight', 'Stable Pressure Control', '', ''), ('highlight', '24/7 Operation', '', ''),
            ('highlight', 'High Efficiency Boilers', '', ''), ('highlight', 'Industrial Integration', '', ''),
            ('feature', 'High Pressure Steam', 'Reliable steam pressure for industrial processes.', 'fa fa-fire'),
            ('feature', 'Process Optimization', 'Optimized steam usage for maximum efficiency.', 'fa fa-cogs'),
            ('feature', 'Safe & Controlled', 'Advanced monitoring and safety systems.', 'fa fa-shield-alt'),
        ],
    },
    {
        'slug': 'gas-supply', 'order': 4, 'header_title_en': 'Gas Supply',
        'eyebrow_en': 'Service Overview', 'title_en': 'Industrial Gas Supply System',
        'description_en': 'Our technopark ensures stable and uninterrupted gas supply for industrial facilities. The system is designed to support high-demand production processes with safety, efficiency, and continuous monitoring.',
        'legacy_image': 'img/gas_suply.png', 'header_class': 'gas-header',
        'secondary_badge_en': 'Features', 'secondary_title_en': 'Why Our Gas Supply System',
        'cta_title_en': 'Looking for Reliable Gas Supply?', 'cta_label_en': 'Contact Us', 'cta_url': 'feedback',
        'items': [
            ('highlight', 'Stable Pressure Supply', '', ''), ('highlight', '24/7 Availability', '', ''),
            ('highlight', 'Industrial Capacity', '', ''), ('highlight', 'Safety Monitoring Systems', '', ''),
            ('feature', 'Reliable Supply', 'Continuous gas flow for uninterrupted production.', 'fa fa-gas-pump'),
            ('feature', 'Pressure Control', 'Accurate pressure regulation for industrial needs.', 'fa fa-tachometer-alt'),
            ('feature', 'Safety Systems', 'Advanced monitoring and emergency protection.', 'fa fa-shield-alt'),
        ],
    },
    {
        'slug': 'security', 'order': 5, 'header_title_en': '24/7 Security Service',
        'eyebrow_en': 'Security Overview', 'title_en': '24/7 Protection for Industrial Facilities',
        'description_en': 'Our security service ensures continuous monitoring and protection of the technopark territory, infrastructure, and residents.\nWe provide professional guards, surveillance systems, and rapid response to any incidents.',
        'legacy_image': 'img/sec2.png', 'header_class': 'security-header',
        'secondary_badge_en': 'Our Features', 'secondary_title_en': 'Comprehensive Security Solutions',
        'cta_title_en': 'Need Reliable Security?', 'cta_description_en': 'Contact us today to secure your business and assets.',
        'cta_label_en': 'Contact Us', 'cta_url': 'feedback',
        'items': [
            ('feature', '24/7 Surveillance', 'Continuous CCTV monitoring across all areas.', 'fa fa-video'),
            ('feature', 'Professional Guards', 'Trained personnel ensuring on-site safety.', 'fa fa-user-shield'),
            ('feature', 'Rapid Response', 'Immediate action in case of emergencies.', 'fa fa-bolt'),
            ('feature', 'Monitoring', 'Constant surveillance and patrol.', 'fa fa-eye'),
            ('feature', 'Detection', 'Identifying threats or unusual activity.', 'fa fa-search'),
            ('feature', 'Response', 'Immediate intervention and control.', 'fa fa-running'),
            ('feature', 'Reporting', 'Detailed incident documentation.', 'fa fa-file-alt'),
        ],
    },
]


PROJECTS = [
    {
        'slug': 'dyeing-finishing', 'order': 1, 'header_title_en': 'Dyeing & Finishing',
        'header_subtitle_en': 'Advanced textile dyeing and finishing solutions with modern technology.',
        'eyebrow_en': 'About Project', 'title_en': 'High Quality Fabric Processing',
        'description_en': 'Our Dyeing & Finishing facility is equipped with modern machinery to ensure high-quality textile processing, color consistency, and eco-friendly production.\nThe project focuses on delivering premium fabrics for garment production, export markets, and industrial applications.',
        'legacy_image': 'img/projects/dyeing1.png', 'header_class': 'dyeing-header',
        'secondary_title_en': 'Production Workflow', 'cta_title_en': 'Looking for Reliable Textile Processing?',
        'cta_label_en': 'Contact Us', 'cta_url': 'feedback',
        'highlights': [('Automated dyeing systems', 'fa fa-cogs'), ('Eco-friendly chemical usage', 'fa fa-leaf'), ('High color fastness standards', 'fa fa-check-circle'), ('Large-scale production capacity', 'fa fa-industry')],
        'stages': [
            ('Technical Approval', 'Fabric specifications and requirements are analyzed and approved.', 'fa fa-clipboard-check'),
            ('Pre-Treatment', 'Cleaning and preparation of raw fabric.', 'fa fa-tint'),
            ('Dyeing', 'Coloring using advanced dyeing machines.', 'fa fa-palette'),
            ('Finishing', 'Softening, drying and chemical finishing.', 'fa fa-wind'),
            ('Quality Control', 'Inspection and testing to meet quality standards.', 'fa fa-search'),
            ('Delivery & Logistics', 'Packaging and shipment to customer or warehouse.', 'fa fa-truck'),
        ],
        'metrics': [('Project Investment', '26M$'), ('Jobs Created', '500+'), ('Production Capacity', '360 Tons/year')],
        'partners': [('Partner 1', 'img/vendors/dv-1.png'), ('Partner 2', 'img/vendors/dv-2.png'), ('Partner 3', 'img/vendors/dv-3.png'), ('Partner 4', 'img/vendors/dv-4.png'), ('Partner 5', 'img/vendors/dv-5.png')],
    },
    {
        'slug': 'flour-production', 'order': 2, 'header_title_en': 'Nasaf Gold – Flour Production',
        'header_subtitle_en': 'High-quality wheat processing with modern milling technology.',
        'eyebrow_en': 'About project', 'title_en': 'High Quality Flour Production',
        'description_en': 'Modern Milling Facility\nThis resident operates a modern flour production facility within Bunyodkor Industrial Technopark, supplying high-quality wheat flour to domestic and international markets.',
        'legacy_image': 'img/projects/flour2.png', 'header_class': 'flour-header',
        'secondary_title_en': 'Production Workflow', 'cta_title_en': 'Looking for Reliable Flour Supply?',
        'cta_label_en': 'Contact Resident', 'cta_url': 'feedback',
        'highlights': [('Automated milling systems', 'fa fa-cogs'), ('Clean and hygienic production', 'fa fa-shield-alt'), ('High daily capacity', 'fa fa-industry'), ('Consistent quality standards', 'fa fa-check-circle')],
        'stages': [('Raw Wheat Intake', '', 'fa fa-truck'), ('Cleaning', '', 'fa fa-filter'), ('Conditioning', '', 'fa fa-tint'), ('Milling', '', 'fa fa-cogs'), ('Quality Control', '', 'fa fa-search'), ('Packaging', '', 'fa fa-box')],
        'metrics': [('Project Investment', '5M$'), ('Jobs Created', '110+'), ('Production Capacity', '2000 Tons/year')],
        'products': [('Premium Wheat Flour', 'High-quality flour for baking and industrial use.'), ('First Grade Flour', 'Balanced quality for daily consumption.'), ('Bran', 'By-product used for animal feed.')],
    },
    {
        'slug': 'power-generation', 'order': 3, 'header_title_en': 'Power Generation',
        'header_subtitle_en': 'Reliable Electricity and Utility Supply for Industrial Operations',
        'eyebrow_en': 'About project', 'title_en': 'High-performance transformers and distribution systems.',
        'description_en': 'Bunyodkor Energy\nBunyodkor Energy is a key resident providing continuous electricity, steam, and hot water supply for industrial production within the technopark.',
        'legacy_image': 'img/electric_zone.png', 'header_class': 'power-header',
        'cta_title_en': 'Need Reliable Energy Supply?', 'cta_label_en': 'Contact Us', 'cta_url': 'feedback',
        'highlights': [('24/7 Power Supply', 'fa fa-bolt'), ('Steam Generation', 'fa fa-fire'), ('Hot Water System', 'fa fa-water'), ('Energy Efficient Operations', 'fa fa-leaf')],
        'metrics': [('Project Investment', '3M$'), ('Jobs Created', '30'), ('Power Capacity', '100 MW')],
    },
    {
        'slug': 'garment-manufacturing', 'order': 4, 'header_title_en': 'Garment Manufacturing',
        'header_subtitle_en': 'Koson Fashion LLC – Modern Apparel Production Facility',
        'eyebrow_en': 'About project', 'title_en': 'High Quality Garment Processing.',
        'description_en': 'Koson Fashion LLC\nKoson Fashion LLC is a garment manufacturing resident specializing in high-quality apparel production for domestic and export markets.',
        'legacy_image': 'img/projects/kosonf1.png', 'header_class': 'kosonf-header',
        'secondary_title_en': 'Production Workflow', 'cta_title_en': 'Looking for Garment Manufacturing Partner?',
        'cta_label_en': 'Contact Us', 'cta_url': 'feedback',
        'highlights': [('Modern Sewing Lines', 'fa fa-tshirt'), ('Skilled Workforce', 'fa fa-users'), ('Quality Control System', 'fa fa-check-circle'), ('Export Ready Production', 'fa fa-globe')],
        'stages': [('Design & Pattern', '', 'fa fa-pencil-ruler'), ('Cutting', '', 'fa fa-cut'), ('Sewing', '', 'fa fa-tshirt'), ('Printing / Finishing', '', 'fa fa-print'), ('Quality Control', '', 'fa fa-search'), ('Packaging', '', 'fa fa-box')],
        'metrics': [('Project Investment', '3M$'), ('Jobs Created', '100+'), ('Production Capacity', '100,000 pcs/year')],
    },
    {
        'slug': 'oil-production', 'order': 5, 'header_title_en': 'Oil Production',
        'header_subtitle_en': 'Vegetable Oil Processing and Production Facility',
        'eyebrow_en': 'About project', 'title_en': 'High-Quality Oil Processing',
        'description_en': "Koson Yog' LLC\nThis resident operates a modern oil production facility, processing raw agricultural materials into high-quality vegetable oil for domestic and export markets.",
        'legacy_image': 'img/projects/oilp.png', 'header_class': 'oil-header',
        'secondary_title_en': 'Production Workflow', 'cta_title_en': 'Looking for Reliable Oil Supply?',
        'cta_label_en': 'Contact Us', 'cta_url': 'feedback',
        'highlights': [('Automated Processing Lines', 'fa fa-cogs'), ('Eco-friendly Production', 'fa fa-leaf'), ('High Production Capacity', 'fa fa-chart-bar'), ('Quality Assurance System', 'fa fa-check-circle')],
        'stages': [('Raw Material Intake', '', 'fa fa-seedling'), ('Cleaning', '', 'fa fa-broom'), ('Pressing / Extraction', '', 'fa fa-compress-arrows-alt'), ('Refining', '', 'fa fa-filter'), ('Quality Control', '', 'fa fa-search'), ('Packaging', '', 'fa fa-box')],
        'metrics': [('Project Investment', '5M$'), ('Jobs Created', '150+'), ('Production Capacity', '10,000 t/year')],
    },
]


def seed_pages(apps, schema_editor):
    ServicePage = apps.get_model('core', 'ServicePage')
    ServiceItem = apps.get_model('core', 'ServicePageItem')
    ProjectPage = apps.get_model('core', 'ProjectPage')
    ProjectItem = apps.get_model('core', 'ProjectPageItem')

    for source in SERVICES:
        spec = source.copy()
        items = spec.pop('items')
        page, created = ServicePage.objects.get_or_create(slug=spec['slug'], defaults=spec)
        if created:
            for order, (section, title, description, icon) in enumerate(items, 1):
                ServiceItem.objects.create(service=page, section=section, order=order, title_en=title, description_en=description, icon=icon)

    for source in PROJECTS:
        spec = source.copy()
        collections = {key: spec.pop(key, []) for key in ('highlights', 'stages', 'metrics', 'products', 'partners')}
        page, created = ProjectPage.objects.get_or_create(slug=spec['slug'], defaults=spec)
        if not created:
            continue
        for order, (title, icon) in enumerate(collections['highlights'], 1):
            ProjectItem.objects.create(project=page, section='highlight', order=order, title_en=title, icon=icon)
        for order, (title, description, icon) in enumerate(collections['stages'], 1):
            ProjectItem.objects.create(project=page, section='stage', order=order, title_en=title, description_en=description, icon=icon)
        for order, (title, value) in enumerate(collections['metrics'], 1):
            ProjectItem.objects.create(project=page, section='metric', order=order, title_en=title, value=value)
        for order, (title, description) in enumerate(collections['products'], 1):
            ProjectItem.objects.create(project=page, section='product', order=order, title_en=title, description_en=description)
        for order, (title, image) in enumerate(collections['partners'], 1):
            ProjectItem.objects.create(project=page, section='partner', order=order, title_en=title, legacy_image=image)


def unseed_pages(apps, schema_editor):
    apps.get_model('core', 'ServicePage').objects.filter(slug__in=[item['slug'] for item in SERVICES]).delete()
    apps.get_model('core', 'ProjectPage').objects.filter(slug__in=[item['slug'] for item in PROJECTS]).delete()


class Migration(migrations.Migration):
    dependencies = [('core', '0006_servicepage_projectpage_and_items')]
    operations = [migrations.RunPython(seed_pages, unseed_pages)]
