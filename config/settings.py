"""Configuración de DentaGest. Valores sensibles desde variables de entorno (.env, fuera del repo)."""
import os
import re
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = os.environ.get("DJANGO_DEBUG", "False") == "True"
ALLOWED_HOSTS = [h for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.postgres",  # búsqueda sin tildes (unaccent)
    "apps.cuentas",
    "apps.bitacora",
    "apps.pacientes",
    "apps.servicios",
    "apps.agenda",
    "apps.cobros",
    "apps.reportes",
    "apps.usuarios",
    "apps.configuracion",
    "apps.portal",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.bitacora.middleware.UsuarioActualMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "apps.portal.middleware.PortalMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "apps.configuracion.context_processors.marca",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DB_SCHEMA = os.environ.get("DB_SCHEMA", "dentagest")
if not re.fullmatch(r"[a-z_][a-z0-9_]{0,62}", DB_SCHEMA):  # va dentro de SQL (CREATE SCHEMA, search_path): solo un nombre simple
    raise ImproperlyConfigured("DB_SCHEMA debe ser un nombre simple: minúsculas, números y guion bajo (por ejemplo dentagest).")
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("DB_NAME", "dentagest"),
        "USER": os.environ.get("DB_USER", "postgres"),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5432"),
        # Todo vive en el esquema propio, no en public. cuentas/apps.py lo crea si falta (p. ej. en la base de pruebas).
        "OPTIONS": {"options": f"-c search_path={DB_SCHEMA}"},
    }
}

AUTH_USER_MODEL = "cuentas.Usuario"
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "inicio"
LOGOUT_REDIRECT_URL = "login"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# RNF-03: cierre de sesión a los 15 min de inactividad.
SESSION_COOKIE_AGE = 900
SESSION_SAVE_EVERY_REQUEST = True
SESSION_COOKIE_HTTPONLY = True
# RNF-03: HTTPS obligatorio en el servidor (DJANGO_HTTPS=True); en local va por http.
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = SECURE_SSL_REDIRECT = os.environ.get("DJANGO_HTTPS") == "True"

# Recuperación de contraseña: el enlace vence en 1 h y deja de servir al cambiar la clave.
PASSWORD_RESET_TIMEOUT = 3600
# Envíos permitidos por hora. Confirmado por el equipo el 2026-12-14.
RECUPERACION_MAX_POR_CORREO = 3
RECUPERACION_MAX_POR_IP = 10

# Correo (RNF-05: SMTP de Gmail, sin costo). Sin contraseña de aplicación en .env, se imprime en consola.
EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp.gmail.com")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
EMAIL_USE_TLS = True
EMAIL_TIMEOUT = 10
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_BACKEND = os.environ.get(
    "EMAIL_BACKEND",
    "django.core.mail.backends.smtp.EmailBackend" if EMAIL_HOST_PASSWORD else "django.core.mail.backends.console.EmailBackend",
)
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", f"DentaGest <{EMAIL_HOST_USER or 'no-responder@localhost'}>")

LANGUAGE_CODE = "es-ec"
TIME_ZONE = "America/Guayaquil"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
