
"""
Configuration Django - EventSika
Compatible développement local et production o2switch.
Django 5.2
"""

import os
import secrets
from pathlib import Path


# =====================================================
# CHEMIN PRINCIPAL DU PROJET
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# =====================================================
# ENVIRONNEMENT
# =====================================================

def env_bool(name, default=False):
    return os.environ.get(
        name,
        str(default)
    ).strip().lower() in ("true", "1", "yes", "on")


DEBUG = env_bool("DJANGO_DEBUG", False)

IS_PRODUCTION = not DEBUG


# =====================================================
# DOSSIER PUBLIC - O2SWITCH
# =====================================================

PUBLIC_ROOT = Path(
    os.environ.get(
        "DJANGO_PUBLIC_ROOT",
        str(BASE_DIR / "public")
    )
)


# =====================================================
# SECURITE - CLE SECRETE
# =====================================================

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY")

if not SECRET_KEY:
    key_path = BASE_DIR / ".secret_key"

    try:
        with key_path.open("x", encoding="utf-8") as stream:
            stream.write(secrets.token_urlsafe(50))

        key_path.chmod(0o600)

    except FileExistsError:
        pass

    SECRET_KEY = key_path.read_text(
        encoding="utf-8"
    ).strip()

if not SECRET_KEY:
    raise RuntimeError("Clé secrète Django vide.")


# =====================================================
# DOMAINES AUTORISES
# =====================================================

ALLOWED_HOSTS = [
    "localhost",
    "127.0.0.1",
    "10.91.19.34",
    "192.168.1.201",
    "192.168.43.55",
    "eventsika.hopesdomaine2.top",
]

EXTRA_ALLOWED_HOSTS = os.environ.get(
    "DJANGO_ALLOWED_HOSTS",
    ""
)

ALLOWED_HOSTS += [
    host.strip()
    for host in EXTRA_ALLOWED_HOSTS.split(",")
    if host.strip()
]


# =====================================================
# PROTECTION CSRF
# =====================================================

CSRF_TRUSTED_ORIGINS = [
    "https://eventsika.hopesdomaine2.top",
]


# =====================================================
# APPLICATIONS DJANGO
# =====================================================

INSTALLED_APPS = [

    # Applications Django
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",

    # Application EventSika
    "events.apps.EventsConfig",
]


# =====================================================
# MODELE UTILISATEUR PERSONNALISE
# =====================================================

AUTH_USER_MODEL = "events.User"


# =====================================================
# MIDDLEWARE
# =====================================================

MIDDLEWARE = [

    "django.middleware.security.SecurityMiddleware",

    # Gestion des fichiers statiques
    "whitenoise.middleware.WhiteNoiseMiddleware",

    "django.contrib.sessions.middleware.SessionMiddleware",

    "django.middleware.common.CommonMiddleware",

    "django.middleware.csrf.CsrfViewMiddleware",

    "django.contrib.auth.middleware.AuthenticationMiddleware",

    "django.contrib.messages.middleware.MessageMiddleware",

    # Gestion de l'inactivité
    "events.idle_lock.IdleLockMiddleware",

    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# =====================================================
# ROUTES ET WSGI
# =====================================================

ROOT_URLCONF = "config.urls"

WSGI_APPLICATION = "config.wsgi.application"


# =====================================================
# TEMPLATES
# =====================================================

TEMPLATES = [
    {
        "BACKEND": (
            "django.template.backends.django.DjangoTemplates"
        ),

        "DIRS": [
            BASE_DIR / "templates",
        ],

        "APP_DIRS": True,

        "OPTIONS": {
            "context_processors": [

                "django.template.context_processors.request",

                "django.contrib.auth.context_processors.auth",

                "django.contrib.messages.context_processors.messages",

                # Notifications EventSika
                "events.context_processors.dashboard_notifications",

                "events.context_processors.notification_counter",
            ],
        },
    },
]


# =====================================================
# BASE DE DONNEES
# =====================================================

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",

        "NAME": BASE_DIR / "db.sqlite3",

        "OPTIONS": {
            "timeout": 20,
        },
    },
}


# =====================================================
# VALIDATION DES MOTS DE PASSE
# =====================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


# =====================================================
# LANGUE ET FUSEAU HORAIRE
# =====================================================

LANGUAGE_CODE = "fr"

TIME_ZONE = "Indian/Antananarivo"

USE_I18N = True

USE_TZ = True


# =====================================================
# FICHIERS STATIQUES : CSS, JS, LOGOS, IMAGES
# =====================================================

STATIC_URL = "/static/"

STATICFILES_DIRS = [
    BASE_DIR / "static",
]

if DEBUG:

    # Développement local
    STATIC_ROOT = BASE_DIR / "staticfiles"

else:

    # Production o2switch
    STATIC_ROOT = PUBLIC_ROOT / "static"


# =====================================================
# FICHIERS MEDIA : IMAGES ET VIDEOS DES EVENEMENTS
# =====================================================

MEDIA_URL = "/media/"

if DEBUG:

    # Développement local
    MEDIA_ROOT = BASE_DIR / "media"

else:

    # Production o2switch
    MEDIA_ROOT = PUBLIC_ROOT / "media"


# =====================================================
# STOCKAGE DES FICHIERS
# =====================================================

STORAGES = {

    "default": {
        "BACKEND": (
            "django.core.files.storage.FileSystemStorage"
        ),
    },

    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG else
            "whitenoise.storage.CompressedStaticFilesStorage"
        ),
    },
}


# =====================================================
# PERMISSIONS DES FICHIERS TELEVERSES
# =====================================================

FILE_UPLOAD_PERMISSIONS = 0o644

FILE_UPLOAD_DIRECTORY_PERMISSIONS = 0o755


# =====================================================
# WHITENOISE
# =====================================================

WHITENOISE_AUTOREFRESH = DEBUG

WHITENOISE_USE_FINDERS = DEBUG

WHITENOISE_MAX_AGE = 0 if DEBUG else 3600


# =====================================================
# AUTHENTIFICATION
# =====================================================

LOGIN_URL = "events:login"


# =====================================================
# GESTION DE L'INACTIVITE
# =====================================================

IDLE_LOCK_SECONDS = int(
    os.environ.get("IDLE_LOCK_SECONDS", "30")
)

IDLE_SESSION_MAX_AGE = 8 * 60 * 60

# Compatibilité avec l'ancien système
INACTIVITY_TIMEOUT = IDLE_SESSION_MAX_AGE


# =====================================================
# GESTION DES SESSIONS
# =====================================================

SESSION_COOKIE_AGE = IDLE_SESSION_MAX_AGE

SESSION_SAVE_EVERY_REQUEST = False

SESSION_EXPIRE_AT_BROWSER_CLOSE = True

SESSION_COOKIE_HTTPONLY = True

SESSION_COOKIE_SAMESITE = "Lax"

CSRF_COOKIE_SAMESITE = "Lax"


# =====================================================
# SECURITE HTTPS
# =====================================================

HTTPS_ENABLED = env_bool("DJANGO_HTTPS", False)

SESSION_COOKIE_SECURE = HTTPS_ENABLED

CSRF_COOKIE_SECURE = HTTPS_ENABLED

SECURE_SSL_REDIRECT = env_bool(
    "DJANGO_SSL_REDIRECT",
    False
)

SECURE_CONTENT_TYPE_NOSNIFF = True

SECURE_REFERRER_POLICY = "same-origin"

X_FRAME_OPTIONS = "DENY"


# =====================================================
# SECURITE HSTS
# =====================================================

SECURE_HSTS_SECONDS = int(
    os.environ.get("DJANGO_HSTS_SECONDS", "0")
)

SECURE_HSTS_INCLUDE_SUBDOMAINS = False

SECURE_HSTS_PRELOAD = False


# =====================================================
# TYPE DE CLE PRIMAIRE
# =====================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# =====================================================
# PAIEMENT DES ABONNEMENTS
# =====================================================

SUBSCRIPTION_PAYMENT_INSTRUCTIONS = """
Seulement par espèces ou par Mobile Money.

Orange : 0320000000 Nom : RAKOTO
Yas : 0340000000 Nom : RAKOTO
Airtel : 0330000000 Nom : RAKOTO.
""".strip()
