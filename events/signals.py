
from django.db import transaction
from django.db.models.signals import pre_save, post_save
from django.dispatch import receiver

from .models import Reservation, Payment
from .notifications import notify_user, notify_organizer


# ==========================================
# MÉMORISER LES ANCIENS STATUTS
# ==========================================

@receiver(pre_save, sender=Reservation)
def reservation_before_save(sender, instance, **kwargs):
    instance._old_status = None

    if instance.pk:
        instance._old_status = (
            Reservation.objects.filter(pk=instance.pk)
            .values_list("status", flat=True)
            .first()
        )


@receiver(pre_save, sender=Payment)
def payment_before_save(sender, instance, **kwargs):
    instance._old_status = None

    if instance.pk:
        instance._old_status = (
            Payment.objects.filter(pk=instance.pk)
            .values_list("status", flat=True)
            .first()
        )


# ==========================================
# NOTIFICATIONS DES RÉSERVATIONS
# ==========================================

@receiver(post_save, sender=Reservation)
def reservation_notification(
    sender, instance, created, **kwargs
):
    old_status = getattr(instance, "_old_status", None)

    if not created and old_status == instance.status:
        return

    reservation_id = instance.pk
    user_id = instance.user_id
    organizer_id = instance.ticket.event.organizer_id
    event_name = instance.ticket.event.name
    quantity = instance.quantity
    status = instance.status

    def send_notifications():
        from django.contrib.auth import get_user_model

        User = get_user_model()
        user = User.objects.filter(pk=user_id).first()
        organizer = User.objects.filter(
            pk=organizer_id
        ).first()

        if created:
            notify_user(
                user,
                "Réservation enregistrée",
                (
                    f"Votre réservation #{reservation_id} "
                    f"pour {event_name} a été enregistrée. "
                    f"Nombre de places : {quantity}."
                )
            )

            notify_user(
                organizer,
                "Nouvelle réservation",
                (
                    f"Une nouvelle réservation "
                    f"#{reservation_id} a été effectuée "
                    f"pour {event_name}."
                )
            )

        elif status == Reservation.Status.CONFIRMED:
            notify_user(
                user,
                "Réservation confirmée",
                (
                    f"Votre réservation #{reservation_id} "
                    f"pour {event_name} est confirmée."
                )
            )

        elif status == Reservation.Status.CANCELLED:
            notify_user(
                user,
                "Réservation annulée",
                (
                    f"Votre réservation #{reservation_id} "
                    f"pour {event_name} a été annulée."
                )
            )

    transaction.on_commit(send_notifications)


# ==========================================
# NOTIFICATIONS DES PAIEMENTS
# ==========================================

@receiver(post_save, sender=Payment)
def payment_notification(
    sender, instance, created, **kwargs
):
    old_status = getattr(instance, "_old_status", None)

    if not created and old_status == instance.status:
        return

    payment_id = instance.pk
    reservation_id = instance.reservation_id
    user_id = instance.reservation.user_id
    organizer_id = (
        instance.reservation.ticket.event.organizer_id
    )
    event_name = instance.reservation.ticket.event.name
    amount = instance.amount
    status = instance.status

    def send_notifications():
        from django.contrib.auth import get_user_model

        User = get_user_model()
        user = User.objects.filter(pk=user_id).first()
        organizer = User.objects.filter(
            pk=organizer_id
        ).first()

        if created:
            notify_user(
                user,
                "Paiement envoyé",
                (
                    f"Votre paiement de {amount} Ar "
                    f"pour {event_name} a été reçu "
                    f"et attend une vérification."
                )
            )

            notify_user(
                organizer,
                "Paiement à vérifier",
                (
                    f"Le paiement #{payment_id} "
                    f"de {amount} Ar pour la réservation "
                    f"#{reservation_id} attend votre validation."
                )
            )

        elif status == Payment.Status.CONFIRMED:
            notify_user(
                user,
                "Paiement validé",
                (
                    f"Votre paiement pour {event_name} "
                    f"a été validé avec succès."
                )
            )

        elif status == Payment.Status.FAILED:
            notify_user(
                user,
                "Paiement refusé",
                (
                    f"Votre paiement pour {event_name} "
                    f"n'a pas été validé. "
                    f"Veuillez vérifier les informations."
                )
            )

    transaction.on_commit(send_notifications)
