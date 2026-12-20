"""Claim and ownership verification models for CampusFind."""

from django.conf import settings
from django.db import models
from django.db.models import Q

from items.validators import validate_uploaded_image


class ClaimStatus(models.TextChoices):
    PENDING = "PENDING", "Pending Review"
    APPROVED = "APPROVED", "Approved"
    REJECTED = "REJECTED", "Rejected"


class Claim(models.Model):
    """Ownership or recovery claim submitted against a LostItem or FoundItem."""

    claimant = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="claims",
    )
    lost_item = models.ForeignKey(
        "items.LostItem",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="claims",
    )
    found_item = models.ForeignKey(
        "items.FoundItem",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="claims",
    )
    claim_description = models.TextField(
        help_text="Describe why you believe this item belongs to you or how you found it."
    )
    proof_of_ownership = models.TextField(
        help_text="Provide hidden identifying details (serial number, stickers, contents, lock screen, etc.)."
    )
    additional_verification = models.TextField(blank=True)
    supporting_image = models.ImageField(
        upload_to="claim_proofs/%Y/%m/",
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )
    status = models.CharField(
        max_length=20,
        choices=ClaimStatus.choices,
        default=ClaimStatus.PENDING,
        db_index=True,
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_claims",
    )
    decision_notes = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    (Q(lost_item__isnull=False) & Q(found_item__isnull=True))
                    | (Q(lost_item__isnull=True) & Q(found_item__isnull=False))
                ),
                name="claim_exactly_one_item_target",
            ),
            models.UniqueConstraint(
                fields=["claimant", "found_item"],
                condition=Q(found_item__isnull=False, status__in=["PENDING", "APPROVED"]),
                name="unique_active_claim_per_user_found_item",
            ),
            models.UniqueConstraint(
                fields=["claimant", "lost_item"],
                condition=Q(lost_item__isnull=False, status__in=["PENDING", "APPROVED"]),
                name="unique_active_claim_per_user_lost_item",
            ),
        ]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["claimant", "status"]),
        ]

    def __str__(self) -> str:
        target = self.target_item
        return f"Claim #{self.pk} by {self.claimant} on {target}"

    @property
    def target_item(self):
        return self.found_item or self.lost_item

    @property
    def target_type(self) -> str:
        return "found" if self.found_item_id else "lost"

    @property
    def item_owner(self):
        item = self.target_item
        return item.reporter if item else None

    @property
    def claimant_public_label(self) -> str:
        profile = getattr(self.claimant, "profile", None)
        if profile:
            return profile.public_display_name
        return self.claimant.get_full_name() or self.claimant.username
