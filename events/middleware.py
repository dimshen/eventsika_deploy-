
import time

from django.conf import settings
from django.contrib.auth import logout
from django.http import JsonResponse
from django.shortcuts import redirect


class InactivityTimeoutMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        if request.user.is_authenticated:

            now = time.time()
            timeout = settings.INACTIVITY_TIMEOUT

            last_activity = request.session.get(
                "last_activity"
            )

            if last_activity is None:
                request.session["last_activity"] = now
                request.session.set_expiry(timeout)

            elif now - last_activity >= timeout:

                logout(request)

                if request.path.startswith("/notifications/"):
                    return JsonResponse(
                        {"expired": True},
                        status=401
                    )

                return redirect("events:login")

        return self.get_response(request)
