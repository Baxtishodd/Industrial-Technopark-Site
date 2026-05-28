from dataclasses import dataclass
from functools import wraps

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from contact.models import ContactSubmission
from core.models import Leadership, Management, SiteContent
from news.models import News

from .panel_forms import (
    ContactSubmissionProcessForm,
    LeadershipForm,
    ManagementForm,
    NewsForm,
    SiteContentForm,
)


@dataclass(frozen=True)
class PanelResource:
    slug: str
    title: str
    model: type
    form_class: type
    list_columns: tuple[str, ...]
    create_label: str
    empty_text: str
    ordering: tuple[str, ...] = ('-pk',)


PANEL_RESOURCES = {
    'site-content': PanelResource(
        slug='site-content',
        title="Sayt matnlari",
        model=SiteContent,
        form_class=SiteContentForm,
        list_columns=('group', 'label', 'key', 'sort_order'),
        create_label="Yangi matn qo'shish",
        empty_text="Hozircha sayt matnlari yo'q.",
        ordering=('group', 'sort_order', 'label'),
    ),
    'management': PanelResource(
        slug='management',
        title='Management',
        model=Management,
        form_class=ManagementForm,
        list_columns=('order', 'fullname_uz', 'position_uz', 'phone', 'email'),
        create_label="Yangi management qo'shish",
        empty_text="Hozircha management ma'lumotlari yo'q.",
        ordering=('order', 'fullname_uz'),
    ),
    'leadership': PanelResource(
        slug='leadership',
        title='Leadership',
        model=Leadership,
        form_class=LeadershipForm,
        list_columns=('order', 'fullname_uz', 'position_uz', 'phone', 'email'),
        create_label="Yangi leadership qo'shish",
        empty_text="Hozircha leadership ma'lumotlari yo'q.",
        ordering=('order', 'fullname_uz'),
    ),
    'news': PanelResource(
        slug='news',
        title='Yangiliklar',
        model=News,
        form_class=NewsForm,
        list_columns=('title_uz', 'category', 'published_at', 'views'),
        create_label="Yangi yangilik qo'shish",
        empty_text="Hozircha yangiliklar yo'q.",
        ordering=('-published_at', '-pk'),
    ),
}


def panel_access_required(view_func):
    @wraps(view_func)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect(f"{reverse('panel_login')}?next={request.get_full_path()}")
        if not request.user.is_staff:
            raise Http404()
        return view_func(request, *args, **kwargs)

    return wrapped


def _panel_nav():
    return [
        {'title': 'Dashboard', 'url_name': 'panel_dashboard', 'active_key': 'dashboard'},
        {'title': 'Sayt matnlari', 'url_name': 'panel_resource_list', 'slug': 'site-content', 'active_key': 'site-content'},
        {'title': 'Management', 'url_name': 'panel_resource_list', 'slug': 'management', 'active_key': 'management'},
        {'title': 'Leadership', 'url_name': 'panel_resource_list', 'slug': 'leadership', 'active_key': 'leadership'},
        {'title': 'Yangiliklar', 'url_name': 'panel_resource_list', 'slug': 'news', 'active_key': 'news'},
        {'title': 'Murojaatlar', 'url_name': 'panel_submissions', 'active_key': 'submissions'},
    ]


def _panel_base_context(active=None):
    return {
        'panel_nav': _panel_nav(),
        'panel_active': active or '',
    }


def panel_login(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('panel_dashboard')

    form = AuthenticationForm(request, data=request.POST or None)
    for field in form.fields.values():
        field.widget.attrs['class'] = 'form-control'

    if request.method == 'POST' and form.is_valid():
        login(request, form.get_user())
        return redirect(request.GET.get('next') or 'panel_dashboard')

    return render(request, 'panel/login.html', {'form': form})


@panel_access_required
def panel_logout(request):
    logout(request)
    return redirect('panel_login')


@panel_access_required
def panel_dashboard(request):
    context = {
        **_panel_base_context('dashboard'),
        'cards': [
            {
                'title': "Sayt matnlari",
                'value': SiteContent.objects.count(),
                'description': "Bosh sahifa, footer va location matnlari",
                'url': reverse('panel_resource_list', kwargs={'slug': 'site-content'}),
            },
            {
                'title': 'Management',
                'value': Management.objects.count(),
                'description': "Rahbariyat va boshqaruv ma'lumotlari",
                'url': reverse('panel_resource_list', kwargs={'slug': 'management'}),
            },
            {
                'title': 'Leadership',
                'value': Leadership.objects.count(),
                'description': 'Liderlik bo‘limi yozuvlari',
                'url': reverse('panel_resource_list', kwargs={'slug': 'leadership'}),
            },
            {
                'title': 'Yangiliklar',
                'value': News.objects.count(),
                'description': 'Saytdagi yangilik va press relizlar',
                'url': reverse('panel_resource_list', kwargs={'slug': 'news'}),
            },
            {
                'title': 'Yangi murojaatlar',
                'value': ContactSubmission.objects.filter(is_processed=False).count(),
                'description': 'Ko‘rib chiqilmagan so‘rovlar',
                'url': reverse('panel_submissions'),
            },
        ],
        'recent_submissions': ContactSubmission.objects.all()[:5],
        'recent_news': News.objects.all()[:5],
    }
    return render(request, 'panel/dashboard.html', context)


def _get_resource(slug):
    resource = PANEL_RESOURCES.get(slug)
    if not resource:
        raise Http404()
    return resource


@panel_access_required
def resource_list(request, slug):
    resource = _get_resource(slug)
    queryset = resource.model.objects.all().order_by(*resource.ordering)
    paginator = Paginator(queryset, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        **_panel_base_context(slug),
        'resource': resource,
        'page_obj': page_obj,
        'list_columns': resource.list_columns,
    }
    return render(request, 'panel/resource_list.html', context)


@panel_access_required
def resource_create(request, slug):
    resource = _get_resource(slug)
    form = resource.form_class(request.POST or None, request.FILES or None)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f"{resource.title} muvaffaqiyatli qo'shildi.")
        return redirect('panel_resource_list', slug=slug)

    context = {
        **_panel_base_context(slug),
        'resource': resource,
        'form': form,
        'page_title': resource.create_label,
        'submit_label': "Saqlash",
    }
    return render(request, 'panel/resource_form.html', context)


@panel_access_required
def resource_edit(request, slug, pk):
    resource = _get_resource(slug)
    instance = get_object_or_404(resource.model, pk=pk)
    form = resource.form_class(request.POST or None, request.FILES or None, instance=instance)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, f"{resource.title} yangilandi.")
        return redirect('panel_resource_list', slug=slug)

    context = {
        **_panel_base_context(slug),
        'resource': resource,
        'form': form,
        'page_title': f"{resource.title} tahrirlash",
        'submit_label': "Yangilash",
        'object': instance,
    }
    return render(request, 'panel/resource_form.html', context)


@panel_access_required
def resource_delete(request, slug, pk):
    resource = _get_resource(slug)
    instance = get_object_or_404(resource.model, pk=pk)

    if request.method == 'POST':
        instance.delete()
        messages.success(request, f"{resource.title} yozuvi o'chirildi.")
        return redirect('panel_resource_list', slug=slug)

    context = {
        **_panel_base_context(slug),
        'resource': resource,
        'object': instance,
    }
    return render(request, 'panel/resource_delete.html', context)


@panel_access_required
def submission_list(request):
    queryset = ContactSubmission.objects.all()
    paginator = Paginator(queryset, 20)
    page_obj = paginator.get_page(request.GET.get('page'))
    context = {
        **_panel_base_context('submissions'),
        'page_obj': page_obj,
    }
    return render(request, 'panel/submission_list.html', context)


@panel_access_required
def submission_detail(request, pk):
    submission = get_object_or_404(ContactSubmission, pk=pk)
    form = ContactSubmissionProcessForm(request.POST or None, instance=submission)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, "Murojaat holati yangilandi.")
        return redirect('panel_submission_detail', pk=pk)

    context = {
        **_panel_base_context('submissions'),
        'submission': submission,
        'form': form,
    }
    return render(request, 'panel/submission_detail.html', context)
