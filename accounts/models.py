"""Account and StudentProfile models for CampusFind."""

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models


phone_validator = RegexValidator(
    regex=r"^[0-9+\-\s()]{7,20}$",
    message="Enter a valid phone number (7 to 20 digits/symbols).",
)


class StudentProfile(models.Model):
    """Extended profile storing verified college metadata for a student user."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    full_name = models.CharField(max_length=150)
    college_id = models.CharField(max_length=50, unique=True, db_index=True)
    department = models.CharField(max_length=100, db_index=True)
    semester = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(12)],
        default=1,
    )
    phone_number = models.CharField(max_length=20, validators=[phone_validator])
    bio = models.CharField(max_length=240, blank=True)
    is_verified_student = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["full_name"]
        indexes = [
            models.Index(fields=["department", "semester"]),
        ]

    def __str__(self) -> str:
        return f"{self.full_name} ({self.college_id})"

    @property
    def public_display_name(self) -> str:
        """Return privacy-safe display name without exposing email, phone, or college ID."""
        parts = self.full_name.strip().split()
        if not parts:
            return "Campus Student"
        if len(parts) == 1:
            short_name = parts[0]
        else:
            short_name = f"{parts[0]} {parts[-1][0]}."
        return f"{short_name} · {self.department}"
