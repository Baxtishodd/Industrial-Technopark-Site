from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from django.utils import translation

from news.models import Album, News


class LocalizedRouteSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.7

    route_names = ()

    def items(self):
        return [
            (language_code, route_name)
            for language_code, _ in settings.LANGUAGES
            for route_name in self.route_names
        ]

    def location(self, item):
        language_code, route_name = item
        with translation.override(language_code):
            return reverse(route_name)


class StaticViewSitemap(LocalizedRouteSitemap):
    route_names = (
        "home",
        "electric_power",
        "security",
        "hot_water",
        "steam_supply",
        "gas_supply",
        "dyeing_finishing",
        "flour_production",
        "power_generation",
        "garment_manufacturing",
        "oil_production",
        "location",
        "feedback",
        "management",
        "leadership",
        "news_list",
        "gallery_list",
        "document_list",
    )


class LocalizedModelSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.6

    def items(self):
        return [
            (language_code, item)
            for language_code, _ in settings.LANGUAGES
            for item in self.queryset()
        ]

    def location(self, item):
        language_code, obj = item
        with translation.override(language_code):
            return self.get_location(obj)

    def lastmod(self, item):
        _, obj = item
        return self.get_lastmod(obj)


class NewsSitemap(LocalizedModelSitemap):
    changefreq = "daily"
    priority = 0.8

    def queryset(self):
        return News.objects.all()

    def get_location(self, obj):
        return reverse("news_detail", args=[obj.pk])

    def get_lastmod(self, obj):
        return obj.published_at


class GallerySitemap(LocalizedModelSitemap):
    priority = 0.6

    def queryset(self):
        return Album.objects.all()

    def get_location(self, obj):
        return reverse("gallery_detail", args=[obj.pk])

    def get_lastmod(self, obj):
        return obj.published_at


sitemaps = {
    "pages": StaticViewSitemap,
    "news": NewsSitemap,
    "gallery": GallerySitemap,
}
