"""Vues EventSika : organizer events."""

from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import ValidationError
from ..services.subscriptions import subscription_summary
from django.shortcuts import render, redirect, get_object_or_404
from ..models import Event, Reservation
from ..forms import EventForm


@login_required
def organizer_events(request):

    # Seuls les organisateurs peuvent accéder à cette page
    if request.user.role != "organizer":
        return redirect("events:home")

    # Récupérer uniquement les événements
    # de l'organisateur connecté
    events = (
        Event.objects
        .filter(organizer=request.user)
        .select_related("category")
        .order_by("-created_at")
    )

    context = {
        "dashboard_page": "events",
        "events": events,
    }

    return render(
        request,
        "pages/organizer/events/list.html",
        context
    )


@login_required
def organizer_event_create(request):
    if request.user.role != "organizer" or not request.user.is_active:
        return redirect("events:home")
    summary = subscription_summary(request.user)
    if not summary["can_create"]:
        messages.info(request, "Votre quota de 2 créations gratuites est atteint. Choisissez un abonnement pour continuer.")
        return redirect("events:organizer_subscription")
    form = EventForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        event = form.save(commit=False)
        event.organizer = request.user
        try:
            event.save()
            form.save_m2m()
        except ValidationError as exc:
            form.add_error(None, exc)
        else:
            return redirect("events:organizer_events")
    return render(request, "pages/organizer/events/create.html", {
        "dashboard_page": "events", "form": form, "subscription_summary": summary,
    })


@login_required
def organizer_event_edit(request, event_id):

    # Seuls les organisateurs peuvent accéder
    if request.user.role != "organizer":
        return redirect("events:home")

    # Chercher l'événement
    # ET vérifier qu'il appartient à l'utilisateur connecté
    event = get_object_or_404(
        Event,
        id=event_id,
        organizer=request.user
    )

    if request.method == "POST":

        form = EventForm(
            request.POST,
            request.FILES,
            instance=event
        )

        if form.is_valid():

            try:
                form.save()
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                return redirect("events:organizer_events")

    else:

        form = EventForm(
            instance=event
        )

    context = {
        "dashboard_page": "events",
        "form": form,
        "event": event,
    }

    return render(
        request,
        "pages/organizer/events/edit.html",
        context
    )


@login_required
def organizer_event_delete(request, event_id):

    # Seuls les organisateurs peuvent accéder
    if request.user.role != "organizer":
        return redirect("events:home")

    # L'événement doit appartenir
    # à l'organisateur connecté
    event = get_object_or_404(
        Event,
        id=event_id,
        organizer=request.user
    )

    if request.method == "POST":

        if Reservation.objects.filter(ticket__event=event).exists():
            messages.error(request, "Cet événement possède des réservations. Archivez-le au lieu de le supprimer.")
            return redirect("events:organizer_events")
        event.delete()

        return redirect(
            "events:organizer_events"
        )

    context = {
        "dashboard_page": "events",
        "event": event,
    }

    return render(
        request,
        "pages/organizer/events/delete.html",
        context
    )


@login_required
def organizer_event_detail(request, event_id):

    if request.user.role != "organizer":
        return redirect("events:home")

    event = get_object_or_404(
        Event.objects.select_related("category", "organizer"),
        id=event_id,
        organizer=request.user
    )

    context = {
        "dashboard_page": "events",
        "event": event,
    }

    return render(
        request,
        "pages/organizer/events/detail.html",
        context
    )
