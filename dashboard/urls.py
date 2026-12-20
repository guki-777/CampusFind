"""URL routes for landing, dashboards, contact, moderation, and custom admin."""

from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.landing_view, name="landing"),
    path("dashboard/", views.user_dashboard_view, name="user_dashboard"),
    path("contact/", views.contact_view, name="contact"),
    path("items/<str:item_type>/<int:pk>/inquire/", views.send_item_inquiry_view, name="send_inquiry"),
    path("items/<str:item_type>/<int:pk>/flag/", views.flag_listing_view, name="flag_listing"),
    path("dashboard/admin/", views.admin_dashboard_view, name="admin_dashboard"),
    path("dashboard/admin/moderate/<str:item_type>/<int:pk>/", views.admin_moderate_item_view, name="admin_moderate_item"),
    path("dashboard/admin/flags/<int:pk>/", views.admin_resolve_flag_view, name="admin_resolve_flag"),
    path("dashboard/admin/categories/", views.admin_manage_category_view, name="admin_manage_category"),
    path("dashboard/admin/users/<int:pk>/toggle/", views.admin_toggle_user_view, name="admin_toggle_user"),
    path("dashboard/admin/messages/<int:pk>/resolve/", views.admin_resolve_contact_view, name="admin_resolve_contact"),
]
