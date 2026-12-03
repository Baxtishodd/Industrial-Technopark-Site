import re
import uuid
from datetime import datetime

from django.db import models
from django.core.validators import FileExtensionValidator
from django.utils.html import strip_tags
from django.utils.translation import get_language, gettext_lazy as _
from django.urls import reverse
from django_ckeditor_5.fields import CKEditor5Field

from core.validators import validate_document_size, validate_image_size


IMAGE_VALIDATORS = [
    FileExtensionValidator(['jpg', 'jpeg', 'png', 'webp', 'gif']),
    validate_image_size,
]
DOCUMENT_VALIDATORS = [
    FileExtensionValidator(['pdf', 'doc', 'docx', 'xls', 'xlsx']),
    validate_document_size,
]


class NewsCategory(models.TextChoices):
    NEWS = 'news', _('News')
    EVENTS = 'events', _('Events')
    PRESS_RELEASE = 'press_release', _('Press-reliz')
    REPORTS = 'reports', _('Reports')


def news_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    today = datetime.now().strftime("%Y/%m/%d")
    return f"news/{today}/{uuid.uuid4()}.{ext}"


class News(models.Model):
    slug = models.SlugField(max_length=180, unique=True, allow_unicode=True, editable=False)
    seo_title_uz = models.CharField(max_length=255, blank=True)
    seo_title_ru = models.CharField(max_length=255, blank=True)
    seo_title_en = models.CharField(max_length=255, blank=True)
    seo_description_uz = models.TextField(blank=True)
    seo_description_ru = models.TextField(blank=True)
    seo_description_en = models.TextField(blank=True)
    category = models.CharField(
        max_length=20,
        choices=NewsCategory.choices,
        default=NewsCategory.NEWS
    )

    title_uz = models.CharField(max_length=255)
    title_ru = models.CharField(max_length=255)
    title_en = models.CharField(max_length=255)

    body_uz = CKEditor5Field('body_uz', config_name='default')
    body_ru = CKEditor5Field('body_ru', config_name='default')
    body_en = CKEditor5Field('body_en', config_name='default')

    image = models.ImageField(upload_to=news_upload_path, validators=IMAGE_VALIDATORS)

    published_at = models.DateField()
    views = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-published_at']
        verbose_name = 'News'
        verbose_name_plural = 'News'

    def __str__(self):
        return self.title_uz

    def save(self, *args, **kwargs):
        from django.db import transaction
        from core.slugs import reserve_and_save
        if not self.slug:
            from core.slugs import unique_slug
            self.slug = unique_slug(type(self), self.title_uz or self.title_en or self.title_ru, 180, self.pk, reserved={'gallery', 'documents'})
        with transaction.atomic():
            reserve_and_save(self, super().save, args, kwargs)

    def get_absolute_url(self):
        return reverse('news_detail_slug', kwargs={'slug': self.slug})

    def get_seo_title(self):
        return getattr(self, 'seo_title_' + (get_language() or 'uz').split('-')[0], '') or self.get_title()

    def get_seo_description(self):
        return getattr(self, 'seo_description_' + (get_language() or 'uz').split('-')[0], '') or self.get_body_text()

    def get_title(self):
        lang = get_language()
        if lang == 'ru':
            return self.title_ru
        elif lang == 'en':
            return self.title_en
        return self.title_uz

    def get_body(self):
        lang = get_language()
        if lang == 'ru':
            return self.body_ru
        elif lang == 'en':
            return self.body_en
        return self.body_uz

    def get_body_text(self):
        """CKEditor HTML'dan toza matn (ro'yxat/excerpt uchun)."""
        raw = self.get_body() or ''
        spaced = re.sub(r'<[^>]*>', ' ', raw)
        return ' '.join(strip_tags(spaced).replace('\xa0', ' ').split())


# ─── GALLERY ───────────────────────────────────────────────

def album_cover_path(instance, filename):
    ext = filename.split('.')[-1]
    today = datetime.now().strftime("%Y/%m/%d")
    return f"gallery/covers/{today}/{uuid.uuid4()}.{ext}"


def album_image_path(instance, filename):
    ext = filename.split('.')[-1]
    today = datetime.now().strftime("%Y/%m/%d")
    return f"gallery/images/{today}/{uuid.uuid4()}.{ext}"


class Album(models.Model):
    title_uz = models.CharField(max_length=255)
    title_ru = models.CharField(max_length=255)
    title_en = models.CharField(max_length=255)

    cover = models.ImageField(upload_to=album_cover_path, validators=IMAGE_VALIDATORS)
    published_at = models.DateField()

    class Meta:
        ordering = ['-published_at']
        verbose_name = 'Album'
        verbose_name_plural = 'Albums'

    def __str__(self):
        return self.title_uz

    def get_title(self):
        lang = get_language()
        if lang == 'ru':
            return self.title_ru
        elif lang == 'en':
            return self.title_en
        return self.title_uz

    def image_count(self):
        return self.images.count()


class AlbumImage(models.Model):
    album = models.ForeignKey(Album, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to=album_image_path, validators=IMAGE_VALIDATORS)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.album.title_uz} - {self.order}"


# ─── DOCUMENT ──────────────────────────────────────────────

class DocumentCategory(models.TextChoices):
    ORDER = 'order', 'Buyruqlar'
    REGULATION = 'regulation', 'Nizomlar'
    REPORT = 'report', 'Hisobotlar'
    OTHER = 'other', 'Boshqalar'


def document_upload_path(instance, filename):
    ext = filename.split('.')[-1]
    today = datetime.now().strftime("%Y/%m/%d")
    return f"documents/{today}/{uuid.uuid4()}.{ext}"


class Document(models.Model):
    category = models.CharField(
        max_length=20,
        choices=DocumentCategory.choices,
        default=DocumentCategory.OTHER
    )

    title_uz = models.CharField(max_length=255)
    title_ru = models.CharField(max_length=255)
    title_en = models.CharField(max_length=255)

    description_uz = models.TextField(blank=True)
    description_ru = models.TextField(blank=True)
    description_en = models.TextField(blank=True)

    file = models.FileField(upload_to=document_upload_path, validators=DOCUMENT_VALIDATORS)
    published_at = models.DateField()

    class Meta:
        ordering = ['-published_at']
        verbose_name = 'Document'
        verbose_name_plural = 'Documents'

    def __str__(self):
        return self.title_uz

    def get_title(self):
        lang = get_language()
        if lang == 'ru':
            return self.title_ru
        elif lang == 'en':
            return self.title_en
        return self.title_uz

    def get_description(self):
        lang = get_language()
        if lang == 'ru':
            return self.description_ru
        elif lang == 'en':
            return self.description_en
        return self.description_uz

    def file_extension(self):
        name = self.file.name
        return name.split('.')[-1].upper() if '.' in name else 'FILE'
