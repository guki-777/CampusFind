"""Service functions for creating in-app notifications and matching lost/found items."""

from django.db.models import Q

from .models import Notification, NotificationType


def create_notification(
    *,
    recipient,
    notification_type: str,
    title: str,
    message: str,
    link: str = "",
) -> Notification:
    """Create and persist a single in-app notification."""
    return Notification.objects.create(
        recipient=recipient,
        notification_type=notification_type,
        title=title[:150],
        message=message,
        link=link[:255],
    )


def notify_potential_matches_for_found_item(found_item) -> int:
    """
    When a FoundItem is reported, notify owners of active LostItems
    in the same category that share meaningful keywords.
    """
    from items.models import ItemStatus, LostItem

    keywords = [w.strip().lower() for w in found_item.item_name.split() if len(w.strip()) >= 3]
    candidates = LostItem.objects.filter(
        category=found_item.category,
        status=ItemStatus.ACTIVE,
        is_approved=True,
    ).exclude(reporter=found_item.reporter)

    if keywords:
        q = Q()
        for kw in keywords[:5]:
            q |= Q(item_name__icontains=kw) | Q(description__icontains=kw)
        matched = candidates.filter(q)[:10]
    else:
        matched = candidates[:5]

    count = 0
    for lost in matched:
        create_notification(
            recipient=lost.reporter,
            notification_type=NotificationType.ITEM_MATCH,
            title=f"Potential match found: {found_item.item_name}",
            message=(
                f"A found {found_item.category.name.lower()} item ('{found_item.item_name}') "
                f"was reported near {found_item.found_location}. Review it to see if it matches your lost '{lost.item_name}'."
            ),
            link=found_item.get_absolute_url(),
        )
        count += 1
    return count


def notify_potential_matches_for_lost_item(lost_item) -> int:
    """
    When a LostItem is reported, notify the reporter about existing active FoundItems
    in the same category with overlapping keywords.
    """
    from items.models import FoundItem, ItemStatus

    keywords = [w.strip().lower() for w in lost_item.item_name.split() if len(w.strip()) >= 3]
    candidates = FoundItem.objects.filter(
        category=lost_item.category,
        status=ItemStatus.ACTIVE,
        is_approved=True,
    ).exclude(reporter=lost_item.reporter)

    if keywords:
        q = Q()
        for kw in keywords[:5]:
            q |= Q(item_name__icontains=kw) | Q(description__icontains=kw)
        matched = candidates.filter(q)[:5]
    else:
        matched = candidates[:3]

    count = 0
    for found in matched:
        create_notification(
            recipient=lost_item.reporter,
            notification_type=NotificationType.ITEM_MATCH,
            title=f"Possible match already listed: {found.item_name}",
            message=(
                f"Someone already reported finding '{found.item_name}' near {found.found_location}. "
                f"Check the listing and submit a claim if it belongs to you."
            ),
            link=found.get_absolute_url(),
        )
        count += 1
    return count
