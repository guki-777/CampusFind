"""API URL routes."""

from django.urls import path

from . import api_views

urlpatterns = [
    path("categories/", api_views.CategoryListAPIView.as_view(), name="api_categories"),
    path("lost/", api_views.LostItemListAPIView.as_view(), name="api_lost_list"),
    path("found/", api_views.FoundItemListAPIView.as_view(), name="api_found_list"),
    path("stats/", api_views.PlatformStatsAPIView.as_view(), name="api_stats"),
]
