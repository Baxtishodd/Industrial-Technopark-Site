from django.core.exceptions import ValidationError


MAX_IMAGE_SIZE = 8 * 1024 * 1024
MAX_DOCUMENT_SIZE = 20 * 1024 * 1024


def _validate_size(file, limit, label):
    if file and file.size > limit:
        max_mb = limit // (1024 * 1024)
        raise ValidationError(f'{label} hajmi {max_mb} MB dan oshmasligi kerak.')


def validate_image_size(file):
    _validate_size(file, MAX_IMAGE_SIZE, 'Rasm')


def validate_document_size(file):
    _validate_size(file, MAX_DOCUMENT_SIZE, 'Hujjat')
