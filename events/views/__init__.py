"""Exports publics compatibles avec les URL existantes."""

from .profile import (
    profile_detail,
    profile_edit,
    profile_password_change,
)

from .reservation_cancellation import (
    participant_reservation_cancel,
    organizer_refund_complete,
)

from .idle_session import (
    idle_status,
    idle_activity,
    idle_lock,
    idle_unlock,
)
from .organizer_requests import organizer_request_document

from .organizer_reports import (
    organizer_revenues,
    organizer_reviews,
)

from .comments import (
    event_comment_create,
    organizer_comments,
    organizer_comment_moderate,
)

from .subscriptions import (
    organizer_subscription,
    subscription_checkout,
    admin_subscription_payments,
    admin_subscription_decide,
    subscription_proof,
)

from .organizer_requests import (
    organizer_request_create,
    admin_organizer_requests,
    admin_organizer_request_decide,
)

from .admin_organizers import (
    admin_organizer_list,
    admin_organizer_detail,
    admin_organizer_set_status,
)

from .public import (
    home_views,
    organizer,
    features_list,
    about,
    contact,
)

from .auth import (
    login_view,
    register_view,
    logout_view,
)

from .events import (
    event_list,
    event_detail,
)

from .dashboard import (
    organizer_dashboard,
    organizer_settings,
)

from .organizer_events import (
    organizer_events,
    organizer_event_create,
    organizer_event_edit,
    organizer_event_delete,
    organizer_event_detail,
)

from .organizer_tickets import (
    organizer_tickets,
    organizer_ticket_create,
    organizer_ticket_edit,
    organizer_ticket_delete,
)

from .reservations import (
    reserve_ticket,
    my_reservations,
)

from .organizer_reservations import (
    organizer_reservations,
    organizer_reservation_confirm,
    organizer_reservation_cancel,
)

from .participants import (
    organizer_participants,
    organizer_participant_detail,
)

from .electronic_tickets import (
    get_owned_reservation,
    electronic_ticket_detail,
    electronic_ticket_qr,
    validate_ticket,
)

from .payments import (
    payment_checkout,
    organizer_payment_confirm,
    payment_proof,
)

from .notifications import (
    mark_notification_read,
    notification_list,
    notification_read,
    notification_read_all,
    notification_delete,
    notification_count,
)

from .sessions import (
    session_activity,
    session_timeout_logout,
)

from .favorites import (
    toggle_favorite,
    my_favorites,
)

__all__ = [
    "home_views",
    "organizer",
    "features_list",
    "about",
    "contact",
    "login_view",
    "register_view",
    "logout_view",
    "event_list",
    "event_detail",
    "organizer_dashboard",
    "organizer_settings",
    "organizer_events",
    "organizer_event_create",
    "organizer_event_edit",
    "organizer_event_delete",
    "organizer_event_detail",
    "organizer_tickets",
    "organizer_ticket_create",
    "organizer_ticket_edit",
    "organizer_ticket_delete",
    "reserve_ticket",
    "my_reservations",
    "organizer_reservations",
    "organizer_reservation_confirm",
    "organizer_reservation_cancel",
    "organizer_participants",
    "organizer_participant_detail",
    "get_owned_reservation",
    "electronic_ticket_detail",
    "electronic_ticket_qr",
    "validate_ticket",
    "payment_checkout",
    "organizer_payment_confirm",
    "payment_proof",
    "mark_notification_read",
    "notification_list",
    "notification_read",
    "notification_read_all",
    "notification_delete",
    "notification_count",
    "session_activity",
    "session_timeout_logout",
    "toggle_favorite",
    "my_favorites",
]
