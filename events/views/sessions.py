"""Vues EventSika : compatibilité des anciennes routes de session."""

from django.contrib.auth import logout
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .idle_session import idle_activity


@never_cache
@require_POST
def session_activity(request):
    """Utilise désormais le système de verrouillage."""
    return idle_activity(request)


@never_cache
@require_POST
def session_timeout_logout(request):
    """Déconnexion explicite de la session."""
    logout(request)

    return JsonResponse({
        "success": True,
    })