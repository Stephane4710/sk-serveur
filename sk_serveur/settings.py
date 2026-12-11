"""
Django settings for sk_serveur project.
"""

from pathlib import Path
import os
import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"


# =====================================================
# SÉCURITÉ
# =====================================================

SECRET_KEY = os.environ.get("SECRET_KEY", "dev-only-change-me")

DEBUG = os.environ.get("DEBUG", "False").lower() == "true"

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        "ALLOWED_HOSTS",
        "sk-serveur.onrender.com,localhost,127.0.0.1,.sslip.io"
    ).split(",")
    if host.strip()
]

# Ajouter les domaines supplémentaires depuis Coolify
extra_hosts = os.environ.get("ALLOWED_HOSTS", "")
ALLOWED_HOSTS += [
    host.strip()
    for host in extra_hosts.split(",")
    if host.strip()
]

CSRF_TRUSTED_ORIGINS = [
    "https://sk-serveur.onrender.com",
    "https://q9wnhc8jbzdx46hkefkbh2eq.143.105.133.158.sslip.io",
]

extra_origins = os.environ.get("CSRF_TRUSTED_ORIGINS", "")
CSRF_TRUSTED_ORIGINS += [
    origin.strip()
    for origin in extra_origins.split(",")
    if origin.strip()
]

# HTTPS derrière le proxy Coolify
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")


# =====================================================
# APPLICATIONS
# =====================================================

INSTALLED_APPS = [
    "jazzmin",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "serveur",
]


# =====================================================
# MIDDLEWARE
# =====================================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


ROOT_URLCONF = "sk_serveur.urls"


# =====================================================
# TEMPLATES
# =====================================================

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [TEMPLATES_DIR],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "serveur.context_processors.dashboard_stats",
            ],
        },
    },
]

WSGI_APPLICATION = "sk_serveur.wsgi.application"


# =====================================================
# BASE DE DONNÉES
# =====================================================

DATABASES = {
    "default": dj_database_url.config(
        default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
    )
}


# =====================================================
# VALIDATION DES MOTS DE PASSE
# =====================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# =====================================================
# LANGUE ET HEURE
# =====================================================

LANGUAGE_CODE = "fr"
TIME_ZONE = "Africa/Abidjan"
USE_I18N = True
USE_TZ = True


# =====================================================
# FICHIERS STATIQUES
# =====================================================

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [
    BASE_DIR / "static",
]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}


# =====================================================
# CONNEXION
# =====================================================

LOGIN_URL = "login"
LOGOUT_REDIRECT_URL = "login"


# =====================================================
# EMAIL GMAIL
# =====================================================

EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 587
EMAIL_USE_TLS = True

EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")

DEFAULT_FROM_EMAIL = EMAIL_HOST_USER
ADMIN_EMAIL = os.environ.get(
    "ADMIN_EMAIL",
    "skofficiel969@gmail.com"
)


# =====================================================
# CLOUDFLARE TURNSTILE
# =====================================================

TURNSTILE_SITE_KEY = os.environ.get("TURNSTILE_SITE_KEY", "")
TURNSTILE_SECRET_KEY = os.environ.get("TURNSTILE_SECRET_KEY", "")

# =====================================================
# INTERFACE ADMINISTRATION SK SERVEUR - JAZZMIN
# =====================================================

JAZZMIN_SETTINGS = {
    "site_title": "SK SERVEUR",
    "site_header": "SK SERVEUR",
    "site_brand": "SK SERVEUR",
    "site_logo": "admin/img/sk-logo.png",
    "custom_css": "admin/css/sk-admin.css",
    "welcome_sign": "Bienvenue dans votre espace d'administration",
    "copyright": "SK SERVEUR",

    "search_model": [
        "auth.User",
        "serveur.Transaction",
        "serveur.Commande",
    ],

    "show_sidebar": True,
    "navigation_expanded": True,
    "show_ui_builder": False,
    "related_modal_active": True,

    "order_with_respect_to": [
        "auth",
        "serveur",
    ],

    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "serveur.category": "fas fa-layer-group",
        "serveur.licence": "fas fa-key",
        "serveur.serviceimei": "fas fa-mobile-alt",
        "serveur.service": "fas fa-tools",
        "serveur.wallet": "fas fa-wallet",
        "serveur.transaction": "fas fa-exchange-alt",
        "serveur.commande": "fas fa-shopping-cart",
        "serveur.historique": "fas fa-history",
        "serveur.paymentconfig": "fas fa-credit-card",
        "serveur.notification": "fas fa-bell",
        "serveur.customfield": "fas fa-list",
        "serveur.commandefieldvalue": "fas fa-file-alt",
    },

    "default_icon_parents": "fas fa-folder",
    "default_icon_children": "fas fa-circle",

    "topmenu_links": [
        {"name": "Site web", "url": "/", "new_window": True},
        {"name": "Administration", "url": "/admin/", "permissions": ["auth.view_user"]},
    ],
}

JAZZMIN_UI_TWEAKS = {
    "theme": "darkly",
    "dark_mode_theme": "darkly",

    "navbar": "navbar-dark",
    "navbar_fixed": True,

    "sidebar": "sidebar-dark-primary",
    "sidebar_fixed": True,
    "sidebar_nav_flat_style": True,
    "sidebar_nav_legacy_style": False,
    "sidebar_nav_compact_style": True,

    "brand_colour": "navbar-primary",
    "accent": "accent-info",

    "button_classes": {
        "primary": "btn-primary",
        "secondary": "btn-secondary",
        "success": "btn-success",
        "danger": "btn-danger",
        "warning": "btn-warning",
        "info": "btn-info",
    },
}
