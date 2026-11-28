"""Vues EventSika : dashboard."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.db.models import Sum
from ..models import Event, Ticket, Reservation, Payment, Notification


@login_required
def organizer_dashboard(request):

    # Sécurité : accès réservé aux organisateurs
    if request.user.role != "organizer":
        return redirect("events:home")

    # Événements de l'organisateur
    organizer_events = Event.objects.filter(
        organizer=request.user
    )

    # Réservations liées à ses événements
    organizer_reservations = Reservation.objects.filter(
        ticket__event__organizer=request.user
    )

    # ==========================================
    # STATISTIQUES DES ÉVÉNEMENTS
    # ==========================================

    total_events = organizer_events.count()

    # Places réservées (en attente + confirmées)
    total_tickets_sold = (
        Ticket.objects
        .filter(event__organizer=request.user)
        .aggregate(total=Sum("quantity_sold"))["total"]
        or 0
    )

    # ==========================================
    # STATISTIQUES DES RÉSERVATIONS
    # ==========================================

    total_reservations = organizer_reservations.count()

    pending_reservations = organizer_reservations.filter(
        status=Reservation.Status.PENDING
    ).count()

    confirmed_reservations = organizer_reservations.filter(
        status=Reservation.Status.CONFIRMED
    ).count()

    cancelled_reservations = organizer_reservations.filter(
        status=Reservation.Status.CANCELLED
    ).count()

    # Nombre de places réservées
    total_tickets_reserved = (
        organizer_reservations
        .exclude(status=Reservation.Status.CANCELLED)
        .aggregate(total=Sum("quantity"))["total"]
        or 0
    )

    # Montant des réservations confirmées
    confirmed_amount = (
        organizer_reservations
        .filter(status=Reservation.Status.CONFIRMED)
        .aggregate(total=Sum("amount"))["total"]
        or 0
    )

    # ==========================================
    # PARTICIPANTS
    # ==========================================

    total_participants = (
        organizer_reservations
        .filter(status=Reservation.Status.CONFIRMED)
        .values("user")
        .distinct()
        .count()
    )

    # ==========================================
    # REVENUS ENCAISSÉS
    # ==========================================

    total_revenue = (
        Payment.objects
        .filter(
            reservation__ticket__event__organizer=request.user,
            status=Payment.Status.CONFIRMED
        )
        .aggregate(total=Sum("amount"))["total"]
        or 0
    )

    # ==========================================
    # ÉVÉNEMENTS RÉCENTS
    # ==========================================

    recent_events = (
        organizer_events
        .select_related("category")
        .order_by("-created_at")[:5]
    )
    # ==========================================
    # NOTIFICATIONS
    # ==========================================

    dashboard_notifications = (
        Notification.objects
        .filter(user=request.user)
        .order_by("-created_at")[:5]
    )

    unread_notifications_count = (
        Notification.objects
        .filter(
            user=request.user,
            is_read=False
        )
        .count()
    )

    # ==========================================
    # CONTEXTE
    # ==========================================

    context = {
        "dashboard_page": "dashboard",

        # Événements et billets
        "total_events": total_events,
        "total_tickets_sold": total_tickets_sold,
        "total_tickets_reserved": total_tickets_reserved,

        # Réservations
        "total_reservations": total_reservations,
        "pending_reservations": pending_reservations,
        "confirmed_reservations": confirmed_reservations,
        "cancelled_reservations": cancelled_reservations,
        "confirmed_amount": confirmed_amount,

        # Participants et revenus
        "total_participants": total_participants,
        "total_revenue": total_revenue,

        # Événements récents
        "recent_events": recent_events,
        "dashboard_notifications": dashboard_notifications,
        "unread_notifications_count": unread_notifications_count,
    }

    return render(
        request,
        "pages/organizer/dashboard.html",
        context
    )


@login_required
def organizer_settings(request):
    return render(
        request,
        "pages/organizer/settings/settings.html",
        {
            "dashboard_page": "settings",
        }
    )
