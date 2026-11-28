from django.conf import settings
from django.db import models
from django.contrib.auth.models import AbstractUser
import uuid
from django.utils import timezone

class SubscriptionTier(models.TextChoices):
    STANDARD = "standard", "Standard"
    VIP = "vip", "VIP"
    PREMIUM = "premium", "Premium"


class User(AbstractUser):
    organizer_tier = models.CharField(
        max_length=10,
        choices=SubscriptionTier.choices,
        default=SubscriptionTier.STANDARD,
        verbose_name="Catégorie organisateur gratuite",
    )

    ROLE_CHOICES = [
        ("participant", "Participant"),
        ("organizer", "Organisateur"),
        ("admin", "Administrateur"),
    ]

    email = models.EmailField(
        unique=True,
        verbose_name="Adresse e-mail",
    )

    phone = models.CharField(
        max_length=20,
        blank=True,
        verbose_name="Téléphone",
    )

    birth_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de naissance",
    )

    photo = models.ImageField(
        upload_to="profiles/",
        blank=True,
        verbose_name="Photo de profil",
    )

    role = models.CharField(
        max_length=20,
        choices=ROLE_CHOICES,
        default="participant",
        verbose_name="Rôle",
    )

    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
        ordering = ["-date_joined"]

    def __str__(self):
        return f"{self.email} - {self.username}"
    
    
    
class Category(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Nom"
    )

    description = models.TextField(
        blank=True,
        verbose_name="Description"
    )

    icon = models.CharField(
        max_length=100,
        blank=True,
        default="fa-calendar",
        verbose_name="Icône"
    )

    is_active = models.BooleanField(
        default=True,
        verbose_name="Active"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Date de modification"
    )

    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Event(models.Model):

    name = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="Nom"
    )
    
    description = models.TextField(
            blank=True,
            verbose_name="Description"
    )

    image = models.ImageField(
        upload_to="images/",
        blank=True,
        null=True,
        verbose_name="Image"
    )
    
    video = models.FileField(
        upload_to="videos/",
        blank=True,
        null=True,
        verbose_name="Vidéo"
    )
    
    category = models.ForeignKey(
            Category,
            on_delete=models.PROTECT,
            related_name="events",
            verbose_name="Catégorie"
    )
    
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="organized_events",
        verbose_name="Organisateur"
    )

    location = models.CharField(
        blank=False,
        max_length=100,
        verbose_name="Lieu"
    )
    
    date = models.DateField(
        verbose_name="Date"
    )

    start_time = models.TimeField(
        verbose_name="Heure de début"
    )

    end_time = models.TimeField(
        blank=True,
        null=True,
        verbose_name="Heure de fin"
    )
    
    @property
    def is_finished(self):
        now = timezone.localtime()

        if self.date < now.date():
            return True

        if self.date > now.date():
            return False

        # Sans heure de fin, l'événement reste disponible
        # jusqu'à la fin de la journée.
        return (
            self.end_time is not None
            and now.time() >= self.end_time
        )
    
    class Status(models.TextChoices):
        DRAFT = "draft", "Brouillon"
        PUBLISHED = "published", "Publié"
        ARCHIVED = "archived", "Archivé"
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name="Statut"
    )
    
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création"
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Date de modification"
    )

    class Meta:
        verbose_name = "Événement"
        verbose_name_plural = "Événements"
        ordering = ["date"]

    def save(self, *args, **kwargs):
        if self._state.adding:
            from .services.subscriptions import save_new_event
            return save_new_event(self, *args, **kwargs)
        from .services.subscriptions import save_existing_event
        return save_existing_event(self, *args, **kwargs)

    def __str__(self):
        return self.name

class Ticket(models.Model):
    
    class Category(models.TextChoices):
        STANDARD = "standard", "STANDARD"
        VIP = "vip", "VIP"
        PREMIUM = "premium", "PREMIUM"

    category = models.CharField(
        max_length=10,
        choices=Category.choices,
        default=Category.STANDARD,
        verbose_name="Catégorie du billet"
    )
    
    number = models.PositiveIntegerField(
        verbose_name="Numéro"
    )
    
    @property
    def remaining(self):
        return max(
            self.quantity - self.quantity_sold,
            0
    )
    
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Prix"
    )
    
    quantity = models.PositiveIntegerField(
        verbose_name="Quantité"
    )

    quantity_sold = models.PositiveIntegerField(
        default=0,
        verbose_name="Quantité vendue"
    )
    
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="tickets",
        verbose_name="Événement"
    )
    
    description = models.TextField(
        blank=True,
        verbose_name="Description"
    )
     
    class Meta:
        verbose_name = "Ticket"
        verbose_name_plural = "Tickets"
        ordering = ["id"]

        constraints = [
            models.UniqueConstraint(
                fields=["event", "number"],
                name="unique_ticket_number_per_event"
            )
        ]

    def __str__(self):
        return (
            f"{self.event.name} - "
            f"{self.get_category_display()} - "
            f"N°{self.number}"
        )

class Reservation(models.Model):
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name="reservations",
        verbose_name="Ticket"
    )
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reservations",
        verbose_name="Utilisateur"
    )
    
    quantity = models.PositiveIntegerField(
        verbose_name="Quantité"
    )
    
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Montant"
    )
    
    @property
    def latest_payment(self):
        return max(
            self.payments.all(),
            key=lambda payment: payment.created_at,
            default=None
        )
    
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmée"
        CANCELLED = "cancelled", "Annulée"
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name="Statut"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création"
    )
    class RefundStatus(models.TextChoices):
        NONE = "none", "Aucun remboursement"
        PENDING = "pending", "À rembourser"
        COMPLETED = "completed", "Remboursé"

    cancelled_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date d’annulation",
    )

    refund_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        verbose_name="Montant à rembourser",
    )

    refund_status = models.CharField(
        max_length=20,
        choices=RefundStatus.choices,
        default=RefundStatus.NONE,
        verbose_name="Statut du remboursement",
    )

    refunded_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date du remboursement",
    )

    refund_reference = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Référence du remboursement",
    )
    class Meta:
        verbose_name = "Réservation"
        verbose_name_plural = "Réservations"
        ordering = ["created_at"]

    def __str__(self):
        return f"Réservation pour {self.user} - {self.ticket.event}"
    
class Payment(models.Model):
    reservation = models.ForeignKey(
        Reservation,
        on_delete=models.CASCADE,
        related_name="payments",
        verbose_name="Réservation"
    )
    
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        verbose_name="Montant"
    )
    
    class PaymentMethod(models.TextChoices):
        ORANGE = "orange", "Orange Money"
        YAS = "yas", "MVola"
        AIRTEL = "airtel", "Airtel Money"
        CASH = "cash", "Espèces"

    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CASH,
        verbose_name="Paiement"
    )
    
    transaction_id = models.CharField(
        max_length=100,
        unique=True,
        verbose_name="ID de transaction"
    )
    
    screenshot = models.ImageField(
        upload_to="screenshots/",
        blank=False,
        verbose_name="Capture d'écran"
    )
    
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmé"
        FAILED = "failed", "Echoué"
        
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name="Statut"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création"
    )
    
    class Meta:
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"
        ordering = ["created_at"]

    def __str__(self):
        return f"Paiement pour - {self.reservation} - {self.amount}"
    
class Review(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Utilisateur"
    )
    
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name="Événement"
    )
    
    class Rating(models.TextChoices):
        BAD = "bad", "Non satisfait"
        GOOD = "good", "Satisfait"
        VERY_GOOD = "very_good", "Très satisfait"
        
    rating = models.CharField(
        max_length=20,
        choices=Rating.choices,
        default=Rating.GOOD,
        verbose_name="Note"
    )
    
    comment = models.TextField(
        max_length=300,
        blank=True,
        verbose_name="Commentaire"
    )
    
    class Status(models.TextChoices):
        DRAFT = "draft", "En attente de validation"
        PUBLISHED = "published", "Approuvée"
        REJECTED = "rejected", "Refusée"
            
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name="Statut"
    )
    
    created_at = models.DateTimeField(
            auto_now_add=True,
            verbose_name="Date de création"
    )
    
    class Meta:
        verbose_name = "Note"
        verbose_name_plural = "Notes"
        ordering = ["user"]

    def __str__(self):
        return f"Avis pour - {self.event} - {self.user}"
    
class ContactMessage(models.Model):
    name = models.CharField(
        max_length=100,
        verbose_name="Nom"
    )
    
    email = models.EmailField(
        max_length=100,
    )
    
    subject = models.CharField(
        max_length=300,
    )
    
    message = models.TextField(
        verbose_name="Message"
    )
    
    is_read = models.BooleanField(
        default=False,
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création"
    )
    
    class Meta:
        verbose_name = "Message"
        verbose_name_plural = "Messages"
        ordering = ["name"]
    
    def __str__(self):
        return self.name
    

class ElectronicTicket(models.Model):

    reservation = models.OneToOneField(
        "events.Reservation",
        on_delete=models.CASCADE,
        related_name="electronic_ticket"
    )

    code = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    is_used = models.BooleanField(
        default=False,
        verbose_name="Billet utilisé"
    )

    used_at = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de validation"
    )

    checked_in_count = models.PositiveIntegerField(
        default=0,
        verbose_name="Nombre d'entrées validées"
    )

    last_checked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="last_checked_tickets",
        verbose_name="Dernier contrôleur"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    @property
    def remaining_entries(self):
        return max(
            self.reservation.quantity - self.checked_in_count,
            0
        )

    class Meta:
        verbose_name = "Billet électronique"
        verbose_name_plural = "Billets électroniques"

    def __str__(self):
        return f"Billet électronique #{self.reservation_id}"


class Notification(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="event_notifications"
    )

    title = models.CharField(max_length=150)
    message = models.TextField()

    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


from django.conf import settings
from django.db import models


class Favorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="favorites"
    )

    event = models.ForeignKey(
        "Event",
        on_delete=models.CASCADE,
        related_name="favorites"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "event"],
                name="unique_user_event_favorite"
            )
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} - {self.event}"

class OrganizerRequest(models.Model):
    phone = models.CharField(max_length=20, blank=True, default="")
    stat_number = models.CharField(max_length=60, blank=True, default="")
    nif_number = models.CharField(max_length=60, blank=True, default="")
    rcs_number = models.CharField(max_length=100, blank=True, default="")
    documents_version = models.PositiveSmallIntegerField(default=0, editable=False)
    photo_data = models.BinaryField(default=bytes, blank=True, editable=False)
    photo_content_type = models.CharField(max_length=30, blank=True, default="", editable=False)
    stat_data = models.BinaryField(default=bytes, blank=True, editable=False)
    stat_content_type = models.CharField(max_length=30, blank=True, default="", editable=False)
    nif_data = models.BinaryField(default=bytes, blank=True, editable=False)
    nif_content_type = models.CharField(max_length=30, blank=True, default="", editable=False)
    rcs_data = models.BinaryField(default=bytes, blank=True, editable=False)
    rcs_content_type = models.CharField(max_length=30, blank=True, default="", editable=False)

    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        APPROVED = "approved", "Acceptée"
        REJECTED = "rejected", "Refusée"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="organizer_requests",
    )
    motivation = models.TextField(max_length=2000)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    admin_comment = models.TextField(max_length=2000, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="reviewed_organizer_requests",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = "Demande organisateur"
        verbose_name_plural = "Demandes organisateur"
        constraints = [
            models.UniqueConstraint(
                fields=["user"], condition=models.Q(status="pending"),
                name="events_one_pending_organizer_request",
            ),
        ]

    def __str__(self):
        return f"{self.user} — {self.get_status_display()}"


# Ces modèles sont déjà intégrés au models.py complet de l'archive.
class SubscriptionPayment(models.Model):
    tier = models.CharField(max_length=10, choices=SubscriptionTier.choices, default=SubscriptionTier.STANDARD)
    pricing_version = models.PositiveSmallIntegerField(default=1, editable=False)

    class Plan(models.TextChoices):
        MONTHLY = "monthly", "Mensuel"
        YEARLY = "yearly", "Annuel"

    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        APPROVED = "approved", "Validé"
        REJECTED = "rejected", "Refusé"

    class Method(models.TextChoices):
        YAS = "yas", "MVola"
        ORANGE = "orange", "Orange Money"
        AIRTEL = "airtel", "Airtel Money"
        CASH = "cash", "Espèces"

    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="subscription_payments")
    plan = models.CharField(max_length=10, choices=Plan.choices)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(max_length=10, choices=Method.choices)
    transaction_id = models.CharField(max_length=100, unique=True)
    # Justificatif privé : aucune URL publique MEDIA_URL.
    proof_data = models.BinaryField(editable=False)
    proof_content_type = models.CharField(max_length=30)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    admin_comment = models.TextField(max_length=2000, blank=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="reviewed_subscription_payments")
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [models.UniqueConstraint(fields=["organizer"], condition=models.Q(status="pending"), name="events_one_pending_subscription_payment")]

    def __str__(self):
        return f"Abonnement #{self.pk} — {self.get_tier_display()} {self.get_plan_display()} — {self.get_status_display()}"


class OrganizerSubscription(models.Model):
    tier = models.CharField(max_length=10, choices=SubscriptionTier.choices, default=SubscriptionTier.STANDARD)

    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="subscriptions")
    payment = models.OneToOneField(SubscriptionPayment, on_delete=models.PROTECT, related_name="subscription")
    plan = models.CharField(max_length=10, choices=SubscriptionPayment.Plan.choices)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-ends_at"]
        constraints = [models.CheckConstraint(condition=models.Q(ends_at__gt=models.F("starts_at")), name="events_subscription_positive_period")]

    def __str__(self):
        return f"{self.get_tier_display()} {self.get_plan_display()} jusqu’au {self.ends_at:%d/%m/%Y}"


class EventCreationLog(models.Model):
    subscription = models.ForeignKey(OrganizerSubscription, on_delete=models.PROTECT, null=True, blank=True, related_name="event_creations")
    organizer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="event_creation_logs")
    event = models.OneToOneField("Event", on_delete=models.SET_NULL, null=True, blank=True, related_name="creation_log")
    event_name = models.CharField(max_length=100)
    created_at = models.DateTimeField()
    year = models.PositiveIntegerField(db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["organizer", "year"], name="events_creation_year_idx")]
