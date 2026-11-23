from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse
from django.utils.translation import gettext as _

from core.seo import build_article_schema, build_seo
from .models import News, NewsCategory, Album, Document, DocumentCategory


def news_list(request):
    category = request.GET.get('category', '')
    news_qs = News.objects.all()

    if category and category in NewsCategory.values:
        news_qs = news_qs.filter(category=category)

    return render(request, 'news/news_list.html', {
        'news_list': news_qs,
        'categories': NewsCategory.choices,
        'active_category': category,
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


def gallery_list(request):
    albums = Album.objects.all()
    return render(request, 'news/gallery_list.html', {
        'albums': albums,
    })


def gallery_detail(request, pk):
    album = get_object_or_404(Album, pk=pk)
    images = album.images.all()
    seo = build_seo(
        request,
        title=album.get_title(),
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
        'images': images,
        'seo': seo,
    })


def document_list(request):
    category = request.GET.get('category', '')
    docs = Document.objects.all()

    if category and category in DocumentCategory.values:
        docs = docs.filter(category=category)

    return render(request, 'news/document_list.html', {
        'documents': docs,
        'categories': DocumentCategory.choices,
        'active_category': category,
    })
