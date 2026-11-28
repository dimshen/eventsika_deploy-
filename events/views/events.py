"""Vues EventSika : events."""

from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from ..models import Event, Category, Favorite
from ..forms import ReservationForm
from .comments import event_comment_context

def event_list(request):

    # Toutes les catégories actives
    categories = Category.objects.filter(
        is_active=True
    ).order_by("name")

    # Événements publiés
    events = (
        Event.objects
        .filter(status=Event.Status.PUBLISHED)
        .select_related("category")
    )

    # ==========================
    # FILTRE PAR CATÉGORIE
    # ==========================

    category_id = request.GET.get("category")

    if category_id and category_id.isdecimal():
        events = events.filter(
            category_id=category_id
        )

    # ==========================
    # RECHERCHE
    # ==========================

    search = request.GET.get("search", "").strip()

    if search:
        events = events.filter(
            name__icontains=search
        )

    # ==========================
    # TRI
    # ==========================

    events = events.order_by("-date")

    # ==========================
    # PAGINATION
    # ==========================

    paginator = Paginator(events, 6)

    page_number = request.GET.get("page")

    page_obj = paginator.get_page(page_number)
    
    favorite_event_ids = set()
    
    if request.user.is_authenticated:
        favorite_event_ids = set(
            Favorite.objects.filter(
                user=request.user
            ).values_list("event_id", flat=True)
        )

    context = {
        "events": page_obj,
        "page_obj": page_obj,
        "categories": categories,
        "selected_category": category_id,
        "search": search,
        "page": "events",
        "favorite_event_ids": favorite_event_ids,
    }

    return render(
        request,
        "pages/events/list.html",
        context
    )


def event_detail(request, event_id):

    event = get_object_or_404(
        Event.objects.select_related(
            "category",
            "organizer"
        ),
        id=event_id,
        status=Event.Status.PUBLISHED
    )

    # Ordre d'affichage des catégories
    tickets = event.tickets.all().order_by(
        "category",
        "price"
    )

    # Regrouper les offres
    tickets_by_category = {
        "standard": [],
        "vip": [],
        "premium": [],
    }

    for ticket in tickets:
        tickets_by_category.setdefault(
            ticket.category, []
        ).append(ticket)

    reservation_form = ReservationForm(event=event)

    context = {
        "event": event,
        "tickets": tickets,
        "tickets_by_category": tickets_by_category,
        "reservation_form": reservation_form,
        "page": "events",
    }

    context.update(event_comment_context(request, event))
    
    return render(
        request,
        "pages/events/detail.html",
        context
    )
