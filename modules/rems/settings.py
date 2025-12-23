"""
REMS Django settings (module-scoped).
Uses .env.rems values; isolates operational console from website/afms.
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
sys.path.insert(0, str(MODULES_ROOT / "rems"))
sys.path.insert(0, str(MODULES_ROOT / "website"))
sys.path.insert(0, str(MODULES_ROOT / "afms"))
sys.path.insert(0, str(REPO_ROOT / "integration-layer" / "service"))

# Load environment variables from .env file (if it exists)
# Try .env.rems first, then .env in repo root
env_files = [
    REPO_ROOT / ".env.rems",
    REPO_ROOT / ".env",
]
for env_file in env_files:
    if env_file.exists():
        load_dotenv(env_file)
        break

# Env
SECRET_KEY = os.getenv("SECRET_KEY", "dev-rems-secret-change")
DEBUG = os.getenv("DEBUG", "False") == "True"
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

# DB
DATABASE_URL = os.getenv("REMS_DB_URL")

if DATABASE_URL:
    DATABASES = {"default": dj_database_url.parse(DATABASE_URL, conn_max_age=600)}
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME", "urbanhive_rems"),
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
    # REMS domain apps (operate on operational data only)
    "real_estate.leads",
    "real_estate.listings",
    "real_estate.dashboard",
    "real_estate.employee_productivity",
    "real_estate.marketing",
    "real_estate.desktop_app",
    "rems.core",
    # Cross-cutting (shared packages)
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

ROOT_URLCONF = "real_estate.urls"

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

WSGI_APPLICATION = "real_estate.wsgi.application"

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

# Encryption key for encrypted model fields
# Generate a proper key with: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
FIELD_ENCRYPTION_KEY = os.getenv(
    "FIELD_ENCRYPTION_KEY",
    "E3T1rGOnMbj4nnaivnTa31I3-LB1kgC6xRMFUX97YUU="  # Dev key - change in production
).strip()

# Celery Configuration
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60  # 30 minutes
CELERY_TASK_SOFT_TIME_LIMIT = 25 * 60  # 25 minutes
CELERY_WORKER_PREFETCH_MULTIPLIER = 4
CELERY_WORKER_MAX_TASKS_PER_CHILD = 1000
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True

# Celery Beat schedule is configured in celery.py