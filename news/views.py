from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.utils.translation import get_language
from django.http import Http404, HttpResponse
from django.views.decorators.cache import cache_control
from django.core.cache import cache
from io import BytesIO
from PIL import Image, ImageOps
from .models import AlbumImage, AlbumVideo
from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext as _
from urllib.parse import urlencode

from core.seo import build_article_schema, build_default_seo, build_seo
from .models import News, NewsCategory, Album, Document, DocumentCategory


def _paginate(request, queryset, per_page, category=''):
    paginator = Paginator(queryset, per_page)
    page_obj = paginator.get_page(request.GET.get('page'))

    page_links = []
    for number in paginator.get_elided_page_range(page_obj.number):
        if isinstance(number, int):
            params = {}
            if category:
                params['category'] = category
            if number > 1:
                params['page'] = number
            query = urlencode(params)
            url = f"{request.path}?{query}" if query else request.path
            page_links.append({
                'number': number,
                'url': url,
                'current': number == page_obj.number,
                'ellipsis': False,
            })
        else:
            page_links.append({'ellipsis': True})

    def page_url(number):
        params = {}
        if category:
            params['category'] = category
        if number > 1:
            params['page'] = number
        query = urlencode(params)
        return f"{request.path}?{query}" if query else request.path

    # Give each paginated/filter view its own canonical URL instead of
    # canonicalizing every page back to the collection's first page.
    seo = build_default_seo(request)
    canonical_params = {}
    if category:
        canonical_params['category'] = category
    if page_obj.number > 1:
        canonical_params['page'] = page_obj.number
    canonical_query = urlencode(canonical_params)
    canonical_path = f"{request.path}?{canonical_query}" if canonical_query else request.path
    seo['canonical_url'] = request.build_absolute_uri(canonical_path)
    if canonical_query:
        seo['alternate_urls'] = {
            language: f"{url}?{canonical_query}"
            for language, url in seo['alternate_urls'].items()
        }
        seo['x_default_url'] = f"{seo['x_default_url']}?{canonical_query}"

    return {
        'page_obj': page_obj,
        'paginator': paginator,
        'page_links': page_links,
        'previous_url': page_url(page_obj.previous_page_number()) if page_obj.has_previous() else '',
        'next_url': page_url(page_obj.next_page_number()) if page_obj.has_next() else '',
        'default_seo': seo,
    }


def news_list(request):
    category = request.GET.get('category', '')
    if category not in NewsCategory.values:
        category = ''

    news_qs = News.objects.all().order_by('-published_at', '-pk')

    if category:
        news_qs = news_qs.filter(category=category)

    pagination = _paginate(request, news_qs, 9, category)
    return render(request, 'news/news_list.html', {
        'news_list': pagination['page_obj'].object_list,
        'categories': NewsCategory.choices,
        'active_category': category,
        **pagination,
    })


def news_detail(request, pk):
    news = get_object_or_404(News, pk=pk)
    return redirect(news.get_absolute_url(), permanent=True)


def news_detail_slug(request, slug):
    from core.slugs import resolve_reserved_page
    from django.http import Http404
    news = resolve_reserved_page(News, 'news', slug)
    if news is None:
        raise Http404()
    if news.slug != slug:
        return redirect(news.get_absolute_url(), permanent=True)
    news.views += 1
    news.save(update_fields=['views'])

    seo = build_seo(
        request,
        title=news.get_seo_title(),
        description=news.get_seo_description(),
        image=news.image.url if news.image else "",
        og_type="article",
        page_type="ItemPage",
        published_time=news.published_at,
        modified_time=news.created_at,
        breadcrumb=[
            (_("Home"), reverse("home")),
            (_("News"), reverse("news_list")),
            (news.get_title(), None),
        ],
        structured_data=[
            build_article_schema(
                request,
                headline=news.get_title(),
                description=news.get_body(),
                image=news.image.url if news.image else "",
                published_at=news.published_at,
                modified_at=news.created_at,
            )
        ],
    )

    return render(request, 'news/news_detail.html', {
        'news': news,
        'seo': seo,
    })


@cache_control(public=True, max_age=86400)
def album_thumbnail(request, kind, pk, width):
    sources = {'photo': (AlbumImage, 'image'), 'cover': (Album, 'cover'), 'poster': (AlbumVideo, 'poster')}
    if kind not in sources or width not in (480, 960, 1440):
        raise Http404
    model, field = sources[kind]
    source = getattr(get_object_or_404(model, pk=pk), field)
    if not source:
        raise Http404
    key = f'album-webp:{source.name}:{width}'
    data = cache.get(key)
    if data is None:
        try:
            with source.open('rb') as stream, Image.open(stream) as image:
                image.draft('RGB', (width, width))
                image.thumbnail((width, width), Image.Resampling.LANCZOS)
                buffer = BytesIO()
                ImageOps.exif_transpose(image).save(buffer, 'WEBP', quality=82)
                data = buffer.getvalue()
        except FileNotFoundError:
            raise Http404
        except (ValueError, OSError, Image.DecompressionBombError):
            return redirect(source.url)
        cache.set(key, data, 86400)
    return HttpResponse(data, content_type='image/webp')


def gallery_list(request):
    albums = Album.objects.annotate(photo_total=Count('images', distinct=True),
                                    video_total=Count('videos', distinct=True)).order_by('-published_at', '-pk')
    query = request.GET.get('q', '').strip()[:120]
    month = request.GET.get('month', '')
    if query:
        albums = albums.filter(Q(title_uz__icontains=query) | Q(title_ru__icontains=query) | Q(title_en__icontains=query))
    if len(month) == 7 and month[4] == '-' and month[:4].isdecimal() and month[5:].isdecimal():
        if 1 <= int(month[5:]) <= 12 and 1 <= int(month[:4]) < 9999:
            albums = albums.filter(published_at__year=int(month[:4]), published_at__month=int(month[5:]))
    page = Paginator(albums, 12).get_page(request.GET.get('page'))
    return render(request, 'news/gallery_list.html', {
        'albums': page, 'query': query, 'month': month,
        'filters': urlencode({'q': query, 'month': month}),
    })


def gallery_detail(request, pk, label=None):
    album = get_object_or_404(Album, pk=pk)
    videos = album.videos.all()
    nodes = []
    for clip in videos:
        node = {
            '@type': 'VideoObject', 'name': clip.title or album.get_title(),
            'thumbnailUrl': request.build_absolute_uri(clip.thumbnail or album.cover.url),
            'inLanguage': get_language() if clip.localized_url != clip.youtube_url else 'uz',
        }
        if clip.youtube_id:
            node['embedUrl'] = f'https://www.youtube-nocookie.com/embed/{clip.youtube_id}'
        elif clip.video:
            node['contentUrl'] = request.build_absolute_uri(clip.video.url)
            node.pop('inLanguage')
        nodes.append(node)
    seo = build_seo(
        request,
        title=album.get_title(),
        canonical_url=request.build_absolute_uri(album.get_absolute_url()),
        structured_data=nodes,
        description=_("Photo gallery for %(title)s at Bunyodkor Industrial Technopark.") % {
            "title": album.get_title(),
        },
        image=album.cover.url if album.cover else "",
        page_type="ItemPage",
        breadcrumb=[
            (_("Home"), reverse("home")),
            (_("Gallery"), reverse("gallery_list")),
            (album.get_title(), None),
        ],
    )
    return render(request, 'news/gallery_detail.html', {
        'album': album,
        'images': album.images.order_by('order', 'pk'),
        'videos': videos,
        'seo': seo,
    })


def document_list(request):
    category = request.GET.get('category', '')
    if category not in DocumentCategory.values:
        category = ''

    docs = Document.objects.all().order_by('-published_at', '-pk')

    if category:
        docs = docs.filter(category=category)

    pagination = _paginate(request, docs, 10, category)
    return render(request, 'news/document_list.html', {
        'documents': pagination['page_obj'].object_list,
        'categories': DocumentCategory.choices,
        'active_category': category,
        **pagination,
    })
