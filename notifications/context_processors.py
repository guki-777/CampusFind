"""Context processor providing unread notification counts for authenticated users."""

from .models import Notification


def unread_notifications_count(request):
    if getattr(request, "user", None) and request.user.is_authenticated:
        count = Notification.objects.filter(recipient=request.user, is_read=False).count()
        recent = list(
            Notification.objects.filter(recipient=request.user).order_by("-created_at")[:5]
        )
        return {
            "unread_notifications_count": count,
            "recent_navbar_notifications": recent,
        }
    return {
        "unread_notifications_count": 0,
        "recent_navbar_notifications": [],
    }
