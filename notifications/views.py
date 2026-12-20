"""Views for listing and managing in-app notifications."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Notification


@login_required
def notification_list_view(request):
    filter_mode = request.GET.get("filter", "all")
    qs = Notification.objects.filter(recipient=request.user).order_by("-created_at")
    if filter_mode == "unread":
        qs = qs.filter(is_read=False)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    unread_count = Notification.objects.filter(recipient=request.user, is_read=False).count()

    return render(
        request,
        "notifications/notification_list.html",
        {
            "page_obj": page_obj,
            "notifications_list": page_obj.object_list,
            "filter_mode": filter_mode,
            "unread_count": unread_count,
        },
    )


@login_required
@require_POST
def mark_notification_read_view(request, pk: int):
    notif = get_object_or_404(Notification, pk=pk, recipient=request.user)
    if not notif.is_read:
        notif.is_read = True
        notif.read_at = timezone.now()
        notif.save(update_fields=["is_read", "read_at", "updated_at"])

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        unread = Notification.objects.filter(recipient=request.user, is_read=False).count()
        return JsonResponse({"ok": True, "unread_count": unread})

    go_to_link = request.POST.get("open_link") == "1"
    if go_to_link and notif.link and notif.link.startswith("/"):
        return redirect(notif.link)
    return redirect("notifications:list")


@login_required
@require_POST
def mark_all_read_view(request):
    Notification.objects.filter(recipient=request.user, is_read=False).update(
        is_read=True, read_at=timezone.now()
    )
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return JsonResponse({"ok": True, "unread_count": 0})
    messages.success(request, "All notifications marked as read.")
    return redirect("notifications:list")
