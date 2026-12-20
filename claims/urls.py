"""URL routes for claims app."""

from django.urls import path

from . import views

app_name = "claims"

urlpatterns = [
    path("my-claims/", views.my_claims_view, name="my_claims"),
    path("submit/<str:item_type>/<int:item_id>/", views.submit_claim_view, name="submit_claim"),
    path("<int:pk>/review/", views.review_claim_view, name="review_claim"),
]
