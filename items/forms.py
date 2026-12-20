"""Forms for reporting and editing Lost and Found items."""

from django import forms
from django.utils import timezone

from .models import FoundItem, ItemCategory, LostItem


COMMON_CAMPUS_LOCATIONS = [
    "Central Library",
    "Main Academic Block",
    "Computer Science Block",
    "Student Cafeteria",
    "Auditorium",
    "Sports Complex",
    "Hostel Courtyard",
    "Parking Area",
    "Science Lab Wing",
    "Admin Building",
]


class LostItemForm(forms.ModelForm):
    """Form for reporting or updating a lost belonging."""

    class Meta:
        model = LostItem
        fields = (
            "item_name",
            "category",
            "description",
            "last_seen_location",
            "date_lost",
            "approximate_time",
            "image",
            "additional_details",
        )
        widgets = {
            "item_name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "e.g., Space Gray MacBook Charger 67W"}
            ),
            "category": forms.Select(attrs={"class": "form-select"}),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Describe color, brand, size, stickers, or identifying marks...",
                }
            ),
            "last_seen_location": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "list": "campusLocationsList",
                    "placeholder": "e.g., Central Library 2nd Floor",
                }
            ),
            "date_lost": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "approximate_time": forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
            "image": forms.ClearableFileInput(attrs={"class": "form-control", "accept": "image/*"}),
            "additional_details": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": "Optional notes (do not include sensitive passwords or full ID numbers)",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = ItemCategory.objects.filter(is_active=True)

    def clean_date_lost(self):
        date_lost = self.cleaned_data["date_lost"]
        if date_lost > timezone.localdate():
            raise forms.ValidationError("Date lost cannot be in the future.")
        return date_lost


class FoundItemForm(forms.ModelForm):
    """Form for reporting or updating a found belonging."""

    class Meta:
        model = FoundItem
        fields = (
            "item_name",
            "category",
            "description",
            "found_location",
            "date_found",
            "approximate_time",
            "handover_location",
            "image",
            "additional_details",
        )
        widgets = {
            "item_name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "e.g., Black Casio Scientific Calculator"}
            ),
            "category": forms.Select(attrs={"class": "form-select"}),
            "description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 4,
                    "placeholder": "Describe general appearance without revealing secret ownership proof details...",
                }
            ),
            "found_location": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "list": "campusLocationsList",
                    "placeholder": "e.g., Main Auditorium Lobby",
                }
            ),
            "date_found": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
            "approximate_time": forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
            "handover_location": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Optional: e.g., Security Desk Block A or kept with finder",
                }
            ),
            "image": forms.ClearableFileInput(attrs={"class": "form-control", "accept": "image/*"}),
            "additional_details": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": "Optional pickup instructions or availability",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = ItemCategory.objects.filter(is_active=True)

    def clean_date_found(self):
        date_found = self.cleaned_data["date_found"]
        if date_found > timezone.localdate():
            raise forms.ValidationError("Date found cannot be in the future.")
        return date_found
