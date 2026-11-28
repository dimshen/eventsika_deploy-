"""Vues EventSika : favorites."""

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.utils.http import url_has_allowed_host_and_scheme
from ..models import Event, Favorite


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
