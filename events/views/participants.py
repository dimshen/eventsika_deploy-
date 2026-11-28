"""Vues EventSika : participants."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.db.models import Sum, Count, Q
from ..models import User, Reservation


@login_required
def organizer_participants(request):

    if request.user.role != "organizer":
        return redirect("events:home")

    search = request.GET.get("search", "").strip()

    reservations = Reservation.objects.filter(
        ticket__event__organizer=request.user
    )

    participant_ids = reservations.values("user_id").distinct()

    participants = User.objects.filter(
        pk__in=participant_ids
    )

    if search:
        participants = participants.filter(
            Q(username__icontains=search)
            | Q(first_name__icontains=search)
            | Q(last_name__icontains=search)
            | Q(email__icontains=search)
            | Q(
                pk__in=reservations.filter(
                    ticket__event__name__icontains=search
                ).values("user_id")
            )
        )

    participants = (
        participants
        .annotate(
            total_reservations=Count(
                "pk"
            )
        )
        .order_by("username")
    )

    context = {
        "dashboard_page": "participants",
        "participants": participants,
        "total_participants": participants.count(),
        "total_reservations": reservations.filter(
            user__in=participants
        ).count(),
        "search": search,
    }

    return render(
        request,
        "pages/organizer/participants/list.html",
        context
    )


@login_required
def organizer_participant_detail(request, participant_id):

    if request.user.role != "organizer":
        return redirect("events:home")

    # Vérifier que ce participant a réservé
    # au moins un événement de cet organisateur
    participant = get_object_or_404(
        User.objects.filter(
            reservations__ticket__event__organizer=request.user
        ).distinct(),
        pk=participant_id
    )

    reservations = (
        Reservation.objects
        .filter(
            user=participant,
            ticket__event__organizer=request.user
        )
        .select_related("ticket", "ticket__event")
        .order_by("-id")
    )

    total_reservations = reservations.count()

    confirmed_reservations = reservations.filter(
        status=Reservation.Status.CONFIRMED
    ).count()

    pending_reservations = reservations.filter(
        status=Reservation.Status.PENDING
    ).count()

    total_places = (
        reservations
        .exclude(status=Reservation.Status.CANCELLED)
        .aggregate(total=Sum("quantity"))["total"] or 0
    )

    confirmed_amount = (
        reservations
        .filter(status=Reservation.Status.CONFIRMED)
        .aggregate(total=Sum("amount"))["total"] or 0
    )

    context = {
        "dashboard_page": "participants",
        "participant": participant,
        "reservations": reservations,
        "total_reservations": total_reservations,
        "confirmed_reservations": confirmed_reservations,
        "pending_reservations": pending_reservations,
        "total_places": total_places,
        "confirmed_amount": confirmed_amount,
    }

    return render(
        request,
        "pages/organizer/participants/detail.html",
        context
    )
