"""Gestion des organisateurs, réservée aux administrateurs actifs."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, IntegerField, OuterRef, Q, Subquery, Value
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_GET, require_POST

from ..models import Event, User


def admin_required(view):
    @login_required
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if not request.user.is_active or not (
            request.user.is_superuser or request.user.role == "admin"
        ):
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapped


@admin_required
@require_GET
def admin_organizer_list(request):
    search = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if status not in ("active", "inactive"):
        status = ""
    organizers = User.objects.filter(role="organizer")
    stats = organizers.aggregate(
        total=Count("pk"),
        active=Count("pk", filter=Q(is_active=True)),
        inactive=Count("pk", filter=Q(is_active=False)),
    )
    if search:
        organizers = organizers.filter(
            Q(username__icontains=search) | Q(email__icontains=search)
            | Q(first_name__icontains=search) | Q(last_name__icontains=search)
            | Q(phone__icontains=search)
        )
    if status:
        organizers = organizers.filter(is_active=(status == "active"))
    # Ne dépend pas du related_name de Event.organizer.
    event_counts = Event.objects.filter(organizer_id=OuterRef("pk")).order_by().values(
        "organizer_id"
    ).annotate(total=Count("pk")).values("total")
    organizers = organizers.annotate(
        event_count=Coalesce(Subquery(event_counts, output_field=IntegerField()), Value(0))
    ).order_by("-date_joined", "-pk")
    page_obj = Paginator(organizers, 15).get_page(request.GET.get("page"))
    query = request.GET.copy()
    query.pop("page", None)
    return render(request, "pages/admin/organizers/list.html", {
        "page": "admin_organizers", "page_obj": page_obj,
        "stats": stats, "search": search, "status": status,
        "query_string": query.urlencode(),
    })


@admin_required
@require_GET
def admin_organizer_detail(request, organizer_id):
    organizer = get_object_or_404(User, pk=organizer_id, role="organizer")
    events = Event.objects.filter(organizer_id=organizer.pk).order_by("-date", "-pk")
    page_obj = Paginator(events, 10).get_page(request.GET.get("page"))
    return render(request, "pages/admin/organizers/detail.html", {
        "page": "admin_organizers", "organizer": organizer, "page_obj": page_obj,
    })


@admin_required
@require_POST
def admin_organizer_set_status(request, organizer_id):
    action = request.POST.get("action")
    if action not in ("activate", "deactivate"):
        raise PermissionDenied("Action invalide.")
    with transaction.atomic():
        organizer = get_object_or_404(
            User.objects.select_for_update(), pk=organizer_id, role="organizer"
        )
        # Un compte privilégié se gère séparément des comptes organisateurs.
        if organizer.pk == request.user.pk or organizer.is_superuser or organizer.is_staff:
            raise PermissionDenied("Ce compte privilégié ne peut pas être modifié ici.")
        organizer.is_active = action == "activate"
        organizer.save(update_fields=["is_active"])
    messages.success(request, "Compte activé." if organizer.is_active else "Compte désactivé.")
    return redirect("events:admin_organizer_detail", organizer_id=organizer.pk)
