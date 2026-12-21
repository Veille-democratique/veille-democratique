"""Réglages Django de l'observatoire.

Toute valeur sensible ou propre à l'environnement vient des variables d'environnement
(fichier `.env` à la racine du dépôt en développement, jamais versionné ; voir `.env.example`).
"""

import os
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent
RACINE_DEPOT = BASE_DIR.parent


def _charger_env(chemin: Path) -> None:
    """Charge un fichier .env simple (CLE=valeur) sans écraser l'environnement existant."""
    if not chemin.is_file():
        return
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        ligne = ligne.strip()
        if ligne and not ligne.startswith("#") and "=" in ligne:
            cle, valeur = ligne.split("=", 1)
            os.environ.setdefault(cle.strip(), valeur.strip())


_charger_env(RACINE_DEPOT / ".env")

DEBUG = os.environ.get("DJANGO_DEBUG", "0") == "1"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY") or ("insecure-dev-only" if DEBUG else None)
if not SECRET_KEY:
    raise RuntimeError("DJANGO_SECRET_KEY doit être défini hors mode DEBUG.")

ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Documentation de l'API (Swagger UI) servie depuis les fichiers du paquet, sans CDN tiers
    # (revue du 04/11/2026, I2 : ni script extérieur, ni adresse IP des visiteurs transmise à un tiers).
    "ninja",
    # Applications du projet (trois couches du modèle de données + API)
    "collecte",
    "donnees",
    "indicateurs",
    "listes",  # jalon 3, listes de mots (partie « moins factuelle »)
    "api",
]

MIDDLEWARE = [
    # Administration réservée au tunnel SSH (audit du 14/12/2026, S1) : en premier
    "config.garde_admin.GardeAdmin",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Cache des GET de l'API, 10 minutes par processus (audit du 13/12/2026, S4 et P3)
    "api.cache_reponses.CacheReponsesApi",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": dj_database_url.parse(
        os.environ.get("DATABASE_URL", "postgres://observatoire:observatoire@127.0.0.1:5432/observatoire"),
        conn_max_age=60,
        # connexion morte après un redémarrage de PostgreSQL (mises à jour automatiques) : vérifiée et
        # rouverte au début de la requête, au lieu d'une erreur 500 par fil (B4, audit du 14/12/2026)
        conn_health_checks=True,
    )
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Europe/Paris"
USE_I18N = True
USE_TZ = True

# Sous /api/ : Apache transmet /api/ à Django, alors que /static/ irait à Nuxt (docs/exploitation.md).
STATIC_URL = "/api/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Journalisation vers la sortie standard (journalctl en production). Sans ce réglage, Django n'écrit les
# erreurs 500 nulle part quand DEBUG=0 (revue du 04/11/2026, I4).
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "{levelname} {name} : {message}", "style": "{"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "simple"}},
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
        "collecte": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "donnees": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "indicateurs": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
}

# Archives téléchargées (hors Git ; décision du 01/11/2026)
# Empreinte MD5 discordante côté AN (fichier publié avant son MD5, constaté les 05 et 06/11/2026) : nouvelle
# tentative après ce délai, en secondes, avant de déclarer l'échec (et d'envoyer l'alerte)
COLLECTE_DELAI_NOUVELLE_TENTATIVE = int(os.environ.get("COLLECTE_DELAI_NOUVELLE_TENTATIVE", "900"))

# Courriels de signalement (jalon 2 : rubriques nouvelles des tables du Conseil, donnees/signalements.py) :
# Postfix du VPS en local (relais OVH, accepte 127.0.0.1) ; destinataire : fichier des alertes d'échec
ALERTE_FICHIER = Path(os.environ.get("ALERTE_FICHIER", "/etc/observatoire/alerte.env"))
MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.smtp.EmailBackend",
        "OPTIONS": {"host": "127.0.0.1", "port": 25, "timeout": 30},
    }
}
# Expéditeur : en production, une adresse d'un domaine accepté par le relais, dans backend.env
DEFAULT_FROM_EMAIL = os.environ.get("DJANGO_DEFAULT_FROM_EMAIL", "alerte@localhost")
DONNEES_BRUTES_DIR = os.environ.get("DONNEES_BRUTES_DIR", str(RACINE_DEPOT / "data" / "collecte"))

# Sécurité en production (cadrage 5, « Sécurité ») ; Apache termine HTTPS en proxy inverse.
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    # Cookies réservés à HTTPS, sauf si l'administration n'est joignable que par un tunnel SSH en HTTP local
    # (décision du 03/11/2026 : /admin bloqué par Apache, la liaison est chiffrée par SSH ;
    # DJANGO_COOKIES_SECURISES=0 dans /etc/observatoire/backend.env, voir docs/exploitation.md).
    _cookies_securises = os.environ.get("DJANGO_COOKIES_SECURISES", "1") == "1"
    SESSION_COOKIE_SECURE = _cookies_securises
    CSRF_COOKIE_SECURE = _cookies_securises
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"
