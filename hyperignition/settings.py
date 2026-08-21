import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_bool(name, default="false"):
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


def _env_list(name, default=""):
    raw = os.environ.get(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


# --- Core Django settings ------------------------------------------------

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "insecure-dev-key-change-me")
DEBUG = _env_bool("DJANGO_DEBUG", "false")
ALLOWED_HOSTS = _env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "django.contrib.messages",
    "vmcontrol",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

# Cookie-based message storage — avoids needing sessions/a database for
# the one-off "start/stop requested" flash messages on the dashboard.
MESSAGE_STORAGE = "django.contrib.messages.storage.cookie.CookieStorage"

ROOT_URLCONF = "hyperignition.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "hyperignition.wsgi.application"

# No database needed for this app — it just proxies WinRM calls.
DATABASES = {}

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Serves static files (CSS) directly out of gunicorn — no nginx, no CDN,
# no external network access needed at runtime. Compressed + hashed
# filenames for cache-busting.
STORAGES = {
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": "INFO"},
}

# --- Hyper-V / WinRM settings --------------------------------------------

HYPERV_HOST = os.environ.get("HYPERV_HOST", "")
HYPERV_PORT = int(os.environ.get("HYPERV_PORT", "5986"))
HYPERV_USER = os.environ.get("HYPERV_USER", "")
HYPERV_PASSWORD = os.environ.get("HYPERV_PASSWORD", "")
HYPERV_TRANSPORT = os.environ.get("HYPERV_TRANSPORT", "ntlm")  # ntlm | kerberos | credssp | basic
HYPERV_USE_SSL = _env_bool("HYPERV_USE_SSL", "true")
HYPERV_CERT_VALIDATION = os.environ.get("HYPERV_CERT_VALIDATION", "validate")  # validate | ignore

# Optional allowlist of VM names this service is permitted to touch.
# If empty, any name is passed through to Get-VM (validated server-side by Hyper-V itself,
# but not restricted to a known set) — set this in production.
HYPERV_VM_ALLOWLIST = _env_list("HYPERV_VM_ALLOWLIST", "")

# --- API auth --------------------------------------------------------------

API_KEY = os.environ.get("API_KEY", "")

# HTTP Basic Auth for the browser dashboard (separate from API_KEY, which
# only guards the JSON endpoints). Leave either blank to disable.
DASHBOARD_USER = os.environ.get("DASHBOARD_USER", "")
DASHBOARD_PASSWORD = os.environ.get("DASHBOARD_PASSWORD", "")
