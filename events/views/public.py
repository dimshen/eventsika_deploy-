"""Vues EventSika : public."""

from django.shortcuts import render
from django.db.models import Sum, Count, Q
from django.utils import timezone
from ..models import Event, Category, Ticket, Reservation, Favorite
from ..services.carousel import eligible_carousel_events


def home_views(request):

    today = timezone.localdate()

    # Catégories actives
    categories = Category.objects.filter(
        is_active=True
    ).order_by("name")

    # Un événement par catégorie
    popular_events = []

    for category in categories:

        event = (
            Event.objects
            .filter(
                category=category,
                status=Event.Status.PUBLISHED,
                date__gte=today
            )
            .order_by("date", "start_time")
            .first()
        )

        if event:
            popular_events.append(event)
    # Toutes les catégories actives et leur nombre d'événements
    categories = (
        Category.objects.filter(is_active=True).annotate(
            total_events=Count(
                "events",
                filter=Q(events__status=Event.Status.PUBLISHED)
            )
        ).order_by("name")
    )
    
    featured_events = eligible_carousel_events()
    # Aucune ancienne sélection ne doit contourner l'éligibilité payante.
    featured_event = featured_events[0] if featured_events else None

    favorite_event_ids = set()

    if request.user.is_authenticated:
        favorite_event_ids = set(
            Favorite.objects.filter(
                user=request.user
            ).values_list("event_id", flat=True)
        )
        
    context = {
        "page": "home",
        "featured_event": featured_event,
        "popular_events": popular_events,
        "categories": categories,
        "favorite_event_ids": favorite_event_ids,
        'featured_events': featured_events,
        'carousel_day': timezone.localdate().isoformat()
    }

    return render(
        request,
        "pages/index.html",
        context
    )


def organizer(request):

    # Événements publiés
    events_count = Event.objects.filter(
        status="published"
    ).count()

    # Réservations confirmées
    confirmed_reservations = Reservation.objects.filter(
        status="confirmed"
    )

    reservations_count = confirmed_reservations.count()

    # Places réservées (réservations confirmées)
    participants_count = (
        confirmed_reservations.aggregate(
            total=Sum("quantity")
        )["total"] or 0
    )

    # Places encore disponibles
    tickets = Ticket.objects.filter(
        event__status="published"
    )

    tickets_total = tickets.aggregate(
        total=Sum("quantity")
    )["total"] or 0

    tickets_sold = tickets.aggregate(
        total=Sum("quantity_sold")
    )["total"] or 0

    tickets_available = max(
        tickets_total - tickets_sold, 0
    )

    # Prochain événement publié
    next_event = Event.objects.filter(
        status="published",
        date__gte=timezone.localdate()
    ).order_by("date", "start_time").first()

    context = {
        "page": "organizer",
        "events_count": events_count,
        "reservations_count": reservations_count,
        "tickets_available": tickets_available,
        "participants_count": participants_count,
        "next_event": next_event,
    }

    return render(
        request,
        "pages/events/organizer.html",
        context
    )


def features_list(request):
    context = {"page" : "features"}
    return render(request, "pages/events/features.html", context)


def about(request):
    context = {"page" : "about"}
    return render(request, "pages/events/about.html", context)


def contact(request):
    context = {"page" : "contact"}
    return render(request, "pages/events/contact.html", context)
