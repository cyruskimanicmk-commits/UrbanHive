"""
Celery configuration for integration layer.
Includes marketing acquisition task schedules.
"""
import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("integration_layer")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()


# ============================================================================
# CELERY BEAT SCHEDULE - Marketing Acquisition Tasks
# ============================================================================

app.conf.beat_schedule = {
    # -------------------------------------------------------------------------
    # Meta Business Suite Sync Tasks
    # -------------------------------------------------------------------------
    
    # Reconcile Meta ad accounts every 15 minutes
    # Compares remote state to local state, flags drift for review
    'reconcile-meta-accounts': {
        'task': 'connectors.meta.tasks.reconcile_meta_accounts',
        'schedule': int(os.getenv('META_RECONCILIATION_INTERVAL', 900)),  # 15 minutes
        'options': {'queue': 'meta_sync'},
    },
    
    # Sync Meta ad insights hourly
    # Fetches impressions, clicks, spend, conversions for all active campaigns
    'sync-meta-insights': {
        'task': 'connectors.meta.tasks.sync_meta_insights',
        'schedule': int(os.getenv('META_INSIGHTS_SYNC_INTERVAL', 3600)),  # 1 hour
        'options': {'queue': 'meta_sync'},
    },
    
    # Refresh Meta OAuth tokens nearing expiration (daily at 2 AM)
    'refresh-meta-tokens': {
        'task': 'connectors.meta.tasks.refresh_expiring_tokens',
        'schedule': crontab(hour=2, minute=0),
        'options': {'queue': 'oauth'},
    },
    
    # Process Meta webhook backlog (every 5 minutes)
    'process-meta-webhook-queue': {
        'task': 'connectors.meta.tasks.process_webhook_queue',
        'schedule': 300,
        'options': {'queue': 'webhooks'},
    },
    
    # -------------------------------------------------------------------------
    # Google Ads Sync Tasks
    # -------------------------------------------------------------------------
    
    # Sync Google Ads insights hourly
    'sync-google-ads-insights': {
        'task': 'connectors.google.tasks.sync_google_ads_insights',
        'schedule': int(os.getenv('GOOGLE_INSIGHTS_SYNC_INTERVAL', 3600)),  # 1 hour
        'options': {'queue': 'google_sync'},
    },
    
    # Upload offline conversions to Google Ads (every 30 minutes)
    'upload-google-offline-conversions': {
        'task': 'connectors.google.tasks.upload_offline_conversions',
        'schedule': 1800,  # 30 minutes
        'options': {'queue': 'google_sync'},
    },
    
    # Refresh Google OAuth tokens nearing expiration (daily at 2:30 AM)
    'refresh-google-tokens': {
        'task': 'connectors.google.tasks.refresh_expiring_tokens',
        'schedule': crontab(hour=2, minute=30),
        'options': {'queue': 'oauth'},
    },
    
    # -------------------------------------------------------------------------
    # Event Gateway & Tracking Tasks
    # -------------------------------------------------------------------------
    
    # Process event gateway queue (every minute)
    'process-event-gateway': {
        'task': 'core.tasks.process_event_gateway_queue',
        'schedule': 60,
        'options': {'queue': 'events'},
    },
    
    # Send server-side events to Meta CAPI (every 2 minutes)
    'send-meta-capi-events': {
        'task': 'connectors.meta.tasks.send_capi_events',
        'schedule': 120,
        'options': {'queue': 'events'},
    },
    
    # Send server-side events to Google Analytics (every 2 minutes)
    'send-ga4-events': {
        'task': 'connectors.google.tasks.send_ga4_events',
        'schedule': 120,
        'options': {'queue': 'events'},
    },
    
    # -------------------------------------------------------------------------
    # Lead Management Tasks
    # -------------------------------------------------------------------------
    
    # Deduplicate new leads (every 10 minutes)
    'deduplicate-leads': {
        'task': 'core.tasks.deduplicate_pending_leads',
        'schedule': 600,
        'options': {'queue': 'leads'},
    },
    
    # Sync leads to CRM (every 5 minutes)
    'sync-leads-to-crm': {
        'task': 'core.tasks.sync_leads_to_crm',
        'schedule': 300,
        'options': {'queue': 'crm_sync'},
    },
    
    # Update lead engagement scores (every 30 minutes)
    'update-lead-engagement-scores': {
        'task': 'core.tasks.update_engagement_scores',
        'schedule': 1800,
        'options': {'queue': 'leads'},
    },
    
    # Update lead segment memberships (hourly)
    'update-lead-segments': {
        'task': 'core.tasks.update_segment_memberships',
        'schedule': 3600,
        'options': {'queue': 'leads'},
    },
    
    # Sync segments to Meta Custom Audiences (daily at 3 AM)
    'sync-segments-to-meta': {
        'task': 'connectors.meta.tasks.sync_custom_audiences',
        'schedule': crontab(hour=3, minute=0),
        'options': {'queue': 'meta_sync'},
    },
    
    # -------------------------------------------------------------------------
    # Analytics & Reporting Tasks
    # -------------------------------------------------------------------------
    
    # Ingest ad performance metrics (daily at 6 AM)
    'ingest-ad-metrics': {
        'task': 'core.tasks.ingest_ad_performance_metrics',
        'schedule': crontab(hour=6, minute=0),
        'options': {'queue': 'analytics'},
    },
    
    # Aggregate funnel metrics (daily at 7 AM)
    'aggregate-funnel-metrics': {
        'task': 'core.tasks.aggregate_funnel_metrics',
        'schedule': crontab(hour=7, minute=0),
        'options': {'queue': 'analytics'},
    },
    
    # Update location page statistics (weekly on Sunday at midnight)
    'update-location-stats': {
        'task': 'core.tasks.update_location_page_stats',
        'schedule': crontab(day_of_week='sunday', hour=0, minute=0),
        'options': {'queue': 'analytics'},
    },
    
    # -------------------------------------------------------------------------
    # AI Copilot & Weekly Reports
    # -------------------------------------------------------------------------
    
    # Generate weekly AI performance report (Monday at 9 AM)
    'generate-weekly-ai-report': {
        'task': 'core.tasks.generate_weekly_ai_report',
        'schedule': crontab(day_of_week='monday', hour=9, minute=0),
        'options': {'queue': 'ai'},
    },
    
    # Process AI approval requests expiration (hourly)
    'expire-ai-approval-requests': {
        'task': 'core.tasks.expire_ai_approval_requests',
        'schedule': 3600,
        'options': {'queue': 'ai'},
    },
    
    # -------------------------------------------------------------------------
    # Task Management & SLA
    # -------------------------------------------------------------------------
    
    # Check task SLAs and send reminders (every 30 minutes)
    'check-task-slas': {
        'task': 'core.tasks.check_task_slas_and_reminders',
        'schedule': 1800,
        'options': {'queue': 'tasks'},
    },
    
    # Escalate overdue tasks (hourly)
    'escalate-overdue-tasks': {
        'task': 'core.tasks.escalate_overdue_tasks',
        'schedule': 3600,
        'options': {'queue': 'tasks'},
    },
    
    # -------------------------------------------------------------------------
    # SEO & Content Calendar
    # -------------------------------------------------------------------------
    
    # Publish scheduled content (every 15 minutes)
    'publish-scheduled-content': {
        'task': 'core.tasks.publish_scheduled_content',
        'schedule': 900,
        'options': {'queue': 'social'},
    },
    
    # Update sitemap (daily at 4 AM)
    'update-sitemap': {
        'task': 'core.tasks.update_sitemap',
        'schedule': crontab(hour=4, minute=0),
        'options': {'queue': 'seo'},
    },
    
    # -------------------------------------------------------------------------
    # Health Monitoring
    # -------------------------------------------------------------------------
    
    # Check OAuth connection health (every 30 minutes)
    'check-oauth-health': {
        'task': 'core.tasks.check_oauth_connection_health',
        'schedule': 1800,
        'options': {'queue': 'health'},
    },
    
    # Alert on critical drift events (every 5 minutes)
    'alert-critical-drift': {
        'task': 'core.tasks.alert_critical_drift_events',
        'schedule': 300,
        'options': {'queue': 'health'},
    },
    
    # -------------------------------------------------------------------------
    # DLQ & Retry Tasks
    # -------------------------------------------------------------------------
    
    # Replay finance DLQ (every 5 minutes)
    'replay-finance-dlq': {
        'task': 'integration_queue.tasks.replay_dlq_task',
        'schedule': 300,
        'args': ('finance.ingestion', 50),
        'options': {'queue': 'dlq'},
    },
    
    # Replay events DLQ (every 5 minutes)
    'replay-events-dlq': {
        'task': 'integration_queue.tasks.replay_dlq_task',
        'schedule': 300,
        'args': ('events.gateway', 100),
        'options': {'queue': 'dlq'},
    },
}

# ============================================================================
# CELERY QUEUES CONFIGURATION
# ============================================================================

app.conf.task_queues = {
    'default': {},
    'meta_sync': {},
    'google_sync': {},
    'oauth': {},
    'webhooks': {},
    'events': {},
    'leads': {},
    'crm_sync': {},
    'analytics': {},
    'ai': {},
    'tasks': {},
    'social': {},
    'seo': {},
    'health': {},
    'dlq': {},
}

app.conf.task_default_queue = 'default'


@app.task(bind=True)
def debug_task(self):
    print(f"Request: {self.request!r}")





