"""
Custom Prometheus metrics for business-specific tracking.
"""
from prometheus_client import Counter, Histogram, Gauge

# Lead metrics
leads_by_source = Counter(
    "marketing_leads_by_source_total",
    "Total leads created by source",
    ["lead_source"],
)

leads_by_status = Counter(
    "marketing_leads_by_status_total",
    "Total leads by status",
    ["status"],
)

# Conversion metrics
conversion_time_seconds = Histogram(
    "marketing_conversion_time_seconds",
    "Time taken for lead to convert (seconds)",
    buckets=(60, 300, 600, 1800, 3600, 7200, 14400, 28800, 86400, float("inf")),
)

# Email metrics
emails_sent_total = Counter(
    "marketing_emails_sent_total",
    "Total emails sent",
    ["email_type", "status"],
)

emails_failed_total = Counter(
    "marketing_emails_failed_total",
    "Total emails that failed to send",
    ["email_type", "error_type"],
)

# CRM sync metrics
crm_sync_duration_seconds = Histogram(
    "marketing_crm_sync_duration_seconds",
    "Duration of CRM sync operations (seconds)",
    ["crm_provider"],
)

crm_sync_total = Counter(
    "marketing_crm_sync_total",
    "Total CRM sync operations",
    ["crm_provider", "status"],
)

# Webhook metrics
webhook_requests_total = Counter(
    "marketing_webhook_requests_total",
    "Total webhook requests received",
    ["webhook_provider", "status"],
)

webhook_processing_duration_seconds = Histogram(
    "marketing_webhook_processing_duration_seconds",
    "Webhook processing duration (seconds)",
    ["webhook_provider"],
)

# Celery task metrics
celery_tasks_total = Counter(
    "marketing_celery_tasks_total",
    "Total Celery tasks executed",
    ["task_name", "status"],
)

celery_task_duration_seconds = Histogram(
    "marketing_celery_task_duration_seconds",
    "Celery task execution duration (seconds)",
    ["task_name"],
)

# Database metrics
database_query_duration_seconds = Histogram(
    "marketing_database_query_duration_seconds",
    "Database query duration (seconds)",
    ["model"],
)

# Cache metrics
cache_hits_total = Counter(
    "marketing_cache_hits_total",
    "Total cache hits",
    ["cache_type"],
)

cache_misses_total = Counter(
    "marketing_cache_misses_total",
    "Total cache misses",
    ["cache_type"],
)

# Active users gauge
active_users = Gauge(
    "marketing_active_users",
    "Number of active users",
)

# Queue depth gauge
celery_queue_depth = Gauge(
    "marketing_celery_queue_depth",
    "Number of tasks in Celery queue",
    ["queue_name"],
)

