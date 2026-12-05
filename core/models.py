from django.conf import settings
from django.db import models
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError
from django.urls import NoReverseMatch, reverse
from django.utils.translation import get_language, gettext
import uuid
from datetime import datetime

from .validators import validate_image_size


IMAGE_VALIDATORS = [
    FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp', 'gif', 'ico']),
    validate_image_size,
]


class AdminLoginAttempt(models.Model):
    address_hash = models.CharField(max_length=64, unique=True)
    failures = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(db_index=True)


class SearchQueryLog(models.Model):
    query = models.CharField(max_length=100)
    normalized_query = models.CharField(max_length=300, db_index=True)
    result_count = models.PositiveIntegerField()
    language = models.CharField(max_length=10)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    visitor_id = models.UUIDField(null=True, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)


class SearchResultClick(models.Model):
    search = models.ForeignKey(SearchQueryLog, on_delete=models.CASCADE, related_name='clicks')
    title = models.CharField(max_length=300)
    destination = models.CharField(max_length=2048)
    position = models.PositiveIntegerField()
    language = models.CharField(max_length=10)
    created_at = models.DateTimeField(auto_now_add=True)


class PageVisit(models.Model):
    path = models.CharField(max_length=500)
    route = models.CharField(max_length=80)
    language = models.CharField(max_length=10)
    visitor_id = models.UUIDField()
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL)
    search_click = models.OneToOneField(SearchResultClick, null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    @property
    def from_search(self):
        return self.search_click_id is not None


class ContentSlugReservation(models.Model):
    kind = models.CharField(max_length=10)
    slug = models.SlugField(max_length=180, allow_unicode=True)
    object_id = models.PositiveBigIntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=['kind', 'slug'], name='unique_content_slug_reservation')]


class TranslatableContentMixin(models.Model):
    class Meta:
        abstract = True

    def translated_value(self, field_prefix: str) -> str:
        lang = (get_language() or 'uz').split('-')[0]
        fallbacks = [lang, 'uz', 'ru', 'en']

        for code in fallbacks:
            value = getattr(self, f"{field_prefix}_{code}", "")
            if value:
                return value
        return ""


class InvestmentOpportunity(TranslatableContentMixin):
    class Status(models.TextChoices):
        AVAILABLE = 'available', 'Mavjud'
        NEGOTIATING = 'negotiating', 'Muzokarada'
        OCCUPIED = 'occupied', 'Band'

    title_uz = models.CharField(max_length=255)
    title_ru = models.CharField(max_length=255)
    title_en = models.CharField(max_length=255)
    description_uz = models.TextField(blank=True)
    description_ru = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    location_uz = models.CharField(max_length=255, blank=True)
    location_ru = models.CharField(max_length=255, blank=True)
    location_en = models.CharField(max_length=255, blank=True)
    infrastructure_uz = models.TextField(blank=True)
    infrastructure_ru = models.TextField(blank=True)
    infrastructure_en = models.TextField(blank=True)
    area = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    image = models.ImageField(upload_to='investment/%Y/%m/', validators=IMAGE_VALIDATORS, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.AVAILABLE)
    is_active = models.BooleanField(default=False)
    order = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['order', '-pk']

    def __str__(self):
        return self.title_uz

    def get_title(self):
        return self.translated_value('title')

    def get_description(self):
        return self.translated_value('description')

    def get_location(self):
        return self.translated_value('location')

    def get_infrastructure(self):
        return self.translated_value('infrastructure')

    def get_absolute_url(self):
        return reverse('investment_detail', kwargs={'pk': self.pk})


class InvestmentImage(models.Model):
    opportunity = models.ForeignKey(InvestmentOpportunity, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='investment/gallery/%Y/%m/', validators=IMAGE_VALIDATORS)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order', 'pk']


def management_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    today = datetime.now().strftime("%Y/%m/%d")
    return f"management/{today}/{uuid.uuid4()}.{ext}"


class Management(TranslatableContentMixin, models.Model):
    avatar = models.ImageField(upload_to=management_upload_path, validators=IMAGE_VALIDATORS)

    fullname_uz = models.CharField(max_length=255)
    fullname_ru = models.CharField(max_length=255)
    fullname_en = models.CharField(max_length=255)

    position_uz = models.CharField(max_length=255)
    position_ru = models.CharField(max_length=255)
    position_en = models.CharField(max_length=255)

    phone = models.CharField(max_length=20)
    email = models.EmailField()

    order = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.fullname_uz

    def get_fullname(self):
        return self.translated_value('fullname')

    def get_position(self):
        return self.translated_value('position')


def leadership_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    today = datetime.now().strftime("%Y/%m/%d")
    return f"leadership/{today}/{uuid.uuid4()}.{ext}"


def partner_logo_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    today = datetime.now().strftime("%Y/%m/%d")
    return f"partner-logos/{today}/{uuid.uuid4()}.{ext}"


class Leadership(TranslatableContentMixin, models.Model):
    avatar = models.ImageField(upload_to=leadership_upload_path, validators=IMAGE_VALIDATORS)

    fullname_uz = models.CharField(max_length=255)
    fullname_ru = models.CharField(max_length=255)
    fullname_en = models.CharField(max_length=255)

    position_uz = models.CharField(max_length=255)
    position_ru = models.CharField(max_length=255)
    position_en = models.CharField(max_length=255)

    phone = models.CharField(max_length=20)
    email = models.EmailField()

    order = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.fullname_uz

    def get_fullname(self):
        return self.translated_value('fullname')

    def get_position(self):
        return self.translated_value('position')


class PartnerLogo(models.Model):
    name = models.CharField(max_length=255)
    logo = models.ImageField(upload_to=partner_logo_upload_path, validators=IMAGE_VALIDATORS)
    website_url = models.URLField(blank=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['order', 'name']
        verbose_name = 'Partner logo'
        verbose_name_plural = 'Partner logos'

    def __str__(self):
        return self.name


class SiteContent(TranslatableContentMixin, models.Model):
    class ContentGroup(models.TextChoices):
        GLOBAL = 'global', 'Global'
        HOME = 'home', 'Home'
        LOCATION = 'location', 'Location'
        FOOTER = 'footer', 'Footer'

    group = models.CharField(max_length=20, choices=ContentGroup.choices)
    key = models.SlugField(
        max_length=100,
        unique=True,
        help_text="Template kaliti. Bir marta ishlatilgach o'zgartirmang.",
    )
    label = models.CharField(max_length=255)
    value_uz = models.TextField(blank=True)
    value_ru = models.TextField(blank=True)
    value_en = models.TextField(blank=True)
    sort_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['group', 'sort_order', 'label']
        verbose_name = 'Site content'
        verbose_name_plural = 'Site content'

    def __str__(self):
        return self.label

    def get_value(self):
        return self.translated_value('value')


def content_page_upload_path(instance, filename):
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else 'bin'
    page_type = 'services' if isinstance(instance, ServicePage) else 'projects'
    return f"{page_type}/{instance.slug}/{uuid.uuid4()}.{ext}"


def content_item_upload_path(instance, filename):
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else 'bin'
    parent = getattr(instance, 'service', None) or getattr(instance, 'project', None)
    slug = parent.slug if parent else 'unassigned'
    return f"page-items/{slug}/{uuid.uuid4()}.{ext}"


class LocalizedContentMixin(models.Model):
    """Three-language content with gettext fallback for migrated legacy text."""

    class Meta:
        abstract = True

    def localized_value(self, field_prefix):
        lang = (get_language() or 'uz').split('-')[0]
        current = getattr(self, f'{field_prefix}_{lang}', '')
        if current:
            return current

        english = getattr(self, f'{field_prefix}_en', '')
        if english:
            if '\n' in english:
                return '\n'.join(gettext(part) if part else '' for part in english.split('\n'))
            translated = gettext(english)
            return translated if translated != english or lang == 'en' else english

        for code in ('uz', 'ru'):
            value = getattr(self, f'{field_prefix}_{code}', '')
            if value:
                return value
        return ''


class ContentPageBase(LocalizedContentMixin):
    slug = models.SlugField(max_length=80, unique=True, allow_unicode=True)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    header_title_uz = models.CharField(max_length=255, blank=True)
    header_title_ru = models.CharField(max_length=255, blank=True)
    header_title_en = models.CharField(max_length=255)
    header_subtitle_uz = models.TextField(blank=True)
    header_subtitle_ru = models.TextField(blank=True)
    header_subtitle_en = models.TextField(blank=True)

    eyebrow_uz = models.CharField(max_length=255, blank=True)
    eyebrow_ru = models.CharField(max_length=255, blank=True)
    eyebrow_en = models.CharField(max_length=255, blank=True)
    title_uz = models.CharField(max_length=255, blank=True)
    title_ru = models.CharField(max_length=255, blank=True)
    title_en = models.CharField(max_length=255)
    description_uz = models.TextField(blank=True)
    description_ru = models.TextField(blank=True)
    description_en = models.TextField(blank=True)

    image = models.ImageField(upload_to=content_page_upload_path, blank=True, validators=IMAGE_VALIDATORS)
    legacy_image = models.CharField(max_length=255, blank=True, editable=False)
    header_class = models.CharField(max_length=80, blank=True)

    secondary_badge_uz = models.CharField(max_length=255, blank=True)
    secondary_badge_ru = models.CharField(max_length=255, blank=True)
    secondary_badge_en = models.CharField(max_length=255, blank=True)
    secondary_title_uz = models.CharField(max_length=255, blank=True)
    secondary_title_ru = models.CharField(max_length=255, blank=True)
    secondary_title_en = models.CharField(max_length=255, blank=True)

    cta_title_uz = models.CharField(max_length=255, blank=True)
    cta_title_ru = models.CharField(max_length=255, blank=True)
    cta_title_en = models.CharField(max_length=255, blank=True)
    cta_description_uz = models.TextField(blank=True)
    cta_description_ru = models.TextField(blank=True)
    cta_description_en = models.TextField(blank=True)
    cta_label_uz = models.CharField(max_length=120, blank=True)
    cta_label_ru = models.CharField(max_length=120, blank=True)
    cta_label_en = models.CharField(max_length=120, blank=True)
    cta_url = models.CharField(max_length=255, blank=True, default='/feedback/')

    seo_title_uz = models.CharField(max_length=255, blank=True)
    seo_title_ru = models.CharField(max_length=255, blank=True)
    seo_title_en = models.CharField(max_length=255, blank=True)
    seo_description_uz = models.TextField(blank=True)
    seo_description_ru = models.TextField(blank=True)
    seo_description_en = models.TextField(blank=True)

    class Meta:
        abstract = True
        ordering = ['order', 'pk']

    def save(self, *args, **kwargs):
        from django.db import transaction
        from .slugs import reserve_and_save
        if not self.slug:
            from .slugs import unique_slug
            self.slug = unique_slug(type(self), self.header_title_uz or self.header_title_en or self.header_title_ru, 80, self.pk)
        with transaction.atomic():
            reserve_and_save(self, super().save, args, kwargs)

    def get_header_title(self):
        return self.localized_value('header_title')

    def get_header_subtitle(self):
        return self.localized_value('header_subtitle')

    def get_eyebrow(self):
        return self.localized_value('eyebrow')

    def get_title(self):
        return self.localized_value('title')

    def get_description(self):
        return self.localized_value('description')

    def get_secondary_badge(self):
        return self.localized_value('secondary_badge')

    def get_secondary_title(self):
        return self.localized_value('secondary_title')

    def get_cta_title(self):
        return self.localized_value('cta_title')

    def get_cta_description(self):
        return self.localized_value('cta_description')

    def get_cta_label(self):
        return self.localized_value('cta_label')

    def get_seo_title(self):
        return self.localized_value('seo_title') or self.get_header_title()

    def get_seo_description(self):
        return self.localized_value('seo_description') or self.get_description()


class ServicePage(ContentPageBase):
    class Meta(ContentPageBase.Meta):
        verbose_name = 'Service page'
        verbose_name_plural = 'Service pages'

    def __str__(self):
        return self.header_title_en


class ProjectPage(ContentPageBase):
    class Meta(ContentPageBase.Meta):
        verbose_name = 'Project page'
        verbose_name_plural = 'Project pages'

    def __str__(self):
        return self.header_title_en


class ContentSectionBase(LocalizedContentMixin):
    class SectionType(models.TextChoices):
        LIST = 'list', 'Qisqa afzalliklar'
        CARDS = 'cards', 'Kartochkalar'
        STEPS = 'steps', 'Jarayon bosqichlari'
        METRICS = 'metrics', 'Raqamli ko‘rsatkichlar'
        PRODUCTS = 'products', 'Mahsulotlar'
        LOGOS = 'logos', 'Hamkorlar logotiplari'
        IMAGE_TEXT = 'image_text', 'Rasm va matn'
        TEXT = 'text', 'Oddiy matn'
        GALLERY = 'gallery', 'Galereya'
        CTA = 'cta', 'Aloqa / CTA'

    class Background(models.TextChoices):
        WHITE = 'white', 'Oq'
        LIGHT = 'light', 'Och kulrang'
        PRIMARY = 'primary', 'Asosiy rang'

    internal_name = models.CharField(max_length=120)
    section_type = models.CharField(max_length=20, choices=SectionType.choices)
    badge_uz = models.CharField(max_length=255, blank=True)
    badge_ru = models.CharField(max_length=255, blank=True)
    badge_en = models.CharField(max_length=255, blank=True)
    title_uz = models.CharField(max_length=255, blank=True)
    title_ru = models.CharField(max_length=255, blank=True)
    title_en = models.CharField(max_length=255, blank=True)
    description_uz = models.TextField(blank=True)
    description_ru = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    image = models.ImageField(upload_to='section-images/', blank=True, validators=IMAGE_VALIDATORS)
    image_position = models.CharField(max_length=5, choices=(('left', 'Chapda'), ('right', 'O‘ngda')), default='right')
    button_label_uz = models.CharField(max_length=120, blank=True)
    button_label_ru = models.CharField(max_length=120, blank=True)
    button_label_en = models.CharField(max_length=120, blank=True)
    button_url = models.CharField(max_length=255, blank=True, help_text='Sayt ichidagi yo‘l yoki https:// havola')
    background = models.CharField(max_length=20, choices=Background.choices, default=Background.WHITE)
    columns = models.PositiveSmallIntegerField(default=3, choices=((2, '2 ustun'), (3, '3 ustun'), (4, '4 ustun')))
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True
        ordering = ['order', 'pk']

    def get_badge(self):
        return self.localized_value('badge')

    def get_title(self):
        return self.localized_value('title')

    def get_description(self):
        return self.localized_value('description')

    def get_button_label(self):
        return self.localized_value('button_label')

    def __str__(self):
        return self.internal_name


class ServicePageSection(ContentSectionBase):
    service = models.ForeignKey(ServicePage, on_delete=models.CASCADE, related_name='sections')

    class Meta(ContentSectionBase.Meta):
        verbose_name = 'Service page section'
        verbose_name_plural = 'Service page sections'


class ProjectPageSection(ContentSectionBase):
    project = models.ForeignKey(ProjectPage, on_delete=models.CASCADE, related_name='sections')

    class Meta(ContentSectionBase.Meta):
        verbose_name = 'Project page section'
        verbose_name_plural = 'Project page sections'


class ContentItemBase(LocalizedContentMixin):
    icon = models.CharField(
        max_length=80,
        blank=True,
        help_text="Font Awesome klassi, masalan: fa fa-bolt",
    )
    value = models.CharField(max_length=120, blank=True)
    title_uz = models.CharField(max_length=255, blank=True)
    title_ru = models.CharField(max_length=255, blank=True)
    title_en = models.CharField(max_length=255)
    description_uz = models.TextField(blank=True)
    description_ru = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    image = models.ImageField(upload_to=content_item_upload_path, blank=True, validators=IMAGE_VALIDATORS)
    legacy_image = models.CharField(max_length=255, blank=True, editable=False)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        abstract = True
        ordering = ['section', 'order', 'pk']

    def get_title(self):
        return self.localized_value('title')

    def get_description(self):
        return self.localized_value('description')

    def get_value(self):
        unit_suffixes = (
            ('Tons/year', 'tons/year'),
            ('t/year', 'tons/year'),
            ('pcs/year', 'pcs/year'),
        )
        for stored_suffix, translation_key in unit_suffixes:
            if self.value.endswith(stored_suffix):
                number = self.value[:-len(stored_suffix)].rstrip()
                return f'{number} {gettext(translation_key)}'
        return self.value

    def __str__(self):
        return self.title_en


class ServicePageItem(ContentItemBase):
    class Section(models.TextChoices):
        HIGHLIGHT = 'highlight', 'Highlight'
        FEATURE = 'feature', 'Feature'

    service = models.ForeignKey(ServicePage, on_delete=models.CASCADE, related_name='items')
    page_section = models.ForeignKey(
        ServicePageSection,
        on_delete=models.CASCADE,
        related_name='blocks',
        blank=True,
        null=True,
    )
    section = models.CharField(max_length=20, choices=Section.choices)

    class Meta(ContentItemBase.Meta):
        verbose_name = 'Service content item'
        verbose_name_plural = 'Service content items'


class ProjectPageItem(ContentItemBase):
    class Section(models.TextChoices):
        HIGHLIGHT = 'highlight', 'Highlight'
        STAGE = 'stage', 'Workflow stage'
        METRIC = 'metric', 'Metric'
        PRODUCT = 'product', 'Product'
        PARTNER = 'partner', 'Partner logo'

    project = models.ForeignKey(ProjectPage, on_delete=models.CASCADE, related_name='items')
    page_section = models.ForeignKey(
        ProjectPageSection,
        on_delete=models.CASCADE,
        related_name='blocks',
        blank=True,
        null=True,
    )
    section = models.CharField(max_length=20, choices=Section.choices)

    class Meta(ContentItemBase.Meta):
        verbose_name = 'Project content item'
        verbose_name_plural = 'Project content items'


def site_settings_upload_path(instance, filename):
    ext = filename.rsplit('.', 1)[-1].lower() if '.' in filename else 'bin'
    return f"site-settings/{uuid.uuid4()}.{ext}"


class SiteSettings(LocalizedContentMixin):
    site_name_uz = models.CharField(max_length=255, blank=True)
    site_name_ru = models.CharField(max_length=255, blank=True)
    site_name_en = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=50, blank=True)
    email = models.EmailField(blank=True)
    address_uz = models.TextField(blank=True)
    address_ru = models.TextField(blank=True)
    address_en = models.TextField(blank=True)
    map_embed_url = models.URLField(blank=True, max_length=1000)
    telegram_url = models.URLField(blank=True)
    facebook_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    youtube_url = models.URLField(blank=True)

    logo = models.ImageField(upload_to=site_settings_upload_path, blank=True, validators=IMAGE_VALIDATORS)
    favicon = models.ImageField(upload_to=site_settings_upload_path, blank=True, validators=IMAGE_VALIDATORS)
    hero_image = models.ImageField(upload_to=site_settings_upload_path, blank=True, validators=IMAGE_VALIDATORS)
    about_image = models.ImageField(upload_to=site_settings_upload_path, blank=True, validators=IMAGE_VALIDATORS)
    default_social_image = models.ImageField(upload_to=site_settings_upload_path, blank=True, validators=IMAGE_VALIDATORS)

    class Meta:
        verbose_name = 'Site settings'
        verbose_name_plural = 'Site settings'

    def save(self, *args, **kwargs):
        self.pk = 1
        return super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def get_site_name(self):
        return self.localized_value('site_name')

    def get_address(self):
        return self.localized_value('address')

    def __str__(self):
        return 'Global site settings'


class MenuItem(LocalizedContentMixin):
    class Location(models.TextChoices):
        NAVBAR = 'navbar', 'Navbar'
        FOOTER = 'footer', 'Footer'

    location = models.CharField(max_length=20, choices=Location.choices)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        related_name='children',
        blank=True,
        null=True,
    )
    label_uz = models.CharField(max_length=120, blank=True)
    label_ru = models.CharField(max_length=120, blank=True)
    label_en = models.CharField(max_length=120)
    named_url = models.CharField(
        max_length=120,
        blank=True,
        help_text="Django URL nomi, masalan: home yoki news_list",
    )
    external_url = models.CharField(max_length=1000, blank=True)
    query_string = models.CharField(max_length=255, blank=True, help_text='Masalan: category=events')
    anchor = models.CharField(max_length=80, blank=True, help_text='Masalan: about')
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    open_new_tab = models.BooleanField(default=False)

    class Meta:
        ordering = ['location', 'order', 'pk']
        verbose_name = 'Menu item'
        verbose_name_plural = 'Menu items'

    def clean(self):
        if self.parent_id and not self.named_url and not self.external_url:
            raise ValidationError('Ichki menyu uchun URL nomi yoki tashqi havola kiritilishi kerak.')
        if self.parent and self.parent.location != self.location:
            raise ValidationError('Ota menyu va ichki menyu bir xil joylashuvda bo‘lishi kerak.')

    def get_label(self):
        return self.localized_value('label')

    def get_url(self):
        if self.external_url:
            return self.external_url
        if not self.named_url:
            return '#'
        try:
            from .views import SERVICE_URL_NAMES, PROJECT_URL_NAMES
            service_legacy = {value: key for key, value in SERVICE_URL_NAMES.items()}
            project_legacy = {value: key for key, value in PROJECT_URL_NAMES.items()}
            if self.named_url.startswith(('project:', 'service:')) or self.named_url in service_legacy or self.named_url in project_legacy:
                if self.named_url.startswith(('project:', 'service:')):
                    kind, slug = self.named_url.split(':', 1)
                elif self.named_url in service_legacy:
                    kind, slug = 'service', service_legacy[self.named_url]
                else:
                    kind, slug = 'project', project_legacy[self.named_url]
                model = ProjectPage if kind == 'project' else ServicePage
                from .slugs import resolve_reserved_page
                page = resolve_reserved_page(model, kind, slug, active_only=True)
                if not page:
                    return '#'
                url = reverse(f'{kind}_detail', kwargs={'slug': page.slug})
            else:
                url = reverse(self.named_url)
        except NoReverseMatch:
            return '#'
        if self.query_string:
            url = f'{url}?{self.query_string.lstrip("?")}'
        if self.anchor:
            return f'{url}#{self.anchor}'
        return url

    def __str__(self):
        return self.label_en


class PageSEO(LocalizedContentMixin):
    route_name = models.CharField(
        max_length=120,
        unique=True,
        help_text='Django URL nomi, masalan: home yoki gallery_list',
    )
    label = models.CharField(max_length=255)
    title_uz = models.CharField(max_length=255, blank=True)
    title_ru = models.CharField(max_length=255, blank=True)
    title_en = models.CharField(max_length=255, blank=True)
    description_uz = models.TextField(blank=True)
    description_ru = models.TextField(blank=True)
    description_en = models.TextField(blank=True)
    image = models.ImageField(upload_to=site_settings_upload_path, blank=True, validators=IMAGE_VALIDATORS)
    is_indexed = models.BooleanField(default=True)
    sitemap_priority = models.DecimalField(max_digits=2, decimal_places=1, default=0.5)

    class Meta:
        ordering = ['label']
        verbose_name = 'Page SEO'
        verbose_name_plural = 'Page SEO'

    def get_title(self):
        return self.localized_value('title')

    def get_description(self):
        return self.localized_value('description')

    def __str__(self):
        return self.label















