"""Views for submitting, viewing, approving, and rejecting claims."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from config.ratelimit import rate_limit_post
from items.models import FoundItem, ItemStatus, LostItem
from notifications.models import NotificationType
from notifications.services import create_notification

from .forms import ClaimForm
from .models import Claim, ClaimStatus


def _get_claim_target(item_type: str, item_id: int):
    if item_type == "found":
        return get_object_or_404(FoundItem, pk=item_id), "found"
    if item_type == "lost":
        return get_object_or_404(LostItem, pk=item_id), "lost"
    raise Http404("Invalid item type.")


@login_required
@rate_limit_post("submit_claim", max_attempts=10, window_seconds=600)
def submit_claim_view(request, item_type: str, item_id: int):
    item, target_type = _get_claim_target(item_type, item_id)

    if item.reporter_id == request.user.pk:
        messages.error(request, "You cannot submit a claim on your own report.")
        return redirect(item.get_absolute_url())

    if not item.is_visible or item.status != ItemStatus.ACTIVE:
        messages.error(request, "This item is no longer open for new claims.")
        return redirect(item.get_absolute_url())

    existing_active = (
        Claim.objects.filter(claimant=request.user, status__in=[ClaimStatus.PENDING, ClaimStatus.APPROVED])
        .filter(found_item=item if target_type == "found" else None, lost_item=item if target_type == "lost" else None)
        .exists()
    )
    if existing_active:
        messages.warning(request, "You already have an active or approved claim for this item.")
        return redirect(item.get_absolute_url())

    if request.method == "POST":
        form = ClaimForm(request.POST, request.FILES)
        if form.is_valid():
            claim = form.save(commit=False)
            claim.claimant = request.user
            if target_type == "found":
                claim.found_item = item
            else:
                claim.lost_item = item
            claim.status = ClaimStatus.PENDING
            claim.save()

            create_notification(
                recipient=item.reporter,
                notification_type=NotificationType.NEW_CLAIM,
                title=f"New claim submitted for '{item.item_name}'",
                message=(
                    f"{claim.claimant_public_label} submitted a verification claim for '{item.item_name}'. "
                    "Review their proof of ownership before approving."
                ),
                link=item.get_absolute_url(),
            )
            messages.success(
                request,
                "Your claim has been submitted for verification! The reporter will review your proof.",
            )
            return redirect("claims:my_claims")
    else:
        form = ClaimForm()

    return render(
        request,
        "claims/submit_claim.html",
        {
            "form": form,
            "item": item,
            "item_type": target_type,
        },
    )


@login_required
def my_claims_view(request):
    submitted_claims = (
        Claim.objects.filter(claimant=request.user)
        .select_related(
            "found_item",
            "found_item__category",
            "found_item__reporter",
            "found_item__reporter__profile",
            "lost_item",
            "lost_item__category",
            "lost_item__reporter",
            "lost_item__reporter__profile",
        )
        .order_by("-created_at")
    )

    received_claims = (
        Claim.objects.filter(
            Q(found_item__reporter=request.user) | Q(lost_item__reporter=request.user)
        )
        .select_related(
            "claimant",
            "claimant__profile",
            "found_item",
            "found_item__category",
            "lost_item",
            "lost_item__category",
        )
        .order_by("-created_at")
    )

    return render(
        request,
        "claims/my_claims.html",
        {
            "submitted_claims": submitted_claims,
            "received_claims": received_claims,
        },
    )


@login_required
@require_POST
@transaction.atomic
def review_claim_view(request, pk: int):
    claim = get_object_or_404(
        Claim.objects.select_related("claimant", "found_item", "lost_item"),
        pk=pk,
    )
    item = claim.target_item
    if not item:
        raise Http404("Target item not found.")

    if item.reporter_id != request.user.pk and not request.user.is_staff:
        raise PermissionDenied("Only the report owner or an administrator can review claims.")

    decision = request.POST.get("decision", "").strip().lower()
    notes = request.POST.get("decision_notes", "").strip()

    if claim.status != ClaimStatus.PENDING:
        messages.info(request, "This claim has already been reviewed.")
        return redirect(request.POST.get("next") or item.get_absolute_url())

    if decision == "approve":
        claim.status = ClaimStatus.APPROVED
        claim.reviewer = request.user
        claim.decision_notes = notes or "Ownership verified. Proceed with safe campus handover."
        claim.reviewed_at = timezone.now()
        claim.save(update_fields=["status", "reviewer", "decision_notes", "reviewed_at", "updated_at"])

        # Mark item as CLAIMED (not automatically RETURNED until handover is confirmed)
        if item.status == ItemStatus.ACTIVE:
            item.status = ItemStatus.CLAIMED
            item.save(update_fields=["status", "updated_at"])

        # Reject other pending claims on the same item
        other_pending = item.claims.filter(status=ClaimStatus.PENDING).exclude(pk=claim.pk)
        for other in other_pending:
            other.status = ClaimStatus.REJECTED
            other.reviewer = request.user
            other.decision_notes = "Another verified claim was approved for this item."
            other.reviewed_at = timezone.now()
            other.save(update_fields=["status", "reviewer", "decision_notes", "reviewed_at", "updated_at"])
            create_notification(
                recipient=other.claimant,
                notification_type=NotificationType.CLAIM_REJECTED,
                title=f"Claim update for '{item.item_name}'",
                message=other.decision_notes,
                link=item.get_absolute_url(),
            )

        create_notification(
            recipient=claim.claimant,
            notification_type=NotificationType.CLAIM_APPROVED,
            title=f"Claim approved for '{item.item_name}'!",
            message=(
                f"Your claim for '{item.item_name}' was approved. "
                "Open the item page to view safe handover instructions and contact details."
            ),
            link=item.get_absolute_url(),
        )
        messages.success(request, f"Claim #{claim.pk} approved! Handover details are now shared with the claimant.")

    elif decision == "reject":
        claim.status = ClaimStatus.REJECTED
        claim.reviewer = request.user
        claim.decision_notes = notes or "Verification details did not sufficiently match the item."
        claim.reviewed_at = timezone.now()
        claim.save(update_fields=["status", "reviewer", "decision_notes", "reviewed_at", "updated_at"])

        create_notification(
            recipient=claim.claimant,
            notification_type=NotificationType.CLAIM_REJECTED,
            title=f"Claim declined for '{item.item_name}'",
            message=f"Reason: {claim.decision_notes}",
            link=item.get_absolute_url(),
        )
        messages.info(request, f"Claim #{claim.pk} has been rejected.")
    else:
        messages.error(request, "Invalid review action.")

    next_url = request.POST.get("next")
    if next_url and next_url.startswith("/"):
        return redirect(next_url)
    return redirect(item.get_absolute_url())
