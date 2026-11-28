"""Abonnements organisateurs et validation manuelle des paiements."""
from functools import wraps
from io import BytesIO

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Max, Q
from django.http import FileResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from ..models import Notification, OrganizerSubscription, SubscriptionPayment, User
from ..services.subscriptions import PLAN_LABELS, PLAN_PRICES, TIER_LABELS, plan_price, payment_price_is_valid, period_end, subscription_summary
from ..subscription_forms import SubscriptionPaymentForm
from .admin_organizers import admin_required


def organizer_required(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_active or request.user.role != "organizer":
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapped


@organizer_required
@require_http_methods(["GET", "POST"])
def organizer_subscription(request):
    if request.method == "POST":
        tier = request.POST.get("tier", "")
        if request.POST.get("action") != "select_free" or tier not in TIER_LABELS:
            raise PermissionDenied
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            if not user.is_active or user.role != "organizer":
                raise PermissionDenied
            if subscription_summary(user)["active_subscription"]:
                messages.error(request, "Votre abonnement payant reste actif jusqu’à son expiration.")
            else:
                user.organizer_tier = tier
                user.save(update_fields=["organizer_tier"])
                messages.success(request, "Catégorie gratuite sélectionnée. Le quota annuel reste commun aux trois catégories.")
        return redirect("events:organizer_subscription")

    history = SubscriptionPayment.objects.filter(organizer=request.user).defer("proof_data").select_related("subscription")
    page_obj = Paginator(history, 10).get_page(request.GET.get("page"))
    return render(request, "pages/subscriptions/plans.html", {
        "page": "subscription", "dashboard_page": "subscription",
        **subscription_summary(request.user), "page_obj": page_obj,
        "pending_payment": history.filter(status="pending").first(),
        "offers": [{"tier": tier, "label": label,
                    "monthly_price": PLAN_PRICES[tier]["monthly"],
                    "yearly_price": PLAN_PRICES[tier]["yearly"]}
                   for tier, label in TIER_LABELS.items()],
    })


@organizer_required
@require_http_methods(["GET", "POST"])
def subscription_checkout(request, plan):
    tier = request.POST.get("tier", request.GET.get("tier", "standard"))
    if plan not in PLAN_LABELS or tier not in TIER_LABELS:
        from django.http import Http404
        raise Http404
    if SubscriptionPayment.objects.filter(organizer=request.user, status="pending").exists():
        messages.info(request, "Vous avez déjà un paiement en attente de validation.")
        return redirect("events:organizer_subscription")
    instructions = getattr(settings, "SUBSCRIPTION_PAYMENT_INSTRUCTIONS", "").strip()
    form = SubscriptionPaymentForm(request.POST or None, request.FILES or None, initial={"tier": tier})
    if request.method == "POST":
        if not instructions:
            messages.error(request, "Les coordonnées de paiement ne sont pas encore configurées. Contactez l’administration.")
        elif form.is_valid():
            image = form.cleaned_data["screenshot"]
            image.seek(0)
            data = image.read()
            mime = "image/jpeg" if image.image.format == "JPEG" else "image/png"
            try:
                with transaction.atomic():
                    user = User.objects.select_for_update().get(pk=request.user.pk)
                    if not user.is_active or user.role != "organizer":
                        raise PermissionDenied
                    if SubscriptionPayment.objects.filter(organizer=user, status="pending").exists():
                        messages.info(request, "Un paiement est déjà en attente.")
                    else:
                        payment = SubscriptionPayment.objects.create(
                            organizer=user, tier=tier, pricing_version=2, plan=plan, amount=plan_price(tier, plan),
                            payment_method=form.cleaned_data["payment_method"],
                            transaction_id=form.cleaned_data["transaction_id"],
                            proof_data=data, proof_content_type=mime,
                        )
                        for admin in User.objects.filter(is_active=True).filter(Q(role="admin") | Q(is_superuser=True)):
                            Notification.objects.create(user=admin, title="Paiement d’abonnement à vérifier", message=f"{user.username} : abonnement {TIER_LABELS[tier]} {PLAN_LABELS[plan]}, paiement #{payment.pk}. Consultez la gestion des abonnements.")
                        messages.success(request, "Justificatif transmis. L’abonnement commencera après validation du paiement.")
                return redirect("events:organizer_subscription")
            except IntegrityError:
                form.add_error(None, "Une demande ou cette référence existe déjà. Actualisez la page avant de réessayer.")
    return render(request, "pages/subscriptions/checkout.html", {
        "page": "subscription", "dashboard_page": "subscription", "form": form,
        "plan_label": TIER_LABELS[tier] + " — " + PLAN_LABELS[plan], "price": plan_price(tier, plan), "instructions": instructions,
    })


@admin_required
@require_GET
def admin_subscription_payments(request):
    status = request.GET.get("status", "pending")
    if status not in ("", "pending", "approved", "rejected"):
        status = "pending"
    payments = SubscriptionPayment.objects.defer("proof_data").select_related("organizer", "reviewed_by", "subscription")
    if status:
        payments = payments.filter(status=status)
    return render(request, "pages/subscriptions/admin.html", {
        "page": "admin_subscriptions", "status": status,
        "page_obj": Paginator(payments, 15).get_page(request.GET.get("page")),
    })


@admin_required
@require_POST
def admin_subscription_decide(request, payment_id):
    action = request.POST.get("action")
    comment = request.POST.get("admin_comment", "").strip()
    if action not in ("approve", "reject") or len(comment) > 2000:
        raise PermissionDenied
    if action == "reject" and not comment:
        messages.error(request, "Indiquez le motif du refus.")
        return redirect("events:admin_subscription_payments")
    owner_id = get_object_or_404(SubscriptionPayment.objects.only("organizer_id"), pk=payment_id).organizer_id
    with transaction.atomic():
        user = User.objects.select_for_update().get(pk=owner_id)
        payment = get_object_or_404(SubscriptionPayment.objects.select_for_update().defer("proof_data"), pk=payment_id)
        if payment.organizer_id == request.user.pk:
            raise PermissionDenied("Vous ne pouvez pas valider votre propre paiement.")
        if payment.status != "pending":
            messages.info(request, "Ce paiement a déjà été traité.")
            return redirect("events:admin_subscription_payments")
        if action == "approve":
            if not user.is_active or user.role != "organizer":
                messages.error(request, "Le compte doit être un organisateur actif.")
                return redirect("events:admin_subscription_payments")
            if not payment_price_is_valid(payment):
                messages.error(request, "La formule ou le montant ne correspond pas au tarif configuré.")
                return redirect("events:admin_subscription_payments")
            # Ajouter une période après la dernière période achetée, sans perdre de jours.
            latest = OrganizerSubscription.objects.filter(organizer=user).aggregate(end=Max("ends_at"))["end"]
            now = timezone.now()
            start = max(now, latest) if latest else now
            end = period_end(start, payment.plan)
            OrganizerSubscription.objects.create(organizer=user, payment=payment, tier=payment.tier, plan=payment.plan, starts_at=start, ends_at=end)
            payment.status = "approved"
            title = "Abonnement validé"
            text = f"Votre abonnement {TIER_LABELS[payment.tier]} {PLAN_LABELS[payment.plan]} est validé. Période du {timezone.localtime(start):%d/%m/%Y à %H:%M} au {timezone.localtime(end):%d/%m/%Y à %H:%M}."
        else:
            payment.status = "rejected"
            title = "Paiement d’abonnement refusé"
            text = "Motif : " + comment
        payment.admin_comment = comment
        payment.reviewed_by = request.user
        payment.reviewed_at = timezone.now()
        payment.save(update_fields=["status", "admin_comment", "reviewed_by", "reviewed_at"])
        Notification.objects.create(user=user, title=title, message=text)
    messages.success(request, "Paiement validé et période d’abonnement ajoutée." if action == "approve" else "Paiement refusé.")
    return redirect("events:admin_subscription_payments")


@login_required
@require_GET
def subscription_proof(request, payment_id):
    payment = get_object_or_404(SubscriptionPayment, pk=payment_id)
    user = request.user
    if not user.is_active or not (payment.organizer_id == user.pk or user.role == "admin" or user.is_superuser):
        raise PermissionDenied
    response = FileResponse(BytesIO(bytes(payment.proof_data)), content_type=payment.proof_content_type)
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    return response
