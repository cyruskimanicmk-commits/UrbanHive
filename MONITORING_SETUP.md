# Monitoring and Observability Setup Guide

This guide explains how to set up Sentry for error tracking and Prometheus for metrics collection in your Django application.

## Overview

The monitoring system provides:
- **Error Tracking**: Sentry integration for error capture and alerting
- **Performance Metrics**: Prometheus metrics for request latency, error rates, and business metrics
- **Dashboards**: Ready-to-use metrics for Grafana or Prometheus dashboards

## Sentry Integration

### What is Sentry?

Sentry is an error tracking and performance monitoring platform that:
- Captures exceptions automatically
- Tracks performance issues
- Provides error context and stack traces
- Sends alerts for critical errors
- Shows error trends and statistics

### Setup

#### 1. Create Sentry Account

1. Go to https://sentry.io
2. Create an account (free tier available)
3. Create a new project
4. Select "Django" as the platform
5. Copy your **DSN** (Data Source Name)

#### 2. Configure Environment Variables

Add to `.env`:
```bash
SENTRY_DSN=https://your-key@your-organization.ingest.sentry.io/project-id
SENTRY_ENVIRONMENT=production
SENTRY_RELEASE=marketing-site@1.0.0
SENTRY_TRACES_SAMPLE_RATE=0.1
SENTRY_PROFILES_SAMPLE_RATE=0.1
```

#### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

#### 4. Verify Integration

Sentry is automatically initialized when `SENTRY_DSN` is set. Check Sentry dashboard after causing an error.

### Sentry Features

#### Automatic Error Capture

All unhandled exceptions are automatically sent to Sentry:
- Stack traces
- Request context
- User information
- Environment details

#### Performance Monitoring

Sentry tracks:
- Slow database queries
- External API calls
- View render times
- N+1 queries

#### Custom Context

Add custom context in your code:

```python
import sentry_sdk

# Set user context
sentry_sdk.set_user({
    "id": user.id,
    "email": user.email,
})

# Add custom tags
sentry_sdk.set_tag("feature", "lead_creation")

# Add breadcrumbs
sentry_sdk.add_breadcrumb(
    category="api",
    message="Creating lead",
    level="info",
)

# Capture custom events
sentry_sdk.capture_message("Important event occurred", level="warning")
```

#### Manual Error Reporting

```python
import sentry_sdk

try:
    # Your code
    pass
except Exception as e:
    sentry_sdk.capture_exception(e)
    # Handle error
```

### Sentry Dashboard

Access your Sentry dashboard at https://sentry.io to:
- View error trends
- See error details and stack traces
- Set up alerts
- View performance data
- Track releases

## Prometheus Integration

### What is Prometheus?

Prometheus is a metrics collection and monitoring system that:
- Collects metrics via HTTP endpoint
- Stores time-series data
- Supports powerful query language (PromQL)
- Integrates with Grafana for visualization

### Setup

#### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

Dependencies:
- `prometheus-client==0.19.0`
- `django-prometheus==2.3.1`

#### 2. Metrics Endpoint

Metrics are available at: **`/metrics/`**

Example:
```bash
curl http://localhost:8000/metrics/
```

#### 3. Configure Prometheus Server

Add to your `prometheus.yml`:

```yaml
scrape_configs:
  - job_name: 'django-marketing-site'
    scrape_interval: 15s
    metrics_path: '/metrics/'
    static_configs:
      - targets: ['localhost:8000']
        labels:
          environment: 'production'
```

### Available Metrics

#### HTTP Request Metrics

- **`django_http_requests_total`**: Total HTTP requests by method, status, endpoint
- **`django_http_request_duration_seconds`**: Request latency histogram
- **`django_http_errors_total`**: Total HTTP errors (4xx, 5xx)
- **`django_active_connections`**: Current active connections

#### Business Metrics

- **`marketing_leads_created_total`**: Total leads created by source
- **`marketing_conversions_total`**: Total conversions by type
- **`marketing_api_requests_total`**: API request count by endpoint

#### Custom Metrics

- **`marketing_leads_by_source_total`**: Leads by source
- **`marketing_leads_by_status_total`**: Leads by status
- **`marketing_emails_sent_total`**: Emails sent by type
- **`marketing_crm_sync_total`**: CRM sync operations
- **`marketing_webhook_requests_total`**: Webhook requests

#### SLA Metrics (per event type)

- **`domain_event_emission_duration_seconds`**: Time to emit domain events (target: <1s)
- **`domain_event_delivery_seconds{event_type}`**: Time from emit to client receipt (targets: lead_status ≤1min, payment_confirmed ≤5min, contract_signed ≤5min)
- **`api_endpoint_latency_seconds{endpoint,method}`**: Per-endpoint latency (target: p95 <500ms for critical paths)

### Metrics Examples

#### Query Request Latency (p95)

```promql
histogram_quantile(0.95, django_http_request_duration_seconds_bucket)
```

#### Query Error Rate

```promql
rate(django_http_errors_total[5m]) / rate(django_http_requests_total[5m])
```

#### Query Requests Per Second

```promql
rate(django_http_requests_total[1m])
```

#### Query Leads Created Per Minute

```promql
rate(marketing_leads_created_total[1m])
```

### Grafana Dashboard

#### Import Dashboard

Create a Grafana dashboard using these queries:

**Request Rate:**
```
sum(rate(django_http_requests_total[5m])) by (endpoint)
```

**Error Rate:**
```
sum(rate(django_http_errors_total[5m])) by (status) / sum(rate(django_http_requests_total[5m]))
```

**Request Latency (p50, p95, p99):**
```
histogram_quantile(0.50, sum(rate(django_http_request_duration_seconds_bucket[5m])) by (le_bucket, endpoint))
histogram_quantile(0.95, sum(rate(django_http_request_duration_seconds_bucket[5m])) by (le_bucket, endpoint))
histogram_quantile(0.99, sum(rate(django_http_request_duration_seconds_bucket[5m])) by (le_bucket, endpoint))
```

**Leads Created:**
```
sum(rate(marketing_leads_created_total[5m])) by (lead_source)
```

**Conversions:**
```
sum(rate(marketing_conversions_total[5m])) by (conversion_type)
```

#### Sample Dashboard JSON

See `grafana_dashboard.json` for a complete dashboard configuration.

### Using Metrics in Code

#### Record Custom Metrics

```python
from monitoring.middleware import record_lead_created, record_conversion

# Record lead creation
record_lead_created(lead_source="website")

# Record conversion
record_conversion(conversion_type="lead_conversion")
```

#### Custom Metrics

```python
from monitoring.custom_metrics import (
    emails_sent_total,
    emails_failed_total,
    crm_sync_duration_seconds,
)

# Record email sent
emails_sent_total.labels(
    email_type="welcome",
    status="success"
).inc()

# Record email failure
emails_failed_total.labels(
    email_type="welcome",
    error_type="smtp_error"
).inc()

# Record CRM sync duration
with crm_sync_duration_seconds.labels(crm_provider="hubspot").time():
    # Sync operation
    sync_to_hubspot()
```

## Request Latency Dashboard

### Metrics Tracked

- **Request Duration**: Histogram of request processing time
- **Percentiles**: p50, p95, p99 latency
- **By Endpoint**: Latency broken down by endpoint
- **By Method**: Latency by HTTP method

### Prometheus Queries

**Average Latency:**
```promql
avg(django_http_request_duration_seconds)
```

**95th Percentile Latency:**
```promql
histogram_quantile(0.95, sum(rate(django_http_request_duration_seconds_bucket[5m])) by (le_bucket, endpoint))
```

**Slowest Endpoints:**
```promql
topk(10, histogram_quantile(0.95, sum(rate(django_http_request_duration_seconds_bucket[5m])) by (le_bucket, endpoint)))
```

## Error Rate Dashboard

### Metrics Tracked

- **Total Errors**: Count of 4xx and 5xx responses
- **Error Rate**: Percentage of requests that result in errors
- **By Status Code**: Error breakdown by status code
- **By Endpoint**: Which endpoints have the most errors

### Prometheus Queries

**Total Error Rate:**
```promql
sum(rate(django_http_errors_total[5m])) / sum(rate(django_http_requests_total[5m])) * 100
```

**Error Rate by Status:**
```promql
sum(rate(django_http_errors_total[5m])) by (status)
```

**Error Rate by Endpoint:**
```promql
sum(rate(django_http_errors_total[5m])) by (endpoint)
```

**Most Error-Prone Endpoints:**
```promql
topk(10, sum(rate(django_http_errors_total[5m])) by (endpoint))
```

## Production Setup

### Sentry Configuration

For production:
1. Use separate Sentry projects for staging/production
2. Set appropriate sample rates (0.1 for high traffic)
3. Configure alert rules
4. Set up release tracking

### Prometheus Configuration

1. **Secure Metrics Endpoint**: Protect `/metrics/` endpoint
2. **Scraping**: Configure Prometheus to scrape regularly
3. **Retention**: Configure appropriate retention period
4. **Alerting**: Set up Prometheus AlertManager

### Protect Metrics Endpoint

Add authentication to `/metrics/`:

```python
# In monitoring/views.py
from django.contrib.auth.decorators import user_passes_test

def is_staff(user):
    return user.is_authenticated and user.is_staff

@user_passes_test(is_staff)
@require_http_methods(["GET"])
def metrics_view(request):
    # ... existing code
```

Or use IP whitelist:
```python
from django.core.exceptions import PermissionDenied

@require_http_methods(["GET"])
def metrics_view(request):
    allowed_ips = ['127.0.0.1', '10.0.0.1']  # Your Prometheus server IPs
    client_ip = request.META.get('REMOTE_ADDR')
    
    if client_ip not in allowed_ips:
        raise PermissionDenied
    
    # ... existing code
```

## Monitoring Stack

### Recommended Setup

1. **Prometheus**: Metrics collection and storage
2. **Grafana**: Visualization and dashboards
3. **AlertManager**: Alert routing and notification
4. **Sentry**: Error tracking and performance monitoring

### Docker Compose Example

```yaml
version: '3.8'

services:
  prometheus:
    image: prom/prometheus:latest
    volumes:
      - ./prometheus.yml:/etc/prometheus/prometheus.yml
      - prometheus_data:/prometheus
    ports:
      - "9090:9090"

  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    environment:
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - grafana_data:/var/lib/grafana
```

## Troubleshooting

### Sentry Not Capturing Errors

1. Check `SENTRY_DSN` is set correctly
2. Verify Sentry SDK is initialized (check logs)
3. Check network connectivity to Sentry
4. Verify sample rates are not 0

### Prometheus Metrics Not Appearing

1. Check `/metrics/` endpoint is accessible
2. Verify middleware is in `MIDDLEWARE`
3. Check Prometheus server can reach Django
4. Verify scrape configuration in Prometheus

### High Memory Usage

- Reduce sample rates for Sentry
- Limit metrics cardinality (avoid too many label combinations)
- Use metric aggregation
- Clean up old metrics

## Best Practices

### 1. Metric Naming

- Use descriptive names
- Follow Prometheus conventions (snake_case)
- Include units in names (seconds, total, etc.)

### 2. Label Cardinality

- Keep label combinations reasonable (< 1000)
- Don't use high-cardinality labels (user IDs, timestamps)
- Group similar metrics

### 3. Sample Rates

- Start with 1.0 (100%) for debugging
- Reduce to 0.1-0.2 for production
- Monitor Sentry quota usage

### 4. Alert Thresholds

Set reasonable alert thresholds:
- Error rate > 5%
- P95 latency > 2 seconds
- Request rate spikes > 3x baseline

### 5. Retention

- Prometheus: 30-90 days
- Sentry: Based on plan (30 days free tier)

## Audit Log Shipping

### Configuration

Audit logs are automatically captured via `audit.middleware.AuditLoggingMiddleware`. To ship to a centralized store:

1. **Configure Log Handler** (e.g., remote syslog, AWS CloudWatch, Elasticsearch):

```python
# In settings/production.py
LOGGING = {
    "handlers": {
        "audit": {
            "class": "logging.handlers.SysLogHandler",
            "address": ("your-log-server", 514),
            "formatter": "json",  # Use JSON formatter for structured logs
        },
    },
    "loggers": {
        "audit": {
            "handlers": ["audit"],
            "level": "INFO",
            "propagate": False,
        },
    },
}
```

2. **Make Logs Immutable**:

- Store in WORM (Write Once, Read Many) storage
- Use append-only databases
- Enable audit log retention policies (e.g., 7 years for financial data)

### Audit Log Contents

- Request timestamp, method, path
- User ID (if authenticated)
- IP address
- Request/response bodies (filtered for PII)
- KYC access events
- Template changes
- Refund transactions

## Additional Resources

- [Sentry Django Documentation](https://docs.sentry.io/platforms/python/guides/django/)
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [PromQL Tutorial](https://prometheus.io/docs/prometheus/latest/querying/basics/)

