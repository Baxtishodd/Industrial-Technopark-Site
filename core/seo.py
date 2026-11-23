import json
import re

from django.conf import settings
from django.templatetags.static import static
from django.urls import reverse
from django.utils.html import strip_tags
from django.utils.text import Truncator
from django.utils.translation import get_language, gettext as _

from .site_content import get_site_content_map, get_site_settings
from .models import PageSEO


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


def _site_id(site_url, fragment):
    """Stable JSON-LD node identifier so schemas can reference each other."""
    return f"{site_url.rstrip('/')}/#{fragment}"


def _languages():
    return [code for code, _ in settings.LANGUAGES]


# Google Maps embed URLs carry the map centre inside the `pb` parameter as
#   ...!2d<longitude>!3d<latitude>...
# The coordinates are read from the CMS-managed map setting instead of being
# hard-coded a second time, so the structured data cannot drift from what the
# Location page actually displays. If that setting is ever replaced with a URL
# without coordinates, `geo` is omitted rather than guessed.
_MAP_LATITUDE_RE = re.compile(r"!3d(-?\d+(?:\.\d+)?)")
_MAP_LONGITUDE_RE = re.compile(r"!2d(-?\d+(?:\.\d+)?)")


def _geo_coordinates(site_content):
    map_url = site_content.get("global_map_embed_url") or ""
    if not map_url:
        return None
    latitude = _MAP_LATITUDE_RE.search(map_url)
    longitude = _MAP_LONGITUDE_RE.search(map_url)
    if not (latitude and longitude):
        return None
    return {
        "@type": "GeoCoordinates",
        "latitude": float(latitude.group(1)),
        "longitude": float(longitude.group(1)),
    }


def _place_schema(site_name, site_url, site_content):
    """The physical technopark site, so AI agents can resolve it as an entity.

    Only values that are verifiable from the CMS are emitted: name, postal
    address, telephone and the coordinates embedded in the configured map.
    No opening hours, ratings, price range or other unverified claims are
    added, and no invented schema.org type is used - `Place` is the most
    specific valid type available here.
    """
    data = {
        "@type": "Place",
        "@id": _site_id(site_url, "place"),
        "name": site_name,
        "url": site_url,
        "containedInPlace": {
            "@type": "Country",
            "name": "Uzbekistan",
        },
    }

    geo = _geo_coordinates(site_content)
    if geo:
        data["geo"] = geo
        # Derived from the verified coordinates, so it can never point
        # somewhere the site does not claim to be.
        data["hasMap"] = (
            f"https://www.google.com/maps?q={geo['latitude']},{geo['longitude']}"
        )

    address = site_content.get("global_address")
    if address:
        data["address"] = {
            "@type": "PostalAddress",
            "streetAddress": _clean_text(address),
            "addressCountry": "UZ",
        }

    phone = site_content.get("global_phone")
    if phone:
        data["telephone"] = phone

    return data


def _organization_schema(site_name, site_url, logo_url, site_content, place_id=None):
    same_as = [
        site_content.get("global_telegram_url"),
        site_content.get("global_facebook_url"),
        site_content.get("global_instagram_url"),
        site_content.get("global_youtube_url"),
        site_content.get("global_linkedin_url"),
    ]
    same_as = [url for url in same_as if url and url != "#"]

    data = {
        "@type": "Organization",
        "@id": _site_id(site_url, "organization"),
        "name": site_name,
        "url": site_url,
        "logo": {
            "@type": "ImageObject",
            "url": logo_url,
        },
        "knowsLanguage": _languages(),
        "areaServed": {
            "@type": "Country",
            "name": "Uzbekistan",
        },
    }

    description = _truncate_description(
        site_content.get("home_about_description")
        or site_content.get("home_contact_description"),
        400,
    )
    if description:
        data["description"] = description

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
            "availableLanguage": _languages(),
        }
        if phone:
            contact_point["telephone"] = phone
        if email:
            contact_point["email"] = email
        data["contactPoint"] = [contact_point]

    if address:
        data["address"] = {
            "@type": "PostalAddress",
            "streetAddress": _clean_text(address),
            "addressCountry": "UZ",
        }

    if place_id:
        data["location"] = {"@id": place_id}

    return data


def _website_schema(site_name, site_url, site_content, organization_id):
    data = {
        "@type": "WebSite",
        "@id": _site_id(site_url, "website"),
        "url": site_url,
        "name": site_name,
        "inLanguage": _languages(),
        "publisher": {"@id": organization_id},
    }

    description = _truncate_description(
        site_content.get("home_about_description")
        or site_content.get("home_contact_description"),
        400,
    )
    if description:
        data["description"] = description

    return data


def _breadcrumb_schema(request, breadcrumb, website_id):
    """breadcrumb: list of (name, url_or_None). Last item URL is optional."""
    if not breadcrumb:
        return None

    elements = []
    for position, (name, url) in enumerate(breadcrumb, start=1):
        element = {
            "@type": "ListItem",
            "position": position,
            "name": _clean_text(name),
        }
        if url:
            element["item"] = _absolute_url(request, url)
        elements.append(element)

    return {
        "@type": "BreadcrumbList",
        "@id": f"{_absolute_url(request, request.path)}#breadcrumb",
        "itemListElement": elements,
        "isPartOf": {"@id": website_id},
    }


def _webpage_schema(
    request,
    *,
    title,
    description,
    image_url,
    page_type="WebPage",
    website_id,
    organization_id,
    about_id=None,
    breadcrumb_id=None,
    published_time=None,
    modified_time=None,
    language=None,
):
    page_url = _absolute_url(request, request.path)
    data = {
        "@type": page_type,
        "@id": f"{page_url}#webpage",
        "url": page_url,
        "name": _clean_text(title),
        "isPartOf": {"@id": website_id},
        "about": {"@id": about_id or organization_id},
        "inLanguage": language or (get_language() or settings.LANGUAGE_CODE).split("-")[0],
        "primaryImageOfPage": {
            "@type": "ImageObject",
            "url": image_url,
        },
        "speakable": {
            "@type": "SpeakableSpecification",
            "cssSelector": ["h1"],
        },
    }

    description = _truncate_description(description, 300)
    if description:
        data["description"] = description

    if breadcrumb_id:
        data["breadcrumb"] = {"@id": breadcrumb_id}

    if published_time:
        data["datePublished"] = published_time.isoformat()
    if modified_time:
        data["dateModified"] = modified_time.isoformat()

    return data


def _item_list_schema(request, items, name, website_id):
    """items: list of (title, url). Helps AI agents enumerate a collection."""
    elements = []
    for position, (title, url) in enumerate(items, start=1):
        elements.append(
            {
                "@type": "ListItem",
                "position": position,
                "name": _clean_text(title),
                "url": _absolute_url(request, url),
            }
        )

    if not elements:
        return None

    return {
        "@type": "ItemList",
        "@id": f"{_absolute_url(request, request.path)}#itemlist",
        "name": _clean_text(name),
        "numberOfItems": len(elements),
        "itemListElement": elements,
        "isPartOf": {"@id": website_id},
    }


def build_article_schema(request, *, headline, description, image, published_at, modified_at=None):
    site_url = request.build_absolute_uri("/")

    page_url = _absolute_url(request, request.path)
    organization_id = _site_id(site_url, "organization")

    data = {
        "@type": "NewsArticle",
        "@id": f"{page_url}#article",
        "headline": _truncate_description(headline, 110),
        "description": _truncate_description(description, 300),
        "mainEntityOfPage": {"@id": f"{page_url}#webpage"},
        "isPartOf": {"@id": _site_id(site_url, "website")},
        "publisher": {"@id": organization_id},
        "author": {"@id": organization_id},
        "inLanguage": (get_language() or settings.LANGUAGE_CODE).split("-")[0],
    }

    if image:
        data["image"] = {
            "@type": "ImageObject",
            "url": _absolute_url(request, image),
        }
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
    page_type="WebPage",
    breadcrumb=None,
    item_list=None,
    about="organization",
):
    site_content = get_site_content_map(request)
    site_settings = get_site_settings(request)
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
    default_image = (
        site_settings.default_social_image.url
        if site_settings and site_settings.default_social_image
        else static("img/logo.jpg")
    )
    logo_image = (
        site_settings.logo.url
        if site_settings and site_settings.logo
        else static("img/logo.jpg")
    )
    image_url = _absolute_url(request, image or default_image)
    alternate_urls = build_alternate_urls(request)
    current_language = (get_language() or settings.LANGUAGE_CODE).split("-")[0]
    site_url = request.build_absolute_uri("/")
    organization_id = _site_id(site_url, "organization")
    website_id = _site_id(site_url, "website")
    place_id = _site_id(site_url, "place")

    place = _place_schema(site_name, site_url, site_content)
    organization = _organization_schema(
        site_name=site_name,
        site_url=site_url,
        logo_url=_absolute_url(request, logo_image),
        site_content=site_content,
        place_id=place_id,
    )
    website = _website_schema(site_name, site_url, site_content, organization_id)

    breadcrumb_node = _breadcrumb_schema(request, breadcrumb, website_id)
    webpage = _webpage_schema(
        request,
        title=full_title,
        description=description or default_description,
        image_url=image_url,
        page_type=page_type,
        website_id=website_id,
        organization_id=organization_id,
        about_id=place_id if about == "place" else None,
        breadcrumb_id=breadcrumb_node["@id"] if breadcrumb_node else None,
        published_time=published_time,
        modified_time=modified_time,
        language=current_language,
    )

    graph = [organization, website, place, webpage]
    if breadcrumb_node:
        graph.append(breadcrumb_node)

    if item_list:
        item_list_node = _item_list_schema(
            request,
            item_list.get("items") or [],
            item_list.get("name") or page_title,
            website_id,
        )
        if item_list_node:
            graph.append(item_list_node)
            webpage["mainEntity"] = {"@id": item_list_node["@id"]}

    if structured_data:
        graph.extend(structured_data)

    # A single JSON-LD graph is easier for AI agents to resolve than several
    # disconnected <script> blocks, and lets nodes reference each other by @id.
    for node in graph:
        node.pop("@context", None)

    payload = {"@context": "https://schema.org", "@graph": graph}

    return {
        "title": full_title,
        "description": meta_description,
        "keywords": keywords or DEFAULT_KEYWORDS,
        "canonical_url": canonical_url or request.build_absolute_uri(request.path),
        "robots": robots,
        "image": image_url,
        "og_type": og_type,
        "locale": LOCALE_MAP.get(current_language, "en_US"),
        # Open Graph needs the other available locales spelled out, otherwise
        # scrapers cannot tell that /uz/ and /en/ are the same page in another
        # language. Order follows settings.LANGUAGES for stable output.
        "alternate_locales": [
            LOCALE_MAP[code]
            for code in _languages()
            if code != current_language and code in LOCALE_MAP
        ],
        "alternate_urls": alternate_urls,
        "x_default_url": alternate_urls.get(settings.LANGUAGE_CODE.split("-")[0], request.build_absolute_uri(request.path)),
        "site_name": site_name,
        "published_time": published_time.isoformat() if published_time else "",
        "modified_time": modified_time.isoformat() if modified_time else "",
        "structured_data": [json.dumps(payload, ensure_ascii=False)],
    }


PAGE_TYPES = {
    "news_list": "CollectionPage",
    "gallery_list": "CollectionPage",
    "document_list": "CollectionPage",
    "rezidents_list": "CollectionPage",
    "feedback": "ContactPage",
    "location": "ContactPage",
    "management": "AboutPage",
    "leadership": "AboutPage",
}

COLLECTION_ROUTES = {"news_list", "gallery_list", "document_list"}

# Pages whose subject is the physical site rather than the organisation.
PLACE_ABOUT_ROUTES = {"location"}

# Used by the llms.txt / llms-full.txt views to group links for AI agents.
PAGE_SECTIONS = (
    ("Overview", ("home",)),
    (
        "Utility services",
        ("electric_power", "hot_water", "steam_supply", "gas_supply", "security"),
    ),
    (
        "Investment projects",
        (
            "dyeing_finishing",
            "flour_production",
            "power_generation",
            "garment_manufacturing",
            "oil_production",
        ),
    ),
    (
        "Company and contact",
        ("management", "leadership", "location", "feedback", "rezidents_list"),
    ),
    ("News and media", ("news_list", "gallery_list", "document_list")),
)


def _default_breadcrumb(route_name, page_title):
    if route_name in ("", "home") or not page_title:
        return None
    return [(_("Home"), reverse("home")), (page_title, None)]


def _collection_items(route_name):
    """Shallow list of collection entries so AI agents can enumerate a section."""
    if route_name == "news_list":
        from news.models import News

        return [(item.get_title(), item.get_absolute_url()) for item in News.objects.all()[:50]]

    if route_name == "gallery_list":
        from news.models import Album

        return [(item.get_title(), reverse("gallery_detail", args=[item.pk])) for item in Album.objects.all()[:50]]

    if route_name == "document_list":
        from news.models import Document

        return [(item.get_title(), reverse("document_list")) for item in Document.objects.all()[:50]]

    return []


def _page_catalog(site_content):
    """Single source of truth for page titles and descriptions.

    Reused by build_default_seo() and by the llms.txt views, so the
    machine-readable files can never drift from the on-page metadata.
    """
    return {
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


def build_default_seo(request):
    route_name = getattr(getattr(request, "resolver_match", None), "url_name", "")
    site_content = get_site_content_map(request)
    page_map = _page_catalog(site_content)

    page_data = page_map.get(route_name, {})
    page_seo = PageSEO.objects.filter(route_name=route_name).first() if route_name else None
    seo_kwargs = {
        "title": page_seo.get_title() if page_seo and page_seo.get_title() else page_data.get("title"),
        "description": page_seo.get_description() if page_seo and page_seo.get_description() else page_data.get("description"),
        "image": page_seo.image.url if page_seo and page_seo.image else page_data.get("image"),
        "page_type": PAGE_TYPES.get(route_name, "WebPage"),
        "breadcrumb": _default_breadcrumb(route_name, page_data.get("title")),
    }
    if page_seo and not page_seo.is_indexed:
        seo_kwargs["robots"] = ROBOTS_NOINDEX_FOLLOW

    # The Location page describes the physical site itself, so its WebPage is
    # about the Place node instead of the Organization.
    if route_name in PLACE_ABOUT_ROUTES:
        seo_kwargs["about"] = "place"

    if route_name in COLLECTION_ROUTES:
        items = _collection_items(route_name)
        if items:
            seo_kwargs["item_list"] = {
                "name": page_data.get("title"),
                "items": items,
            }

    if route_name == "news_list" and request.GET.get("category"):
        seo_kwargs["robots"] = ROBOTS_NOINDEX_FOLLOW
        seo_kwargs["canonical_url"] = request.build_absolute_uri(reverse("news_list"))
    elif route_name == "document_list" and request.GET.get("category"):
        seo_kwargs["robots"] = ROBOTS_NOINDEX_FOLLOW
        seo_kwargs["canonical_url"] = request.build_absolute_uri(reverse("document_list"))

    return build_seo(request, **seo_kwargs)
