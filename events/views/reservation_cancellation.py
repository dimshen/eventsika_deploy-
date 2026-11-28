from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F, Sum, Q
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST

from ..models import Event, Notification, Payment, Reservation, Ticket, ElectronicTicket


def cancellation_deadline(event):
    """Date et heure de début moins cinq jours."""
    start = datetime.combine(event.date, event.start_time)

    if settings.USE_TZ:
        start = timezone.make_aware(
            start,
            timezone.get_default_timezone(),
        )

    return start - timedelta(days=5)


@login_required
@require_POST
def participant_reservation_cancel(request, reservation_id):
    if request.user.role != "participant":
        messages.error(
            request,
            "Cette action est réservée aux participants.",
        )
        return redirect("events:my_reservations")

    if request.POST.get("accept_cancellation") != "yes":
        messages.error(
            request,
            "Veuillez accepter les conditions d’annulation.",
        )
        return redirect("events:my_reservations")

    with transaction.atomic():
        reservation = get_object_or_404(
            Reservation.objects.select_for_update(),
            pk=reservation_id,
            user=request.user,
        )

        # Verrouiller également l’événement pendant la décision.
        event = Event.objects.select_for_update().get(
            pk=reservation.ticket.event_id,
        )

        if reservation.status == Reservation.Status.CANCELLED:
            messages.info(
                request,
                "Cette réservation est déjà annulée.",
            )
            return redirect("events:my_reservations")

        if timezone.now() > cancellation_deadline(event):
            messages.error(
                request,
                "Annulation impossible : la date limite est dépassée. "
                "Vous devez annuler au plus tard cinq jours "
                "avant le début de l’événement.",
            )
            return redirect("events:my_reservations")

        if ElectronicTicket.objects.filter(reservation=reservation).filter(
            Q(is_used=True)
            | Q(checked_in_count__gt=0)
        ).exists():
            messages.error(request, "Un billet déjà utilisé ne peut pas être annulé.")
            return redirect("events:my_reservations")

        paid_amount = (
            Payment.objects
            .filter(
                reservation=reservation,
                status=Payment.Status.CONFIRMED,
            )
            .aggregate(total=Sum("amount"))["total"]
            or Decimal("0.00")
        )

        refund_amount = (
            paid_amount * Decimal("0.50")
        ).quantize(
            Decimal("0.01"),
            rounding=ROUND_HALF_UP,
        )

        restored = Ticket.objects.filter(
            pk=reservation.ticket_id,
            quantity_sold__gte=reservation.quantity,
        ).update(
            quantity_sold=F("quantity_sold") - reservation.quantity,
        )

        if not restored:
            messages.error(
                request,
                "Le stock présente une incohérence. "
                "Votre réservation n’a pas été annulée. "
                "Contactez l’organisateur.",
            )
            return redirect("events:my_reservations")

        reservation.status = Reservation.Status.CANCELLED
        reservation.cancelled_at = timezone.now()
        reservation.refund_amount = refund_amount
        reservation.refund_status = (
            Reservation.RefundStatus.PENDING
            if refund_amount > 0
            else Reservation.RefundStatus.NONE
        )

        reservation.save(update_fields=[
            "status",
            "cancelled_at",
            "refund_amount",
            "refund_status",
        ])

        Notification.objects.create(
            user=event.organizer,
            title="Réservation annulée par le participant",
            message=(
                f"La réservation #{reservation.pk} pour "
                f"« {event.name} » a été annulée. "
                f"Montant à rembourser : {refund_amount} Ar."
            ),
        )

    messages.success(
        request,
        (
            f"Réservation annulée. L’organisateur doit vous "
            f"rembourser {refund_amount} Ar."
            if refund_amount > 0
            else "Réservation annulée. Aucun paiement confirmé "
                 "ne donne lieu à un remboursement."
        ),
    )

    return redirect("events:my_reservations")


@login_required
@require_POST
def organizer_refund_complete(request, reservation_id):
    if request.user.role != "organizer":
        return redirect("events:home")

    reference = request.POST.get("refund_reference", "").strip()

    if not reference or len(reference) > 100:
        messages.error(
            request,
            "Indiquez une référence de remboursement "
            "de 100 caractères maximum.",
        )
        return redirect("events:organizer_reservations")

    with transaction.atomic():
        reservation = get_object_or_404(
            Reservation.objects.select_for_update(),
            pk=reservation_id,
            ticket__event__organizer=request.user,
        )

        if (
            reservation.status != Reservation.Status.CANCELLED
            or reservation.refund_status
            != Reservation.RefundStatus.PENDING
            or reservation.refund_amount <= 0
        ):
            messages.error(
                request,
                "Cette réservation n’a aucun remboursement "
                "en attente.",
            )
            return redirect("events:organizer_reservations")

        reservation.refund_status = (
            Reservation.RefundStatus.COMPLETED
        )
        reservation.refunded_at = timezone.now()
        reservation.refund_reference = reference

        reservation.save(update_fields=[
            "refund_status",
            "refunded_at",
            "refund_reference",
        ])

        Notification.objects.create(
            user=reservation.user,
            title="Remboursement déclaré effectué",
            message=(
                f"L’organisateur a déclaré le remboursement de "
                f"{reservation.refund_amount} Ar pour la réservation "
                f"#{reservation.pk}. Référence : {reference}."
            ),
        )

    messages.success(
        request,
        "Le remboursement a été enregistré comme effectué.",
    )

    return redirect("events:organizer_reservations")