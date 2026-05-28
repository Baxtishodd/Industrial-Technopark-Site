import json
import re

from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse
from django.utils.html import strip_tags
from django.utils.text import Truncator
from django.utils.translation import get_language, gettext as _

from .site_content import get_site_content_map


DEFAULT_SITE_NAME = "Bunyodkor Industrial Technopark"
DEFAULT_KEYWORDS = (
    "Bunyodkor Industrial Technopark, industrial technopark Uzbekistan, "
    "industrial zone Koson, manufacturing infrastructure, investment projects, "
    "utility services, textile production"
)
LOCALE_MAP = {
    "uz": "uz_UZ",
    "ru": "ru_RU",
    "en": "en_US",
}
ROBOTS_INDEX_FOLLOW = "index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1"
ROBOTS_NOINDEX_FOLLOW = "noindex,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1"


def _clean_text(value):
    if not value:
        return ""
    return " ".join(strip_tags(str(value)).split())


def _truncate_description(value, max_length=160):
    cleaned = _clean_text(value)
    if not cleaned:
        return ""
    return Truncator(cleaned).chars(max_length)


def _absolute_url(request, value):
    if not value:
        return ""
    if value.startswith(("http://", "https://")):
        return value
    return request.build_absolute_uri(value)


def _strip_language_prefix(path):
    codes = "|".join(re.escape(code) for code, _ in settings.LANGUAGES)
    stripped = re.sub(rf"^/(?:{codes})(?=/|$)", "", path or "/", count=1)
    return stripped or "/"


def build_alternate_urls(request):
    relative_path = _strip_language_prefix(request.path)
    if not relative_path.startswith("/"):
        relative_path = f"/{relative_path}"

    urls = {}
    for code, _ in settings.LANGUAGES:
        localized_path = f"/{code}/" if relative_path == "/" else f"/{code}{relative_path}"
        urls[code] = request.build_absolute_uri(localized_path)
    return urls


def _organization_schema(site_name, site_url, logo_url, site_content):
    same_as = [
        site_content.get("global_telegram_url"),
        site_content.get("global_facebook_url"),
        site_content.get("global_instagram_url"),
        site_content.get("global_youtube_url"),
        site_content.get("global_linkedin_url"),
    ]
    same_as = [url for url in same_as if url and url != "#"]

    data = {
        "@context": "https://schema.org",
        "@type": "Organization",
        "name": site_name,
        "url": site_url,
        "logo": logo_url,
    }

    if same_as:
        data["sameAs"] = same_as

    phone = site_content.get("global_phone")
    email = site_content.get("global_email")
    address = site_content.get("global_address")

    if phone or email:
        contact_point = {
            "@type": "ContactPoint",
            "contactType": "customer support",
            "areaServed": "UZ",
        }
        if phone:
            contact_point["telephone"] = phone
        if email:
            contact_point["email"] = email
        data["contactPoint"] = [contact_point]

    if address:
        data["address"] = {
            "@type": "PostalAddress",
            "streetAddress": address,
            "addressCountry": "UZ",
        }

    return data


def build_article_schema(request, *, headline, description, image, published_at, modified_at=None):
    site_content = get_site_content_map(request)
    site_name = site_content.get("global_site_name") or DEFAULT_SITE_NAME
    site_url = request.build_absolute_uri("/")
    logo_url = _absolute_url(request, static("img/logo.jpg"))

    data = {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": _clean_text(headline),
        "description": _truncate_description(description),
        "mainEntityOfPage": request.build_absolute_uri(request.path),
        "publisher": {
            "@type": "Organization",
            "name": site_name,
            "logo": {
                "@type": "ImageObject",
                "url": logo_url,
            },
        },
        "author": {
            "@type": "Organization",
            "name": site_name,
        },
    }

    if image:
        data["image"] = [_absolute_url(request, image)]
    if published_at:
        data["datePublished"] = published_at.isoformat()
    if modified_at:
        data["dateModified"] = modified_at.isoformat()

    return data


def build_seo(
    request,
    *,
    title=None,
    description=None,
    image=None,
    keywords=None,
    canonical_url=None,
    robots=ROBOTS_INDEX_FOLLOW,
    og_type="website",
    structured_data=None,
    published_time=None,
    modified_time=None,
):
    site_content = get_site_content_map(request)
    site_name = site_content.get("global_site_name") or DEFAULT_SITE_NAME
    default_description = (
        site_content.get("home_about_description")
        or site_content.get("home_contact_description")
        or site_content.get("location_description")
        or site_name
    )

    page_title = _clean_text(title) or site_name
    full_title = page_title if page_title == site_name else f"{page_title} | {site_name}"
    meta_description = _truncate_description(description or default_description)
    image_url = _absolute_url(request, image or static("img/logo.jpg"))
    alternate_urls = build_alternate_urls(request)
    current_language = (get_language() or settings.LANGUAGE_CODE).split("-")[0]

    schemas = [
        _organization_schema(
            site_name=site_name,
            site_url=request.build_absolute_uri("/"),
            logo_url=_absolute_url(request, static("img/logo.jpg")),
            site_content=site_content,
        )
    ]
    if structured_data:
        schemas.extend(structured_data)

    return {
        "title": full_title,
        "description": meta_description,
        "keywords": keywords or DEFAULT_KEYWORDS,
        "canonical_url": canonical_url or request.build_absolute_uri(request.path),
        "robots": robots,
        "image": image_url,
        "og_type": og_type,
        "locale": LOCALE_MAP.get(current_language, "en_US"),
        "alternate_urls": alternate_urls,
        "x_default_url": alternate_urls.get(settings.LANGUAGE_CODE.split("-")[0], request.build_absolute_uri(request.path)),
        "site_name": site_name,
        "published_time": published_time.isoformat() if published_time else "",
        "modified_time": modified_time.isoformat() if modified_time else "",
        "structured_data": [json.dumps(item, ensure_ascii=False) for item in schemas if item],
    }


def build_default_seo(request):
    route_name = getattr(getattr(request, "resolver_match", None), "url_name", "")
    site_content = get_site_content_map(request)

    page_map = {
        "home": {
            "title": site_content.get("home_hero_title") or site_content.get("global_site_name"),
            "description": site_content.get("home_about_description") or site_content.get("home_contact_description"),
            "image": static("img/technopark.png"),
        },
        "electric_power": {
            "title": _("Electric Power Supply"),
            "description": _(
                "Reliable electric power supply for industrial production and infrastructure at Bunyodkor Industrial Technopark."
            ),
            "image": static("img/electric_zone.png"),
        },
        "security": {
            "title": _("24/7 Security"),
            "description": _(
                "Continuous industrial site security and a protected environment for companies operating in Bunyodkor Industrial Technopark."
            ),
            "image": static("img/sec1.png"),
        },
        "hot_water": {
            "title": _("Hot Water Supply"),
            "description": site_content.get("home_service_3_body") or _(
                "Stable hot water infrastructure that supports daily industrial processes and manufacturing operations."
            ),
            "image": static("img/hot-water.png"),
        },
        "steam_supply": {
            "title": _("Steam Supply"),
            "description": site_content.get("home_service_2_body") or _(
                "Industrial steam supply for production processes and manufacturing facilities in the technopark."
            ),
            "image": static("img/steam-supply.png"),
        },
        "gas_supply": {
            "title": _("Natural Gas Supply"),
            "description": site_content.get("home_service_4_body") or _(
                "Continuous natural gas supply for industrial and manufacturing operations at Bunyodkor Industrial Technopark."
            ),
            "image": static("img/gas_suply.png"),
        },
        "dyeing_finishing": {
            "title": _("Dyeing & Finishing"),
            "description": _(
                "Advanced textile dyeing and finishing project with modern technology and export-oriented production capacity."
            ),
            "image": static("img/projects/dyeing1.png"),
        },
        "flour_production": {
            "title": _("Flour Production"),
            "description": _(
                "Industrial flour production project focused on efficient processing, food quality, and reliable supply."
            ),
            "image": static("img/projects/flourp.png"),
        },
        "power_generation": {
            "title": _("Power Generation"),
            "description": _(
                "Power generation project supporting industrial energy demand and infrastructure growth in the technopark."
            ),
            "image": static("img/technopark.png"),
        },
        "garment_manufacturing": {
            "title": _("Garment Manufacturing"),
            "description": _(
                "Garment manufacturing project with modern production lines, quality control, and export-focused operations."
            ),
            "image": static("img/projects/kosonf1.png"),
        },
        "oil_production": {
            "title": _("Oil Production"),
            "description": _(
                "Industrial oil production project designed for large-scale processing, quality assurance, and sustainable growth."
            ),
            "image": static("img/projects/oilp.png"),
        },
        "location": {
            "title": site_content.get("location_header_title") or _("Our Location"),
            "description": site_content.get("location_description"),
            "image": static("img/logo.jpg"),
        },
        "feedback": {
            "title": _("Contact Us"),
            "description": site_content.get("home_contact_description") or _(
                "Contact Bunyodkor Industrial Technopark for investment, infrastructure, and industrial cooperation opportunities."
            ),
            "image": static("img/logo.jpg"),
        },
        "management": {
            "title": _("Management"),
            "description": _(
                "Meet the management team and key contacts of Bunyodkor Industrial Technopark."
            ),
            "image": static("img/logo.jpg"),
        },
        "leadership": {
            "title": _("Leadership"),
            "description": _(
                "Explore the leadership team of Bunyodkor Industrial Technopark and their contact details."
            ),
            "image": static("img/logo.jpg"),
        },
        "news_list": {
            "title": _("News"),
            "description": _(
                "Latest news, events, press releases, and reports from Bunyodkor Industrial Technopark."
            ),
            "image": static("img/logo.jpg"),
        },
        "gallery_list": {
            "title": _("Gallery"),
            "description": _(
                "Photo gallery featuring projects, events, and industrial activity at Bunyodkor Industrial Technopark."
            ),
            "image": static("img/logo.jpg"),
        },
        "document_list": {
            "title": _("Documents"),
            "description": _(
                "Official documents, reports, regulations, and downloadable files from Bunyodkor Industrial Technopark."
            ),
            "image": static("img/logo.jpg"),
        },
        "rezidents_list": {
            "title": _("Residents"),
            "description": _(
                "Information for current and future resident companies of Bunyodkor Industrial Technopark."
            ),
            "image": static("img/logo.jpg"),
        },
    }

    page_data = page_map.get(route_name, {})
    seo_kwargs = {
        "title": page_data.get("title"),
        "description": page_data.get("description"),
        "image": page_data.get("image"),
    }

    if route_name == "news_list" and request.GET.get("category"):
        seo_kwargs["robots"] = ROBOTS_NOINDEX_FOLLOW
        seo_kwargs["canonical_url"] = request.build_absolute_uri(reverse("news_list"))
    elif route_name == "document_list" and request.GET.get("category"):
        seo_kwargs["robots"] = ROBOTS_NOINDEX_FOLLOW
        seo_kwargs["canonical_url"] = request.build_absolute_uri(reverse("document_list"))

    return build_seo(request, **seo_kwargs)
