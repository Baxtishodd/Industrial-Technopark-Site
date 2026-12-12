from django.urls import path
from . import views

urlpatterns = [
    # News
    path('', views.news_list, name='news_list'),
    path('<int:pk>/', views.news_detail, name='news_detail'),

    # Gallery
    path('thumb/<str:kind>/<int:pk>/<int:width>/', views.album_thumbnail, name='album_thumb'),
    path('gallery/', views.gallery_list, name='gallery_list'),
    path('gallery/<int:pk>/', views.gallery_detail, name='gallery_detail'),

    path('gallery/<int:pk>/<str:label>/', views.gallery_detail, name='gallery_named'),

    # Documents
    path('documents/', views.document_list, name='document_list'),
    path('<str:slug>/', views.news_detail_slug, name='news_detail_slug'),
]
