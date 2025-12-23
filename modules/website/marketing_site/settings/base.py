"""
Base Django settings for marketing_site project.

This module contains common settings shared across all environments.
Environment-specific settings should override these in development.py,
staging.py, or production.py.
"""
from pathlib import Path
import os
from datetime import timedelta
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent
""" M-Pesa (Daraja) Configuration """
MPESA_BASE_URL = os.getenv("MPESA_BASE_URL", "https://sandbox.safaricom.co.ke")
MPESA_CONSUMER_KEY = os.getenv("MPESA_CONSUMER_KEY", "")
MPESA_CONSUMER_SECRET = os.getenv("MPESA_CONSUMER_SECRET", "")
MPESA_SHORTCODE = os.getenv("MPESA_SHORTCODE", "")
MPESA_PASSKEY = os.getenv("MPESA_PASSKEY", "")
MPESA_CALLBACK_URL = os.getenv("MPESA_CALLBACK_URL", "")



# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party apps
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",
    "storages",
    "graphene_django",
    "channels",
    # Local / shared apps (mapped to their relocated packages)
    "core",  # Core business logic models (County, Locality, etc.)
    "accounts",
    "real_estate.leads",
    "accounting.analytics",
    "marketing_tags",
    "accounting.consent",
    "shared.audit",
    "real_estate.dashboard",
    "real_estate.ab_testing",
    "shared.api_validation",  # API contract validation
    "real_estate.properties",
    "real_estate.sales",
    "shared.ai_integration",  # AI integration with multiple providers
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "monitoring.middleware.PrometheusMetricsMiddleware",  # Prometheus metrics (early to track all requests)
    "ab_testing.middleware.ABTestingMiddleware",  # A/B Testing middleware (before messages)
    "ab_testing.middleware.ABTestingVaryMiddleware",  # A/B Testing cache vary middleware
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "audit.middleware.AuditLoggingMiddleware",
]

ROOT_URLCONF = "marketing_site.urls"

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

WSGI_APPLICATION = "marketing_site.wsgi.application"


# Password validation
# https://docs.djangoproject.com/en/4.2/ref/settings/#auth-password-validators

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


# Internationalization
# https://docs.djangoproject.com/en/4.2/topics/i18n/

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# Default primary key field type
# https://docs.djangoproject.com/en/4.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Custom User Model
AUTH_USER_MODEL = "accounts.CustomUser"

# Django REST Framework configuration
REST_FRAMEWORK = {
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
        "marketing_site.throttling.BurstRateThrottle",
        "marketing_site.throttling.AnonBurstRateThrottle",
        "marketing_site.throttling.LeadsRateThrottle",
        "marketing_site.throttling.KYCRateThrottle",
        "marketing_site.throttling.WebhookHighThroughput",
    ],
    "DEFAULT_THROTTLE_RATES": {
        # Authentication endpoints - strict limits to prevent brute force
        "auth": os.getenv("THROTTLE_RATE_AUTH", "5/minute"),
        "anon_auth": os.getenv("THROTTLE_RATE_ANON_AUTH", "3/minute"),
        # Consent endpoints - moderate limits
        "consent": os.getenv("THROTTLE_RATE_CONSENT", "20/minute"),
        "anon_consent": os.getenv("THROTTLE_RATE_ANON_CONSENT", "10/minute"),
        # Analytics endpoints (Facebook CAPI, GA4) - higher limits for event tracking
        "analytics": os.getenv("THROTTLE_RATE_ANALYTICS", "100/minute"),
        "anon_analytics": os.getenv("THROTTLE_RATE_ANON_ANALYTICS", "60/minute"),
        # Dashboard/metrics endpoints - moderate limits
        "dashboard": os.getenv("THROTTLE_RATE_DASHBOARD", "30/minute"),
        "anon_dashboard": os.getenv("THROTTLE_RATE_ANON_DASHBOARD", "10/minute"),
        # Webhook endpoints - higher limits for webhook receivers
        "webhook": os.getenv("THROTTLE_RATE_WEBHOOK", "200/minute"),
        "webhook_high": os.getenv("THROTTLE_RATE_WEBHOOK_HIGH", "500/minute"),
        # Business flows
        "leads": os.getenv("THROTTLE_RATE_LEADS", "100/minute"),
        "kyc": os.getenv("THROTTLE_RATE_KYC", "30/minute"),
        # Burst protection - very short window to prevent sudden spikes
        "burst": os.getenv("THROTTLE_RATE_BURST", "10/second"),
        "anon_burst": os.getenv("THROTTLE_RATE_ANON_BURST", "5/second"),
        # Default rates (fallback)
        "anon": os.getenv("THROTTLE_RATE_ANON", "20/hour"),
        "user": os.getenv("THROTTLE_RATE_USER", "1000/hour"),
    },
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 100,
}

# JWT Settings
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=int(os.getenv("JWT_ACCESS_TOKEN_LIFETIME_MINUTES", "60"))),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=int(os.getenv("JWT_REFRESH_TOKEN_LIFETIME_DAYS", "7"))),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": os.getenv("SECRET_KEY", ""),  # Will be set by environment-specific settings
    "AUTH_HEADER_TYPES": ("Bearer",),
    "AUTH_HEADER_NAME": "HTTP_AUTHORIZATION",
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
    "AUTH_TOKEN_CLASSES": ("rest_framework_simplejwt.tokens.AccessToken",),
    "TOKEN_TYPE_CLAIM": "token_type",
}

# Encryption (for django-encrypted-model-fields)
FIELD_ENCRYPTION_KEY = os.getenv(
    "FIELD_ENCRYPTION_KEY",
    "change-me-32-bytes-secret-key-1234"  # 32-byte fallback for local/dev/test
)

# CSRF trusted origins
CSRF_TRUSTED_ORIGINS = os.getenv("CSRF_TRUSTED_ORIGINS", "").split(",") if os.getenv("CSRF_TRUSTED_ORIGINS") else []

# CORS configuration
CORS_ALLOWED_ORIGINS = os.getenv("CORS_ALLOWED_ORIGINS", "").split(",") if os.getenv("CORS_ALLOWED_ORIGINS") else []
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_ALL_ORIGINS = os.getenv("CORS_ALLOW_ALL_ORIGINS", "False") == "True"

# Audit Logging Configuration
AUDIT_LOG_REQUEST_BODY = os.getenv("AUDIT_LOG_REQUEST_BODY", "True") == "True"
AUDIT_LOG_RESPONSE_BODY = os.getenv("AUDIT_LOG_RESPONSE_BODY", "False") == "True"
AUDIT_LOG_MAX_BODY_LENGTH = int(os.getenv("AUDIT_LOG_MAX_BODY_LENGTH", "10000"))
AUDIT_LOG_SENSITIVE_FIELDS = [
    "password",
    "token",
    "secret",
    "api_key",
    "access_token",
    "refresh_token",
    "authorization",
    "credit_card",
    "cvv",
    "ssn",
    "social_security",
]
AUDIT_LOG_EXCLUDED_PATHS = ["/admin", "/static", "/media"]

# Segment Configuration
SEGMENT_WRITE_KEY = os.getenv("SEGMENT_WRITE_KEY", "")
SEGMENT_API_ENDPOINT = os.getenv("SEGMENT_API_ENDPOINT", "https://api.segment.io/v1")

# GraphQL Configuration
GRAPHENE = {
    "SCHEMA": "graphql_schema.schema.schema",
    "MIDDLEWARE": [
        "graphql_schema.middleware.AuthenticationMiddleware",
    ],
}

# Channels Configuration
ASGI_APPLICATION = "marketing_site.asgi.application"

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [os.getenv("CHANNEL_LAYERS_REDIS_HOST", "redis://localhost:6379/1")],
        },
    },
}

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

# SendGrid Configuration
SENDGRID_API_KEY = os.getenv("SENDGRID_API_KEY", "")
SENDGRID_FROM_EMAIL = os.getenv("SENDGRID_FROM_EMAIL", "noreply@example.com")
SENDGRID_FROM_NAME = os.getenv("SENDGRID_FROM_NAME", "Marketing Site")

# HubSpot Configuration
HUBSPOT_API_KEY = os.getenv("HUBSPOT_API_KEY", "")

# Sentry Configuration (will be initialized in environment-specific settings)
SENTRY_ENVIRONMENT = os.getenv("SENTRY_ENVIRONMENT", os.getenv("DJANGO_ENV", "development"))
SENTRY_RELEASE = os.getenv("SENTRY_RELEASE", "marketing-site@1.0.0")
SENTRY_TRACES_SAMPLE_RATE = float(os.getenv("SENTRY_TRACES_SAMPLE_RATE", "0.1"))
SENTRY_PROFILES_SAMPLE_RATE = float(os.getenv("SENTRY_PROFILES_SAMPLE_RATE", "0.1"))

# Prometheus Configuration
PROMETHEUS_EXPORT_MIGRATIONS = os.getenv("PROMETHEUS_EXPORT_MIGRATIONS", "False") == "True"

# Finance/Ops webhook secrets
FINANCE_WEBHOOK_SECRET = os.getenv("FINANCE_WEBHOOK_SECRET", "")
OPS_WEBHOOK_SECRET = os.getenv("OPS_WEBHOOK_SECRET", "")

# Redis Cache Configuration
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": os.getenv(
            "REDIS_CACHE_URL",
            os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1"),
        ),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "COMPRESSOR": "django_redis.compressors.zlib.ZlibCompressor",
            "IGNORE_EXCEPTIONS": True,
        },
        "KEY_PREFIX": "marketing_site",
        "TIMEOUT": int(os.getenv("CACHE_DEFAULT_TIMEOUT", "300")),
        "VERSION": int(os.getenv("CACHE_VERSION", "1")),
    }
}

# Cache settings
CACHE_DEFAULT_TIMEOUT = int(os.getenv("CACHE_DEFAULT_TIMEOUT", "300"))
CACHE_DASHBOARD_TIMEOUT = int(os.getenv("CACHE_DASHBOARD_TIMEOUT", "60"))
CACHE_LEAD_LIST_TIMEOUT = int(os.getenv("CACHE_LEAD_LIST_TIMEOUT", "30"))
CACHE_CONSENT_TIMEOUT = int(os.getenv("CACHE_CONSENT_TIMEOUT", "60"))

# Consent Expiration Configuration
CONSENT_EXPIRATION_MONTHS = int(os.getenv("CONSENT_EXPIRATION_MONTHS", "12"))  # Default: 12 months
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000")  # Frontend URL for renewal links

# Logging Configuration (base, can be overridden)
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {process:d} {thread:d} {message}",
            "style": "{",
        },
        "simple": {
            "format": "{levelname} {message}",
            "style": "{",
        },
    },
    "filters": {
        "require_debug_false": {
            "()": "django.utils.log.RequireDebugFalse",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {
            "handlers": ["console"],
            "level": os.getenv("DJANGO_LOG_LEVEL", "INFO"),
            "propagate": False,
        },
        "django.request": {
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
        "marketing_site": {
            "handlers": ["console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

