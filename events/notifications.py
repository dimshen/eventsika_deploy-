
from django.contrib.auth import get_user_model
from .models import Notification


def notify_user(user, title, message):
    """
    Créer une notification pour un utilisateur.
    """
    if not user or not user.pk:
        return None

    return Notification.objects.create(
        user=user,
        title=title,
        message=message,
    )


def notify_organizer(event, title, message):
    """
    Informer l'organisateur d'un événement.
    """
    return notify_user(
        event.organizer,
        title,
        message
    )


def notify_admins(title, message):
    """
    Informer les administrateurs actifs.
    """
    User = get_user_model()

    admins = User.objects.filter(
        is_active=True,
        is_staff=True
    )

    notifications = [
        Notification(
            user=admin,
            title=title,
            message=message
        )
        for admin in admins
    ]

    return Notification.objects.bulk_create(
        notifications
    )
