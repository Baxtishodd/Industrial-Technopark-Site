from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from news.models import Album, News
from core.models import InvestmentOpportunity, ServicePage, ProjectPage


# ── lastmod for static pages ──────────────────────────────────────────────────
#
# /sitemap.xml is regenerated on every request, so there is no per-page
# modification timestamp we can read. Two honest options exist and both are
# supported here:
#
#   1. Set SITE_CONTENT_LAST_MODIFIED to the date of your last deploy / content
#      edit. This is exact and is what a deploy hook should do, e.g.
#          SITE_CONTENT_LAST_MODIFIED = date(2026, 11, 3)
#   2. Leave it as None and the newest News/Album publication date is used as a
#      "content changed" proxy. Real data, just coarser.
#
# If neither yields a date, no <lastmod> is emitted at all. A missing lastmod is
# harmless; a wrong one teaches crawlers to distrust the whole file.
SITE_CONTENT_LAST_MODIFIED = None


def content_last_modified():
    """Best available 'the site content changed' date, or None."""
    if SITE_CONTENT_LAST_MODIFIED is not None:
        return SITE_CONTENT_LAST_MODIFIED

    candidates = []
    newest_news = News.objects.order_by("-published_at").values_list(
        "published_at", flat=True
    )[:1]
    candidates.extend([d for d in newest_news if d])
    newest_album = Album.objects.order_by("-published_at").values_list(
        "published_at", flat=True
    )[:1]
    candidates.extend([d for d in newest_album if d])

    if not candidates:
        return None
    newest = max(candidates)
    return newest.date() if hasattr(newest, "date") else newest


# ── sitemap base ──────────────────────────────────────────────────────────────
class I18nSitemap(Sitemap):
    """
    One <url> entry per language, each carrying the other languages as
    <xhtml:link rel="alternate" hreflang="..."> alternates.

    Django expands items() into (item, lang_code) tuples itself and activates
    the language before calling location()/lastmod(), so the subclasses below
    only ever deal with a plain item.

    x_default is deliberately OFF. Django's x_default option builds the
    default-language URL by stripping the language prefix
    ("/ru/news/" -> "/news/"). Verified behaviour on this project: an
    unprefixed path answers 302 and redirects to the prefixed one, so it is
    reachable but it is not the canonical URL. The HTML <head> already emits
    x-default pointing straight at the /ru/ URL, and the sitemap should agree
    with it rather than add a redirect hop for crawlers.
    """

    i18n = True
    alternates = True
    x_default = False
    changefreq = "weekly"
    priority = 0.7


class StaticViewSitemap(I18nSitemap):
    route_names = (
        "home",
        "location",
        "feedback",
        "management",
        "leadership",
        "news_list",
        "gallery_list",
        "document_list",
        "investment_list",
    )

    def items(self):
        return self.route_names

    def location(self, route_name):
        return reverse(route_name)

    def lastmod(self, route_name):
        return content_last_modified()


class ModelSitemap(I18nSitemap):
    changefreq = "weekly"
    priority = 0.6

    def items(self):
        return list(self.get_queryset())

    def get_location(self, obj):
        raise NotImplementedError

    def get_lastmod(self, obj):
        raise NotImplementedError


class NewsSitemap(ModelSitemap):
    changefreq = "daily"
    priority = 0.8

    def get_queryset(self):
        return News.objects.all()

    def get_location(self, obj):
        return obj.get_absolute_url()

    def location(self, obj):
        return self.get_location(obj)

    def lastmod(self, obj):
        return self.get_lastmod(obj)

    def get_lastmod(self, obj):
        return obj.published_at


class ContentPageSitemap(I18nSitemap):
    def items(self):
        return list(ServicePage.objects.filter(is_active=True)) + list(ProjectPage.objects.filter(is_active=True))

    def location(self, obj):
        route = 'service_detail' if isinstance(obj, ServicePage) else 'project_detail'
        return reverse(route, kwargs={'slug': obj.slug})


class InvestmentSitemap(I18nSitemap):
    def items(self):
        return InvestmentOpportunity.objects.filter(is_active=True)

    def location(self, obj):
        return obj.get_absolute_url()

    def lastmod(self, obj):
        return obj.updated_at


class GallerySitemap(ModelSitemap):
    changefreq = "weekly"
    priority = 0.6

    def get_queryset(self):
        return Album.objects.all()

    def get_location(self, obj):
        return reverse("gallery_detail", args=[obj.pk])

    def location(self, obj):
        return self.get_location(obj)

    def lastmod(self, obj):
        return self.get_lastmod(obj)

    def get_lastmod(self, obj):
        return obj.published_at


# The project mounts django.contrib.sitemaps.views.sitemap (not .index) at
# /sitemap.xml, so all sections are merged into ONE <urlset> file and these keys
# are internal labels only. `?p=` on that view is pagination (a page number),
# not a section selector. Keys are kept stable anyway so a future switch to the
# index view does not change public URLs.
sitemaps = {
    "pages": StaticViewSitemap,
    "news": NewsSitemap,
    "content_pages": ContentPageSitemap,
    "gallery": GallerySitemap,
    "investment": InvestmentSitemap,
}
