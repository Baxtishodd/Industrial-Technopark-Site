import re
import unicodedata
from html import unescape

from django.conf import settings
from django.db.models import Prefetch
from django.urls import reverse
from django.utils.html import strip_tags
from django.utils.translation import gettext_lazy as _, override

from news.models import Album, Document, News

from .models import (
    InvestmentOpportunity, MenuItem, ProjectPage, ProjectPageItem, ProjectPageSection,
    ServicePage, ServicePageItem, ServicePageSection,
)
from .seo import _page_catalog
from .site_content import get_site_content_map


LANGUAGES = ('uz', 'ru', 'en')
APOSTROPHES = str.maketrans({character: "'" for character in '‘’ʻʼ`´'})
HTML_TAG = re.compile(r'<[^>]*>')
INVESTMENT_LABELS = {
    'uz': 'Investitsiya imkoniyatlari',
    'ru': 'Инвестиционные возможности',
    'en': 'Investment Opportunities',
}
PAGE_LABELS = {'uz': 'Sahifa', 'ru': 'Страница', 'en': 'Page'}
RESULT_LABELS = {
    'news': _('News'), 'service': _('Service'), 'project': _('Project'),
    'gallery': _('Gallery'), 'document': _('Document'),
}
STATIC_ROUTES = (
    'home', 'location', 'feedback', 'management', 'leadership',
    'investment_list', 'news_list', 'gallery_list', 'document_list',
)
PUBLIC_ROUTES = frozenset(STATIC_ROUTES + (
    'investment_detail', 'news_detail_slug', 'gallery_detail',
    'service_detail', 'project_detail',
))


def normalize_text(value):
    return ' '.join(unicodedata.normalize('NFKC', value).translate(APOSTROPHES).casefold().split())


def _search_text(value):
    return normalize_text(unescape(strip_tags(HTML_TAG.sub(' ', str(value or '')))))


def _fields(instance, *fields):
    return [getattr(instance, f'{field}_{lang}', '') for field in fields for lang in LANGUAGES]


def result_label(kind, language):
    if kind == 'page':
        return PAGE_LABELS[language]
    if kind == 'investment':
        return INVESTMENT_LABELS[language]
    with override(language):
        return str(RESULT_LABELS[kind])


def _titles_by_language(instance, *fields):
    return {
        lang: [getattr(instance, f'{field}_{lang}', '') for field in fields]
        for lang in LANGUAGES
    }


def _result_language(titles, phrase, phrase_pattern, default):
    exact = {code for code, values in titles.items() if phrase in values}
    if exact:
        return next(iter(exact)) if len(exact) == 1 else default
    if ' ' in phrase:
        partial = {
            code for code, values in titles.items()
            if any(phrase_pattern.search(value) for value in values)
        }
        if len(partial) == 1:
            return next(iter(partial))
    return default


def _page_details(page):
    descriptions = _fields(
        page, 'header_subtitle', 'eyebrow', 'description', 'cta_title', 'cta_description',
    )
    descriptions.extend((page.get_description(), page.get_header_subtitle()))
    for section in page.sections.all():
        descriptions.extend(_fields(section, 'title', 'badge', 'description'))
        descriptions.extend((section.get_title(), section.get_description()))
        for block in section.blocks.all():
            descriptions.extend(_fields(block, 'title', 'description'))
            descriptions.extend((block.get_title(), block.get_description()))
    return descriptions


def find_results(request, query):
    phrase = normalize_text(query)
    words = set(phrase.split())
    if not words:
        return []
    results = []
    language = getattr(request, 'LANGUAGE_CODE', settings.LANGUAGE_CODE).split('-')[0]
    phrase_pattern = re.compile(r'(?<!\w)' + re.escape(phrase) + r'(?!\w)')

    def add(kind, titles, get_title, get_url, descriptions=(), get_excerpt=None):
        localized_titles = {
            code: [_search_text(value) for value in values if value]
            for code, values in titles.items()
        }
        title_texts = [value for values in localized_titles.values() for value in values]
        all_text = ' '.join((*title_texts, *(_search_text(value) for value in descriptions)))
        if not all(word in all_text for word in words):
            return
        result_language = _result_language(localized_titles, phrase, phrase_pattern, language)
        with override(result_language):
            title = str(get_title(result_language) or next(
                (value for values in titles.values() for value in values if value), '',
            ))
            url = get_url()
            excerpt = str(get_excerpt(result_language) or '') if get_excerpt else ''
        current_title = _search_text(titles[language][0]) if titles[language] else ''
        score = (
            phrase in title_texts,
            phrase == current_title,
            any(phrase_pattern.search(text) for text in title_texts),
            sum(any(word in text for text in title_texts) for word in words),
            phrase in all_text,
        )
        results.append((score, {
            'type': kind, 'title': title, 'url': url, 'excerpt': excerpt,
            'language': result_language, 'label': result_label(kind, result_language),
        }))

    page_models = (
        ('service', ServicePage, ServicePageSection, ServicePageItem),
        ('project', ProjectPage, ProjectPageSection, ProjectPageItem),
    )
    for kind, model, section_model, block_model in page_models:
        sections = section_model.objects.filter(is_active=True).prefetch_related(
            Prefetch('blocks', queryset=block_model.objects.filter(is_active=True)),
        )
        for page in model.objects.filter(is_active=True).prefetch_related(
            Prefetch('sections', queryset=sections),
        ).iterator(chunk_size=100):
            titles = _titles_by_language(page, 'header_title', 'title')
            for code in LANGUAGES:
                with override(code):
                    translated = (page.get_header_title(), page.get_title())
                for title, english in zip(translated, titles['en']):
                    if code == 'en' or title != english:
                        titles[code].append(title)
            add(kind, titles, lambda _: page.get_header_title(),
                lambda: reverse(f'{kind}_detail', args=[page.slug]),
                _page_details(page), lambda _: page.get_description())

    for item in News.objects.all().iterator(chunk_size=100):
        add('news', _titles_by_language(item, 'title'), lambda _: item.get_title(),
            item.get_absolute_url, _fields(item, 'body'), lambda _: item.get_body_text())
    for item in Album.objects.all().iterator(chunk_size=100):
        add('gallery', _titles_by_language(item, 'title'), lambda _: item.get_title(),
            lambda: reverse('gallery_detail', args=[item.pk]))
    for item in Document.objects.exclude(file='').iterator(chunk_size=100):
        add('document', _titles_by_language(item, 'title'), lambda _: item.get_title(),
            lambda: item.file.url, _fields(item, 'description'), lambda _: item.get_description())
    for item in InvestmentOpportunity.objects.filter(is_active=True).iterator(chunk_size=100):
        add('investment', _titles_by_language(item, 'title'), lambda _: item.get_title(),
            item.get_absolute_url, _fields(item, 'description', 'location', 'infrastructure'),
            lambda _: item.get_description())

    catalogs = {}
    home_descriptions = []
    for code in LANGUAGES:
        with override(code):
            content = get_site_content_map(request if code == language else None)
            catalogs[code] = {
                route: {
                    'title': str(data['title'] or ''),
                    'description': str(data['description'] or ''),
                }
                for route, data in _page_catalog(content).items()
            }
            home_descriptions.extend(content.get(key) for key in (
                'home_about_title', 'home_about_description', 'home_contact_description',
            ))
    menu_titles = {}
    for item in MenuItem.objects.filter(is_active=True, named_url__in=STATIC_ROUTES):
        route_titles = menu_titles.setdefault(item.named_url, {code: [] for code in LANGUAGES})
        for code in LANGUAGES:
            route_titles[code].append(getattr(item, f'label_{code}'))
    for route in STATIC_ROUTES:
        if route == 'investment_list':
            add('investment', {code: [label] for code, label in INVESTMENT_LABELS.items()},
                INVESTMENT_LABELS.__getitem__, lambda: reverse(route))
        else:
            titles = {
                code: [catalogs[code][route]['title'], *menu_titles.get(route, {}).get(code, ())]
                for code in LANGUAGES
            }
            descriptions = [catalogs[code][route]['description'] for code in LANGUAGES]
            if route == 'home':
                descriptions.extend(home_descriptions)
            add('page', titles, lambda code: catalogs[code][route]['title'],
                lambda: reverse(route), descriptions, lambda code: catalogs[code][route]['description'])

    results.sort(key=lambda entry: entry[0], reverse=True)
    return [result for _, result in results]
