"""Revenus et avis de l’organisateur connecté."""

from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q, Sum
from django.shortcuts import redirect, render

from ..models import Payment, Review


@login_required
def organizer_revenues(request):
    if request.user.role != "organizer":
        return redirect("events:home")

    payments = Payment.objects.filter(
        reservation__ticket__event__organizer=request.user
    )

    totals = payments.aggregate(
        confirmed_amount=Sum(
            "amount",
            filter=Q(status=Payment.Status.CONFIRMED),
        ),
        pending_amount=Sum(
            "amount",
            filter=Q(status=Payment.Status.PENDING),
        ),
        confirmed_count=Count(
            "pk",
            filter=Q(status=Payment.Status.CONFIRMED),
        ),
        pending_count=Count(
            "pk",
            filter=Q(status=Payment.Status.PENDING),
        ),
    )

    page_obj = Paginator(
        payments.select_related(
            "reservation__user",
            "reservation__ticket__event",
        ).order_by("-created_at", "-pk"),
        15,
    ).get_page(request.GET.get("page"))

    return render(
        request,
        "pages/organizer/revenues.html",
        {
            "dashboard_page": "payments",
            "confirmed_amount": totals["confirmed_amount"] or Decimal("0"),
            "pending_amount": totals["pending_amount"] or Decimal("0"),
            "confirmed_count": totals["confirmed_count"],
            "pending_count": totals["pending_count"],
            "page_obj": page_obj,
        },
    )


@login_required
def organizer_reviews(request):
    if request.user.role != "organizer":
        return redirect("events:home")

    reviews = Review.objects.filter(
        event__organizer=request.user
    )

    stats = reviews.aggregate(
        total=Count("pk"),
        pending=Count(
            "pk",
            filter=Q(status=Review.Status.DRAFT),
        ),
        published=Count(
            "pk",
            filter=Q(status=Review.Status.PUBLISHED),
        ),
        satisfied=Count(
            "pk",
            filter=Q(
                status=Review.Status.PUBLISHED,
                rating__in=[
                    Review.Rating.GOOD,
                    Review.Rating.VERY_GOOD,
                ],
            ),
        ),
    )

    satisfaction = (
        round(stats["satisfied"] * 100 / stats["published"])
        if stats["published"]
        else None
    )

    page_obj = Paginator(
        reviews.select_related(
            "user",
            "event",
        ).order_by("-created_at", "-pk"),
        15,
    ).get_page(request.GET.get("page"))

    return render(
        request,
        "pages/organizer/reviews.html",
        {
            "dashboard_page": "reviews",
            "stats": stats,
            "satisfaction": satisfaction,
            "page_obj": page_obj,
        },
    )