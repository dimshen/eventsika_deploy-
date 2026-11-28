import time
import uuid

from django.conf import settings
from django.contrib.auth import authenticate
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_POST, require_http_methods

from ..idle_lock import idle_state


def anonymous():
    return JsonResponse({'expired': True}, status=401)


@never_cache
@require_GET
def idle_status(request):
    if not request.user.is_authenticated:
        return anonymous()
    return JsonResponse(idle_state(request))


@never_cache
@require_POST
def idle_activity(request):
    if not request.user.is_authenticated:
        return anonymous()
    state = idle_state(request)
    if state['locked']:
        return JsonResponse(state, status=423)
    request.session['last_activity'] = time.time()
    request.session.set_expiry(getattr(settings, 'IDLE_SESSION_MAX_AGE', 28800))
    return JsonResponse(idle_state(request))


@never_cache
@require_POST
def idle_lock(request):
    if not request.user.is_authenticated:
        return anonymous()
    request.session['idle_locked'] = True
    return JsonResponse(idle_state(request))


@never_cache
@require_http_methods(['GET', 'POST'])
def idle_unlock(request):
    if not request.user.is_authenticated:
        if request.method == 'POST':
            return anonymous()
        return redirect('events:login')
    state = idle_state(request)
    error = ''
    if request.method == 'POST':
        now = time.time()
        blocked_until = request.session.get('idle_blocked_until', 0)
        if now < blocked_until:
            error = 'Patientez une minute avant de réessayer.'
            status = 429
        else:
            password = request.POST.get('password', '')
            user = None
            if password:
                user = authenticate(
                    request,
                    username=request.user.get_username(),
                    password=password,
                )
            if user is not None and user.pk == request.user.pk and user.is_active:
                request.session['idle_locked'] = False
                request.session['last_activity'] = now
                request.session['idle_id'] = uuid.uuid4().hex
                request.session.pop('idle_failures', None)
                request.session.pop('idle_blocked_until', None)
                request.session.set_expiry(getattr(settings, 'IDLE_SESSION_MAX_AGE', 28800))
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({'success': True})
                return redirect('events:home')
            failures = request.session.get('idle_failures', 0) + 1
            if failures >= 5:
                request.session['idle_blocked_until'] = now + 60
                failures = 0
            request.session['idle_failures'] = failures
            error = 'Mot de passe incorrect.'
            status = 400
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'error': error}, status=status)
    elif not state['locked']:
        return redirect('events:home')
    return render(request, 'pages/auth/idle_unlock.html', {'unlock_error': error})
