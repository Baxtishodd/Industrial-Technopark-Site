
from django.conf.urls.i18n import i18n_patterns, set_language
from django.contrib import admin
from django.contrib.sitemaps.views import sitemap
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from core.seo_views import robots_txt
from core.ai_views import llms_txt, llms_full_txt
from core.sitemaps import sitemaps


urlpatterns = [
    # 🔥 BU TASHQARIDA BO‘LADI
    path('set-language/', set_language, name='set_language'),
    path('robots.txt', robots_txt, name='robots_txt'),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),

    # AI / agent discovery endpoints (documented at the site root, not /xx/)
    path('llms.txt', llms_txt, name='llms_txt'),
    path('llms-full.txt', llms_full_txt, name='llms_full'),

    path('ckeditor5/', include('django_ckeditor_5.urls')),
]

urlpatterns += i18n_patterns(

    path('admin/', admin.site.urls),
    path('panel/', include('core.panel_urls')),
    path('', include('core.urls')),
    path('news/', include('news.urls')),
    # path('rezidents/', include('rezidents.urls')),
    # path('contact/', include('contact.urls')),
)

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
