"""
AFMS Django settings (module-scoped).
Uses .env.afms values; isolates finance from website/rems.
"""
import os
import sys
from pathlib import Path
from datetime import timedelta
import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
MODULES_ROOT = BASE_DIR.parent  # /modules
REPO_ROOT = MODULES_ROOT.parent
sys.path.insert(0, str(REPO_ROOT))  # Add repo root for shared packages
sys.path.insert(0, str(MODULES_ROOT / "afms"))
sys.path.insert(0, str(MODULES_ROOT / "website"))
sys.path.insert(0, str(MODULES_ROOT / "rems"))
sys.path.insert(0, str(REPO_ROOT / "integration-layer" / "service"))

# Load environment variables from .env file (if it exists)
# Try .env.afms first, then .env in repo root
env_files = [
    REPO_ROOT / ".env.afms",
    REPO_ROOT / ".env",
]
for env_file in env_files:
    if env_file.exists():
        load_dotenv(env_file)
        break

SECRET_KEY = os.getenv("SECRET_KEY", "dev-afms-secret-change")
DEBUG = os.getenv("DEBUG", "False") == "True"
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

DATABASE_URL = os.getenv("AFMS_DB_URL")
if DATABASE_URL:
    DATABASES = {"default": dj_database_url.parse(DATABASE_URL, conn_max_age=600)}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME", "urbanhive_afms"),
            "USER": os.getenv("DB_USER", "postgres"),
            "PASSWORD": os.getenv("DB_PASSWORD", ""),
            "HOST": os.getenv("DB_HOST", "localhost"),
            "PORT": os.getenv("DB_PORT", "5432"),
        }
    }

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    # Shared core components
    "shared.core",
    "shared.monitoring",
    # AFMS domain apps
    "accounting.finance",
    # Cross-cutting
    "shared_rbac",
    "shared_audit",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Unified middleware (if available)
    "shared.core.unified_middleware.UnifiedExceptionMiddleware",
    "shared.core.unified_middleware.UnifiedLoggingMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "shared.core.unified_middleware.UnifiedCorsMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "shared.core.unified_middleware.UnifiedSecurityHeadersMiddleware",
    "shared_rbac.middleware.TokenRevocationMiddleware",
]

ROOT_URLCONF = "accounting.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "accounting.wsgi.application"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
}
