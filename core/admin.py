from django.contrib import admin
from .models import Leadership, Management, PartnerLogo, SiteContent
from django.utils.html import format_html


admin.site.site_header = "Texnopark Admin"
admin.site.site_title = "Texnopark Admin"
admin.site.index_title = "Sayt ma'lumotlarini boshqarish"


@admin.register(Management)
class ManagementAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Main', {
            'fields': ('order',)
        }),
        ('Avatar', {
            'fields': ('avatar', 'avatar_preview')
        }),
        ('Fullname', {
            'fields': ('fullname_uz', 'fullname_ru', 'fullname_en')
        }),
        ('Position', {
            'fields': ('position_uz', 'position_ru', 'position_en')
        }),
        ('Contact', {
            'fields': ('phone', 'email')
        }),
    )
    ordering = ('order',)
    list_display = ('order', 'preview', 'fullname_uz', 'position_uz', 'phone', 'email')
    list_display_links = ('fullname_uz',)

    def preview(self, obj):
        if obj.avatar:
            return format_html(
                '<img src="{}" width="50" height="50" style="border-radius:50%;" />',
                obj.avatar.url
            )
        return "-"

    readonly_fields = ('avatar_preview',)

    def avatar_preview(self, obj):
        if obj and obj.avatar:
            return format_html(
                '<img src="{}" width="150" />',
                obj.avatar.url
            )
        return "No Image"


@admin.register(Leadership)
class LeadershipAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Main', {
            'fields': ('order',)
        }),
        ('Avatar', {
            'fields': ('avatar', 'avatar_preview')
        }),
        ('Fullname', {
            'fields': ('fullname_uz', 'fullname_ru', 'fullname_en')
        }),
        ('Position', {
            'fields': ('position_uz', 'position_ru', 'position_en')
        }),
        ('Contact', {
            'fields': ('phone', 'email')
        }),
    )
    ordering = ('order',)
    list_display = ('order', 'preview', 'fullname_uz', 'position_uz', 'phone', 'email')
    list_display_links = ('fullname_uz',)

    def preview(self, obj):
        if obj.avatar:
            return format_html(
                '<img src="{}" width="50" height="50" style="border-radius:50%;" />',
                obj.avatar.url
            )
        return "-"

    readonly_fields = ('avatar_preview',)

    def avatar_preview(self, obj):
        if obj and obj.avatar:
            return format_html(
                '<img src="{}" width="150" />',
                obj.avatar.url
            )
        return "No Image"


@admin.register(SiteContent)
class SiteContentAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Structure', {
            'fields': ('group', 'sort_order', 'key', 'label')
        }),
        ('Uzbek', {
            'fields': ('value_uz',)
        }),
        ('Russian', {
            'fields': ('value_ru',)
        }),
        ('English', {
            'fields': ('value_en',)
        }),
    )
    list_display = ('group', 'sort_order', 'label', 'key')
    list_filter = ('group',)
    search_fields = ('label', 'key', 'value_uz', 'value_ru', 'value_en')
    ordering = ('group', 'sort_order', 'label')


@admin.register(PartnerLogo)
class PartnerLogoAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Main', {
            'fields': ('order', 'is_active')
        }),
        ('Content', {
            'fields': ('name', 'website_url')
        }),
        ('Logo', {
            'fields': ('logo', 'logo_preview')
        }),
    )
    list_display = ('order', 'preview', 'name', 'is_active', 'website_url')
    list_filter = ('is_active',)
    search_fields = ('name', 'website_url')
    ordering = ('order', 'name')
    readonly_fields = ('logo_preview',)

    def preview(self, obj):
        if obj.logo:
            return format_html(
                '<img src="{}" width="90" height="50" style="object-fit:contain; background:#fff; border:1px solid #ddd; padding:4px;" />',
                obj.logo.url
            )
        return "-"

    def logo_preview(self, obj):
        if obj and obj.logo:
            return format_html(
                '<img src="{}" width="220" style="object-fit:contain; background:#fff; border:1px solid #ddd; padding:8px;" />',
                obj.logo.url
            )
        return "No Image"
