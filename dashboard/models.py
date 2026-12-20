"""Support, listing moderation, and privacy-safe inquiry models."""

from django.conf import settings
from django.db import models
from django.db.models import Q


class ContactCategory(models.TextChoices):
    GENERAL = "GENERAL", "General Question"
    VERIFICATION = "VERIFICATION", "Claim & Verification Help"
    TECHNICAL = "TECHNICAL", "Technical Issue"
    SAFETY = "SAFETY", "Safety / Policy Concern"
    FEEDBACK = "FEEDBACK", "Feedback & Suggestions"


class ContactMessage(models.Model):
    """Message submitted through the Contact / Help page."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="contact_messages",
    )
    name = models.CharField(max_length=120)
    email = models.EmailField()
    category = models.CharField(
        max_length=30,
        choices=ContactCategory.choices,
        default=ContactCategory.GENERAL,
    )
    subject = models.CharField(max_length=180)
    message = models.TextField()
    is_resolved = models.BooleanField(default=False, db_index=True)
    admin_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.subject} ({self.email})"


class FlagReason(models.TextChoices):
    SPAM = "SPAM", "Spam or Duplicate Listing"
    FAKE = "FAKE", "Suspicious or Fake Report"
    INAPPROPRIATE = "INAPPROPRIATE", "Inappropriate Content"
    PRIVACY = "PRIVACY", "Exposes Private Information"
    OTHER = "OTHER", "Other"


class FlagStatus(models.TextChoices):
    OPEN = "OPEN", "Open"
    DISMISSED = "DISMISSED", "Dismissed"
    ACTION_TAKEN = "ACTION_TAKEN", "Action Taken"


class InappropriateReport(models.Model):
    """User-submitted flag on a suspicious or inappropriate item listing."""

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="submitted_flags",
    )
    lost_item = models.ForeignKey(
        "items.LostItem",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="flags",
    )
    found_item = models.ForeignKey(
        "items.FoundItem",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="flags",
    )
    reason = models.CharField(max_length=30, choices=FlagReason.choices, default=FlagReason.SPAM)
    details = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=FlagStatus.choices,
        default=FlagStatus.OPEN,
        db_index=True,
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_flags",
    )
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
                name="flag_exactly_one_item_target",
            ),
        ]

    @property
    def target_item(self):
        return self.found_item or self.lost_item


class ItemInquiry(models.Model):
    """Privacy-safe message sent from an authenticated student to a listing reporter."""

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_inquiries",
    )
    lost_item = models.ForeignKey(
        "items.LostItem",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="inquiries",
    )
    found_item = models.ForeignKey(
        "items.FoundItem",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="inquiries",
    )
    message = models.TextField()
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
                name="inquiry_exactly_one_item_target",
            ),
        ]

    @property
    def target_item(self):
        return self.found_item or self.lost_item
