"""Tarifs, périodes et contrôle du quota de création."""
import calendar
from datetime import datetime, timedelta
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import router, transaction
from django.utils import timezone

FREE_EVENT_LIMIT = 2
TIER_LABELS = {"standard": "Standard", "vip": "VIP", "premium": "Premium"}
PLAN_PRICES = {
    "standard": {"monthly": Decimal("100000"), "yearly": Decimal("1000000")},
    "vip": {"monthly": Decimal("300000"), "yearly": Decimal("3000000")},
    "premium": {"monthly": Decimal("550000"), "yearly": Decimal("6000000")},
}


def plan_price(tier, plan):
    try:
        return PLAN_PRICES[tier][plan]
    except KeyError:
        raise ValidationError("Catégorie ou durée d’abonnement invalide.")


def payment_price_is_valid(payment):
    if payment.tier not in PLAN_PRICES or payment.plan not in PLAN_LABELS:
        return False
    if payment.amount == plan_price(payment.tier, payment.plan):
        return True
    # Montant déjà proposé avant cette mise à jour : ne pas réécrire l'historique.
    return (payment.pricing_version == 1 and payment.tier == "standard"
            and payment.plan == "yearly" and payment.amount == Decimal("900000"))

PLAN_LABELS = {"monthly": "Mensuel", "yearly": "Annuel"}


def period_end(start, plan):
    if plan not in PLAN_LABELS:
        raise ValidationError("Durée invalide.")
    local = timezone.localtime(start) if timezone.is_aware(start) else start
    months = 1 if plan == "monthly" else 12
    index = local.year * 12 + local.month - 1 + months
    year, month = divmod(index, 12)
    month += 1
    return local.replace(year=year, month=month, day=min(local.day, calendar.monthrange(year, month)[1]))


def sync_existing_events(user_id, using="default"):
    from ..models import Event, EventCreationLog
    existing = Event.objects.using(using).filter(organizer_id=user_id, creation_log__isnull=True)
    for event in existing.iterator():
        created = event.created_at
        year = timezone.localtime(created).year if timezone.is_aware(created) else created.year
        EventCreationLog.objects.using(using).get_or_create(
            event_id=event.pk,
            defaults={"organizer_id": user_id, "event_name": event.name, "created_at": created, "year": year},
        )


def subscription_summary(user):
    from ..models import EventCreationLog, OrganizerSubscription
    now = timezone.now()
    year = timezone.localdate().year
    # Inclut les événements historiques encore présents, même avant l'initialisation.
    sync_existing_events(user.pk)
    active = OrganizerSubscription.objects.filter(
        organizer=user, starts_at__lte=now, ends_at__gt=now,
    ).order_by("-ends_at").first()
    used = EventCreationLog.objects.filter(organizer=user, year=year).count()
    return {"active_subscription": active, "year": year, "used": used,
            "remaining": max(0, FREE_EVENT_LIMIT-used), "limit": FREE_EVENT_LIMIT,
            "can_create": bool(active) or used < FREE_EVENT_LIMIT,
            "selected_tier": active.tier if active else user.organizer_tier}


def save_new_event(event, *args, **kwargs):
    """Appelé par Event.save : événement et registre sont enregistrés ensemble."""
    from ..models import Event, EventCreationLog, OrganizerSubscription, User
    using = kwargs.get("using") or router.db_for_write(Event, instance=event)
    with transaction.atomic(using=using):
        user = User.objects.using(using).select_for_update().get(pk=event.organizer_id)
        if not user.is_active or user.role != "organizer":
            raise ValidationError("La création nécessite un compte organisateur actif.")
        sync_existing_events(user.pk, using)
        now = timezone.now()
        year = timezone.localdate(now).year
        active = OrganizerSubscription.objects.using(using).filter(
            organizer_id=user.pk, starts_at__lte=now, ends_at__gt=now,
        ).order_by("-ends_at").first()
        if active:
            validate_event_period(event, active)
        used = EventCreationLog.objects.using(using).filter(organizer_id=user.pk, year=year).count()
        if not active and used >= FREE_EVENT_LIMIT:
            raise ValidationError("Votre quota gratuit de 2 créations pour cette année est atteint. Un abonnement actif est nécessaire.")
        # Appeler le parent évite de rappeler Event.save.
        super(Event, event).save(*args, **kwargs)
        EventCreationLog.objects.using(using).create(
            organizer_id=user.pk, event_id=event.pk, event_name=event.name,
            created_at=event.created_at, year=year, subscription=active,
        )


def validate_event_period(event, subscription):
    start = datetime.combine(event.date, event.start_time)
    if timezone.is_aware(subscription.starts_at):
        start = timezone.make_aware(start, timezone.get_current_timezone())
    if not subscription.starts_at <= start < subscription.ends_at:
        raise ValidationError("La date et l’heure de l’événement doivent être comprises dans la période de votre abonnement actif.")
    if event.end_time:
        end = datetime.combine(event.date, event.end_time)
        if event.end_time <= event.start_time:
            end += timedelta(days=1)
        if timezone.is_aware(subscription.starts_at):
            end = timezone.make_aware(end, timezone.get_current_timezone())
        if end > subscription.ends_at:
            raise ValidationError("La fin de l’événement dépasse la période de votre abonnement.")


def save_existing_event(event, *args, **kwargs):
    from ..models import Event, EventCreationLog, OrganizerSubscription, User
    using = kwargs.get("using") or router.db_for_write(Event, instance=event)
    with transaction.atomic(using=using):
        User.objects.using(using).select_for_update().get(pk=event.organizer_id)
        original = Event.objects.using(using).get(pk=event.pk)
        if original.organizer_id != event.organizer_id:
            raise ValidationError("Le transfert d’un événement à un autre organisateur n’est pas autorisé.")
        changed = original.date != event.date or original.start_time != event.start_time or original.end_time != event.end_time
        log = EventCreationLog.objects.using(using).filter(event_id=event.pk).first()
        if changed and log and log.subscription_id:
            now = timezone.now()
            active = OrganizerSubscription.objects.using(using).filter(
                organizer_id=event.organizer_id, starts_at__lte=now, ends_at__gt=now,
            ).order_by("-ends_at").first()
            if not active:
                raise ValidationError("Un abonnement actif est nécessaire pour déplacer un événement créé avec un abonnement.")
            validate_event_period(event, active)
        return super(Event, event).save(*args, **kwargs)
