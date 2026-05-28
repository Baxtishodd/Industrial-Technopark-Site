from django.contrib import admin
from .models import ContactSubmission


@admin.register(ContactSubmission)
class ContactSubmissionAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Submission', {
            'fields': ('source', 'created_at', 'is_processed')
        }),
        ('Contact', {
            'fields': ('name', 'email', 'phone')
        }),
        ('Message', {
            'fields': ('message',)
        }),
        ('Telegram', {
            'fields': ('telegram_sent', 'telegram_error')
        }),
    )
    list_display = (
        'created_at',
        'source',
        'name',
        'phone',
        'email',
        'telegram_sent',
        'is_processed',
    )
    list_filter = ('source', 'telegram_sent', 'is_processed', 'created_at')
    search_fields = ('name', 'email', 'phone', 'message')
    list_editable = ('is_processed',)
    readonly_fields = (
        'source',
        'created_at',
        'name',
        'email',
        'phone',
        'message',
        'telegram_sent',
        'telegram_error',
    )

    def has_add_permission(self, request):
        return False
