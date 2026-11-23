from django.utils.text import slugify
from django.core.exceptions import ValidationError
from django.db import router


def slug_kind(model):
    return {'servicepage': 'service', 'projectpage': 'project', 'news': 'news'}[model._meta.model_name]


def resolve_reserved_page(model, kind, slug, active_only=False):
    from core.models import ContentSlugReservation
    query = model.objects.all()
    if active_only:
        query = query.filter(is_active=True)
    page = query.filter(slug=slug).first()
    if page:
        return page
    reservation = ContentSlugReservation.objects.filter(kind=kind, slug=slug).first()
    return query.filter(pk=reservation.object_id).first() if reservation else None


def reserve_and_save(instance, save_method, args, kwargs):
    from core.models import ContentSlugReservation
    db = kwargs.get('using') or router.db_for_write(type(instance), instance=instance)
    kind = slug_kind(type(instance))
    updates = kwargs.get('update_fields')
    old = None
    if instance.pk:
        old = type(instance).objects.using(db).select_for_update().filter(pk=instance.pk).values_list('slug', flat=True).first()
    if old and updates is not None and 'slug' not in updates:
        save_method(*args, **kwargs)
        return
    if old:
        previous, _ = ContentSlugReservation.objects.using(db).get_or_create(kind=kind, slug=old, defaults={'object_id': instance.pk})
        if previous.object_id != instance.pk:
            raise ValidationError({'slug': 'Bu URL boshqa sahifaga tegishli.'})
        reservation, _ = ContentSlugReservation.objects.using(db).get_or_create(kind=kind, slug=instance.slug, defaults={'object_id': instance.pk})
        if reservation.object_id != instance.pk:
            raise ValidationError({'slug': 'Bu URL boshqa sahifada yoki eski URL tarixida ishlatilgan.'})
    save_method(*args, **kwargs)
    if not old:
        reservation, _ = ContentSlugReservation.objects.using(db).get_or_create(kind=kind, slug=instance.slug, defaults={'object_id': instance.pk})
        if reservation.object_id != instance.pk:
            raise ValidationError({'slug': 'Bu URL boshqa sahifada yoki eski URL tarixida ishlatilgan.'})


def unique_slug(model, text, max_length=80, exclude_pk=None, reserved=()):
    from core.models import ContentSlugReservation
    base = slugify(text or '', allow_unicode=True).strip('-_')[:max_length].strip('-_') or 'sahifa'
    if base.isdecimal():
        base = 'sahifa-' + base
    queryset = model.objects.all()
    if exclude_pk:
        queryset = queryset.exclude(pk=exclude_pk)
    candidate = base
    number = 2
    reservations = ContentSlugReservation.objects.filter(kind=slug_kind(model))
    if exclude_pk:
        reservations = reservations.exclude(object_id=exclude_pk)
    while candidate.casefold() in reserved or queryset.filter(slug=candidate).exists() or reservations.filter(slug=candidate).exists():
        suffix = f'-{number}'
        candidate = base[:max_length - len(suffix)].rstrip('-_') + suffix
        number += 1
    return candidate
