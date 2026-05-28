from django.db import models
from django.utils.translation import get_language
import uuid
from datetime import datetime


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


def management_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    today = datetime.now().strftime("%Y/%m/%d")
    return f"management/{today}/{uuid.uuid4()}.{ext}"


class Management(TranslatableContentMixin, models.Model):
    avatar = models.ImageField(upload_to=management_upload_path)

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
    avatar = models.ImageField(upload_to=leadership_upload_path)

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
    logo = models.ImageField(upload_to=partner_logo_upload_path)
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















