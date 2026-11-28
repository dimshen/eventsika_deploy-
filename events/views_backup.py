# ==========================================
# DJANGO CONTRIB
# ==========================================

from django.contrib import messages
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.hashers import make_password
from django.contrib.auth.decorators import login_required

# ==========================================
# HTTP ET SHORTCUTS
# ==========================================

from django.shortcuts import (
    render,
    redirect,
    get_object_or_404,
)

from django.http import (
    JsonResponse,
    HttpResponse,
    FileResponse,
    Http404,
)

from django.views.decorators.http import (
    require_POST,
    require_http_methods,
)

from django.urls import reverse

# ==========================================
# BASE DE DONNÉES
# ==========================================

from django.db import transaction

from django.db.models import (
    F,
    Sum,
    Count,
    Q,
)

# ==========================================
# CONFIGURATION ET UTILITAIRES
# ==========================================

from django.conf import settings
from django.utils import timezone
from django.core.exceptions import (
    PermissionDenied,
    ValidationError,
)
from django.core.paginator import Paginator
from django.utils.http import url_has_allowed_host_and_scheme

import uuid
import time

# ==========================================
# MODÈLES EVENTSIKA
# ==========================================

from .models import (
    Event,
    Category,
    User,
    Ticket,
    Reservation,
    Payment,
    ElectronicTicket,
    Notification,
    Favorite,
)

# ==========================================
# FORMULAIRES EVENTSIKA
# ==========================================

from .forms import (
    EventForm,
    TicketForm,
    ReservationForm,
)

# ==========================================
# QR CODE
# ==========================================

from .utils.qr_code import generate_qr_code

# Create your views here.

def home_views(request):

    today = timezone.localdate()

    # Événement à la une
    featured_event = (
        Event.objects
        .filter(
            status=Event.Status.PUBLISHED,
            date__gte=today
        )
        .select_related("category")
        .order_by("date", "start_time")
        .first()
    )

    # Catégories actives
    categories = Category.objects.filter(
        is_active=True
    ).order_by("name")

    # Un événement par catégorie
    popular_events = []

    for category in categories:

        event = (
            Event.objects
            .filter(
                category=category,
                status=Event.Status.PUBLISHED,
                date__gte=today
            )
            .order_by("date", "start_time")
            .first()
        )

        if event:
            popular_events.append(event)
    # Toutes les catégories actives et leur nombre d'événements
    categories = (
        Category.objects.filter(is_active=True).annotate(
            total_events=Count(
                "events",
                filter=Q(events__status=Event.Status.PUBLISHED)
            )
        ).order_by("name")
    )
    
    featured_events = (
        Event.objects
        .filter(status="published", date__gte=timezone.localdate())
        .select_related("category", "organizer")
        .order_by("date")[:6]
    )

    favorite_event_ids = set()

    if request.user.is_authenticated:
        favorite_event_ids = set(
            Favorite.objects.filter(
                user=request.user
            ).values_list("event_id", flat=True)
        )
        
    context = {
        "page": "home",
        "featured_event": featured_event,
        "popular_events": popular_events,
        "categories": categories,
        "favorite_event_ids": favorite_event_ids,
        'featured_events' : featured_events
    }

    return render(
        request,
        "pages/index.html",
        context
    )

def event_list(request):

    # Toutes les catégories actives
    categories = Category.objects.filter(
        is_active=True
    ).order_by("name")

    # Événements publiés
    events = (
        Event.objects
        .filter(status=Event.Status.PUBLISHED)
        .select_related("category")
    )

    # ==========================
    # FILTRE PAR CATÉGORIE
    # ==========================

    category_id = request.GET.get("category")

    if category_id:
        events = events.filter(
            category_id=category_id
        )

    # ==========================
    # RECHERCHE
    # ==========================

    search = request.GET.get("search", "").strip()

    if search:
        events = events.filter(
            name__icontains=search
        )

    # ==========================
    # TRI
    # ==========================

    events = events.order_by("-date")

    # ==========================
    # PAGINATION
    # ==========================

    paginator = Paginator(events, 6)

    page_number = request.GET.get("page")

    page_obj = paginator.get_page(page_number)
    
    favorite_event_ids = set()
    
    if request.user.is_authenticated:
        favorite_event_ids = set(
            Favorite.objects.filter(
                user=request.user
            ).values_list("event_id", flat=True)
        )

    context = {
        "events": page_obj,
        "page_obj": page_obj,
        "categories": categories,
        "selected_category": category_id,
        "search": search,
        "page": "events",
        "favorite_event_ids": favorite_event_ids,
    }

    return render(
        request,
        "pages/events/list.html",
        context
    )

def organizer(request):

    # Événements publiés
    events_count = Event.objects.filter(
        status="published"
    ).count()

    # Réservations confirmées
    confirmed_reservations = Reservation.objects.filter(
        status="confirmed"
    )

    reservations_count = confirmed_reservations.count()

    # Places réservées (réservations confirmées)
    participants_count = (
        confirmed_reservations.aggregate(
            total=Sum("quantity")
        )["total"] or 0
    )

    # Places encore disponibles
    tickets = Ticket.objects.filter(
        event__status="published"
    )

    tickets_total = tickets.aggregate(
        total=Sum("quantity")
    )["total"] or 0

    tickets_sold = tickets.aggregate(
        total=Sum("quantity_sold")
    )["total"] or 0

    tickets_available = max(
        tickets_total - tickets_sold, 0
    )

    # Prochain événement publié
    next_event = Event.objects.filter(
        status="published",
        date__gte=timezone.localdate()
    ).order_by("date", "start_time").first()

    context = {
        "page": "organizer",
        "events_count": events_count,
        "reservations_count": reservations_count,
        "tickets_available": tickets_available,
        "participants_count": participants_count,
        "next_event": next_event,
    }

    return render(
        request,
        "pages/events/organizer.html",
        context
    )


def features_list(request):
    context = {"page" : "features"}
    return render(request, "pages/events/features.html", context)

def about(request):
    context = {"page" : "about"}
    return render(request, "pages/events/about.html", context)

def contact(request):
    context = {"page" : "contact"}
    return render(request, "pages/events/contact.html", context)

def login_view(request):

    if request.user.is_authenticated:
        return redirect("events:home")

    if request.method == "POST":
        email = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        errors = []

        if not email:
            errors.append("L'adresse e-mail est obligatoire.")

        if not password:
            errors.append("Le mot de passe est obligatoire.")

        if not errors:
            try:
                user = User.objects.get(email=email)
                authenticated_user = authenticate(
                    request,
                    username=user.username,
                    password=password,
                )
                
                if authenticated_user is not None:
                    login(request, authenticated_user)
                    messages.success(
                        request,
                        f"Bienvenue {authenticated_user.username} !"
                    )

                    return redirect("events:home")

                else:

                    messages.error(
                        request,
                        "Adresse e-mail ou mot de passe incorrect."
                    )

            except User.DoesNotExist:

                messages.error(
                    request,
                    "Adresse e-mail ou mot de passe incorrect."
                )

        for error in errors:
            messages.error(request, error)

    return render(
        request,
        "pages/auth/login.html",
        {"page": "login"},
    )

def register_view(request):
    
    if request.user.is_authenticated:
        return redirect("events:home")

    if request.method == "POST":

        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        password_confirm = request.POST.get("password_confirm", "")

        errors = []

        # Vérification email
        if not email:
            errors.append("L'adresse e-mail est obligatoire.")

        # Vérification mot de passe
        if not password:
            errors.append("Le mot de passe est obligatoire.")

        # Confirmation mot de passe
        if password != password_confirm:
            errors.append(
                "Les deux mots de passe ne correspondent pas."
            )

        # Vérification email existant
        if email and User.objects.filter(email=email).exists():
            errors.append(
                "Cette adresse e-mail est déjà utilisée."
            )

        # Création du compte
        if not errors:

            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                role="participant",
            )

            login(request, user)

            messages.success(
                request,
                "Bienvenue sur EventSika ! Votre compte a été créé."
            )

            return redirect("events:home")

        # Afficher les erreurs
        for error in errors:
            messages.error(request, error)

    return render(
        request,
        "pages/auth/auth.html",
        {
            "page": "register",
        }
    )
    
def logout_view(request):

    if request.method == "POST":
        logout(request)

    return redirect("events:home")


def event_detail(request, event_id):

    event = get_object_or_404(
        Event.objects.select_related(
            "category",
            "organizer"
        ),
        id=event_id,
        status=Event.Status.PUBLISHED
    )

    # Ordre d'affichage des catégories
    tickets = event.tickets.all().order_by(
        "category",
        "price"
    )

    # Regrouper les offres
    tickets_by_category = {
        "standard": [],
        "vip": [],
        "premium": [],
    }

    for ticket in tickets:
        tickets_by_category.setdefault(
            ticket.category, []
        ).append(ticket)

    reservation_form = ReservationForm(event=event)

    context = {
        "event": event,
        "tickets": tickets,
        "tickets_by_category": tickets_by_category,
        "reservation_form": reservation_form,
        "page": "events",
    }

    return render(
        request,
        "pages/events/detail.html",
        context
    )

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
def organizer_events(request):

    # Seuls les organisateurs peuvent accéder à cette page
    if request.user.role != "organizer":
        return redirect("events:home")

    # Récupérer uniquement les événements
    # de l'organisateur connecté
    events = (
        Event.objects
        .filter(organizer=request.user)
        .select_related("category")
        .order_by("-created_at")
    )

    context = {
        "dashboard_page": "events",
        "events": events,
    }

    return render(
        request,
        "pages/organizer/events/list.html",
        context
    )
    
@login_required
def organizer_event_create(request):

    if request.user.role != "organizer":
        return redirect("events:home")

    if request.method == "POST":

        form = EventForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            event = form.save(commit=False)

            # L'organisateur est automatiquement
            # l'utilisateur connecté
            event.organizer = request.user

            event.save()

            return redirect(
                "events:organizer_events"
            )

    else:

        form = EventForm()

    context = {
        "dashboard_page": "events",
        "form": form,
    }

    return render(
        request,
        "pages/organizer/events/create.html",
        context
    )
    
@login_required
def organizer_event_edit(request, event_id):

    # Seuls les organisateurs peuvent accéder
    if request.user.role != "organizer":
        return redirect("events:home")

    # Chercher l'événement
    # ET vérifier qu'il appartient à l'utilisateur connecté
    event = get_object_or_404(
        Event,
        id=event_id,
        organizer=request.user
    )

    if request.method == "POST":

        form = EventForm(
            request.POST,
            request.FILES,
            instance=event
        )

        if form.is_valid():

            form.save()

            return redirect(
                "events:organizer_events"
            )

    else:

        form = EventForm(
            instance=event
        )

    context = {
        "dashboard_page": "events",
        "form": form,
        "event": event,
    }

    return render(
        request,
        "pages/organizer/events/edit.html",
        context
    )
    
@login_required
def organizer_event_delete(request, event_id):

    # Seuls les organisateurs peuvent accéder
    if request.user.role != "organizer":
        return redirect("events:home")

    # L'événement doit appartenir
    # à l'organisateur connecté
    event = get_object_or_404(
        Event,
        id=event_id,
        organizer=request.user
    )

    if request.method == "POST":

        event.delete()

        return redirect(
            "events:organizer_events"
        )

    context = {
        "dashboard_page": "events",
        "event": event,
    }

    return render(
        request,
        "pages/organizer/events/delete.html",
        context
    )
    
@login_required
def organizer_event_detail(request, event_id):

    if request.user.role != "organizer":
        return redirect("events:home")

    event = get_object_or_404(
        Event.objects.select_related("category", "organizer"),
        id=event_id,
        organizer=request.user
    )

    context = {
        "dashboard_page": "events",
        "event": event,
    }

    return render(
        request,
        "pages/organizer/events/detail.html",
        context
    )
    
@login_required
def organizer_tickets(request):

    if request.user.role != "organizer":
        return redirect("events:home")

    tickets = (
        Ticket.objects
        .filter(event__organizer=request.user)
        .select_related("event")
        .order_by("-id")
    )

    context = {
        "dashboard_page": "tickets",
        "tickets": tickets,
    }

    return render(
        request,
        "pages/organizer/tickets/list.html",
        context
    )
    
@login_required
def organizer_ticket_create(request):

    # Vérifier que l'utilisateur est organisateur
    if request.user.role != "organizer":
        return redirect("events:home")

    # Initialiser le formulaire
    form = TicketForm(
        request.POST or None,
        organizer=request.user
    )

    # Enregistrer le billet
    if request.method == "POST" and form.is_valid():

        ticket = form.save(commit=False)

        ticket.quantity_sold = 0

        ticket.save()

        messages.success(
            request,
            "Billet créé avec succès !"
        )

        return redirect("events:organizer_tickets")

    # Afficher le formulaire
    context = {
        "dashboard_page": "tickets",
        "form": form,
    }

    return render(
        request,
        "pages/organizer/tickets/create.html",
        context
    )
    
@login_required
def organizer_ticket_edit(request, ticket_id):

    if request.user.role != "organizer":
        return redirect("events:home")

    ticket = get_object_or_404(
        Ticket,
        id=ticket_id,
        event__organizer=request.user
    )

    form = TicketForm(
        request.POST or None,
        instance=ticket,
        organizer=request.user
    )

    if request.method == "POST" and form.is_valid():

        form.save()

        messages.success(
            request,
            "Le billet a été modifié avec succès."
        )

        return redirect("events:organizer_tickets")

    context = {
        "dashboard_page": "tickets",
        "form": form,
        "ticket": ticket,
    }

    return render(
        request,
        "pages/organizer/tickets/edit.html",
        context
    )
    
@login_required
def organizer_ticket_delete(request, ticket_id):

    if request.user.role != "organizer":
        return redirect("events:home")

    ticket = get_object_or_404(
        Ticket,
        id=ticket_id,
        event__organizer=request.user
    )

    if request.method == "POST":

        if ticket.reservation_set.exists():
            messages.error(
                request,
                "Impossible de supprimer ce billet : "
                "des réservations y sont associées."
            )
            return redirect("events:organizer_tickets")

        ticket.delete()

        messages.success(
            request,
            "Le billet a été supprimé avec succès."
        )

        return redirect("events:organizer_tickets")

    return render(
        request,
        "pages/organizer/tickets/delete.html",
        {
            "dashboard_page": "tickets",
            "ticket": ticket,
        }
    )
    

@login_required
@require_POST
def reserve_ticket(request, event_id):

    # 1. Vérifier que l'événement est publié
    event = get_object_or_404(
        Event,
        id=event_id,
        status=Event.Status.PUBLISHED
    )

    # 2. Valider le formulaire
    form = ReservationForm(
        request.POST,
        event=event
    )

    if not form.is_valid():
        messages.error(
            request,
            "Veuillez vérifier les informations de réservation."
        )
        return redirect(
            "events:detail",
            event_id=event.id
        )

    selected_ticket = form.cleaned_data["ticket"]
    quantity = form.cleaned_data["quantity"]

    # 3. Réserver les places de manière atomique
    with transaction.atomic():

        updated = Ticket.objects.filter(
            pk=selected_ticket.pk,
            event=event,
            quantity__gte=F("quantity_sold") + quantity
        ).update(
            quantity_sold=F("quantity_sold") + quantity
        )

        if not updated:
            messages.error(
                request,
                "Il n'y a plus assez de billets disponibles."
            )
            return redirect(
                "events:detail",
                event_id=event.id
            )

        # 4. Récupérer le billet
        ticket = Ticket.objects.get(
            pk=selected_ticket.pk
        )

        # 5. Calculer le montant côté serveur
        amount = ticket.price * quantity

        # True si le montant est égal à 0 Ar
        is_free = amount == 0

        # 6. Déterminer le statut
        status = (
            Reservation.Status.CONFIRMED
            if is_free
            else Reservation.Status.PENDING
        )

        # 7. Créer la réservation
        reservation = Reservation.objects.create(
            user=request.user,
            ticket=ticket,
            quantity=quantity,
            amount=amount,
            status=status
        )

        # 8. Générer le billet électronique
        # uniquement pour les réservations gratuites
        if is_free:
            ElectronicTicket.objects.get_or_create(
                reservation=reservation
            )

        # 9. Notifier l'organisateur
        Notification.objects.create(
            user=event.organizer,
            title=(
                "Réservation gratuite confirmée"
                if is_free
                else "Nouvelle réservation"
            ),
            message=(
                f"Réservation #{reservation.id} : "
                f"{quantity} place(s) "
                f"{ticket.get_category_display()} "
                f"pour {event.name}. "
                f"Montant : {amount} Ar. "
                + (
                    "Réservation confirmée automatiquement."
                    if is_free
                    else "En attente de paiement."
                )
            )
        )

    # 10. Redirection après validation

    if is_free:

        messages.success(
            request,
            "Votre réservation gratuite est confirmée ! "
            "Votre billet électronique est disponible."
        )

        return redirect(
            "events:electronic_ticket",
            reservation_id=reservation.id
        )

    messages.success(
        request,
        "Votre réservation a été enregistrée. "
        "Veuillez maintenant effectuer le paiement."
    )

    return redirect(
        "events:payment_checkout",
        reservation_id=reservation.id
    )


@login_required
def my_reservations(request):

    reservations = (
        Reservation.objects
        .filter(user=request.user)
        .select_related(
            "ticket",
            "ticket__event"
        )
        .order_by("-id")
    )

    context = {
        "page": "my_reservations",
        "reservations": reservations,
    }

    return render(
        request,
        "pages/reservations/list.html",
        context
    )
    

# ==========================================
# RÉSERVATIONS - DASHBOARD ORGANISATEUR
# ==========================================

@login_required
def organizer_reservations(request):

    if request.user.role != "organizer":
        return redirect("events:home")

    reservations = (
        Reservation.objects
        .filter(ticket__event__organizer=request.user)
        .select_related(
            "user",
            "ticket",
            "ticket__event"
        )
        .prefetch_related("payments")
        .order_by("-id")
    )

    context = {
        "dashboard_page": "reservations",
        "reservations": reservations,

        "total_reservations": reservations.count(),

        "pending_count": reservations.filter(
            status=Reservation.Status.PENDING
        ).count(),

        "confirmed_count": reservations.filter(
            status=Reservation.Status.CONFIRMED
        ).count(),

        "cancelled_count": reservations.filter(
            status=Reservation.Status.CANCELLED
        ).count(),
    }

    return render(
        request,
        "pages/organizer/reservations/list.html",
        context
    )




@login_required
@require_POST
def organizer_reservation_confirm(request, reservation_id):

    if request.user.role != "organizer":
        return redirect("events:home")

    with transaction.atomic():

        reservation = get_object_or_404(
            Reservation.objects.select_for_update(),
            id=reservation_id,
            ticket__event__organizer=request.user
        )

        # 1. Vérifier le statut de la réservation
        if reservation.status != Reservation.Status.PENDING:

            messages.error(
                request,
                "Seules les réservations en attente peuvent être confirmées."
            )

        # 2. Vérifier le paiement pour les billets payants
        elif (
            reservation.amount > 0
            and not reservation.payments.filter(
                status=Payment.Status.CONFIRMED,
                amount=reservation.amount
            ).exists()
        ):

            messages.error(
                request,
                "Impossible de confirmer cette réservation : "
                "aucun paiement validé correspondant au montant."
            )

        # 3. Confirmer la réservation
        else:

            reservation.status = Reservation.Status.CONFIRMED
            reservation.save(update_fields=["status"])

            messages.success(
                request,
                "La réservation a été confirmée."
            )

    return redirect("events:organizer_reservations")



@login_required
@require_POST
def organizer_reservation_cancel(request, reservation_id):

    if request.user.role != "organizer":
        return redirect("events:home")

    with transaction.atomic():

        reservation = get_object_or_404(
            Reservation.objects.select_for_update(),
            id=reservation_id,
            ticket__event__organizer=request.user
        )

        if reservation.status == Reservation.Status.CANCELLED:
            messages.warning(
                request,
                "Cette réservation est déjà annulée."
            )

        else:
            # Libérer les places réservées
            updated = Ticket.objects.filter(
                pk=reservation.ticket_id,
                quantity_sold__gte=reservation.quantity
            ).update(
                quantity_sold=F("quantity_sold") - reservation.quantity
            )

            if not updated:
                messages.error(
                    request,
                    "Impossible de rétablir le stock des billets."
                )
            else:
                reservation.status = Reservation.Status.CANCELLED
                reservation.save(update_fields=["status"])

                messages.success(
                    request,
                    "Réservation annulée et billets remis en stock."
                )

    return redirect("events:organizer_reservations")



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

def get_owned_reservation(request, reservation_id):
    reservation = get_object_or_404(
        Reservation.objects.select_related(
            "ticket__event"
        ),
        pk=reservation_id
    )

    # À adapter si ton modèle Reservation utilise
    # un autre champ pour désigner le participant.
    if reservation.user_id != request.user.pk:
        raise PermissionDenied

    return reservation


@login_required
def electronic_ticket_detail(request, reservation_id):

    reservation = get_owned_reservation(
        request,
        reservation_id
    )

    if reservation.status != "confirmed":
        return HttpResponse(
            "Cette réservation n'est pas confirmée.",
            status=403
        )

    electronic_ticket, created = (
        ElectronicTicket.objects.get_or_create(
            reservation=reservation
        )
    )

    return render(
        request,
        "pages/events/electronic_ticket.html",
        {
            "reservation": reservation,
            "electronic_ticket": electronic_ticket,
        }
    )


@login_required
def electronic_ticket_qr(request, reservation_id):

    reservation = get_owned_reservation(
        request,
        reservation_id
    )

    if reservation.status != "confirmed":
        return HttpResponse(status=403)

    electronic_ticket = get_object_or_404(
        ElectronicTicket,
        reservation=reservation
    )

    image = generate_qr_code(
        electronic_ticket.code
    )

    return HttpResponse(
        image,
        content_type="image/png"
    )




@login_required
@require_http_methods(["GET", "POST"])
def validate_ticket(request):

    template = "pages/events/validate_ticket.html"

    if request.user.role != "organizer":
        raise PermissionDenied(
            "Accès réservé aux organisateurs."
        )

    if request.method == "GET":
        return render(request, template)

    code = request.POST.get("code", "").strip()

    try:
        ticket_code = uuid.UUID(code)
    except (ValueError, AttributeError):
        return render(request, template, {
            "error": "Le QR Code est invalide."
        })

    with transaction.atomic():

        # Verrouiller la réservation afin d'éviter
        # deux validations simultanées.
        reservation = (
            Reservation.objects
            .select_for_update()
            .select_related("ticket__event", "user")
            .filter(
                electronic_ticket__code=ticket_code,
                ticket__event__organizer=request.user
            )
            .first()
        )

        if reservation is None:
            return render(request, template, {
                "error": "Billet introuvable ou accès refusé."
            })

        electronic_ticket = (
            ElectronicTicket.objects
            .select_for_update()
            .get(reservation=reservation)
        )

        if reservation.status != Reservation.Status.CONFIRMED:
            return render(request, template, {
                "error": "Cette réservation n'est pas confirmée."
            })

        # Compatibilité avec les anciens billets
        # qui étaient entièrement marqués comme utilisés.
        if (
            electronic_ticket.is_used
            and electronic_ticket.checked_in_count == 0
        ):
            return render(request, template, {
                "error": (
                    "Ce billet était déjà utilisé avant "
                    "la mise à jour du système."
                )
            })

        remaining = (
            reservation.quantity
            - electronic_ticket.checked_in_count
        )

        if remaining <= 0:
            return render(request, template, {
                "error": "Toutes les places ont déjà été utilisées."
            })

        electronic_ticket.checked_in_count += 1
        electronic_ticket.last_checked_by = request.user

        # Le billet est entièrement utilisé lorsque
        # toutes ses places ont été contrôlées.
        if electronic_ticket.checked_in_count >= reservation.quantity:
            electronic_ticket.is_used = True
            electronic_ticket.used_at = timezone.now()

        electronic_ticket.save(update_fields=[
            "checked_in_count",
            "last_checked_by",
            "is_used",
            "used_at",
        ])

        remaining = (
            reservation.quantity
            - electronic_ticket.checked_in_count
        )

    return render(request, template, {
        "success": "Entrée validée avec succès !",
        "ticket": electronic_ticket,
        "reservation": reservation,
        "remaining_entries": remaining,
    })


@login_required
def organizer_settings(request):
    return render(
        request,
        "pages/organizer/settings/settings.html",
        {
            "dashboard_page": "settings",
        }
    )

@login_required
@require_POST
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(
        Notification,
        id=notification_id,
        user=request.user
    )

    notification.is_read = True
    notification.save(update_fields=["is_read"])

    return redirect("events:organizer_dashboard")


@login_required
@require_http_methods(["GET", "POST"])
def payment_checkout(request, reservation_id):

    reservation = get_object_or_404(
        Reservation.objects.select_related(
            "ticket__event"
        ),
        pk=reservation_id,
        user=request.user
    )

    if reservation.status != Reservation.Status.PENDING:
        messages.error(
            request,
            "Cette réservation n'est plus en attente."
        )
        return redirect("events:my_reservations")

    # Éviter de soumettre plusieurs justificatifs en attente.
    if reservation.payments.filter(
        status__in=[
            Payment.Status.PENDING,
            Payment.Status.CONFIRMED
        ]
    ).exists():
        messages.info(
            request,
            "Un paiement est déjà enregistré pour cette réservation."
        )
        return redirect("events:my_reservations")

    if request.method == "POST":
        method = request.POST.get("payment_method", "")
        transaction_id = request.POST.get(
            "transaction_id", ""
        ).strip()
        screenshot = request.FILES.get("screenshot")

        valid_methods = {
            Payment.PaymentMethod.ORANGE,
            Payment.PaymentMethod.YAS,
            Payment.PaymentMethod.AIRTEL,
        }

        if method not in valid_methods:
            messages.error(
                request,
                "Choisissez un moyen de paiement valide."
            )
        elif not transaction_id or not screenshot:
            messages.error(
                request,
                "La référence et le justificatif sont obligatoires."
            )
        elif Payment.objects.filter(
            transaction_id=transaction_id
        ).exists():
            messages.error(
                request,
                "Cette référence de transaction existe déjà."
            )
        else:
            payment = Payment(
                reservation=reservation,
                amount=reservation.amount,
                payment_method=method,
                transaction_id=transaction_id,
                screenshot=screenshot,
                status=Payment.Status.PENDING
            )

            try:
                payment.full_clean()
                payment.save()

            except ValidationError:
                messages.error(
                    request,
                    "Les informations du paiement sont invalides."
                )

            else:
                messages.success(
                    request,
                    "Justificatif reçu. Votre paiement est "
                    "en attente de vérification."
                )
                return redirect("events:my_reservations")

    return render(
        request,
        "pages/events/checkout.html",
        {
            "reservation": reservation,
            "payment_methods": [
                (Payment.PaymentMethod.ORANGE, "Orange Money"),
                (Payment.PaymentMethod.YAS, "MVola"),
                (Payment.PaymentMethod.AIRTEL, "Airtel Money"),
            ],
        }
    )
    

@login_required
@require_POST
def organizer_payment_confirm(request, payment_id):

    if request.user.role != "organizer":
        return redirect("events:home")

    with transaction.atomic():

        payment = get_object_or_404(
            Payment.objects.select_for_update()
            .select_related("reservation"),
            pk=payment_id,
            reservation__ticket__event__organizer=request.user
        )

        reservation = payment.reservation

        if payment.status != Payment.Status.PENDING:
            messages.error(
                request,
                "Ce paiement a déjà été traité."
            )

        elif reservation.status != Reservation.Status.PENDING:
            messages.error(
                request,
                "La réservation n'est plus en attente."
            )

        elif payment.amount != reservation.amount:
            messages.error(
                request,
                "Le montant du paiement ne correspond pas."
            )

        else:
            payment.status = Payment.Status.CONFIRMED
            payment.save(update_fields=["status"])

            messages.success(
                request,
                "Paiement validé avec succès. "
                "Vous pouvez maintenant confirmer la réservation."
            )

    return redirect("events:organizer_reservations")


@login_required
def payment_proof(request, payment_id):

    payment = get_object_or_404(
        Payment.objects.select_related(
            "reservation__ticket__event"
        ),
        pk=payment_id
    )

    organizer_id = (
        payment.reservation.ticket.event.organizer_id
    )

    if not (
        request.user.is_staff
        or request.user.is_superuser
        or request.user.pk == organizer_id
    ):
        raise PermissionDenied

    if not payment.screenshot:
        raise Http404("Justificatif introuvable.")

    try:
        file = payment.screenshot.open("rb")
    except (OSError, ValueError):
        raise Http404("Fichier introuvable.")

    return FileResponse(
        file,
        content_type="image/jpeg" if
        payment.screenshot.name.lower().endswith((".jpg", ".jpeg"))
        else "image/png" if
        payment.screenshot.name.lower().endswith(".png")
        else "application/octet-stream",
        as_attachment=False
    )

# ==========================================
# LISTE DES NOTIFICATIONS
# ==========================================

@login_required
def notification_list(request):

    notifications = Notification.objects.filter(
        user=request.user
    ).order_by("-created_at")

    return render(
        request,
        "pages/events/notifications.html",
        {
            "notifications": notifications
        }
    )


# ==========================================
# MARQUER UNE NOTIFICATION COMME LUE
# ==========================================

@login_required
@require_POST
def notification_read(request, notification_id):

    notification = get_object_or_404(
        Notification,
        pk=notification_id,
        user=request.user
    )

    notification.is_read = True
    notification.save(update_fields=["is_read"])

    return redirect("events:notifications")


# ==========================================
# TOUT MARQUER COMME LU
# ==========================================

@login_required
@require_POST
def notification_read_all(request):

    Notification.objects.filter(
        user=request.user,
        is_read=False
    ).update(is_read=True)

    return redirect("events:notifications")


# ==========================================
# SUPPRIMER UNE NOTIFICATION
# ==========================================

@login_required
@require_POST
def notification_delete(request, notification_id):

    notification = get_object_or_404(
        Notification,
        pk=notification_id,
        user=request.user
    )

    notification.delete()

    return redirect("events:notifications")


# ==========================================
# COMPTEUR DES NOTIFICATIONS NON LUES
# ==========================================

@login_required
def notification_count(request):

    count = Notification.objects.filter(
        user=request.user,
        is_read=False
    ).count()

    return JsonResponse({
        "count": count
    })


@login_required
@require_POST
def session_activity(request):

    now = time.time()

    last_activity = request.session.get(
        "last_activity"
    )

    timeout = settings.INACTIVITY_TIMEOUT

    if last_activity is not None:
        if now - last_activity >= timeout:
            logout(request)

            return JsonResponse(
                {"expired": True},
                status=401
            )

    request.session["last_activity"] = now
    request.session.set_expiry(timeout)

    return JsonResponse({
        "success": True,
        "expires_in": timeout
    })


@login_required
@require_POST
def session_timeout_logout(request):

    logout(request)

    return JsonResponse({
        "success": True
    })


@login_required
@require_POST
def toggle_favorite(request, event_id):
    event = get_object_or_404(Event, pk=event_id)

    favorite, created = Favorite.objects.get_or_create(
        user=request.user,
        event=event
    )

    if not created:
        favorite.delete()

    next_url = request.POST.get("next", "")

    if (
        next_url
        and url_has_allowed_host_and_scheme(
            url=next_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure()
        )
    ):
        return redirect(next_url)

    return redirect("events:detail", event_id=event.id)


@login_required
def my_favorites(request):

    favorites = (
        Favorite.objects
        .filter(user=request.user)
        .select_related("event")
    )

    return render(
        request,
        "pages/events/my_favorites.html",
        {
            "favorites": favorites,
            "page": "my_favorites"
        }
    )
