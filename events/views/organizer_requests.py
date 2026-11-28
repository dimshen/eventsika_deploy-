"""Demandes de passage du rôle participant au rôle organisateur."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from ..models import Notification, OrganizerRequest, User
from ..organizer_request_forms import OrganizerApplicationForm, application_values, application_is_complete
from django.http import FileResponse, Http404
from io import BytesIO

DOCUMENT_FIELDS = ("photo_data", "stat_data", "nif_data", "rcs_data")
from .admin_organizers import admin_required


@login_required
@require_http_methods(["GET", "POST"])
def organizer_request_create(request):
    if not request.user.is_active:
        raise PermissionDenied
    if request.user.role == "organizer":
        return redirect("events:organizer_dashboard")
    if request.user.role != "participant" or request.user.is_staff or request.user.is_superuser:
        raise PermissionDenied
    history = OrganizerRequest.objects.filter(user=request.user).defer(*DOCUMENT_FIELDS).select_related("reviewed_by")
    pending = history.filter(status=OrganizerRequest.Status.PENDING).first()
    initial = {name: getattr(pending, name) for name in ("phone", "stat_number", "nif_number", "rcs_number", "motivation")} if pending else {"phone": request.user.phone}
    form = OrganizerApplicationForm(request.POST if request.method == "POST" else None,
                                    request.FILES if request.method == "POST" else None, initial=initial)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                user = User.objects.select_for_update().get(pk=request.user.pk)
                if not user.is_active or user.role != "participant" or user.is_staff or user.is_superuser:
                    raise PermissionDenied
                existing = OrganizerRequest.objects.filter(user=user, status="pending").first()
                if existing and existing.documents_version == 1:
                    messages.info(request, "Votre dossier complet est déjà en attente de validation.")
                else:
                    values = application_values(form)
                    if existing:
                        for key, value in values.items():
                            setattr(existing, key, value)
                        existing.save(update_fields=list(values))
                        application = existing
                    else:
                        application = OrganizerRequest.objects.create(user=user, **values)
                    for admin in User.objects.filter(is_active=True).filter(Q(role="admin") | Q(is_superuser=True)):
                        Notification.objects.create(user=admin, title="Dossier organisateur à examiner",
                            message=f"Le dossier #{application.pk} de {user.username} est prêt à être examiné.")
                    messages.success(request, "Votre dossier a été transmis à l’administration.")
            return redirect("events:organizer_request_create")
        except IntegrityError:
            if not OrganizerRequest.objects.filter(user=request.user, status="pending").exists():
                raise
            messages.info(request, "Une demande est déjà en attente.")
            return redirect("events:organizer_request_create")
    return render(request, "pages/organizer_requests/apply.html", {
        "page": "organizer_request", "form": form, "pending_request": pending,
        "page_obj": Paginator(history, 10).get_page(request.GET.get("page")),
    })


@admin_required
@require_GET
def admin_organizer_requests(request):
    status = request.GET.get("status", "pending")
    if status not in ("", "pending", "approved", "rejected"):
        status = "pending"
    applications = OrganizerRequest.objects.defer(*DOCUMENT_FIELDS).select_related("user", "reviewed_by")
    pending_count = applications.filter(status=OrganizerRequest.Status.PENDING).count()
    if status:
        applications = applications.filter(status=status)
    page_obj = Paginator(applications, 15).get_page(request.GET.get("page"))
    return render(request, "pages/organizer_requests/admin_list.html", {
        "page": "admin_organizers", "page_obj": page_obj,
        "status": status, "pending_count": pending_count,
    })


@admin_required
@require_POST
def admin_organizer_request_decide(request, request_id):
    action = request.POST.get("action")
    comment = request.POST.get("admin_comment", "").strip()
    if action not in ("approve", "reject") or len(comment) > 2000:
        raise PermissionDenied("Décision invalide.")
    if action == "reject" and not comment:
        messages.error(request, "Indiquez le motif du refus.")
        return redirect("events:admin_organizer_requests")
    user_id = get_object_or_404(OrganizerRequest, pk=request_id).user_id
    with transaction.atomic():
        user = User.objects.select_for_update().get(pk=user_id)
        application = get_object_or_404(
            OrganizerRequest.objects.select_for_update(), pk=request_id, user_id=user.pk
        )
        if application.status != OrganizerRequest.Status.PENDING:
            messages.info(request, "Cette demande a déjà été traitée.")
            return redirect("events:admin_organizer_requests")
        if action == "approve":
            if not application_is_complete(application):
                messages.error(request, "Le dossier est incomplet. Le participant doit joindre les pièces requises avant validation.")
                return redirect("events:admin_organizer_requests")
            if not user.is_active or user.role != "participant" or user.is_staff or user.is_superuser:
                messages.error(request, "Validation impossible : le compte doit être un participant actif sans privilèges administratifs.")
                return redirect("events:admin_organizer_requests")
            user.role = "organizer"
            user.phone = application.phone
            user.save(update_fields=["role", "phone"])
            application.status = OrganizerRequest.Status.APPROVED
            title = "Demande organisateur acceptée"
            text = "Votre compte est désormais organisateur. Vous pouvez accéder au tableau de bord depuis le menu."
        else:
            application.status = OrganizerRequest.Status.REJECTED
            title = "Demande organisateur refusée"
            text = "Votre demande n’a pas été acceptée. Motif : " + comment
        application.admin_comment = comment
        application.reviewed_by = request.user
        application.reviewed_at = timezone.now()
        application.save(update_fields=["status", "admin_comment", "reviewed_by", "reviewed_at"])
        Notification.objects.create(user=user, title=title, message=text)
    messages.success(request, "Demande acceptée : rôle organisateur attribué." if action == "approve" else "Demande refusée ; le participant a été informé.")
    return redirect("events:admin_organizer_requests")


@login_required
@require_GET
def organizer_request_document(request, request_id, kind):
    if kind not in {"photo", "stat", "nif", "rcs"}:
        raise Http404
    application = get_object_or_404(OrganizerRequest.objects.only("user_id"), pk=request_id)
    user = request.user
    if not user.is_active or not (application.user_id == user.pk or user.role == "admin" or user.is_superuser):
        raise PermissionDenied
    data = getattr(application, kind + "_data")
    mime = getattr(application, kind + "_content_type")
    if not data or mime not in {"image/jpeg", "image/png"}:
        raise Http404
    response = FileResponse(BytesIO(bytes(data)), content_type=mime)
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Security-Policy"] = "default-src 'none'; sandbox"
    return response
