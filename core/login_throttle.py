"""Shared database-backed limit for both staff login endpoints."""
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from django.utils.crypto import salted_hmac

from core.models import AdminLoginAttempt


LIMIT = 5
WINDOW = timedelta(minutes=15)


def _identity(request):
    # Trust REMOTE_ADDR only; forwarding headers require explicit proxy configuration.
    address = request.META.get('REMOTE_ADDR') or 'unknown'
    return salted_hmac('admin-login-limit', address, secret=settings.SECRET_KEY, algorithm='sha256').hexdigest()


class AdminLoginThrottleMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if getattr(request, '_staff_login_attempt', False):
            key = request._staff_login_key
            if request.user.is_authenticated and request.user.is_staff:
                AdminLoginAttempt.objects.filter(address_hash=key).delete()
            else:
                now = timezone.now()
                with transaction.atomic():
                    record, _ = AdminLoginAttempt.objects.get_or_create(
                        address_hash=key, defaults={'expires_at': now + WINDOW},
                    )
                    record = AdminLoginAttempt.objects.select_for_update().get(pk=record.pk)
                    if record.expires_at <= now:
                        record.failures = 0
                        record.expires_at = now + WINDOW
                    record.failures += 1
                    record.save(update_fields=['failures', 'expires_at'])
        return response

    def process_view(self, request, view_func, view_args, view_kwargs):
        if request.method != 'POST' or request.resolver_match.view_name not in ('panel_login', 'admin:login'):
            return None
        if request.user.is_authenticated and request.user.is_staff:
            return None
        key = _identity(request)
        now = timezone.now()
        attempt = AdminLoginAttempt.objects.filter(address_hash=key, expires_at__gt=now, failures__gte=LIMIT).first()
        if attempt:
            response = HttpResponse('Kirish urinishlari soni oshdi. 15 daqiqadan so‘ng qayta urinib ko‘ring.', status=429, content_type='text/plain; charset=utf-8')
            response['Retry-After'] = str(max(1, int((attempt.expires_at - now).total_seconds())))
            return response
        request._staff_login_attempt = True
        request._staff_login_key = key
        return None
