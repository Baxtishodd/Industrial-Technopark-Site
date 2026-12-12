from django.core.management.base import BaseCommand, CommandError
from PIL import Image

from core.gallery_images import build_previews
from news.models import Album, AlbumImage, AlbumVideo


class Command(BaseCommand):
    help = 'Build missing previews without replacing original gallery files or changing database rows.'

    def handle(self, **options):
        seen = set()
        created = failures = 0
        for model, field in ((Album, 'cover'), (AlbumImage, 'image'), (AlbumVideo, 'poster')):
            for item in model.objects.only(field).iterator():
                source = getattr(item, field)
                if not source or source.name in seen:
                    continue
                seen.add(source.name)
                try:
                    created += build_previews(source.storage, source.name)
                except (OSError, ValueError, Image.DecompressionBombError) as exc:
                    failures += 1
                    self.stderr.write(f'{model.__name__} #{item.pk}: {exc}')
        self.stdout.write(f'Sources: {len(seen)}, previews created: {created}')
        if failures:
            raise CommandError(f'Failed to process {failures} gallery files')
