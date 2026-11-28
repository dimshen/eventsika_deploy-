from django.urls import path
from . import views

app_name = "events"

urlpatterns = [

    # ==============================
    # SITE PUBLIC
    # ==============================

    path(
        "",
        views.home_views,
        name="home"
    ),

    path(
        "events/",
        views.event_list,
        name="list_events"
    ),

    path(
        "events/<int:event_id>/",
        views.event_detail,
        name="detail"
    ),

    path(
        "organizer/",
        views.organizer,
        name="organizer"
    ),

    path(
        "features/",
        views.features_list,
        name="features"
    ),

    path(
        "about/",
        views.about,
        name="about"
    ),

    path(
        "contact/",
        views.contact,
        name="contact"
    ),


    # ==============================
    # AUTHENTIFICATION
    # ==============================

    path(
        "auth/login/",
        views.login_view,
        name="login"
    ),

    path(
        "auth/logout/",
        views.logout_view,
        name="logout"
    ),

    path(
        "inscription/",
        views.register_view,
        name="register"
    ),


    # ==============================
    # DASHBOARD ORGANISATEUR
    # ==============================

    path(
        "organizer/dashboard/",
        views.organizer_dashboard,
        name="organizer_dashboard"
    ),

    path(
        "organizer/events/",
        views.organizer_events,
        name="organizer_events"
    ),
    
    path(
        "organizer/events/create/",
        views.organizer_event_create,
        name="organizer_event_create"
    ),
    
    path(
        "organizer/events/<int:event_id>/edit/",
        views.organizer_event_edit,
        name="organizer_event_edit"
    ),
    
    path(
        "organizer/events/<int:event_id>/delete/",
        views.organizer_event_delete,
        name="organizer_event_delete"
    ),
    
    path(
        "organizer/events/<int:event_id>/",
        views.organizer_event_detail,
        name="organizer_event_detail"
    ),
    
    path(
        "organizer/tickets/",
        views.organizer_tickets,
        name="organizer_tickets"
    ),
    
    path(
        "organizer/tickets/create/",
        views.organizer_ticket_create,
        name="organizer_ticket_create"
    ),
    
    path(
        "organizer/tickets/<int:ticket_id>/edit/",
        views.organizer_ticket_edit,
        name="organizer_ticket_edit"
    ),

    path(
        "organizer/tickets/<int:ticket_id>/delete/",
        views.organizer_ticket_delete,
        name="organizer_ticket_delete"
    ),
    
    path(
        "events/<int:event_id>/reserve/",
        views.reserve_ticket,
        name="reserve_ticket"
    ),
    
    path(
        "mes-reservations/",
        views.my_reservations,
        name="my_reservations"
    ),

    # RÉSERVATIONS ORGANISATEUR

    path(
        "organizer/reservations/",
        views.organizer_reservations,
        name="organizer_reservations"
    ),

    path(
        "organizer/reservations/<int:reservation_id>/confirm/",
        views.organizer_reservation_confirm,
        name="organizer_reservation_confirm"
    ),

    path(
        "organizer/reservations/<int:reservation_id>/cancel/",
        views.organizer_reservation_cancel,
        name="organizer_reservation_cancel"
    ),
    
    path(
        "organizer/participants/",
        views.organizer_participants,
        name="organizer_participants"
    ),
    
    path(
        "organizer/participants/<int:participant_id>/",
        views.organizer_participant_detail,
        name="organizer_participant_detail"
    ),
    
    path(
        "mes-reservations/<int:reservation_id>/billet/",
        views.electronic_ticket_detail,
        name="electronic_ticket"
    ),

    path(
        "mes-reservations/<int:reservation_id>/billet/qr/",
        views.electronic_ticket_qr,
        name="electronic_ticket_qr"
    ),
    
    path(
        "organizer/validate-ticket/",
        views.validate_ticket,
        name="validate_ticket"
    ),
    
    path(
        "organizer/settings/",
        views.organizer_settings,
        name="organizer_settings"
    ),

    path(
        "organizer/notifications/<int:notification_id>/read/",
        views.mark_notification_read,
        name="mark_notification_read"
    ),
    
    path(
        "payments/<int:reservation_id>/",
        views.payment_checkout,
        name="payment_checkout"
    ),
    
    path(
        "organizer/payments/<int:payment_id>/confirm/",
        views.organizer_payment_confirm,
        name="organizer_payment_confirm"
    ),
    
    path(
        "payments/<int:payment_id>/proof/",
        views.payment_proof,
        name="payment_proof"
    ),
    
    # ==========================================
    # NOTIFICATIONS
    # ==========================================

    path(
        "notifications/",
        views.notification_list,
        name="notifications"
    ),

    path(
        "notifications/<int:notification_id>/read/",
        views.notification_read,
        name="notification_read"
    ),

    path(
        "notifications/read-all/",
        views.notification_read_all,
        name="notification_read_all"
    ),

    path(
        "notifications/<int:notification_id>/delete/",
        views.notification_delete,
        name="notification_delete"
    ),

    path(
        "notifications/count/",
        views.notification_count,
        name="notification_count"
    ),

    path(
        "auth/session-activity/",
        views.session_activity,
        name="session_activity"
    ),

    path(
        "auth/session-logout/",
        views.session_timeout_logout,
        name="session_timeout_logout"
    ),
    
    path(
        "events/<int:event_id>/favorite/",
        views.toggle_favorite,
        name="toggle_favorite"
    ),

    path(
        "mes-favoris/",
        views.my_favorites,
        name="my_favorites"
    ),
    path("gestion/organisateurs/", views.admin_organizer_list, name="admin_organizers"),
    path("gestion/organisateurs/<int:organizer_id>/", views.admin_organizer_detail, name="admin_organizer_detail"),
    path("gestion/organisateurs/<int:organizer_id>/statut/", views.admin_organizer_set_status, name="admin_organizer_set_status"),
    path("devenir-organisateur/", views.organizer_request_create, name="organizer_request_create"),
    path("gestion/demandes-organisateur/", views.admin_organizer_requests, name="admin_organizer_requests"),
    path("gestion/demandes-organisateur/<int:request_id>/decision/", views.admin_organizer_request_decide, name="admin_organizer_request_decide"),
    path("organizer/subscription/", views.organizer_subscription, name="organizer_subscription"),
    path("organizer/subscription/<str:plan>/checkout/", views.subscription_checkout, name="subscription_checkout"),
    path("gestion/abonnements/", views.admin_subscription_payments, name="admin_subscription_payments"),
    path("gestion/abonnements/<int:payment_id>/decision/", views.admin_subscription_decide, name="admin_subscription_decide"),
    path("abonnements/<int:payment_id>/justificatif/", views.subscription_proof, name="subscription_proof"),path("events/<int:event_id>/comments/create/", views.event_comment_create, name="event_comment_create"),
    path("organizer/comments/", views.organizer_comments, name="organizer_comments"),
    path("organizer/comments/<int:review_id>/moderate/", views.organizer_comment_moderate, name="organizer_comment_moderate"),
    path(
        "organizer/revenues/",
        views.organizer_revenues,
        name="organizer_revenues",
    ),
    
    path(
        "organizer/reviews/",
        views.organizer_reviews,
        name="organizer_reviews",
    ),

    path(
        "demandes-organisateur/<int:request_id>/documents/<str:kind>/",
        views.organizer_request_document,
        name="organizer_request_document",
    ),
    # Verrouillage après inactivité
    path(
        "auth/idle/status/",
        views.idle_status,
        name="idle_status",
    ),
    path(
        "auth/idle/activity/",
        views.idle_activity,
        name="idle_activity",
    ),
    path(
        "auth/idle/lock/",
        views.idle_lock,
        name="idle_lock",
    ),
    path(
        "auth/idle/unlock/",
        views.idle_unlock,
        name="idle_unlock",
    ),
    
    path(
        "mes-reservations/<int:reservation_id>/annuler/",
        views.participant_reservation_cancel,
        name="participant_reservation_cancel",
    ),
    path(
        "organizer/reservations/<int:reservation_id>/remboursement/",
        views.organizer_refund_complete,
        name="organizer_refund_complete",
    ),
    path(
        "mon-profil/",
        views.profile_detail,
        name="profile",
    ),
    path(
        "mon-profil/modifier/",
        views.profile_edit,
        name="profile_edit",
    ),
    path(
        "mon-profil/mot-de-passe/",
        views.profile_password_change,
        name="profile_password_change",
    ),
]