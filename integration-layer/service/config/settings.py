"""
Django settings for integration layer service.
"""
import os
import sys
from pathlib import Path
from datetime import timedelta
try:
    from cryptography.fernet import Fernet
    CRYPTOGRAPHY_AVAILABLE = True
except ImportError:
    CRYPTOGRAPHY_AVAILABLE = False
    Fernet = None
import dj_database_url

# Build paths inside the project
BASE_DIR = Path(__file__).resolve().parent.parent.parent
REPO_ROOT = BASE_DIR.parent

# Add repo root for shared packages
sys.path.insert(0, str(REPO_ROOT))

# Security
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
DEBUG = os.getenv("DEBUG", "False") == "True"
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

# Application definition
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "corsheaders",
    "django_celery_beat",
    "core",
    "connectors",
    "api",
    "integration_queue",
    "sync",
    "audit",
    "shared_rbac",
    "shared_audit",
    "integration_layer.social_publishing",
    "modules.rems.real_estate.employee_productivity",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Unified middleware (if available)
    "shared.core.unified_middleware.UnifiedExceptionMiddleware",
    "shared.core.unified_middleware.UnifiedLoggingMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "shared.core.unified_middleware.UnifiedCorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "shared.core.unified_middleware.UnifiedSecurityHeadersMiddleware",
    "audit.middleware.AuditLogMiddleware",
    "shared_rbac.middleware.TokenRevocationMiddleware",
]

ROOT_URLCONF = "config.urls"

# Database (module-scoped)
DATABASE_URL = os.getenv("INTEGRATION_DB_URL")
if DATABASE_URL:
    DATABASES = {
        "default": dj_database_url.parse(DATABASE_URL, conn_max_age=600),
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME", "urbanhive_integration"),
            "USER": os.getenv("DB_USER", "postgres"),
            "PASSWORD": os.getenv("DB_PASSWORD", ""),
            "HOST": os.getenv("DB_HOST", "localhost"),
            "PORT": os.getenv("DB_PORT", "5432"),
        }
    }

# REST Framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 100,
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
        "rest_framework.throttling.ScopedRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100/hour",
        "user": "1000/hour",
        "webhook": "200/minute",
        "event_gateway": os.getenv("EVENT_GATEWAY_RATE", "300/minute"),
        "lead_intake": os.getenv("LEAD_INTAKE_RATE", "200/minute"),
    },
}

# JWT
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
}

# CORS
CORS_ALLOWED_ORIGINS = os.getenv("CORS_ALLOWED_ORIGINS", "").split(",") if os.getenv("CORS_ALLOWED_ORIGINS") else []
CORS_ALLOW_CREDENTIALS = True

# Celery
CELERY_BROKER_URL = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = "UTC"
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TASK_REJECT_ON_WORKER_LOST = True

# Retry configuration
CELERY_TASK_DEFAULT_RETRY_DELAY = 60  # seconds
CELERY_TASK_MAX_RETRIES = 3

# Celery Beat schedules
CELERY_BEAT_SCHEDULE = {
    "replay-finance-dlq": {
        "task": "integration_queue.tasks.replay_dlq_task",
        "schedule": 300,  # every 5 minutes
        "args": ("finance.ingestion", 50),
    },
}

# Encryption for OAuth tokens
if CRYPTOGRAPHY_AVAILABLE:
    ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", Fernet.generate_key().decode())
    ENCRYPTION_CIPHER = Fernet(ENCRYPTION_KEY.encode())
else:
    ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY", "")
    ENCRYPTION_CIPHER = None

# External Service URLs
ZOHO_CRM_API_URL = "https://www.zohoapis.com/crm/v2"
ZOHO_PROJECTS_API_URL = "https://projectsapi.zoho.com/restapi"
META_API_URL = "https://graph.facebook.com/v18.0"
GOOGLE_ADS_API_URL = "https://googleads.googleapis.com/v14"
LINKEDIN_API_URL = "https://api.linkedin.com/v2"
HUBSPOT_API_URL = "https://api.hubapi.com"

# Google Workspace Configuration
GOOGLE_WORKSPACE_CLIENT_ID = os.getenv("GOOGLE_WORKSPACE_CLIENT_ID", "")
GOOGLE_WORKSPACE_CLIENT_SECRET = os.getenv("GOOGLE_WORKSPACE_CLIENT_SECRET", "")
GOOGLE_WORKSPACE_REDIRECT_URI = os.getenv("GOOGLE_WORKSPACE_REDIRECT_URI", "http://localhost:8000/api/v1/google/oauth/callback/")
GOOGLE_WORKSPACE_PROJECT_ID = os.getenv("GOOGLE_WORKSPACE_PROJECT_ID", "")

# Microsoft 365 Configuration
MICROSOFT_365_CLIENT_ID = os.getenv("MICROSOFT_365_CLIENT_ID", "")
MICROSOFT_365_CLIENT_SECRET = os.getenv("MICROSOFT_365_CLIENT_SECRET", "")
MICROSOFT_365_REDIRECT_URI = os.getenv("MICROSOFT_365_REDIRECT_URI", "http://localhost:8000/api/v1/microsoft365/oauth/callback/")
MICROSOFT_365_TENANT_ID = os.getenv("MICROSOFT_365_TENANT_ID", "common")  # Use "common" for multi-tenant

# Enabled CRM and PM Providers
# Set to empty list [] to enable all registered connectors
# Or specify which ones to enable: ["zoho_crm", "hubspot"]
ENABLED_CRM_PROVIDERS = os.getenv("ENABLED_CRM_PROVIDERS", "").split(",") if os.getenv("ENABLED_CRM_PROVIDERS") else []
ENABLED_PM_PROVIDERS = os.getenv("ENABLED_PM_PROVIDERS", "").split(",") if os.getenv("ENABLED_PM_PROVIDERS") else []

# HubSpot Configuration
HUBSPOT_API_KEY = os.getenv("HUBSPOT_API_KEY", "")

# Webhook secrets
WEBHOOK_SECRET_ZOHO = os.getenv("WEBHOOK_SECRET_ZOHO", "")
WEBHOOK_SECRET_META = os.getenv("WEBHOOK_SECRET_META", "")
EVENT_GATEWAY_SHARED_SECRET = os.getenv("EVENT_GATEWAY_SHARED_SECRET", "")

# Idempotency
IDEMPOTENCY_KEY_TTL = 3600  # 1 hour

# Audit Log
AUDIT_LOG_IMMUTABLE = os.getenv("AUDIT_LOG_IMMUTABLE", "True") == "True"
AUDIT_LOG_RETENTION_DAYS = int(os.getenv("AUDIT_LOG_RETENTION_DAYS", "365"))

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Default primary key
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

