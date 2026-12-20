from django.contrib import admin
from .models import FoundItem, ItemCategory, LostItem


@admin.register(ItemCategory)
class ItemCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "icon", "is_active", "created_at")
    list_filter = ("is_active",)
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(LostItem)
class LostItemAdmin(admin.ModelAdmin):
    list_display = ("item_name", "category", "last_seen_location", "date_lost", "status", "is_approved", "reporter")
    list_filter = ("status", "is_approved", "category", "date_lost")
    search_fields = ("item_name", "description", "last_seen_location", "reporter__username")
    date_hierarchy = "date_lost"


@admin.register(FoundItem)
class FoundItemAdmin(admin.ModelAdmin):
    list_display = ("item_name", "category", "found_location", "date_found", "status", "is_approved", "reporter")
    list_filter = ("status", "is_approved", "category", "date_found")
    search_fields = ("item_name", "description", "found_location", "reporter__username")
    date_hierarchy = "date_found"
