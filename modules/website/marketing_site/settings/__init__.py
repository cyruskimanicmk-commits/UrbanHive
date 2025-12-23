"""
Django settings module selector.

This module automatically selects the appropriate settings module based on
the DJANGO_ENV environment variable.

Usage:
    Set DJANGO_ENV to one of: development, staging, production
    Default: development

    Alternatively, set DJANGO_SETTINGS_MODULE directly:
    export DJANGO_SETTINGS_MODULE=marketing_site.settings.production

Example:
    export DJANGO_ENV=production
    python manage.py runserver
"""
import os

# Determine environment (default to development)
ENV = os.getenv("DJANGO_ENV", "development").lower()

# Map environment names to settings modules
ENV_SETTINGS_MAP = {
    "development": "marketing_site.settings.development",
    "dev": "marketing_site.settings.development",
    "staging": "marketing_site.settings.staging",
    "stage": "marketing_site.settings.staging",
    "production": "marketing_site.settings.production",
    "prod": "marketing_site.settings.production",
}

# Only set default if DJANGO_SETTINGS_MODULE is not already set
if "DJANGO_SETTINGS_MODULE" not in os.environ:
    # Get settings module for current environment
    SETTINGS_MODULE = ENV_SETTINGS_MAP.get(ENV, "marketing_site.settings.development")
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", SETTINGS_MODULE)
else:
    # Use the explicitly set module
    SETTINGS_MODULE = os.environ["DJANGO_SETTINGS_MODULE"]

# Import all settings from the selected module based on DJANGO_SETTINGS_MODULE
if SETTINGS_MODULE.endswith(".production") or SETTINGS_MODULE.endswith(".prod"):
    from .production import *
elif SETTINGS_MODULE.endswith(".staging") or SETTINGS_MODULE.endswith(".stage"):
    from .staging import *
else:
    # Default to development
    from .development import *

