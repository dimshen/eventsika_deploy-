"""Vues EventSika : organizer reservations."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.db import transaction
from django.db.models import F
from ..models import Ticket, Reservation, Payment, ElectronicTicket
from django.utils import timezone


@login_required
def organizer_reservations(request):

    if request.user.role != "organizer":
        return redirect("events:home")

    reservations = (
        Reservation.objects
        .filter(ticket__event__organizer=request.user)
        .select_related(
            "user",
            "ticket",
            "ticket__event"
        )
        .prefetch_related("payments")
        .order_by("-id")
    )

    context = {
        "dashboard_page": "reservations",
        "reservations": reservations,

        "total_reservations": reservations.count(),

        "pending_count": reservations.filter(
            status=Reservation.Status.PENDING
        ).count(),

        "confirmed_count": reservations.filter(
            status=Reservation.Status.CONFIRMED
        ).count(),

        "cancelled_count": reservations.filter(
            status=Reservation.Status.CANCELLED
        ).count(),
    }

    return render(
        request,
        "pages/organizer/reservations/list.html",
        context
    )


@login_required
@require_POST
def organizer_reservation_confirm(request, reservation_id):

    if request.user.role != "organizer":
        return redirect("events:home")

    with transaction.atomic():

        reservation = get_object_or_404(
            Reservation.objects.select_for_update(),
            id=reservation_id,
            ticket__event__organizer=request.user
        )

        # 1. Vérifier le statut de la réservation
        if reservation.status != Reservation.Status.PENDING:

            messages.error(
                request,
                "Seules les réservations en attente peuvent être confirmées."
            )

        # 2. Vérifier le paiement pour les billets payants
        elif (
            reservation.amount > 0
            and not reservation.payments.filter(
                status=Payment.Status.CONFIRMED,
                amount=reservation.amount
            ).exists()
        ):

            messages.error(
                request,
                "Impossible de confirmer cette réservation : "
                "aucun paiement validé correspondant au montant."
            )

        # 3. Confirmer la réservation
        else:

            reservation.status = Reservation.Status.CONFIRMED
            reservation.save(update_fields=["status"])
            ElectronicTicket.objects.get_or_create(reservation=reservation)

            messages.success(
                request,
                "La réservation a été confirmée."
            )

    return redirect("events:organizer_reservations")


@login_required
@require_POST
def organizer_reservation_cancel(request, reservation_id):

    if request.user.role != "organizer":
        return redirect("events:home")

    with transaction.atomic():

        reservation = get_object_or_404(
            Reservation.objects.select_for_update(),
            id=reservation_id,
            ticket__event__organizer=request.user
        )

        if reservation.status == Reservation.Status.CANCELLED:
            messages.warning(
                request,
                "Cette réservation est déjà annulée."
            )

        elif reservation.payments.filter(status=Payment.Status.CONFIRMED).exists():
            messages.error(request, "Annulation organisateur avec paiement : traitement manuel requis. Aucun stock ni paiement n’a été modifié.")
        else:
            # Libérer les places réservées
            updated = Ticket.objects.filter(
                pk=reservation.ticket_id,
                quantity_sold__gte=reservation.quantity
            ).update(
                quantity_sold=F("quantity_sold") - reservation.quantity
            )

            if not updated:
                messages.error(
                    request,
                    "Impossible de rétablir le stock des billets."
                )
            else:
                reservation.status = Reservation.Status.CANCELLED
                reservation.cancelled_at = timezone.now()
                reservation.save(update_fields=["status", "cancelled_at"])

                messages.success(
                    request,
                    "Réservation annulée et billets remis en stock."
                )

    return redirect("events:organizer_reservations")
