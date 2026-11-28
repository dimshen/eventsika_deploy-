"""Verrouillage d'inactivité des comptes connectés."""
import time
import uuid

from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import redirect
from django.urls import resolve, Resolver404


def idle_state(request):
    now = time.time()
    if not request.session.get('idle_id'):
        request.session['idle_id'] = uuid.uuid4().hex
    last = request.session.get('last_activity')
    if not isinstance(last, (float, int)):
        last = now
        request.session['last_activity'] = last
    timeout = getattr(settings, 'IDLE_LOCK_SECONDS', 900)
    if now - last >= timeout:
        request.session['idle_locked'] = True
    return {
        'locked': bool(request.session.get('idle_locked', False)),
        'remaining_ms': max(0, int((timeout - (now - last)) * 1000)),
        'session_id': request.session['idle_id'],
    }


class IdleLockMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            state = idle_state(request)
            try:
                name = resolve(request.path_info).view_name
            except Resolver404:
                name = None
            allowed = {
                'events:idle_unlock', 'events:idle_status',
                'events:idle_activity', 'events:idle_lock',
                'events:logout', 'events:session_timeout_logout',
            }
            if state['locked'] and name not in allowed:
                if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return JsonResponse({'locked': True}, status=423)
                return redirect('events:idle_unlock')
        return self.get_response(request)
