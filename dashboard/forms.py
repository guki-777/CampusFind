"""Forms for Contact / Help, listing flags, inquiries, and category management."""

from django import forms

from items.models import ItemCategory

from .models import ContactMessage, InappropriateReport, ItemInquiry


class ContactMessageForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ("name", "email", "category", "subject", "message")
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Your full name"}),
            "email": forms.EmailInput(attrs={"class": "form-control", "placeholder": "you@college.edu"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "subject": forms.TextInput(attrs={"class": "form-control", "placeholder": "Brief summary of your question"}),
            "message": forms.Textarea(
                attrs={"class": "form-control", "rows": 4, "placeholder": "Share details so our campus team can help..."}
            ),
        }


class InappropriateReportForm(forms.ModelForm):
    class Meta:
        model = InappropriateReport
        fields = ("reason", "details")
        widgets = {
            "reason": forms.Select(attrs={"class": "form-select"}),
            "details": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Optional context explaining why this listing looks suspicious or inappropriate...",
                }
            ),
        }


class ItemInquiryForm(forms.ModelForm):
    class Meta:
        model = ItemInquiry
        fields = ("message",)
        widgets = {
            "message": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Send a safe campus message (e.g., clarifying location or time without sharing private info)...",
                }
            ),
        }

    def clean_message(self):
        msg = self.cleaned_data["message"].strip()
        if len(msg) < 8:
            raise forms.ValidationError("Please enter a clear message (at least 8 characters).")
        return msg


class CategoryForm(forms.ModelForm):
    class Meta:
        model = ItemCategory
        fields = ("name", "icon", "description", "is_active")
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Category name"}),
            "icon": forms.TextInput(attrs={"class": "form-control", "placeholder": "Lucide icon (e.g. laptop, key-round)"}),
            "description": forms.TextInput(attrs={"class": "form-control", "placeholder": "Short description"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }
