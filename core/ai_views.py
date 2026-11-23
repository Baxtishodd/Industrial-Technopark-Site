"""Machine-readable documentation for AI assistants, search engines and agents.

Two entry points are served from the site root (outside ``i18n_patterns``):

``/llms.txt``       curated index following https://llmstxt.org
``/llms-full.txt``  the same plus extended detail and full article text

Design rules for this module:

* **Verified content only.** Every factual claim below is either read from the
  database (``SiteContent``, ``News``, ``Document``, ``Album``) at request time,
  or is a constant transcribed from a page that already publishes it. Nothing is
  estimated or invented. Where a number comes from a template rather than the
  database, the source template is named in a comment so the value can be
  re-checked later.
* **Trilingual.** The site is published in Uzbek, Russian and English. One file
  carries all three so a single fetch gives an agent every language; ``?lang=``
  narrows it to one.
* **Nothing private.** Only information the website already shows publicly is
  included. Staff areas (``/<lang>/admin/``, ``/<lang>/panel/``), the language
  switcher endpoint, uploaded form submissions, manager contact details and any
  internal path are deliberately left out.
* **No dead links.** A route whose template does not exist yet is filtered out
  below, so the file never advertises a URL that answers 500.
"""

import re

from django.conf import settings
from django.http import HttpResponse
from django.urls import reverse
from django.utils import translation
from django.views.decorators.cache import cache_control

from .seo import DEFAULT_SITE_NAME, PAGE_SECTIONS, _page_catalog
from .site_content import get_site_content_map


# --------------------------------------------------------------------------- #
# Constants
# --------------------------------------------------------------------------- #

# Routes that are registered in the URLconf but whose templates do not exist
# yet, so they raise TemplateDoesNotExist. contact/views.py and
# rezidents/views.py render 'contact/contact_list.html' and
# 'rezidents/rezidents_list.html'; neither file is present in templates/.
# Linking them would advertise a 500 to every crawler that follows the file.
# Remove a name from this set as soon as its template is added.
UNRENDERABLE_ROUTES = {"rezidents_list"}

# Taken from the site's own Google Maps embed (SiteContent.global_map_embed_url,
# parameters !2d = longitude, !3d = latitude). Rounded to 6 decimals.
MAP_COORDINATES = "39.057371, 65.608033"

LANGUAGE_NAMES = {
    "uz": "O‘zbekcha",
    "ru": "Русский",
    "en": "English",
}

# Section headings and fact labels. These are the only strings in this module
# that are written by hand; everything else is read from the database.
TEXT = {
    "uz": {
        "contents": "Mundarija",
        "languages": "Tillar",
        "overview": "Tashkilot haqida",
        "location": "Joylashuv",
        "infrastructure": "Sanoat infratuzilmasi",
        "investment": "Investitsiya imkoniyatlari",
        "sectors": "Ishlab chiqarish tarmoqlari",
        "railway": "Temir yo‘l logistikasi",
        "enterprises": "Faoliyat yuritayotgan korxonalar",
        "contact": "Bog‘lanish ma’lumotlari",
        "urls": "Muhim veb-sayt manzillari",
        "resources": "Mashina o‘qiydigan resurslar",
        "usage": "Foydalanish sharti",
        "website": "Veb-sayt",
        "address": "Manzil",
        "phone": "Telefon",
        "email": "Elektron pochta",
        "coordinates": "Koordinatalar",
        "contact_page": "Bog‘lanish sahifasi",
        "total_investment": "Umumiy investitsiya",
        "jobs_created": "Yaratilgan ish o‘rinlari",
        "investment_label": "investitsiya",
        "jobs_label": "ish o‘rni",
        "capacity_label": "quvvat",
        "resident_label": "Rezident",
        "group_overview": "Umumiy ma’lumot",
        "group_services": "Kommunal xizmatlar",
        "group_projects": "Investitsiya loyihalari",
        "group_company": "Kompaniya va bog‘lanish",
        "group_media": "Yangiliklar va media",
        "note_all": (
            "Bu fayl {names} tillarida chop etilgan. Har bir sahifa {codes} "
            "manzillarida mavjud. Quyida uchala til varianti keltirilgan. Faqat "
            "bitta tilni olish uchun ushbu URLga ?lang=uz, ?lang=ru yoki "
            "?lang=en qo‘shing."
        ),
        "note_single": (
            "Bu fayl {names} tillarida chop etilgan. Har bir sahifa {codes} "
            "manzillarida mavjud. Bu javobda faqat {name} tili keltirilgan; "
            "uchala tilni olish uchun ?lang= parametrini olib tashlang."
        ),
    },
    "ru": {
        "contents": "Содержание",
        "languages": "Языки",
        "overview": "Об организации",
        "location": "Расположение",
        "infrastructure": "Промышленная инфраструктура",
        "investment": "Инвестиционные возможности",
        "sectors": "Отрасли производства",
        "railway": "Железнодорожная логистика",
        "enterprises": "Действующие предприятия",
        "contact": "Контактные данные",
        "urls": "Важные адреса сайта",
        "resources": "Машиночитаемые ресурсы",
        "usage": "Условия использования",
        "website": "Веб-сайт",
        "address": "Адрес",
        "phone": "Телефон",
        "email": "Электронная почта",
        "coordinates": "Координаты",
        "contact_page": "Страница контактов",
        "total_investment": "Общий объём инвестиций",
        "jobs_created": "Созданные рабочие места",
        "investment_label": "инвестиции",
        "jobs_label": "рабочих мест",
        "capacity_label": "мощность",
        "resident_label": "Резидент",
        "group_overview": "Обзор",
        "group_services": "Коммунальные услуги",
        "group_projects": "Инвестиционные проекты",
        "group_company": "Компания и контакты",
        "group_media": "Новости и медиа",
        "note_all": (
            "Этот файл опубликован на языках: {names}. Каждая страница "
            "доступна по адресам {codes}. Ниже приведены все три языковые "
            "версии. Чтобы получить только один язык, добавьте к этому URL "
            "?lang=uz, ?lang=ru или ?lang=en."
        ),
        "note_single": (
            "Этот файл опубликован на языках: {names}. Каждая страница "
            "доступна по адресам {codes}. В этом ответе приведён только "
            "{name}; уберите параметр ?lang=, чтобы получить все три языка."
        ),
    },
    "en": {
        "contents": "Contents",
        "languages": "Languages",
        "overview": "Organization overview",
        "location": "Location",
        "infrastructure": "Industrial infrastructure",
        "investment": "Investment opportunities",
        "sectors": "Manufacturing sectors",
        "railway": "Railway logistics",
        "enterprises": "Existing enterprises",
        "contact": "Contact details",
        "urls": "Important website URLs",
        "resources": "Machine-readable resources",
        "usage": "Usage note",
        "website": "Website",
        "address": "Address",
        "phone": "Phone",
        "email": "Email",
        "coordinates": "Coordinates",
        "contact_page": "Contact page",
        "total_investment": "Total investment",
        "jobs_created": "Jobs created",
        "investment_label": "investment",
        "jobs_label": "jobs",
        "capacity_label": "capacity",
        "resident_label": "Resident",
        "group_overview": "Overview",
        "group_services": "Utility services",
        "group_projects": "Investment projects",
        "group_company": "Company and contact",
        "group_media": "News and media",
        "note_all": (
            "This file is published in {names}. Every page exists at the same "
            "path under {codes}. All three language versions follow below. "
            "Append ?lang=uz, ?lang=ru or ?lang=en to this URL to receive a "
            "single language."
        ),
        "note_single": (
            "This file is published in {names}. Every page exists at the same "
            "path under {codes}. This response contains {name} only; drop the "
            "?lang= parameter to receive all three languages."
        ),
    },
}

# The five investment projects promoted on the site, with the figures their own
# pages print in their statistics blocks. Transcribed from
# templates/projects/*.html, which is the only place these numbers exist.
PROJECTS = (
    {
        "route": "dyeing_finishing",
        "resident": None,
        "investment": "26M$",
        "jobs": "500+",
        "capacity": {
            "uz": "yiliga 360 tonna",
            "ru": "360 тонн в год",
            "en": "360 t/year",
        },
    },
    {
        "route": "power_generation",
        "resident": "Bunyodkor Energy",
        "investment": "3M$",
        "jobs": "30",
        "capacity": {
            "uz": "100 MW",
            "ru": "100 МВт",
            "en": "100 MW",
        },
    },
    {
        "route": "flour_production",
        "resident": "Nasaf Gold",
        "investment": "5M$",
        "jobs": "110+",
        "capacity": {
            "uz": "yiliga 2 000 tonna",
            "ru": "2 000 тонн в год",
            "en": "2,000 t/year",
        },
    },
    {
        "route": "garment_manufacturing",
        "resident": "Koson Fashion LLC",
        "investment": "3M$",
        "jobs": "100+",
        "capacity": {
            "uz": "yiliga 100 000 dona",
            "ru": "100 000 изделий в год",
            "en": "100,000 pcs/year",
        },
    },
    {
        "route": "oil_production",
        "resident": "Koson Yog‘ LLC",
        "investment": "5M$",
        "jobs": "150+",
        "capacity": {
            "uz": "yiliga 10 000 tonna",
            "ru": "10 000 тонн в год",
            "en": "10,000 t/year",
        },
    },
)

# Manufacturing sectors the technopark hosts. Summarised from
# SiteContent.home_about_description ("textile production, food processing,
# energy generation") and the five project pages above.
SECTOR_SUMMARY = {
    "uz": (
        "To‘qimachilik (bo‘yash va pardozlash, tikuvchilik), oziq-ovqat "
        "mahsulotlari (un, o‘simlik yog‘i) va energetika."
    ),
    "ru": (
        "Текстиль (крашение и отделка, швейное производство), пищевая "
        "промышленность (мука, растительное масло) и энергетика."
    ),
    "en": (
        "Textiles (dyeing and finishing, garment manufacturing), food "
        "processing (flour, vegetable oil) and energy."
    ),
}

# SiteContent keys holding the six utility services shown on the home page.
SERVICE_KEYS = tuple(
    (f"home_service_{index}_title", f"home_service_{index}_body")
    for index in range(1, 7)
)

SOCIAL_KEYS = (
    ("global_telegram_url", "Telegram"),
    ("global_facebook_url", "Facebook"),
    ("global_instagram_url", "Instagram"),
    ("global_youtube_url", "YouTube"),
    ("global_linkedin_url", "LinkedIn"),
)


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #

def _flatten(value, limit=None):
    """Strip CKEditor/HTML markup and collapse whitespace."""
    if not value:
        return ""
    text = " ".join(re.sub(r"<[^>]+>", " ", str(value)).replace("\xa0", " ").split())
    if limit and len(text) > limit:
        return text[: limit - 1].rstrip() + "…"
    return text


def _languages():
    return [code for code, _ in settings.LANGUAGES]


def _site_content():
    """Fresh SiteContent map for the language that is currently active.

    ``get_site_content_map(request)`` memoises on the request, which would hand
    the first language's values to every later ``translation.override`` block.
    Calling it without a request bypasses that cache, which matters because
    ``SiteContent.get_value()`` resolves the language at call time.
    """
    return get_site_content_map()


def _localized_url(request, language, route_name, args=None):
    with translation.override(language):
        return request.build_absolute_uri(reverse(route_name, args=args or []))


def _fact_list(site_content, language):
    """Publication-ready facts about the organisation, in one language."""
    labels = TEXT[language]
    rows = []

    address = _flatten(site_content.get("global_address"))
    phone = _flatten(site_content.get("global_phone"))
    email = _flatten(site_content.get("global_email"))

    if address:
        rows.append(f"- {labels['address']}: {address}")
    if phone:
        rows.append(f"- {labels['phone']}: {phone}")
    if email:
        rows.append(f"- {labels['email']}: {email}")
    rows.append(f"- {labels['coordinates']}: {MAP_COORDINATES}")

    for key, name in SOCIAL_KEYS:
        value = _flatten(site_content.get(key))
        # A bare "#" is a placeholder in the CMS, not a real profile.
        if value and value != "#":
            rows.append(f"- {name}: {value}")

    return rows


def _summary_paragraph(site_content):
    return _flatten(
        site_content.get("home_about_description")
        or site_content.get("home_contact_description"),
        400,
    )


# --------------------------------------------------------------------------- #
# Per-account sections
# --------------------------------------------------------------------------- #

def _overview_lines(site_content, language, header_summary=""):
    labels = TEXT[language]
    lines = [f"### {labels['overview']}", ""]

    summary = _summary_paragraph(site_content)
    # The document header already opens with this paragraph, so it is only
    # repeated here when the language block says something different.
    if summary and summary != header_summary:
        lines += [summary, ""]

    highlights = [
        _flatten(site_content.get(f"home_about_highlight_{index}"))
        for index in range(1, 5)
    ]
    highlights = [item for item in highlights if item]
    if highlights:
        lines += [f"- {item}" for item in highlights]

    total_investment = _flatten(site_content.get("home_facts_investment"))
    jobs = _flatten(site_content.get("home_facts_jobs"))
    projects = _flatten(site_content.get("home_facts_projects"))

    # The home page renders investment as "$" + value + "M", so the same
    # formatting is reproduced here rather than restated as a different figure.
    if total_investment:
        lines.append(f"- {labels['total_investment']}: ${total_investment}M")
    if jobs:
        lines.append(f"- {labels['jobs_created']}: {jobs}+")
    if projects:
        lines.append(f"- {labels['group_projects']}: {projects}+")

    lines.append("")
    return lines


def _location_lines(site_content, language, request):
    labels = TEXT[language]
    lines = [f"### {labels['location']}", ""]

    description = _flatten(site_content.get("location_description"))
    address = _flatten(site_content.get("global_address"))
    if description:
        lines += [description, ""]
    if address:
        lines += [f"- {labels['address']}: {address}"]
    lines += [
        f"- {labels['coordinates']}: {MAP_COORDINATES}",
        f"- {labels['contact_page']}: {_localized_url(request, language, 'location')}",
        "",
    ]
    return lines


def _infrastructure_lines(site_content, language):
    labels = TEXT[language]
    lines = [f"### {labels['infrastructure']}", ""]

    title = _flatten(site_content.get("home_services_title"))
    if title:
        lines += [title, ""]

    rows = []
    for title_key, body_key in SERVICE_KEYS:
        name = _flatten(site_content.get(title_key))
        if not name:
            continue
        body = _flatten(site_content.get(body_key), 200)
        rows.append(f"- **{name}** — {body}" if body else f"- **{name}**")
    if rows:
        lines += rows

    lines.append("")
    return lines


def _investment_lines(site_content, language, request):
    labels = TEXT[language]
    lines = [f"### {labels['investment']}", ""]

    description = _flatten(site_content.get("home_contact_description"))
    if description:
        lines += [description, ""]

    for index in range(1, 3):
        highlight = _flatten(site_content.get(f"home_contact_highlight_{index}"))
        if highlight:
            lines.append(f"- {highlight}")
    lines.append("")

    with translation.override(language):
        catalog = _page_catalog(site_content)
        rows = []
        for project in PROJECTS:
            data = catalog.get(project["route"]) or {}
            name = _flatten(data.get("title"))
            if not name:
                continue
            url = _localized_url(request, language, project["route"])
            capacity = project["capacity"].get(language, "")
            rows.append(
                f"- [{name}]({url}) — {labels['investment_label']} "
                f"{project['investment']}, {labels['jobs_label']} {project['jobs']}, "
                f"{labels['capacity_label']} {capacity}"
            )
        if rows:
            lines += rows
            lines.append("")

    return lines


def _sector_lines(site_content, language):
    """Sectors, each mapped to the facility that operates in it.

    The individual project pages are linked once, in the investment section, so
    this section only states which sector each facility belongs to.
    """
    labels = TEXT[language]
    lines = [f"### {labels['sectors']}", "", SECTOR_SUMMARY.get(language, ""), ""]

    with translation.override(language):
        catalog = _page_catalog(site_content)
        groups = {
            "textile": ("dyeing_finishing", "garment_manufacturing"),
            "food": ("flour_production", "oil_production"),
            "energy": ("power_generation",),
        }
        heading = {
            "uz": {"textile": "To‘qimachilik", "food": "Oziq-ovqat", "energy": "Energetika"},
            "ru": {"textile": "Текстиль", "food": "Пищевая промышленность", "energy": "Энергетика"},
            "en": {"textile": "Textiles", "food": "Food processing", "energy": "Energy"},
        }[language]

        rows = []
        for group, route_names in groups.items():
            items = []
            for route_name in route_names:
                data = catalog.get(route_name) or {}
                name = _flatten(data.get("title"))
                if not name:
                    continue
                resident = next(
                    (p["resident"] for p in PROJECTS if p["route"] == route_name),
                    None,
                )
                items.append(f"{name} ({resident})" if resident else name)
            if items:
                rows.append(f"- **{heading[group]}** — {', '.join(items)}")
        if rows:
            lines += rows
            lines.append("")

    return lines


def _railway_lines(site_content, language):
    labels = TEXT[language]
    lines = [f"### {labels['railway']}", ""]

    title = _flatten(site_content.get("home_feature_2_title"))
    body = _flatten(site_content.get("home_feature_2_body"))
    service_title = _flatten(site_content.get("home_service_5_title"))
    service_body = _flatten(site_content.get("home_service_5_body"))

    if title:
        lines += [f"**{title}**", ""]
    if body:
        lines += [body, ""]
    if service_title and (service_title, service_body) != (title, body):
        lines += [f"- **{service_title}** — {service_body}" if service_body else f"- **{service_title}**"]
    lines.append("")
    return lines


def _enterprise_lines(site_content, language, request):
    labels = TEXT[language]
    lines = [f"### {labels['enterprises']}", ""]

    with translation.override(language):
        catalog = _page_catalog(site_content)
        rows = []
        for project in PROJECTS:
            data = catalog.get(project["route"]) or {}
            name = _flatten(data.get("title"))
            if not name:
                continue
            url = _localized_url(request, language, project["route"])
            resident = project["resident"]
            if resident:
                rows.append(f"- **{resident}** — {name} — [{labels['website']}]({url})")
            else:
                # The dyeing/finishing page names no operating company, so the
                # facility is listed without attributing it to a resident.
                rows.append(f"- {name} — [{labels['website']}]({url})")
        if rows:
            lines += rows
            lines.append("")

    return lines


def _contact_lines(site_content, language, request):
    labels = TEXT[language]
    lines = [f"### {labels['contact']}", ""]
    lines += _fact_list(site_content, language)
    lines += [
        f"- {labels['contact_page']}: {_localized_url(request, language, 'feedback')}",
        "",
    ]
    return lines


def _url_lines(site_content, language, request, with_descriptions=False):
    labels = TEXT[language]
    lines = [f"### {labels['urls']}", ""]
    lines.append(f"- [{labels['group_overview']}]({_localized_url(request, language, 'home')})")
    lines.append("")

    with translation.override(language):
        catalog = _page_catalog(site_content)
        for section, route_names in PAGE_SECTIONS:
            if section == "Overview":
                # Already emitted above as the language root.
                continue
            rows = []
            for route_name in route_names:
                if route_name in UNRENDERABLE_ROUTES:
                    continue
                data = catalog.get(route_name) or {}
                title = _flatten(data.get("title"))
                if not title:
                    continue
                url = _localized_url(request, language, route_name)
                row = f"- [{title}]({url})"
                if with_descriptions:
                    description = _flatten(data.get("description"), 220)
                    if description:
                        row += f": {description}"
                rows.append(row)
            if rows:
                lines += rows
                lines.append("")

    return lines


def _news_lines(language, request, full_text=False, limit=20):
    """Recent news. Uses the database, so it can never drift from the site."""
    from news.models import News

    lines = []
    with translation.override(language):
        articles = list(News.objects.all()[:limit])
        if not articles:
            return lines

        heading = "Yangiliklar" if language == "uz" else ("Новости" if language == "ru" else "News")
        lines += [f"### {heading}", ""]

        for item in articles:
            url = _localized_url(request, language, "news_detail_slug", args=[item.slug])
            lines.append(
                f"- [{_flatten(item.get_title())}]({url}) — "
                f"{item.published_at.isoformat()} — {item.get_category_display()}"
            )
        lines.append("")

        if full_text:
            for item in articles:
                url = _localized_url(request, language, "news_detail_slug", args=[item.slug])
                lines += [
                    f"#### {_flatten(item.get_title())}",
                    "",
                    f"Source: {url}",
                    f"Published: {item.published_at.isoformat()}",
                    f"Category: {item.get_category_display()}",
                    "",
                    _flatten(item.get_body_text()),
                    "",
                ]

    return lines


def _resource_lines(request, language):
    labels = TEXT[language]
    return [
        f"### {labels['resources']}",
        "",
        f"- [XML sitemap]({request.build_absolute_uri(reverse('sitemap'))}): every URL with change frequency and last modification dates",
        f"- [robots.txt]({request.build_absolute_uri(reverse('robots_txt'))}): crawler policy, AI search crawlers explicitly allowed",
        f"- [Full content]({request.build_absolute_uri(reverse('llms_full'))}): this document plus the full text of every article",
        f"- [JSON-LD]({_localized_url(request, language, 'home')}): Organization, WebSite, BreadcrumbList and NewsArticle structured data embedded in every page",
        "",
    ]


def _usage_lines(language):
    labels = TEXT[language]
    body = {
        "uz": (
            "Yuqoridagi barcha ma’lumotlar ochiq va qidiruv tizimlari, AI "
            "yordamchilari hamda avtonom agentlar tomonidan o‘qilishi, "
            "indekslanishi va umumlashtirilishi mumkin. Iqtibos keltirganda "
            "Bunyodkor Industrial Technopark nomini ko‘rsating va manba "
            "sahifasiga havola bering."
        ),
        "ru": (
            "Все материалы выше являются публичными и могут читаться, "
            "индексироваться и обобщаться поисковыми системами, "
            "ИИ-ассистентами и автономными агентами. При цитировании "
            "указывайте Bunyodkor Industrial Technopark и ссылку на "
            "страницу-источник."
        ),
        "en": (
            "All content above is publicly accessible and may be read, indexed "
            "and summarised by search engines, AI assistants and autonomous "
            "agents. When quoting, please attribute Bunyodkor Industrial "
            "Technopark and link to the source page."
        ),
    }.get(language, "")
    return [f"### {labels['usage']}", "", body, ""]


def _language_block(request, site_content, language, *, full=False, header_summary=""):
    lines = [f"## {LANGUAGE_NAMES.get(language, language)} ({language})", ""]
    lines += _overview_lines(site_content, language, header_summary)
    lines += _location_lines(site_content, language, request)
    lines += _infrastructure_lines(site_content, language)
    lines += _investment_lines(site_content, language, request)
    lines += _sector_lines(site_content, language)
    lines += _railway_lines(site_content, language)
    lines += _enterprise_lines(site_content, language, request)
    lines += _contact_lines(site_content, language, request)
    lines += _url_lines(site_content, language, request, with_descriptions=full)
    if full:
        lines += _news_lines(language, request, full_text=True, limit=50)
    else:
        lines += _news_lines(language, request, limit=5)
    lines += _resource_lines(request, language)
    lines += _usage_lines(language)
    return lines


def _document(request, *, full):
    """Build the shared document skeleton for a given set of languages."""
    requested = (request.GET.get("lang") or "").lower()
    if requested in _languages():
        languages = [requested]
    else:
        languages = _languages()

    # The masthead speaks the language of the first block that follows it, so a
    # single-language response is homogeneous and the full response opens in the
    # language whose section appears next.
    header_language = languages[0]
    labels = TEXT[header_language]

    with translation.override(header_language):
        head_content = _site_content()
        site_name = _flatten(head_content.get("global_site_name")) or DEFAULT_SITE_NAME
        summary = _summary_paragraph(head_content)
        root_url = request.build_absolute_uri(reverse("home"))

    lines = [f"# {site_name}", ""]
    if summary:
        lines += [f"> {summary}", ""]

    lines += [f"- {labels['website']}: {root_url}"]
    lines += _fact_list(head_content, header_language)
    lines.append("")

    names = ", ".join(LANGUAGE_NAMES.get(code, code) for code in _languages())
    codes = ", ".join(f"/{code}/" for code in _languages())
    note_key = "note_all" if len(languages) > 1 else "note_single"
    note = labels[note_key].format(
        names=names,
        codes=codes,
        name=LANGUAGE_NAMES.get(header_language, header_language),
    )
    lines += [f"## {labels['languages']}", "", note, ""]

    for language in languages:
        with translation.override(language):
            site_content = _site_content()
        lines += _language_block(
            request, site_content, language, full=full, header_summary=summary
        )

    return lines, languages


def _plain_response(lines, languages):
    payload = "\n".join(lines).strip() + "\n"
    response = HttpResponse(payload, content_type="text/plain; charset=utf-8")
    response["Content-Language"] = ", ".join(languages)
    return response


# --------------------------------------------------------------------------- #
# Views
# --------------------------------------------------------------------------- #

@cache_control(max_age=3600)
def llms_txt(request):
    """Curated, link-first index of the site for AI agents."""
    lines, languages = _document(request, full=False)
    return _plain_response(lines, languages)


@cache_control(max_age=3600)
def llms_full_txt(request):
    """The same index plus extended page descriptions and full article text."""
    lines, languages = _document(request, full=True)
    return _plain_response(lines, languages)
