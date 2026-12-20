"""DRF serializers exposing privacy-safe item data."""

from rest_framework import serializers

from .models import FoundItem, ItemCategory, LostItem


class ItemCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = ItemCategory
        fields = ("id", "name", "slug", "icon", "description")


class LostItemSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    reporter_label = serializers.CharField(source="reporter_public_label", read_only=True)
    detail_url = serializers.CharField(source="get_absolute_url", read_only=True)

    class Meta:
        model = LostItem
        fields = (
            "id",
            "item_name",
            "category",
            "category_name",
            "description",
            "last_seen_location",
            "date_lost",
            "approximate_time",
            "image",
            "status",
            "reporter_label",
            "detail_url",
            "created_at",
        )


class FoundItemSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    reporter_label = serializers.CharField(source="reporter_public_label", read_only=True)
    detail_url = serializers.CharField(source="get_absolute_url", read_only=True)

    class Meta:
        model = FoundItem
        fields = (
            "id",
            "item_name",
            "category",
            "category_name",
            "description",
            "found_location",
            "date_found",
            "approximate_time",
            "handover_location",
            "image",
            "status",
            "reporter_label",
            "detail_url",
            "created_at",
        )
