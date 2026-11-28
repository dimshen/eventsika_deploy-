"""Vues EventSika : electronic tickets."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.http import HttpResponse
from django.views.decorators.http import require_http_methods
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import PermissionDenied
import uuid
from ..models import Reservation, ElectronicTicket
from ..utils.qr_code import generate_qr_code

def get_owned_reservation(request, reservation_id):
    reservation = get_object_or_404(
        Reservation.objects.select_related(
            "ticket__event"
        ),
        pk=reservation_id
    )

    # À adapter si ton modèle Reservation utilise
    # un autre champ pour désigner le participant.
    if reservation.user_id != request.user.pk:
        raise PermissionDenied

    return reservation


@login_required
def electronic_ticket_detail(request, reservation_id):

    reservation = get_owned_reservation(
        request,
        reservation_id
    )

    if reservation.status != "confirmed":
        return HttpResponse(
            "Cette réservation n'est pas confirmée.",
            status=403
        )

    electronic_ticket, created = (
        ElectronicTicket.objects.get_or_create(
            reservation=reservation
        )
    )

    return render(
        request,
        "pages/events/electronic_ticket.html",
        {
            "reservation": reservation,
            "electronic_ticket": electronic_ticket,
        }
    )


@login_required
def electronic_ticket_qr(request, reservation_id):

    reservation = get_owned_reservation(
        request,
        reservation_id
    )

    if reservation.status != "confirmed":
        return HttpResponse(status=403)

    electronic_ticket = get_object_or_404(
        ElectronicTicket,
        reservation=reservation
    )

    image = generate_qr_code(
        electronic_ticket.code
    )

    return HttpResponse(
        image,
        content_type="image/png"
    )


@login_required
@require_http_methods(["GET", "POST"])
def validate_ticket(request):

    template = "pages/events/validate_ticket.html"

    if request.user.role != "organizer":
        raise PermissionDenied(
            "Accès réservé aux organisateurs."
        )

    if request.method == "GET":
        return render(request, template)

    code = request.POST.get("code", "").strip()

    try:
        ticket_code = uuid.UUID(code)
    except (ValueError, AttributeError):
        return render(request, template, {
            "error": "Le QR Code est invalide."
        })

    with transaction.atomic():

        # Verrouiller la réservation afin d'éviter
        # deux validations simultanées.
        reservation = (
            Reservation.objects
            .select_for_update()
            .select_related("ticket__event", "user")
            .filter(
                electronic_ticket__code=ticket_code,
                ticket__event__organizer=request.user
            )
            .first()
        )

        if reservation is None:
            return render(request, template, {
                "error": "Billet introuvable ou accès refusé."
            })

        electronic_ticket = (
            ElectronicTicket.objects
            .select_for_update()
            .get(reservation=reservation)
        )

        if reservation.status != Reservation.Status.CONFIRMED:
            return render(request, template, {
                "error": "Cette réservation n'est pas confirmée."
            })

        # Compatibilité avec les anciens billets
        # qui étaient entièrement marqués comme utilisés.
        if (
            electronic_ticket.is_used
            and electronic_ticket.checked_in_count == 0
        ):
            return render(request, template, {
                "error": (
                    "Ce billet était déjà utilisé avant "
                    "la mise à jour du système."
                )
            })

        remaining = (
            reservation.quantity
            - electronic_ticket.checked_in_count
        )

        if remaining <= 0:
            return render(request, template, {
                "error": "Toutes les places ont déjà été utilisées."
            })

        electronic_ticket.checked_in_count += 1
        electronic_ticket.last_checked_by = request.user

        # Le billet est entièrement utilisé lorsque
        # toutes ses places ont été contrôlées.
        if electronic_ticket.checked_in_count >= reservation.quantity:
            electronic_ticket.is_used = True
            electronic_ticket.used_at = timezone.now()

        electronic_ticket.save(update_fields=[
            "checked_in_count",
            "last_checked_by",
            "is_used",
            "used_at",
        ])

        remaining = (
            reservation.quantity
            - electronic_ticket.checked_in_count
        )

    return render(request, template, {
        "success": "Entrée validée avec succès !",
        "ticket": electronic_ticket,
        "reservation": reservation,
        "remaining_entries": remaining,
    })
