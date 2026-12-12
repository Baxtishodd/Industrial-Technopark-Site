import re
import uuid
from datetime import datetime

from django.db import models
from django.core.validators import FileExtensionValidator
from django.core.exceptions import ValidationError
from urllib.parse import urlparse, parse_qs
from django.utils.html import strip_tags
from django.utils.text import slugify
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


_ALBUM_LATIN = str.maketrans({
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo',
    'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm',
    'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u',
    'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'shch',
    'ъ': '', 'ы': 'y', 'ь': '', 'э': 'e', 'ю': 'yu', 'я': 'ya',
    'ў': 'o', 'қ': 'q', 'ғ': 'g', 'ҳ': 'h',
})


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

    def url_label(self):
        title = self.get_title().lower().translate(_ALBUM_LATIN)
        return slugify(title)[:120].rstrip('-_') or 'album'

    def get_absolute_url(self):
        return reverse('gallery_named', args=[self.pk, self.url_label()])

    def image_count(self):
        return self.images.count()


class AlbumImage(models.Model):
    album = models.ForeignKey(Album, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to=album_image_path, validators=IMAGE_VALIDATORS)
    order = models.PositiveIntegerField(default=0)

    alt_uz = models.CharField("Rasm tavsifi UZ", max_length=255, blank=True)
    alt_ru = models.CharField("Rasm tavsifi RU", max_length=255, blank=True)
    alt_en = models.CharField("Rasm tavsifi EN", max_length=255, blank=True)

    @property
    def alt_text(self):
        return getattr(self, f'alt_{get_language()}', '') or self.alt_uz

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.album.title_uz} - {self.order}"


# ─── DOCUMENT ──────────────────────────────────────────────

def album_video_path(instance, filename):
    return f'gallery/videos/{datetime.now():%Y/%m/%d}/{uuid.uuid4()}.mp4'


def validate_video_size(file):
    if file and file.size > 100 * 1024 * 1024:
        raise ValidationError('Video hajmi 100 MB dan oshmasligi kerak.')


def youtube_video_id(url):
    try:
        parsed = urlparse(url)
        host = (parsed.hostname or '').lower()
        if parsed.scheme not in ('http', 'https') or parsed.username or parsed.password:
            return None
        if host in ('youtu.be', 'www.youtu.be'):
            video_id = parsed.path.strip('/')
        elif host in ('youtube.com', 'www.youtube.com', 'm.youtube.com'):
            parts = parsed.path.strip('/').split('/')
            video_id = parts[1] if len(parts) == 2 and parts[0] in ('shorts', 'embed') else (parse_qs(parsed.query).get('v', [''])[0] if parsed.path == '/watch' else '')
        else:
            return None
        return video_id if re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id) else None
    except ValueError:
        return None


class AlbumVideo(models.Model):
    album = models.ForeignKey(Album, on_delete=models.CASCADE, related_name='videos')
    title = models.CharField('Video nomi', max_length=255, blank=True)
    video = models.FileField('MP4 video', upload_to=album_video_path, blank=True, validators=[FileExtensionValidator(['mp4']), validate_video_size])
    youtube_url = models.URLField('YouTube UZ', blank=True)
    youtube_url_ru = models.URLField('YouTube RU', blank=True)
    youtube_url_en = models.URLField('YouTube EN', blank=True)
    poster = models.ImageField('Video muqovasi', upload_to=album_cover_path, validators=IMAGE_VALIDATORS, blank=True)
    duration_seconds = models.PositiveIntegerField('Davomiyligi (soniya)', null=True, blank=True)
    order = models.PositiveIntegerField('Tartib', default=0)

    class Meta:
        ordering = ['order', 'pk']

    def clean(self):
        super().clean()
        fields = ('youtube_url', 'youtube_url_ru', 'youtube_url_en')
        if self.video:
            if any(getattr(self, key) for key in fields):
                raise ValidationError('MP4 va YouTube havolasini birga kiritmang.')
            return
        if not self.youtube_url:
            raise ValidationError({'youtube_url': 'MP4 yoki asosiy YouTube UZ havolasini kiriting.'})
        errors = {key: 'YouTube havolasini tekshiring.' for key in fields
                  if getattr(self, key) and not youtube_video_id(getattr(self, key))}
        if errors:
            raise ValidationError(errors)

    @property
    def localized_url(self):
        return getattr(self, f'youtube_url_{get_language()}', '') or self.youtube_url

    @property
    def youtube_id(self):
        return youtube_video_id(self.localized_url) if self.localized_url else None

    @property
    def thumbnail(self):
        if self.poster:
            return self.poster.url
        if self.youtube_id:
            return f'https://i.ytimg.com/vi/{self.youtube_id}/maxresdefault.jpg'
        return ''

    def __str__(self):
        return self.title or str(self.album)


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
