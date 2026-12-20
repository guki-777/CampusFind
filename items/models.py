"""Item category, LostItem, and FoundItem models for CampusFind."""

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.text import slugify

from .validators import validate_uploaded_image


class ItemCategory(models.Model):
    """Managed category for lost and found campus belongings."""

    name = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(max_length=90, unique=True, blank=True)
    icon = models.CharField(max_length=50, default="package")
    description = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Item categories"
        ordering = ["name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return self.name


class ItemStatus(models.TextChoices):
    ACTIVE = "ACTIVE", "Active"
    CLAIMED = "CLAIMED", "Claim Approved"
    RETURNED = "RETURNED", "Returned"
    FLAGGED = "FLAGGED", "Under Review"
    REMOVED = "REMOVED", "Removed"


class BaseReportedItem(models.Model):
    """Shared fields and behavior for LostItem and FoundItem."""

    item_name = models.CharField(max_length=150, db_index=True)
    category = models.ForeignKey(
        ItemCategory,
        on_delete=models.PROTECT,
        related_name="%(class)ss",
    )
    description = models.TextField()
    additional_details = models.TextField(blank=True)
    status = models.CharField(
        max_length=20,
        choices=ItemStatus.choices,
        default=ItemStatus.ACTIVE,
        db_index=True,
    )
    is_approved = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

    @property
    def is_visible(self) -> bool:
        return self.is_approved and self.status not in {ItemStatus.REMOVED, ItemStatus.FLAGGED}

    @property
    def reporter_public_label(self) -> str:
        profile = getattr(self.reporter, "profile", None)
        if profile:
            return profile.public_display_name
        return self.reporter.get_full_name() or self.reporter.username


class LostItem(BaseReportedItem):
    """Belonging reported as lost by a student."""

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="lost_items",
    )
    last_seen_location = models.CharField(max_length=150, db_index=True)
    date_lost = models.DateField(db_index=True)
    approximate_time = models.TimeField(null=True, blank=True)
    image = models.ImageField(
        upload_to="lost_items/%Y/%m/",
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["category", "status"]),
            models.Index(fields=["-date_lost"]),
        ]

    def __str__(self) -> str:
        return f"[Lost] {self.item_name}"

    @property
    def item_type(self) -> str:
        return "lost"

    @property
    def location(self) -> str:
        return self.last_seen_location

    @property
    def event_date(self):
        return self.date_lost

    def get_absolute_url(self) -> str:
        return reverse("items:item_detail", kwargs={"item_type": "lost", "pk": self.pk})


class FoundItem(BaseReportedItem):
    """Belonging reported as found on campus."""

    reporter = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="found_items",
    )
    found_location = models.CharField(max_length=150, db_index=True)
    date_found = models.DateField(db_index=True)
    approximate_time = models.TimeField(null=True, blank=True)
    handover_location = models.CharField(
        max_length=150,
        blank=True,
        help_text="Optional campus office or security desk where the item was deposited.",
    )
    image = models.ImageField(
        upload_to="found_items/%Y/%m/",
        blank=True,
        null=True,
        validators=[validate_uploaded_image],
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"]),
            models.Index(fields=["category", "status"]),
            models.Index(fields=["-date_found"]),
        ]

    def __str__(self) -> str:
        return f"[Found] {self.item_name}"

    @property
    def item_type(self) -> str:
        return "found"

    @property
    def location(self) -> str:
        return self.found_location

    @property
    def event_date(self):
        return self.date_found

    def get_absolute_url(self) -> str:
        return reverse("items:item_detail", kwargs={"item_type": "found", "pk": self.pk})
