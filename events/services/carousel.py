"""Hero : événements des organisateurs payants puis gratuits."""

from django.utils import timezone


CAROUSEL_PRIORITY = {
    "premium": 0,
    "vip": 1,
    "standard": 2,
    "free": 3,
}


def eligible_carousel_events():
    from ..models import Event, OrganizerSubscription

    now = timezone.now()

    subscriptions = (
        OrganizerSubscription.objects
        .filter(
            starts_at__lte=now,
            ends_at__gt=now,
            organizer__is_active=True,
            organizer__role="organizer",
        )
        .order_by("-ends_at", "-pk")
    )

    active_subscriptions = {}

    for subscription in subscriptions:
        active_subscriptions.setdefault(
            subscription.organizer_id,
            subscription,
        )

    # Tous les organisateurs actifs, même sans abonnement.
    events = (
        Event.objects
        .filter(
            organizer__is_active=True,
            organizer__role="organizer",
            status=Event.Status.PUBLISHED,
            date__gte=timezone.localdate(now),
        )
        .select_related("category", "organizer")
        .order_by("date", "start_time", "pk")
    )

    result = []

    for event in events:
        if event.is_finished:
            continue

        subscription = active_subscriptions.get(
            event.organizer_id
        )

        if (
            subscription is not None
            and subscription.tier in {"premium", "vip", "standard"}
        ):
            event.carousel_tier = subscription.tier
            event.carousel_ends_at = subscription.ends_at
        else:
            event.carousel_tier = "free"
            event.carousel_ends_at = None

        result.append(event)

    # Premium → VIP → Standard → Gratuit.
    # Tous les événements d’un organisateur restent regroupés.
    # À niveau égal, les organisateurs sont classés par identifiant.
    result.sort(
        key=lambda event: (
            CAROUSEL_PRIORITY[event.carousel_tier],
            event.organizer_id,
        )
    )

    return result