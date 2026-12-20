"""URL routes for items app."""

from django.urls import path

from . import views

app_name = "items"

urlpatterns = [
    path("lost/", views.lost_items_list, name="lost_list"),
    path("found/", views.found_items_list, name="found_list"),
    path("search/", views.search_redirect_view, name="search_redirect"),
    path("lost/report/", views.report_lost_item, name="report_lost"),
    path("found/report/", views.report_found_item, name="report_found"),
    path("lost/<int:pk>/edit/", views.edit_lost_item, name="edit_lost"),
    path("found/<int:pk>/edit/", views.edit_found_item, name="edit_found"),
    path("<str:item_type>/<int:pk>/delete/", views.delete_item_view, name="delete_item"),
    path("<str:item_type>/<int:pk>/mark-returned/", views.mark_item_returned_view, name="mark_returned"),
    path("my-reports/", views.my_reports_view, name="my_reports"),
    path("<str:item_type>/<int:pk>/", views.item_detail_view, name="item_detail"),
]
