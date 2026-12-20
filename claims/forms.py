"""Forms for submitting and reviewing ownership claims."""

from django import forms

from .models import Claim


class ClaimForm(forms.ModelForm):
    """Form requiring meaningful verification details to protect against fake claims."""

    class Meta:
        model = Claim
        fields = (
            "claim_description",
            "proof_of_ownership",
            "additional_verification",
            "supporting_image",
        )
        widgets = {
            "claim_description": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Explain when and where you lost/found this item and why you are claiming it...",
                }
            ),
            "proof_of_ownership": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Provide hidden proof only the true owner would know (e.g., wallpaper, serial/engraving, contents inside bag, sticker marks)...",
                }
            ),
            "additional_verification": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 2,
                    "placeholder": "Optional extra verification (e.g., purchase receipt details, ID match, or available handover times)",
                }
            ),
            "supporting_image": forms.ClearableFileInput(
                attrs={"class": "form-control", "accept": "image/*"}
            ),
        }

    def clean_claim_description(self):
        text = self.cleaned_data["claim_description"].strip()
        if len(text) < 15:
            raise forms.ValidationError("Please provide at least 15 characters describing your claim.")
        return text

    def clean_proof_of_ownership(self):
        proof = self.cleaned_data["proof_of_ownership"].strip()
        if len(proof) < 10:
            raise forms.ValidationError(
                "Please provide meaningful verification details (at least 10 characters)."
            )
        return proof
