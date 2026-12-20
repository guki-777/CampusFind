"""Django REST Framework read/search API views."""

from django.db.models import Q
from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import FoundItem, ItemCategory, ItemStatus, LostItem
from .serializers import FoundItemSerializer, ItemCategorySerializer, LostItemSerializer


class CategoryListAPIView(generics.ListAPIView):
    permission_classes = [AllowAny]
    pagination_class = None
    serializer_class = ItemCategorySerializer
    queryset = ItemCategory.objects.filter(is_active=True)


class LostItemListAPIView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = LostItemSerializer

    def get_queryset(self):
        qs = (
            LostItem.objects.select_related("category", "reporter", "reporter__profile")
            .filter(is_approved=True)
            .exclude(status__in=[ItemStatus.REMOVED, ItemStatus.FLAGGED])
        )
        q = self.request.query_params.get("q", "").strip()
        cat = self.request.query_params.get("category", "").strip()
        if q:
            qs = qs.filter(Q(item_name__icontains=q) | Q(description__icontains=q) | Q(last_seen_location__icontains=q))
        if cat:
            qs = qs.filter(category__slug=cat)
        return qs.order_by("-created_at")


class FoundItemListAPIView(generics.ListAPIView):
    permission_classes = [AllowAny]
    serializer_class = FoundItemSerializer

    def get_queryset(self):
        qs = (
            FoundItem.objects.select_related("category", "reporter", "reporter__profile")
            .filter(is_approved=True)
            .exclude(status__in=[ItemStatus.REMOVED, ItemStatus.FLAGGED])
        )
        q = self.request.query_params.get("q", "").strip()
        cat = self.request.query_params.get("category", "").strip()
        if q:
            qs = qs.filter(Q(item_name__icontains=q) | Q(description__icontains=q) | Q(found_location__icontains=q))
        if cat:
            qs = qs.filter(category__slug=cat)
        return qs.order_by("-created_at")


class PlatformStatsAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        lost_active = LostItem.objects.filter(status=ItemStatus.ACTIVE, is_approved=True).count()
        found_active = FoundItem.objects.filter(status=ItemStatus.ACTIVE, is_approved=True).count()
        returned_total = (
            LostItem.objects.filter(status=ItemStatus.RETURNED).count()
            + FoundItem.objects.filter(status=ItemStatus.RETURNED).count()
        )
        return Response(
            {
                "active_lost": lost_active,
                "active_found": found_active,
                "returned_total": returned_total,
            }
        )
