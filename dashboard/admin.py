from django.contrib import admin
from .models import ContactMessage, InappropriateReport, ItemInquiry


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("subject", "name", "email", "category", "is_resolved", "created_at")
    list_filter = ("category", "is_resolved", "created_at")
    search_fields = ("subject", "name", "email", "message")


@admin.register(InappropriateReport)
class InappropriateReportAdmin(admin.ModelAdmin):
    list_display = ("id", "reason", "status", "reporter", "reviewed_by", "created_at")
    list_filter = ("reason", "status", "created_at")
    search_fields = ("details", "reporter__username")


@admin.register(ItemInquiry)
class ItemInquiryAdmin(admin.ModelAdmin):
    list_display = ("id", "sender", "created_at")
    search_fields = ("message", "sender__username")
