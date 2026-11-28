"""Vues EventSika : notifications."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from ..models import Notification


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


@login_required
@require_POST
def notification_read_all(request):

    Notification.objects.filter(
        user=request.user,
        is_read=False
    ).update(is_read=True)

    return redirect("events:notifications")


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


@login_required
def notification_count(request):

    count = Notification.objects.filter(
        user=request.user,
        is_read=False
    ).count()

    return JsonResponse({
        "count": count
    })
