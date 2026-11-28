from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from ..models import Event, Notification, Review
from ..review_forms import EventCommentForm

def can_comment(user, event):
    return (
        user.is_authenticated
        and user.is_active
        and user.role in {"participant", "organizer"}
        and event.status == Event.Status.PUBLISHED
    )


def event_comment_context(request, event):
    comments = (
        Review.objects
        .filter(
            event=event,
            status=Review.Status.PUBLISHED,
        )
        .exclude(comment="")
        .select_related("user")
        .order_by("-created_at", "-pk")
    )

    return {
        "approved_comments": Paginator(
            comments,
            10,
        ).get_page(request.GET.get("comments_page")),
        "can_submit_comment": can_comment(request.user, event),
        "comment_form": EventCommentForm(),
    }


@login_required
@require_POST
def event_comment_create(request, event_id):
    event = get_object_or_404(
        Event.objects.select_related("organizer"),
        pk=event_id,
        status=Event.Status.PUBLISHED,
    )

    if not can_comment(request.user, event):
        messages.error(
            request,
            "Un compte participant ou organisateur est nécessaire "
            "pour commenter.",
        )
        return redirect("events:detail", event_id=event.pk)

    form = EventCommentForm(request.POST)

    if form.is_valid():
        with transaction.atomic():
            review = form.save(commit=False)
            review.user = request.user
            review.event = event
            review.status = Review.Status.DRAFT
            review.save()

            Notification.objects.create(
                user=event.organizer,
                title="Commentaire à valider",
                message=(
                    f"Un commentaire a été envoyé pour « {event.name} ». "
                    "Consultez la rubrique Commentaires du tableau de bord."
                ),
            )

        messages.success(
            request,
            "Votre commentaire a été envoyé et attend "
            "la validation de l’organisateur.",
        )
        return redirect("events:detail", event_id=event.pk)

    # Réafficher les erreurs en conservant le texte saisi.
    from ..forms import ReservationForm

    tickets = event.tickets.all().order_by("category", "price")

    tickets_by_category = {
        "standard": [],
        "vip": [],
        "premium": [],
    }

    for ticket in tickets:
        tickets_by_category.setdefault(
            ticket.category,
            [],
        ).append(ticket)

    context = {
        "event": event,
        "page": "events",
        "tickets": tickets,
        "tickets_by_category": tickets_by_category,
        "reservation_form": ReservationForm(event=event),
    }

    context.update(event_comment_context(request, event))
    context["comment_form"] = form

    return render(
        request,
        "pages/events/detail.html",
        context,
        status=400,
    )

@login_required
def organizer_comments(request):
    if request.user.role != "organizer":
        raise Http404
    selected_status = request.GET.get("status", Review.Status.DRAFT)
    if selected_status not in {Review.Status.DRAFT, Review.Status.PUBLISHED, "rejected", "all"}:
        selected_status = Review.Status.DRAFT
    comments = Review.objects.filter(event__organizer=request.user).select_related("event", "user").order_by("-created_at", "-pk")
    pending_count = comments.filter(status=Review.Status.DRAFT).count()
    if selected_status != "all":
        comments = comments.filter(status=selected_status)
    return render(request, "pages/organizer/comments/list.html", {
        "dashboard_page": "comments", "selected_status": selected_status,
        "pending_count": pending_count,
        "comments_page": Paginator(comments, 20).get_page(request.GET.get("page")),
    })


@login_required
@require_POST
def organizer_comment_moderate(request, review_id):
    if request.user.role != "organizer":
        raise Http404
    action = request.POST.get("action")
    if action not in {"approve", "reject"}:
        messages.error(request, "Action invalide.")
        return redirect("events:organizer_comments")
    with transaction.atomic():
        review = get_object_or_404(
            Review.objects.select_for_update(), pk=review_id,
            event__organizer=request.user,
        )
        if review.status != Review.Status.DRAFT:
            messages.info(request, "Ce commentaire a déjà été traité.")
        else:
            approved = action == "approve"
            review.status = Review.Status.PUBLISHED if approved else "rejected"
            review.save(update_fields=["status"])
            Notification.objects.create(
                user=review.user,
                title="Commentaire approuvé" if approved else "Commentaire refusé",
                message=f"Votre commentaire pour « {review.event.name} » a été " + ("approuvé et est maintenant visible." if approved else "refusé par l’organisateur."),
            )
            messages.success(request, "Commentaire approuvé." if approved else "Commentaire refusé.")
    return redirect("events:organizer_comments")
