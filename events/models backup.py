from django.db import models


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
        "auth.User",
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

    def __str__(self):
        return self.name
    
class Ticket(models.Model):
    number = models.PositiveIntegerField(
        verbose_name="Numéro"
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
        return str(self.number)

class Reservation(models.Model):
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.CASCADE,
        related_name="reservations",
        verbose_name="Ticket"
    )
    
    user = models.ForeignKey(
        "auth.User",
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
    
    class Meta:
        verbose_name = "Réservation"
        verbose_name_plural = "Réservations"
        ordering = ["event"]

    def __str__(self):
        return f"Réservation pour {self.user} - {self.event}"
    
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
        "auth.User",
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
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Publiée"
            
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
    
