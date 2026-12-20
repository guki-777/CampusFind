"""In-app notification models for CampusFind."""

from django.conf import settings
from django.db import models


class NotificationType(models.TextChoices):
    NEW_CLAIM = "NEW_CLAIM", "New Claim Received"
    CLAIM_APPROVED = "CLAIM_APPROVED", "Claim Approved"
    CLAIM_REJECTED = "CLAIM_REJECTED", "Claim Rejected"
    ITEM_MATCH = "ITEM_MATCH", "Potential Item Match"
    STATUS_CHANGE = "STATUS_CHANGE", "Report Status Changed"
    ITEM_INQUIRY = "ITEM_INQUIRY", "New Message About Item"
    ADMIN_ALERT = "ADMIN_ALERT", "Platform Notice"


class Notification(models.Model):
    """In-app alert sent to a student or administrator."""

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    notification_type = models.CharField(
        max_length=30,
        choices=NotificationType.choices,
        default=NotificationType.ADMIN_ALERT,
        db_index=True,
    )
    title = models.CharField(max_length=150)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["recipient", "is_read", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"[{self.notification_type}] {self.title} -> {self.recipient}"
