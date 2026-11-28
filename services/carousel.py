"""Éligibilité serveur : une préférence gratuite ne donne jamais accès au hero."""
from django.utils import timezone


def eligible_carousel_events():
    from ..models import Event, OrganizerSubscription
    now = timezone.now()
    subscriptions = OrganizerSubscription.objects.filter(
        starts_at__lte=now, ends_at__gt=now,
        organizer__is_active=True, organizer__role="organizer",
    ).order_by("-ends_at", "-pk")
    active = {}
    for subscription in subscriptions:
        # Même choix de période que le service de quota, en cas de données historiques superposées.
        active.setdefault(subscription.organizer_id, subscription)
    if not active:
        return []
    events = Event.objects.filter(
        organizer_id__in=active, status=Event.Status.PUBLISHED,
        date__gte=timezone.localdate(now),
    ).select_related("category", "organizer").order_by("date", "start_time", "pk")
    result = []
    for event in events:
        if event.is_finished:
            continue
        subscription = active[event.organizer_id]
        if subscription.tier not in {"standard", "vip", "premium"}:
            continue
        event.carousel_tier = subscription.tier
        event.carousel_ends_at = subscription.ends_at
        result.append(event)
    priority = {"premium": 0, "vip": 1, "standard": 2}
    result.sort(key=lambda event: priority[event.carousel_tier])
    return result
