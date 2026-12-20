"""Authentication, registration, and profile views."""

from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from claims.models import Claim
from config.ratelimit import rate_limit_post
from items.models import FoundItem, ItemStatus, LostItem

from .forms import StudentLoginForm, StudentProfileUpdateForm, StudentRegistrationForm
from .models import StudentProfile


@rate_limit_post("register", max_attempts=8, window_seconds=600)
def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:user_dashboard")

    if request.method == "POST":
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f"Welcome to CampusFind, {user.profile.full_name}! Your student account is ready.",
            )
            return redirect("dashboard:user_dashboard")
    else:
        form = StudentRegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


@rate_limit_post("login", max_attempts=12, window_seconds=300)
def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard:user_dashboard")

    next_url = request.GET.get("next") or request.POST.get("next", "")
    if request.method == "POST":
        form = StudentLoginForm(request=request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            if not form.cleaned_data.get("remember_me"):
                request.session.set_expiry(0)
            messages.success(request, f"Welcome back, {user.first_name or user.username}!")
            if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
                return redirect(next_url)
            return redirect("dashboard:user_dashboard")
    else:
        form = StudentLoginForm(request=request)

    return render(request, "accounts/login.html", {"form": form, "next": next_url})


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, "You have been signed out safely.")
    return redirect("dashboard:landing")


@login_required
def profile_view(request):
    profile, _ = StudentProfile.objects.get_or_create(
        user=request.user,
        defaults={
            "full_name": request.user.get_full_name() or request.user.username,
            "college_id": f"ADMIN-{request.user.pk}",
            "department": "Administration",
            "semester": 1,
            "phone_number": "Not provided",
        },
    )

    if request.method == "POST":
        form = StudentProfileUpdateForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("accounts:profile")
    else:
        form = StudentProfileUpdateForm(instance=profile)

    stats = {
        "lost_count": LostItem.objects.filter(reporter=request.user).count(),
        "found_count": FoundItem.objects.filter(reporter=request.user).count(),
        "returned_count": (
            LostItem.objects.filter(reporter=request.user, status=ItemStatus.RETURNED).count()
            + FoundItem.objects.filter(reporter=request.user, status=ItemStatus.RETURNED).count()
        ),
        "claims_count": Claim.objects.filter(claimant=request.user).count(),
    }

    return render(
        request,
        "accounts/profile.html",
        {
            "profile": profile,
            "form": form,
            "stats": stats,
        },
    )
