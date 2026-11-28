"""Vues EventSika : auth."""

from django.contrib import messages
from django.contrib.auth import login, authenticate, logout, get_user_model
from django.shortcuts import render, redirect
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.contrib.auth.password_validation import validate_password
import time
from ..models import User

from ..auth_forms import LoginForm

User = get_user_model()


def login_view(request):
    if request.user.is_authenticated:
        return redirect("events:home")

    form = LoginForm(
        request.POST if request.method == "POST" else None
    )

    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["username"]
        password = form.cleaned_data["password"]

        user = User.objects.filter(email__iexact=email).first()

        authenticated_user = authenticate(
            request,
            username=user.username if user else email,
            password=password,
        )

        if (
            user is not None
            and authenticated_user is not None
            and authenticated_user.pk == user.pk
        ):
            login(request, authenticated_user)
            request.session["last_activity"] = time.time()
            request.session["idle_locked"] = False
            request.session.pop("idle_failures", None)
            request.session.pop("idle_blocked_until", None)
            request.session.set_expiry(settings.IDLE_SESSION_MAX_AGE)
            request.session.pop("reset_activity_timer", None)
            

            messages.success(
                request,
                f"Bienvenue {authenticated_user.username} !",
            )

            return redirect("events:home")

        form.add_error(
            None,
            "Adresse e-mail ou mot de passe incorrect.",
        )

    return render(
        request,
        "pages/auth/login.html",
        {
            "page": "login",
            "form": form,
        },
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
        if email and User.objects.filter(email__iexact=email).exists():
            errors.append(
                "Cette adresse e-mail est déjà utilisée."
            )

        if email:
            try:
                validate_email(email)
            except ValidationError:
                errors.append("Adresse e-mail invalide.")
        if password:
            try:
                validate_password(password, User(username=email, email=email))
            except ValidationError as exc:
                errors.extend(exc.messages)

        # Création du compte
        if not errors:

            user = User.objects.create_user(
                username=email,
                email=email,
                password=password,
                role="participant",
            )

            login(request, user)
            request.session["last_activity"] = time.time()
            request.session["idle_locked"] = False
            request.session.set_expiry(settings.IDLE_SESSION_MAX_AGE)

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
        "pages/auth/login.html",
        {
            "page": "register",
        }
    )


def logout_view(request):

    if request.method == "POST":
        logout(request)

    return redirect("events:home")
