"""
Celery configuration for marketing_site project.

This module configures Celery to work with Django.
"""
import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module for the 'celery' program.
# Use environment variable to determine settings module
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "marketing_site.settings")

app = Celery("marketing_site")

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object("django.conf:settings", namespace="CELERY")

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Configure Celery Beat schedule for periodic tasks
app.conf.beat_schedule = {
    "sync-leads-to-hubspot-hourly": {
        "task": "real_estate.leads.sync_leads_to_hubspot",
        "schedule": crontab(minute=0),  # Run every hour at minute 0
        # Alternatively: schedule: 3600.0 for every hour
    },
    "send-google-ads-conversions-hourly": {
        "task": "real_estate.leads.send_google_ads_conversions",
        "schedule": crontab(minute=0),  # Run every hour at minute 0
    },
    "broadcast-kpi-updates": {
        "task": "real_estate.dashboard.broadcast_kpi_updates",
        "schedule": crontab(minute="*"),  # Run every minute
    },
    "expire-old-consents-and-send-renewal": {
        "task": "accounting.consent.expire_old_consents_and_send_renewal",
        "schedule": crontab(hour=9, minute=0),  # Run daily at 9:00 AM
    },
    # Core business logic tasks
    "check-reservation-expiry": {
        "task": "core.check_reservation_expiry",
        "schedule": crontab(hour=0, minute=0),  # Run daily at midnight
    },
    "send-payment-reminders": {
        "task": "core.send_payment_reminders",
        "schedule": crontab(hour=9, minute=0),  # Run daily at 9:00 AM
    },
    "check-payment-delinquency": {
        "task": "core.check_payment_delinquency",
        "schedule": crontab(hour=0, minute=30),  # Run daily at 12:30 AM
    },
    "daily-reconciliation": {
        "task": "core.daily_reconciliation",
        "schedule": crontab(hour=23, minute=59),  # Run daily at 11:59 PM
    },
    "check-budget-overruns": {
        "task": "core.check_budget_overruns",
        "schedule": crontab(hour=8, minute=0),  # Run daily at 8:00 AM
    },
    "inherit-plot-status": {
        "task": "core.inherit_plot_status",
        "schedule": crontab(hour=1, minute=0),  # Run daily at 1:00 AM
    },
    # Demand ranking tasks
    "recalculate-demand-scores": {
        "task": "core.recalculate_demand_scores",
        "schedule": crontab(minute=0),  # Run every hour at minute 0
    },
}


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Debug task for testing Celery setup."""
    print(f"Request: {self.request!r}")

