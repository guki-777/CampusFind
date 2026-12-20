"""Authentication, registration, and student profile forms."""

from django import forms
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.db import transaction

from .models import StudentProfile, phone_validator

User = get_user_model()

DEPARTMENT_CHOICES = [
    ("", "Select your department"),
    ("Computer Science & Engineering", "Computer Science & Engineering"),
    ("Information Science & Engineering", "Information Science & Engineering"),
    ("Electronics & Communication", "Electronics & Communication"),
    ("Electrical & Electronics", "Electrical & Electronics"),
    ("Mechanical Engineering", "Mechanical Engineering"),
    ("Civil Engineering", "Civil Engineering"),
    ("Artificial Intelligence & Data Science", "Artificial Intelligence & Data Science"),
    ("Business Administration (MBA/BBA)", "Business Administration (MBA/BBA)"),
    ("Sciences & Humanities", "Sciences & Humanities"),
    ("Architecture & Design", "Architecture & Design"),
    ("Other", "Other"),
]


class StudentRegistrationForm(UserCreationForm):
    """Creates a Django User and linked StudentProfile in one atomic step."""

    full_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g., Aarav Sharma"}),
    )
    email = forms.EmailField(
        label="Student Email",
        widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "aarav.sharma@college.edu"}),
    )
    college_id = forms.CharField(
        label="College ID",
        max_length=50,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g., 1CG24CS042"}),
    )
    department = forms.ChoiceField(
        choices=DEPARTMENT_CHOICES,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    semester = forms.ChoiceField(
        choices=[(i, f"Semester {i}") for i in range(1, 9)],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    phone_number = forms.CharField(
        max_length=20,
        validators=[phone_validator],
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "+91 98765 43210"}),
    )

    class Meta:
        model = User
        fields = ("full_name", "email", "college_id", "department", "semester", "phone_number", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs.update(
            {"class": "form-control", "placeholder": "Create a strong password (min 8 chars)"}
        )
        self.fields["password2"].widget.attrs.update(
            {"class": "form-control", "placeholder": "Re-enter your password"}
        )

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this student email already exists.")

        allowed_domains = getattr(settings, "ALLOWED_COLLEGE_EMAIL_DOMAINS", [])
        if allowed_domains:
            domain = email.split("@")[-1].lower()
            if domain not in allowed_domains:
                allowed_str = ", ".join(f"@{d}" for d in allowed_domains)
                raise forms.ValidationError(
                    f"Please use your official college email address ({allowed_str})."
                )
        return email

    def clean_college_id(self):
        college_id = self.cleaned_data["college_id"].strip().upper()
        if StudentProfile.objects.filter(college_id__iexact=college_id).exists():
            raise forms.ValidationError("This College ID is already registered.")
        return college_id

    @transaction.atomic
    def save(self, commit=True):
        user = super().save(commit=False)
        email = self.cleaned_data["email"]
        full_name = self.cleaned_data["full_name"].strip()
        name_parts = full_name.split(None, 1)

        # Derive a unique username from college_id / email prefix
        base_username = self.cleaned_data["college_id"].lower()
        username = base_username
        counter = 1
        while User.objects.filter(username=username).exists():
            username = f"{base_username}_{counter}"
            counter += 1

        user.username = username
        user.email = email
        user.first_name = name_parts[0][:150] if name_parts else ""
        user.last_name = name_parts[1][:150] if len(name_parts) > 1 else ""

        if commit:
            user.save()
            StudentProfile.objects.create(
                user=user,
                full_name=full_name,
                college_id=self.cleaned_data["college_id"],
                department=self.cleaned_data["department"],
                semester=int(self.cleaned_data["semester"]),
                phone_number=self.cleaned_data["phone_number"].strip(),
            )
        return user


class StudentLoginForm(forms.Form):
    """Authenticates a student via student email or username."""

    identifier = forms.CharField(
        label="Student Email or Username",
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "you@college.edu or username", "autofocus": True}
        ),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control", "placeholder": "Enter your password"})
    )
    remember_me = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def __init__(self, request=None, *args, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        identifier = cleaned_data.get("identifier", "").strip()
        password = cleaned_data.get("password")

        if identifier and password:
            username = identifier
            if "@" in identifier:
                matched_user = User.objects.filter(email__iexact=identifier).first()
                if matched_user:
                    username = matched_user.username

            self.user_cache = authenticate(self.request, username=username, password=password)
            if self.user_cache is None:
                raise forms.ValidationError("Invalid email/username or password. Please try again.")
            if not self.user_cache.is_active:
                raise forms.ValidationError("This account has been deactivated. Contact campus support.")
        return cleaned_data

    def get_user(self):
        return self.user_cache


class StudentProfileUpdateForm(forms.ModelForm):
    """Allows students to update their editable profile metadata."""

    department = forms.ChoiceField(
        choices=DEPARTMENT_CHOICES[1:],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    semester = forms.ChoiceField(
        choices=[(i, f"Semester {i}") for i in range(1, 9)],
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = StudentProfile
        fields = ("full_name", "department", "semester", "phone_number", "bio")
        widgets = {
            "full_name": forms.TextInput(attrs={"class": "form-control"}),
            "phone_number": forms.TextInput(attrs={"class": "form-control"}),
            "bio": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "Optional campus hostel/block or preferred pickup spot",
                }
            ),
        }

    def save(self, commit=True):
        profile = super().save(commit=False)
        profile.semester = int(self.cleaned_data["semester"])
        if commit:
            profile.save()
            parts = profile.full_name.strip().split(None, 1)
            profile.user.first_name = parts[0][:150] if parts else ""
            profile.user.last_name = parts[1][:150] if len(parts) > 1 else ""
            profile.user.save(update_fields=["first_name", "last_name"])
        return profile
