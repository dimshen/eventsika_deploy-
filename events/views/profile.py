from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.db import IntegrityError, transaction
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from ..profile_forms import ProfileForm


@login_required
def profile_detail(request):
    return render(
        request,
        "pages/profile/detail.html",
        {
            "page": "profile",
            "profile": request.user,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def profile_edit(request):
    form = ProfileForm(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None,
        instance=request.user,
    )

    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
        except IntegrityError:
            form.add_error(
                None,
                "Ce nom d’utilisateur ou cette adresse e-mail "
                "vient d’être utilisé. Vérifiez vos informations.",
            )
        else:
            messages.success(
                request,
                "Votre profil a été mis à jour.",
            )
            return redirect("events:profile")

    return render(
        request,
        "pages/profile/form.html",
        {
            "page": "profile",
            "form": form,
            "changing_password": False,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def profile_password_change(request):
    form = PasswordChangeForm(
        user=request.user,
        data=request.POST if request.method == "POST" else None,
    )

    if request.method == "POST" and form.is_valid():
        user = form.save()

        # Conserver la connexion après changement du mot de passe.
        update_session_auth_hash(request, user)

        messages.success(
            request,
            "Votre mot de passe a été modifié.",
        )

        return redirect("events:profile")

    return render(
        request,
        "pages/profile/form.html",
        {
            "page": "profile",
            "form": form,
            "changing_password": True,
        },
    )