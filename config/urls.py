"""Root URL configuration for CampusFind."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("dashboard.urls")),
    path("accounts/", include("accounts.urls")),
    path("items/", include("items.urls")),
    path("claims/", include("claims.urls")),
    path("notifications/", include("notifications.urls")),
    path("api/", include("items.api_urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
