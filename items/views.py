"""Views for reporting, browsing, searching, editing, and inspecting items."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from claims.forms import ClaimForm
from claims.models import Claim, ClaimStatus
from config.ratelimit import rate_limit_post
from dashboard.forms import InappropriateReportForm, ItemInquiryForm
from notifications.models import NotificationType
from notifications.services import (
    create_notification,
    notify_potential_matches_for_found_item,
    notify_potential_matches_for_lost_item,
)

from .forms import COMMON_CAMPUS_LOCATIONS, FoundItemForm, LostItemForm
from .models import FoundItem, ItemCategory, ItemStatus, LostItem


def _apply_item_filters(request, queryset, *, date_field: str, location_field: str):
    """Apply search, category, location, date range, status, and sorting filters."""
    q = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()
    location = request.GET.get("location", "").strip()
    date_from = request.GET.get("date_from", "").strip()
    date_to = request.GET.get("date_to", "").strip()
    status_filter = request.GET.get("status", "").strip()
    sort = request.GET.get("sort", "newest").strip()

    if q:
        queryset = queryset.filter(
            Q(item_name__icontains=q)
            | Q(description__icontains=q)
            | Q(**{f"{location_field}__icontains": q})
            | Q(category__name__icontains=q)
        )

    if category_slug:
        queryset = queryset.filter(category__slug=category_slug)

    if location:
        queryset = queryset.filter(**{f"{location_field}__icontains": location})

    if date_from:
        queryset = queryset.filter(**{f"{date_field}__gte": date_from})

    if date_to:
        queryset = queryset.filter(**{f"{date_field}__lte": date_to})

    if status_filter in {ItemStatus.ACTIVE, ItemStatus.CLAIMED, ItemStatus.RETURNED}:
        queryset = queryset.filter(status=status_filter)

    sort_map = {
        "newest": "-created_at",
        "oldest": "created_at",
        "date_desc": f"-{date_field}",
        "name_asc": "item_name",
    }
    queryset = queryset.order_by(sort_map.get(sort, "-created_at"))
    return queryset, {
        "q": q,
        "category": category_slug,
        "location": location,
        "date_from": date_from,
        "date_to": date_to,
        "status": status_filter,
        "sort": sort,
    }


def lost_items_list(request):
    base_qs = (
        LostItem.objects.select_related("category", "reporter", "reporter__profile")
        .filter(is_approved=True)
        .exclude(status__in=[ItemStatus.REMOVED, ItemStatus.FLAGGED])
    )
    filtered_qs, filters = _apply_item_filters(
        request, base_qs, date_field="date_lost", location_field="last_seen_location"
    )
    paginator = Paginator(filtered_qs, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    locations = (
        LostItem.objects.filter(is_approved=True)
        .exclude(status__in=[ItemStatus.REMOVED, ItemStatus.FLAGGED])
        .values_list("last_seen_location", flat=True)
        .distinct()
        .order_by("last_seen_location")
    )

    return render(
        request,
        "items/lost_list.html",
        {
            "page_obj": page_obj,
            "items_list": page_obj.object_list,
            "categories": ItemCategory.objects.filter(is_active=True),
            "locations": locations,
            "filters": filters,
            "total_count": filtered_qs.count(),
        },
    )


def found_items_list(request):
    base_qs = (
        FoundItem.objects.select_related("category", "reporter", "reporter__profile")
        .filter(is_approved=True)
        .exclude(status__in=[ItemStatus.REMOVED, ItemStatus.FLAGGED])
    )
    filtered_qs, filters = _apply_item_filters(
        request, base_qs, date_field="date_found", location_field="found_location"
    )
    paginator = Paginator(filtered_qs, 9)
    page_obj = paginator.get_page(request.GET.get("page"))

    locations = (
        FoundItem.objects.filter(is_approved=True)
        .exclude(status__in=[ItemStatus.REMOVED, ItemStatus.FLAGGED])
        .values_list("found_location", flat=True)
        .distinct()
        .order_by("found_location")
    )

    return render(
        request,
        "items/found_list.html",
        {
            "page_obj": page_obj,
            "items_list": page_obj.object_list,
            "categories": ItemCategory.objects.filter(is_active=True),
            "locations": locations,
            "filters": filters,
            "total_count": filtered_qs.count(),
        },
    )


def search_redirect_view(request):
    """Unified search entry point from landing page."""
    item_scope = request.GET.get("scope", "lost")
    q = request.GET.get("q", "").strip()
    target = "items:found_list" if item_scope == "found" else "items:lost_list"
    if q:
        return redirect(f"{redirect(target).url}?q={q}")
    return redirect(target)


@login_required
@rate_limit_post("report_lost", max_attempts=15, window_seconds=600)
def report_lost_item(request):
    if request.method == "POST":
        form = LostItemForm(request.POST, request.FILES)
        if form.is_valid():
            lost_item = form.save(commit=False)
            lost_item.reporter = request.user
            lost_item.save()
            match_count = notify_potential_matches_for_lost_item(lost_item)
            msg = f"Lost item '{lost_item.item_name}' has been reported."
            if match_count:
                msg += f" We found {match_count} potential match(es) — check your notifications!"
            messages.success(request, msg)
            return redirect(lost_item.get_absolute_url())
    else:
        form = LostItemForm()

    return render(
        request,
        "items/report_lost.html",
        {"form": form, "campus_locations": COMMON_CAMPUS_LOCATIONS},
    )


@login_required
@rate_limit_post("report_found", max_attempts=15, window_seconds=600)
def report_found_item(request):
    if request.method == "POST":
        form = FoundItemForm(request.POST, request.FILES)
        if form.is_valid():
            found_item = form.save(commit=False)
            found_item.reporter = request.user
            found_item.save()
            notified_count = notify_potential_matches_for_found_item(found_item)
            msg = f"Found item '{found_item.item_name}' is now listed."
            if notified_count:
                msg += f" {notified_count} student(s) with matching lost reports were notified."
            messages.success(request, msg)
            return redirect(found_item.get_absolute_url())
    else:
        form = FoundItemForm()

    return render(
        request,
        "items/report_found.html",
        {"form": form, "campus_locations": COMMON_CAMPUS_LOCATIONS},
    )


def _get_item_or_404(item_type: str, pk: int):
    if item_type == "lost":
        return get_object_or_404(
            LostItem.objects.select_related("category", "reporter", "reporter__profile"), pk=pk
        )
    if item_type == "found":
        return get_object_or_404(
            FoundItem.objects.select_related("category", "reporter", "reporter__profile"), pk=pk
        )
    raise Http404("Unknown item type.")


def item_detail_view(request, item_type: str, pk: int):
    item = _get_item_or_404(item_type, pk)
    is_owner = request.user.is_authenticated and item.reporter_id == request.user.pk
    is_admin = request.user.is_authenticated and request.user.is_staff

    if not item.is_visible and not (is_owner or is_admin):
        raise Http404("This listing is no longer publicly available.")

    user_claim = None
    approved_claim = None
    incoming_claims = []
    potential_matches = []

    if item_type == "found":
        claims_qs = item.claims.select_related("claimant", "claimant__profile")
        opposite_qs = FoundItem.objects.none()
        if is_owner or is_admin:
            potential_matches = (
                LostItem.objects.filter(
                    category=item.category, status=ItemStatus.ACTIVE, is_approved=True
                )
                .exclude(reporter=item.reporter)
                .order_by("-created_at")[:4]
            )
    else:
        claims_qs = item.claims.select_related("claimant", "claimant__profile")
        if is_owner or is_admin:
            potential_matches = (
                FoundItem.objects.filter(
                    category=item.category, status=ItemStatus.ACTIVE, is_approved=True
                )
                .exclude(reporter=item.reporter)
                .order_by("-created_at")[:4]
            )

    approved_claim = claims_qs.filter(status=ClaimStatus.APPROVED).first()

    if request.user.is_authenticated:
        user_claim = claims_qs.filter(claimant=request.user).first()
        if is_owner or is_admin:
            incoming_claims = list(claims_qs)

    # Privacy protection: only reveal handover contact details to owner, staff, or approved claimant
    can_view_handover_contact = bool(
        is_owner
        or is_admin
        or (
            request.user.is_authenticated
            and approved_claim
            and approved_claim.claimant_id == request.user.pk
        )
    )

    can_claim = (
        request.user.is_authenticated
        and not is_owner
        and item.status == ItemStatus.ACTIVE
        and (user_claim is None or user_claim.status == ClaimStatus.REJECTED)
    )

    return render(
        request,
        "items/item_detail.html",
        {
            "item": item,
            "item_type": item_type,
            "is_owner": is_owner,
            "is_admin": is_admin,
            "user_claim": user_claim,
            "approved_claim": approved_claim,
            "incoming_claims": incoming_claims,
            "can_view_handover_contact": can_view_handover_contact,
            "can_claim": can_claim,
            "claim_form": ClaimForm(),
            "inquiry_form": ItemInquiryForm(),
            "flag_form": InappropriateReportForm(),
            "potential_matches": potential_matches,
        },
    )


@login_required
def edit_lost_item(request, pk: int):
    item = get_object_or_404(LostItem, pk=pk)
    if item.reporter_id != request.user.pk and not request.user.is_staff:
        raise PermissionDenied("You can only edit your own lost item reports.")

    if request.method == "POST":
        form = LostItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, f"Updated '{item.item_name}'.")
            return redirect(item.get_absolute_url())
    else:
        form = LostItemForm(instance=item)

    return render(
        request,
        "items/edit_lost.html",
        {"form": form, "item": item, "campus_locations": COMMON_CAMPUS_LOCATIONS},
    )


@login_required
def edit_found_item(request, pk: int):
    item = get_object_or_404(FoundItem, pk=pk)
    if item.reporter_id != request.user.pk and not request.user.is_staff:
        raise PermissionDenied("You can only edit your own found item reports.")

    if request.method == "POST":
        form = FoundItemForm(request.POST, request.FILES, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, f"Updated '{item.item_name}'.")
            return redirect(item.get_absolute_url())
    else:
        form = FoundItemForm(instance=item)

    return render(
        request,
        "items/edit_found.html",
        {"form": form, "item": item, "campus_locations": COMMON_CAMPUS_LOCATIONS},
    )


@login_required
@require_POST
def delete_item_view(request, item_type: str, pk: int):
    item = _get_item_or_404(item_type, pk)
    if item.reporter_id != request.user.pk and not request.user.is_staff:
        raise PermissionDenied("You can only delete your own reports.")
    title = item.item_name
    item.delete()
    messages.success(request, f"Report '{title}' has been deleted.")
    return redirect("items:my_reports")


@login_required
@require_POST
def mark_item_returned_view(request, item_type: str, pk: int):
    item = _get_item_or_404(item_type, pk)
    if item.reporter_id != request.user.pk and not request.user.is_staff:
        raise PermissionDenied("Only the report owner or an administrator can update report status.")

    if item.status == ItemStatus.RETURNED:
        messages.info(request, "This item is already marked as returned.")
        return redirect(item.get_absolute_url())

    item.status = ItemStatus.RETURNED
    item.save(update_fields=["status", "updated_at"])

    # Notify any approved claimant
    approved = item.claims.filter(status=ClaimStatus.APPROVED).select_related("claimant").first()
    if approved:
        create_notification(
            recipient=approved.claimant,
            notification_type=NotificationType.STATUS_CHANGE,
            title=f"Item marked as returned: {item.item_name}",
            message=f"'{item.item_name}' has been marked as returned by the reporter. Thank you for using CampusFind!",
            link=item.get_absolute_url(),
        )

    messages.success(request, f"'{item.item_name}' has been marked as Returned!")
    return redirect(item.get_absolute_url())


@login_required
def my_reports_view(request):
    lost_reports = (
        LostItem.objects.filter(reporter=request.user)
        .select_related("category")
        .annotate(claim_count=Count("claims"))
        .order_by("-created_at")
    )
    found_reports = (
        FoundItem.objects.filter(reporter=request.user)
        .select_related("category")
        .annotate(claim_count=Count("claims"))
        .order_by("-created_at")
    )
    return render(
        request,
        "items/my_reports.html",
        {
            "lost_reports": lost_reports,
            "found_reports": found_reports,
        },
    )
