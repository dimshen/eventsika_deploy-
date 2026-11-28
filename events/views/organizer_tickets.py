"""Vues EventSika : organizer tickets."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from ..models import Ticket
from ..forms import TicketForm


@login_required
def organizer_tickets(request):

    if request.user.role != "organizer":
        return redirect("events:home")

    tickets = (
        Ticket.objects
        .filter(event__organizer=request.user)
        .select_related("event")
        .order_by("-id")
    )

    context = {
        "dashboard_page": "tickets",
        "tickets": tickets,
    }

    return render(
        request,
        "pages/organizer/tickets/list.html",
        context
    )


@login_required
def organizer_ticket_create(request):

    # Vérifier que l'utilisateur est organisateur
    if request.user.role != "organizer":
        return redirect("events:home")

    # Initialiser le formulaire
    form = TicketForm(
        request.POST or None,
        organizer=request.user
    )

    # Enregistrer le billet
    if request.method == "POST" and form.is_valid():

        ticket = form.save(commit=False)

        ticket.quantity_sold = 0

        ticket.save()

        messages.success(
            request,
            "Billet créé avec succès !"
        )

        return redirect("events:organizer_tickets")

    # Afficher le formulaire
    context = {
        "dashboard_page": "tickets",
        "form": form,
    }

    return render(
        request,
        "pages/organizer/tickets/create.html",
        context
    )


@login_required
def organizer_ticket_edit(request, ticket_id):

    if request.user.role != "organizer":
        return redirect("events:home")

    ticket = get_object_or_404(
        Ticket,
        id=ticket_id,
        event__organizer=request.user
    )

    form = TicketForm(
        request.POST or None,
        instance=ticket,
        organizer=request.user
    )

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Le billet a été modifié avec succès."
        )

        return redirect("events:organizer_tickets")

    context = {
        "dashboard_page": "tickets",
        "form": form,
        "ticket": ticket,
    }

    return render(
        request,
        "pages/organizer/tickets/edit.html",
        context
    )


@login_required
def organizer_ticket_delete(request, ticket_id):

    if request.user.role != "organizer":
        return redirect("events:home")

    ticket = get_object_or_404(
        Ticket,
        id=ticket_id,
        event__organizer=request.user
    )

    if request.method == "POST":

        if ticket.reservations.exists():
            messages.error(
                request,
                "Impossible de supprimer ce billet : "
                "des réservations y sont associées."
            )
            return redirect("events:organizer_tickets")

        ticket.delete()

        messages.success(
            request,
            "Le billet a été supprimé avec succès."
        )

        return redirect("events:organizer_tickets")

    return render(
        request,
        "pages/organizer/tickets/delete.html",
        {
            "dashboard_page": "tickets",
            "ticket": ticket,
        }
    )
