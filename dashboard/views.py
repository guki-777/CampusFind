"""Views for landing page, user dashboard, custom admin dashboard, contact, and moderation."""

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from claims.models import Claim, ClaimStatus
from config.ratelimit import rate_limit_post
from items.models import FoundItem, ItemCategory, ItemStatus, LostItem
from notifications.models import Notification, NotificationType
from notifications.services import create_notification

from .forms import CategoryForm, ContactMessageForm, InappropriateReportForm, ItemInquiryForm
from .models import ContactMessage, FlagStatus, InappropriateReport

User = get_user_model()


def landing_view(request):
    recent_lost = list(
        LostItem.objects.select_related("category", "reporter", "reporter__profile")
        .filter(is_approved=True, status=ItemStatus.ACTIVE)
        .order_by("-created_at")[:3]
    )
    recent_found = list(
        FoundItem.objects.select_related("category", "reporter", "reporter__profile")
        .filter(is_approved=True, status=ItemStatus.ACTIVE)
        .order_by("-created_at")[:3]
    )

    # Interleave recent lost and found items cleanly
    recent_items = []
    for i in range(max(len(recent_lost), len(recent_found))):
        if i < len(recent_lost):
            recent_items.append(recent_lost[i])
        if i < len(recent_found):
            recent_items.append(recent_found[i])

    total_lost = LostItem.objects.filter(is_approved=True).exclude(status=ItemStatus.REMOVED).count()
    total_found = FoundItem.objects.filter(is_approved=True).exclude(status=ItemStatus.REMOVED).count()
    returned_items = (
        LostItem.objects.filter(status=ItemStatus.RETURNED).count()
        + FoundItem.objects.filter(status=ItemStatus.RETURNED).count()
    )
    total_students = User.objects.filter(is_active=True).count()
    categories = ItemCategory.objects.filter(is_active=True)[:9]

    return render(
        request,
        "landing.html",
        {
            "recent_items": recent_items[:6],
            "categories": categories,
            "stats": {
                "total_reports": total_lost + total_found,
                "active_listings": (
                    LostItem.objects.filter(status=ItemStatus.ACTIVE, is_approved=True).count()
                    + FoundItem.objects.filter(status=ItemStatus.ACTIVE, is_approved=True).count()
                ),
                "returned_items": returned_items,
                "total_students": total_students,
            },
        },
    )


@login_required
def user_dashboard_view(request):
    user = request.user
    user_lost = LostItem.objects.filter(reporter=user).select_related("category")
    user_found = FoundItem.objects.filter(reporter=user).select_related("category")

    total_lost = user_lost.count()
    total_found = user_found.count()
    active_reports = (
        user_lost.filter(status=ItemStatus.ACTIVE).count()
        + user_found.filter(status=ItemStatus.ACTIVE).count()
    )
    returned_items = (
        user_lost.filter(status=ItemStatus.RETURNED).count()
        + user_found.filter(status=ItemStatus.RETURNED).count()
    )

    my_claims = Claim.objects.filter(claimant=user).select_related("found_item", "lost_item")
    incoming_pending_claims = Claim.objects.filter(
        Q(found_item__reporter=user) | Q(lost_item__reporter=user),
        status=ClaimStatus.PENDING,
    ).count()

    recent_notifications = Notification.objects.filter(recipient=user).order_by("-created_at")[:5]
    unread_count = Notification.objects.filter(recipient=user, is_read=False).count()

    recent_lost = list(user_lost.order_by("-created_at")[:4])
    recent_found = list(user_found.order_by("-created_at")[:4])
    recent_reports = sorted(recent_lost + recent_found, key=lambda x: x.created_at, reverse=True)[:5]

    # Category distribution for dashboard visualization (across platform active items)
    category_stats = []
    max_cat_count = 1
    for cat in ItemCategory.objects.filter(is_active=True):
        c_count = (
            LostItem.objects.filter(category=cat, is_approved=True).exclude(status=ItemStatus.REMOVED).count()
            + FoundItem.objects.filter(category=cat, is_approved=True).exclude(status=ItemStatus.REMOVED).count()
        )
        if c_count > 0:
            category_stats.append({"name": cat.name, "count": c_count, "icon": cat.icon})
            max_cat_count = max(max_cat_count, c_count)

    for row in category_stats:
        row["pct"] = round((row["count"] / max_cat_count) * 100)

    platform_total = (
        LostItem.objects.filter(is_approved=True).exclude(status=ItemStatus.REMOVED).count()
        + FoundItem.objects.filter(is_approved=True).exclude(status=ItemStatus.REMOVED).count()
    )
    platform_returned = (
        LostItem.objects.filter(status=ItemStatus.RETURNED).count()
        + FoundItem.objects.filter(status=ItemStatus.RETURNED).count()
    )
    recovery_rate = round((platform_returned / platform_total) * 100) if platform_total else 0

    return render(
        request,
        "dashboard/user_dashboard.html",
        {
            "stats": {
                "total_lost": total_lost,
                "total_found": total_found,
                "active_reports": active_reports,
                "returned_items": returned_items,
                "incoming_pending_claims": incoming_pending_claims,
                "my_claims_count": my_claims.count(),
                "unread_count": unread_count,
                "recovery_rate": recovery_rate,
            },
            "recent_reports": recent_reports,
            "recent_claims": my_claims.order_by("-created_at")[:4],
            "recent_notifications": recent_notifications,
            "category_stats": sorted(category_stats, key=lambda x: x["count"], reverse=True)[:6],
        },
    )


@rate_limit_post("contact", max_attempts=8, window_seconds=600)
def contact_view(request):
    initial = {}
    if request.user.is_authenticated:
        profile = getattr(request.user, "profile", None)
        initial = {
            "name": profile.full_name if profile else request.user.get_full_name() or request.user.username,
            "email": request.user.email,
        }

    if request.method == "POST":
        form = ContactMessageForm(request.POST)
        if form.is_valid():
            msg_obj = form.save(commit=False)
            if request.user.is_authenticated:
                msg_obj.user = request.user
            msg_obj.save()
            messages.success(
                request,
                "Your message has been sent to the CampusFind support desk. We'll respond via email shortly.",
            )
            return redirect("dashboard:contact")
    else:
        form = ContactMessageForm(initial=initial)

    return render(request, "contact.html", {"form": form})


@login_required
@require_POST
@rate_limit_post("inquiry", max_attempts=12, window_seconds=600)
def send_item_inquiry_view(request, item_type: str, pk: int):
    if item_type == "lost":
        item = get_object_or_404(LostItem, pk=pk)
    elif item_type == "found":
        item = get_object_or_404(FoundItem, pk=pk)
    else:
        raise Http404("Invalid item type.")

    if item.reporter_id == request.user.pk:
        messages.info(request, "You are the reporter of this listing.")
        return redirect(item.get_absolute_url())

    form = ItemInquiryForm(request.POST)
    if form.is_valid():
        inquiry = form.save(commit=False)
        inquiry.sender = request.user
        if item_type == "lost":
            inquiry.lost_item = item
        else:
            inquiry.found_item = item
        inquiry.save()

        sender_label = (
            request.user.profile.public_display_name
            if hasattr(request.user, "profile")
            else request.user.username
        )
        create_notification(
            recipient=item.reporter,
            notification_type=NotificationType.ITEM_INQUIRY,
            title=f"Message about '{item.item_name}'",
            message=f"{sender_label} wrote: \"{inquiry.message}\"",
            link=item.get_absolute_url(),
        )
        messages.success(
            request,
            "Your message was delivered securely via in-app notifications without exposing personal contact details.",
        )
    else:
        for err in form.errors.values():
            messages.error(request, err[0])

    return redirect(item.get_absolute_url())


@login_required
@require_POST
@rate_limit_post("flag_listing", max_attempts=8, window_seconds=600)
def flag_listing_view(request, item_type: str, pk: int):
    if item_type == "lost":
        item = get_object_or_404(LostItem, pk=pk)
        existing = InappropriateReport.objects.filter(
            reporter=request.user, lost_item=item, status=FlagStatus.OPEN
        ).exists()
    elif item_type == "found":
        item = get_object_or_404(FoundItem, pk=pk)
        existing = InappropriateReport.objects.filter(
            reporter=request.user, found_item=item, status=FlagStatus.OPEN
        ).exists()
    else:
        raise Http404("Invalid item type.")

    if existing:
        messages.info(request, "You have already flagged this listing for administrator review.")
        return redirect(item.get_absolute_url())

    form = InappropriateReportForm(request.POST)
    if form.is_valid():
        flag = form.save(commit=False)
        flag.reporter = request.user
        if item_type == "lost":
            flag.lost_item = item
        else:
            flag.found_item = item
        flag.save()
        messages.success(
            request,
            "Thank you. This listing has been reported to campus administrators for review.",
        )
    else:
        messages.error(request, "Please select a valid reason to report this listing.")

    return redirect(item.get_absolute_url())


@login_required
def admin_dashboard_view(request):
    if not request.user.is_staff:
        raise PermissionDenied("Administrator access required.")

    active_tab = request.GET.get("tab", "overview")

    lost_items = LostItem.objects.select_related("category", "reporter", "reporter__profile").order_by("-created_at")
    found_items = FoundItem.objects.select_related("category", "reporter", "reporter__profile").order_by("-created_at")
    claims = Claim.objects.select_related(
        "claimant", "claimant__profile", "found_item", "lost_item", "reviewer"
    ).order_by("-created_at")
    users = User.objects.select_related("profile").order_by("-date_joined")
    categories = ItemCategory.objects.annotate(
        lost_total=Count("lostitems", distinct=True),
        found_total=Count("founditems", distinct=True),
    ).order_by("name")
    flags = InappropriateReport.objects.select_related(
        "reporter", "lost_item", "found_item", "reviewed_by"
    ).order_by("-created_at")
    contact_messages = ContactMessage.objects.order_by("-created_at")

    stats = {
        "total_users": users.count(),
        "total_lost": lost_items.count(),
        "total_found": found_items.count(),
        "returned_total": (
            lost_items.filter(status=ItemStatus.RETURNED).count()
            + found_items.filter(status=ItemStatus.RETURNED).count()
        ),
        "pending_claims": claims.filter(status=ClaimStatus.PENDING).count(),
        "approved_claims": claims.filter(status=ClaimStatus.APPROVED).count(),
        "open_flags": flags.filter(status=FlagStatus.OPEN).count(),
        "unresolved_contacts": contact_messages.filter(is_resolved=False).count(),
    }

    return render(
        request,
        "dashboard/admin_dashboard.html",
        {
            "active_tab": active_tab,
            "stats": stats,
            "lost_items": lost_items[:50],
            "found_items": found_items[:50],
            "claims": claims[:50],
            "users": users[:50],
            "categories": categories,
            "flags": flags[:50],
            "contact_messages": contact_messages[:50],
            "category_form": CategoryForm(),
        },
    )


@login_required
@require_POST
def admin_moderate_item_view(request, item_type: str, pk: int):
    if not request.user.is_staff:
        raise PermissionDenied("Administrator access required.")

    if item_type == "lost":
        item = get_object_or_404(LostItem, pk=pk)
    elif item_type == "found":
        item = get_object_or_404(FoundItem, pk=pk)
    else:
        raise Http404("Invalid item type.")

    action = request.POST.get("action", "")
    if action == "approve":
        item.is_approved = True
        if item.status in {ItemStatus.FLAGGED, ItemStatus.REMOVED}:
            item.status = ItemStatus.ACTIVE
        item.save(update_fields=["is_approved", "status", "updated_at"])
        messages.success(request, f"Listing '{item.item_name}' approved and active.")
    elif action == "reject":
        item.is_approved = False
        item.status = ItemStatus.FLAGGED
        item.save(update_fields=["is_approved", "status", "updated_at"])
        create_notification(
            recipient=item.reporter,
            notification_type=NotificationType.ADMIN_ALERT,
            title=f"Listing placed under review: {item.item_name}",
            message="An administrator flagged your listing for review. Please contact help desk if needed.",
            link=item.get_absolute_url(),
        )
        messages.warning(request, f"Listing '{item.item_name}' marked as suspicious / under review.")
    elif action == "remove":
        item.is_approved = False
        item.status = ItemStatus.REMOVED
        item.save(update_fields=["is_approved", "status", "updated_at"])
        create_notification(
            recipient=item.reporter,
            notification_type=NotificationType.ADMIN_ALERT,
            title=f"Listing removed: {item.item_name}",
            message="Your listing was removed by a campus administrator for policy compliance.",
        )
        messages.info(request, f"Listing '{item.item_name}' removed from public view.")

    return redirect(f"{redirect('dashboard:admin_dashboard').url}?tab=reports")


@login_required
@require_POST
def admin_resolve_flag_view(request, pk: int):
    if not request.user.is_staff:
        raise PermissionDenied("Administrator access required.")

    flag = get_object_or_404(InappropriateReport, pk=pk)
    action = request.POST.get("action", "")
    item = flag.target_item

    if action == "remove_item" and item:
        item.is_approved = False
        item.status = ItemStatus.REMOVED
        item.save(update_fields=["is_approved", "status", "updated_at"])
        flag.status = FlagStatus.ACTION_TAKEN
        flag.reviewed_by = request.user
        flag.save(update_fields=["status", "reviewed_by", "updated_at"])
        messages.success(request, "Flagged listing removed and report resolved.")
    elif action == "dismiss":
        flag.status = FlagStatus.DISMISSED
        flag.reviewed_by = request.user
        flag.save(update_fields=["status", "reviewed_by", "updated_at"])
        messages.info(request, "Flag dismissed.")

    return redirect(f"{redirect('dashboard:admin_dashboard').url}?tab=flags")


@login_required
@require_POST
def admin_manage_category_view(request):
    if not request.user.is_staff:
        raise PermissionDenied("Administrator access required.")

    action = request.POST.get("action", "create")
    if action == "create":
        form = CategoryForm(request.POST)
        if form.is_valid():
            cat = form.save(commit=False)
            cat.slug = slugify(cat.name)
            cat.save()
            messages.success(request, f"Category '{cat.name}' added.")
        else:
            for err in form.errors.values():
                messages.error(request, err[0])
    elif action == "toggle":
        cat = get_object_or_404(ItemCategory, pk=request.POST.get("category_id"))
        cat.is_active = not cat.is_active
        cat.save(update_fields=["is_active", "updated_at"])
        messages.info(request, f"Category '{cat.name}' is now {'active' if cat.is_active else 'hidden'}.")

    return redirect(f"{redirect('dashboard:admin_dashboard').url}?tab=categories")


@login_required
@require_POST
def admin_toggle_user_view(request, pk: int):
    if not request.user.is_staff:
        raise PermissionDenied("Administrator access required.")

    target_user = get_object_or_404(User, pk=pk)
    if target_user.pk == request.user.pk:
        messages.warning(request, "You cannot deactivate your own active admin account.")
    else:
        target_user.is_active = not target_user.is_active
        target_user.save(update_fields=["is_active"])
        messages.info(
            request,
            f"User '{target_user.username}' is now {'active' if target_user.is_active else 'suspended'}.",
        )
    return redirect(f"{redirect('dashboard:admin_dashboard').url}?tab=users")


@login_required
@require_POST
def admin_resolve_contact_view(request, pk: int):
    if not request.user.is_staff:
        raise PermissionDenied("Administrator access required.")

    msg_obj = get_object_or_404(ContactMessage, pk=pk)
    msg_obj.is_resolved = not msg_obj.is_resolved
    msg_obj.save(update_fields=["is_resolved", "updated_at"])
    messages.success(request, "Contact inquiry status updated.")
    return redirect(f"{redirect('dashboard:admin_dashboard').url}?tab=messages")
