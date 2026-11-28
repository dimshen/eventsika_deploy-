"""Vues EventSika : reservations."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.db import transaction
from django.db.models import F
from ..models import Event, Ticket, Reservation, ElectronicTicket, Notification
from ..forms import ReservationForm


@login_required
@require_POST
def reserve_ticket(request, event_id):  
    event = get_object_or_404(Event, pk=event_id, status=Event.Status.PUBLISHED, organizer__is_active=True)

    # Bloquer les réservations des événements terminés
    if event.is_finished:
        messages.error(
            request,
            "Cet événement est terminé. Les réservations sont fermées."
        )
        return redirect("events:detail", event_id=event.pk)
    # 2. Valider le formulaire
    form = ReservationForm(
        request.POST,
        event=event
    )

    if not form.is_valid():
        messages.error(
            request,
            "Veuillez vérifier les informations de réservation."
        )
        return redirect(
            "events:detail",
            event_id=event.id
        )

    selected_ticket = form.cleaned_data["ticket"]
    quantity = form.cleaned_data["quantity"]

    # 3. Réserver les places de manière atomique
    with transaction.atomic():

        updated = Ticket.objects.filter(
            pk=selected_ticket.pk,
            event=event,
            quantity__gte=F("quantity_sold") + quantity
        ).update(
            quantity_sold=F("quantity_sold") + quantity
        )

        if not updated:
            messages.error(
                request,
                "Il n'y a plus assez de billets disponibles."
            )
            return redirect(
                "events:detail",
                event_id=event.id
            )

        # 4. Récupérer le billet
        ticket = Ticket.objects.get(
            pk=selected_ticket.pk
        )

        # 5. Calculer le montant côté serveur
        amount = ticket.price * quantity

        # True si le montant est égal à 0 Ar
        is_free = amount == 0

        # 6. Déterminer le statut
        status = (
            Reservation.Status.CONFIRMED
            if is_free
            else Reservation.Status.PENDING
        )

        # 7. Créer la réservation
        reservation = Reservation.objects.create(
            user=request.user,
            ticket=ticket,
            quantity=quantity,
            amount=amount,
            status=status
        )

        # 8. Générer le billet électronique
        # uniquement pour les réservations gratuites
        if is_free:
            ElectronicTicket.objects.get_or_create(
                reservation=reservation
            )

    # 10. Redirection après validation

    if is_free:

        messages.success(
            request,
            "Votre réservation gratuite est confirmée ! "
            "Votre billet électronique est disponible."
        )

        return redirect(
            "events:electronic_ticket",
            reservation_id=reservation.id
        )

    messages.success(
        request,
        "Votre réservation a été enregistrée. "
        "Veuillez maintenant effectuer le paiement."
    )

    return redirect(
        "events:payment_checkout",
        reservation_id=reservation.id
    )


@login_required
def my_reservations(request):

    reservations = (
        Reservation.objects
        .filter(user=request.user)
        .select_related(
            "ticket",
            "ticket__event"
        )
        .prefetch_related("payments")
        .order_by("-id")
    )

    context = {
        "page": "my_reservations",
        "reservations": reservations,
    }

    return render(
        request,
        "pages/reservations/list.html",
        context
    )
