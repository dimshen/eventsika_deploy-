"""Vues EventSika : payments."""

from django.contrib import messages
from django import forms
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.http import FileResponse, Http404
from django.views.decorators.http import require_POST, require_http_methods
from django.db import transaction
from django.core.exceptions import PermissionDenied, ValidationError
from ..models import Reservation, Payment


@login_required
@require_http_methods(["GET", "POST"])
@transaction.atomic
def payment_checkout(request, reservation_id):

    reservation = get_object_or_404(
        Reservation.objects.select_for_update().select_related(
            "ticket__event"
        ),
        pk=reservation_id,
        user=request.user
    )

    if reservation.status != Reservation.Status.PENDING:
        messages.error(
            request,
            "Cette réservation n'est plus en attente."
        )
        return redirect("events:my_reservations")

    # Éviter de soumettre plusieurs justificatifs en attente.
    if reservation.payments.filter(
        status__in=[
            Payment.Status.PENDING,
            Payment.Status.CONFIRMED
        ]
    ).exists():
        messages.info(
            request,
            "Un paiement est déjà enregistré pour cette réservation."
        )
        return redirect("events:my_reservations")

    if request.method == "POST":
        method = request.POST.get("payment_method", "")
        transaction_id = request.POST.get(
            "transaction_id", ""
        ).strip()
        screenshot = request.FILES.get("screenshot")

        if screenshot:
            try:
                screenshot = forms.ImageField().clean(screenshot)
                if screenshot.size > 5 * 1024 * 1024 or screenshot.image.format not in {"JPEG", "PNG"}:
                    raise ValidationError("Image JPEG/PNG de 5 Mo maximum requise.")
                screenshot.seek(0)
            except ValidationError:
                messages.error(request, "Justificatif invalide : choisissez une image JPEG ou PNG de 5 Mo maximum.")
                return redirect("events:payment_checkout", reservation_id=reservation.pk)

        valid_methods = {
            Payment.PaymentMethod.ORANGE,
            Payment.PaymentMethod.YAS,
            Payment.PaymentMethod.AIRTEL,
        }

        if method not in valid_methods:
            messages.error(
                request,
                "Choisissez un moyen de paiement valide."
            )
        elif not transaction_id or not screenshot:
            messages.error(
                request,
                "La référence et le justificatif sont obligatoires."
            )
        elif Payment.objects.filter(
            transaction_id=transaction_id
        ).exists():
            messages.error(
                request,
                "Cette référence de transaction existe déjà."
            )
        else:
            payment = Payment(
                reservation=reservation,
                amount=reservation.amount,
                payment_method=method,
                transaction_id=transaction_id,
                screenshot=screenshot,
                status=Payment.Status.PENDING
            )

            try:
                payment.full_clean()
                payment.save()

            except ValidationError:
                messages.error(
                    request,
                    "Les informations du paiement sont invalides."
                )

            else:
                messages.success(
                    request,
                    "Justificatif reçu. Votre paiement est "
                    "en attente de vérification."
                )
                return redirect("events:my_reservations")

    return render(
        request,
        "pages/events/checkout.html",
        {
            "reservation": reservation,
            "payment_methods": [
                (Payment.PaymentMethod.ORANGE, "Orange Money"),
                (Payment.PaymentMethod.YAS, "MVola"),
                (Payment.PaymentMethod.AIRTEL, "Airtel Money"),
            ],
        }
    )


@login_required
@require_POST
def organizer_payment_confirm(request, payment_id):

    if request.user.role != "organizer":
        return redirect("events:home")

    with transaction.atomic():

        payment_info = get_object_or_404(
            Payment.objects.only("reservation_id"), pk=payment_id,
            reservation__ticket__event__organizer=request.user,
        )
        reservation = get_object_or_404(
            Reservation.objects.select_for_update(), pk=payment_info.reservation_id,
            ticket__event__organizer=request.user,
        )
        payment = get_object_or_404(
            Payment.objects.select_for_update(), pk=payment_id, reservation=reservation,
        )

        if payment.status != Payment.Status.PENDING:
            messages.error(
                request,
                "Ce paiement a déjà été traité."
            )

        elif reservation.status != Reservation.Status.PENDING:
            messages.error(
                request,
                "La réservation n'est plus en attente."
            )

        elif payment.amount != reservation.amount:
            messages.error(
                request,
                "Le montant du paiement ne correspond pas."
            )

        elif reservation.payments.filter(status=Payment.Status.CONFIRMED).exists():
            messages.error(request, "Un paiement est déjà confirmé pour cette réservation.")
        else:
            payment.status = Payment.Status.CONFIRMED
            payment.save(update_fields=["status"])

            messages.success(
                request,
                "Paiement validé avec succès. "
                "Vous pouvez maintenant confirmer la réservation."
            )

    return redirect("events:organizer_reservations")


@login_required
def payment_proof(request, payment_id):

    payment = get_object_or_404(
        Payment.objects.select_related(
            "reservation__ticket__event"
        ),
        pk=payment_id
    )

    organizer_id = (
        payment.reservation.ticket.event.organizer_id
    )

    if not (
        request.user.is_staff
        or request.user.is_superuser
        or request.user.pk == organizer_id
    ):
        raise PermissionDenied

    if not payment.screenshot:
        raise Http404("Justificatif introuvable.")

    try:
        file = payment.screenshot.open("rb")
    except (OSError, ValueError):
        raise Http404("Fichier introuvable.")

    response = FileResponse(
        file,
        content_type="image/jpeg" if
        payment.screenshot.name.lower().endswith((".jpg", ".jpeg"))
        else "image/png" if
        payment.screenshot.name.lower().endswith(".png")
        else "application/octet-stream",
        as_attachment=False
    )
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@login_required
def payment_media_proof(request, filename):
    """Protège aussi l'ancienne URL /media/screenshots/... en développement."""
    payment = get_object_or_404(Payment, screenshot="screenshots/" + filename)
    return payment_proof(request, payment.pk)
