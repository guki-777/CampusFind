from django.contrib import admin
from .models import Claim


@admin.register(Claim)
class ClaimAdmin(admin.ModelAdmin):
    list_display = ("id", "claimant", "target_type", "status", "reviewer", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("claimant__username", "claim_description", "proof_of_ownership")
