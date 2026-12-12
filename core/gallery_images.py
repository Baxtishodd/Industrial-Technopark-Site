"""Precompute gallery previews beside the existing filesystem media."""
import os
from pathlib import Path, PurePosixPath
from tempfile import NamedTemporaryFile

from PIL import Image, ImageOps

WIDTHS = (480, 960, 1440)
FORMATS = {'.jpeg': 'JPEG', '.jpg': 'JPEG', '.png': 'PNG', '.webp': 'WEBP'}


def preview_name(name, width):
    path = PurePosixPath(name)
    return str(path.with_name(f'{path.stem}.{width}w{path.suffix}'))


def preview_url(storage, name, width):
    variant = preview_name(name, width)
    return storage.url(variant) if storage.exists(variant) else storage.url(name)


def build_previews(storage, name):
    """Return the number created. Uploaded gallery files have immutable UUID names."""
    fmt = FORMATS.get(PurePosixPath(name).suffix.lower())
    if not fmt:
        return 0
    source = Path(storage.path(name))
    pending = [w for w in WIDTHS if not storage.exists(preview_name(name, w))]
    if not pending:
        return 0
    created = 0
    with Image.open(source) as original:
        if original.format != fmt or getattr(original, 'is_animated', False):
            return 0
        image = ImageOps.exif_transpose(original)
        options = {'optimize': True} if fmt == 'PNG' else {'quality': 85}
        if fmt == 'JPEG':
            options.update(optimize=True, progressive=True)
        if image.info.get('icc_profile'):
            options['icc_profile'] = image.info['icc_profile']
        for width in pending:
            if width >= image.width:
                continue
            target = Path(storage.path(preview_name(name, width)))
            height = max(1, round(image.height * width / image.width))
            small = image.resize((width, height), Image.Resampling.LANCZOS)
            with NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
                staging = Path(tmp.name)
            try:
                small.save(staging, fmt, **options)
                if staging.stat().st_size >= source.stat().st_size:
                    continue
                staging.chmod(source.stat().st_mode & 0o666)
                os.replace(staging, target)
                created += 1
            finally:
                staging.unlink(missing_ok=True)
    return created
