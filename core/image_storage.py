"""Optimize newly uploaded raster images while retaining their file format."""
import logging
from pathlib import PurePosixPath
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.files.storage import FileSystemStorage
from PIL import Image, ImageOps, UnidentifiedImageError

from .gallery_images import build_previews

logger = logging.getLogger(__name__)


def optimize_image(content, *, limit_gallery=False):
    """Return a smaller JPEG, PNG or WebP, or the original upload unchanged.

    Animated images, icons, SVGs and other formats keep their original bytes.
    Image dimensions are limited to 2560px on the longest side. Existing files
    are never processed again simply because their model is edited.
    """
    try:
        content.seek(0)
        with Image.open(content) as image:
            image_format = image.format
            if image_format not in {'JPEG', 'PNG', 'WEBP'} or getattr(image, 'is_animated', False):
                return content
            image = ImageOps.exif_transpose(image)
            oversized = max(image.size) > 2560
            image.thumbnail((2560, 2560), Image.Resampling.LANCZOS)
            output = BytesIO()
            if image_format == 'JPEG':
                if image.mode not in ('RGB', 'L'):
                    image = image.convert('RGB')
                image.save(output, format='JPEG', quality=85, optimize=True, progressive=True)
            elif image_format == 'PNG':
                image.save(output, format='PNG', optimize=True)
            else:
                image.save(output, format='WEBP', quality=85, method=4)
            if output.tell() < content.size or (limit_gallery and oversized):
                return ContentFile(output.getvalue(), name=content.name)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        logger.warning('Image optimization skipped for an unsupported upload', exc_info=True)
    finally:
        content.seek(0)
    return content


class OptimizedMediaStorage(FileSystemStorage):
    def _save(self, name, content):
        gallery = name.startswith(('gallery/images/', 'gallery/covers/'))
        if PurePosixPath(name.lower()).suffix in {'.jpg', '.jpeg', '.png', '.webp'}:
            content = optimize_image(content, limit_gallery=gallery)
        saved = super()._save(name, content)
        if gallery:
            try:
                build_previews(self, saved)
            except (OSError, ValueError, Image.DecompressionBombError):
                logger.warning('Could not build previews for %s', saved, exc_info=True)
        return saved
