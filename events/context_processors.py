
from .models import Notification


def notification_counter(request):
    if not request.user.is_authenticated:
        return {
            "unread_notifications_count": 0,
            "recent_notifications": [],
        }

    notifications = Notification.objects.filter(
        user=request.user
    )

    return {
        "unread_notifications_count": notifications.filter(
            is_read=False
        ).count(),

        "recent_notifications": notifications.order_by(
            "-created_at"
        )[:5],
    }


def dashboard_notifications(request):
    """
    Fonction de compatibilité temporaire.
    """
    return {}
