from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path

from portfolio import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("experience/", views.experience, name="experience"),
    path("hire-me/", views.hire_me, name="hire_me"),
    path("gallery/", views.gallery, name="gallery"),
    path("gallery/data.json", views.gallery_data, name="gallery_data"),
    path(
        "gallery/<int:artwork_id>/interest/",
        views.artwork_interest,
        name="artwork_interest",
    ),
    path("intro/data.json", views.intro_data, name="intro_data"),
]

if settings.DEBUG and not settings.USE_B2:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
