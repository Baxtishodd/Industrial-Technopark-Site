from django.urls import path

from . import panel_views


urlpatterns = [
    path('login/', panel_views.panel_login, name='panel_login'),
    path('logout/', panel_views.panel_logout, name='panel_logout'),
    path('', panel_views.panel_dashboard, name='panel_dashboard'),
    path('site-content/', panel_views.site_content_sections, name='panel_site_content'),
    path('settings/', panel_views.site_settings_edit, name='panel_site_settings'),
    path('site-content/section/<slug:section_slug>/', panel_views.site_content_section_edit, name='panel_site_content_section'),
    path('submissions/', panel_views.submission_list, name='panel_submissions'),
    path('submissions/<int:pk>/', panel_views.submission_detail, name='panel_submission_detail'),
    path('search-analytics/', panel_views.search_analytics, name='panel_search_analytics'),
    path('<slug:slug>/', panel_views.resource_list, name='panel_resource_list'),
    path('<slug:slug>/create/', panel_views.resource_create, name='panel_resource_create'),
    path('<slug:slug>/<int:pk>/edit/', panel_views.resource_edit, name='panel_resource_edit'),
    path('<slug:slug>/<int:pk>/delete/', panel_views.resource_delete, name='panel_resource_delete'),
]
