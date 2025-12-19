# Infrastructure & Deployment Guide

## Overview

This guide covers production infrastructure setup, environment configuration, Docker deployment, and observability.

## 7.1 Environment Variables & Secrets (Multi-Env)

### Core Variables

```bash
# Django
SECRET_KEY=your-secret-key-min-50-chars
DEBUG=False
DJANGO_ENV=production
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Database
USE_POSTGRES=True
DATABASE_URL=postgresql://user:pass@host:5432/dbname
DB_NAME=marketing_site_db
DB_USER=postgres
DB_PASSWORD=strong-password-here
DB_HOST=db
DB_PORT=5432

# Redis
REDIS_URL=redis://redis:6379/1
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
CHANNEL_LAYERS_REDIS_HOST=redis://redis:6379/1
```

### Authentication

```bash
# JWT
JWT_ACCESS_TOKEN_LIFETIME_MINUTES=60
JWT_REFRESH_TOKEN_LIFETIME_DAYS=7
JWT_COOKIE_DOMAIN=yourdomain.com
```

### Third-Party Integrations

```bash
# HubSpot CRM
HUBSPOT_API_KEY=your-key

# Google Analytics 4
GA4_MEASUREMENT_ID=G-XXXXXXXXXX
GA4_API_SECRET=your-secret

# Facebook Conversions API
FACEBOOK_PIXEL_ID=your-pixel-id
FACEBOOK_ACCESS_TOKEN=your-token

# Google Ads
GOOGLE_ADS_CUSTOMER_ID=1234567890
GOOGLE_ADS_CONVERSION_ACTION_ID=123456789
GOOGLE_ADS_DEVELOPER_TOKEN=your-token

# SendGrid Email
SENDGRID_API_KEY=SG.your-key
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
SENDGRID_FROM_NAME=Your Company

# Segment Analytics
SEGMENT_WRITE_KEY=your-key
```

### Webhook Secrets

```bash
# HMAC secrets for webhook verification
OPS_WEBHOOK_SECRET=change-me-ops-secret
FINANCE_WEBHOOK_SECRET=change-me-finance-secret
HUBSPOT_WEBHOOK_SECRET=change-me-hubspot-secret
```

### M-Pesa (Daraja)

```bash
MPESA_BASE_URL=https://sandbox.safaricom.co.ke
MPESA_CONSUMER_KEY=your-key
MPESA_CONSUMER_SECRET=your-secret
MPESA_SHORTCODE=174379
MPESA_PASSKEY=your-passkey
MPESA_CALLBACK_URL=https://yourdomain.com/api/payments/mpesa/callback/
```

### Monitoring

```bash
# Sentry
SENTRY_DSN=your-sentry-dsn
SENTRY_ENVIRONMENT=production
SENTRY_RELEASE=marketing-site@1.0.0

# Prometheus
PROMETHEUS_EXPORT_MIGRATIONS=True
```

**See `.env.example` for complete template.**

## 7.2 Docker Compose Services

### Services Overview

| Service | Image | Purpose | Port | Health Check |
|---------|-------|---------|------|--------------|
| **web** | Django (Daphne/ASGI) | HTTP + WebSocket server | 8000 (internal) | `GET /healthz` |
| **nginx** | Nginx Alpine | Reverse proxy, TLS, HTTP/2 | 80, 443 | `GET /healthz` |
| **db** | PostgreSQL 15 | Database | 5432 | `pg_isready` |
| **redis** | Redis 7 | Cache & message broker | 6379 | `redis-cli ping` |
| **celery_worker** | Django | Background tasks | - | `celery inspect ping` |
| **celery_beat** | Django | Task scheduler | - | Process check |

### Service Details

#### Web Service (Daphne/ASGI)

- **Command**: `daphne -b 0.0.0.0 -p 8000 marketing_site.asgi:application`
- **Why ASGI**: Required for Django Channels (WebSocket support)
- **Health Check**: `/healthz` endpoint (liveness probe)
- **Readiness**: `/readyz` endpoint (checks DB + Redis)

#### Nginx Reverse Proxy

- **Config**: `nginx.conf` (mounted as read-only)
- **Features**:
  - HTTP/2 support (when TLS enabled)
  - WebSocket proxying (`/ws/`)
  - Static file serving (`/static/`, `/media/`)
  - Rate limiting on `/api/`
  - Gzip compression
  - Security headers

#### Health Checks

All services include health checks:

```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/healthz"]
  interval: 30s
  timeout: 10s
  retries: 3
  start_period: 40s
```

**Endpoints**:
- `/healthz` - Liveness (basic process check)
- `/readyz` - Readiness (DB + Redis connectivity)

### Starting Services

```bash
# Build and start all services
docker-compose up -d --build

# Check status
docker-compose ps

# View logs
docker-compose logs -f web
docker-compose logs -f celery_worker

# Scale workers
docker-compose up -d --scale celery_worker=4
```

## 7.3 Observability

### Prometheus Metrics

**Endpoint**: `/metrics/` (protected by nginx IP whitelist in production)

**Metrics**:
- HTTP requests (`django_http_requests_total`)
- Request duration (`django_http_request_duration_seconds`)
- Errors (`django_http_errors_total`)
- Business metrics (`marketing_leads_created_total`, etc.)
- **SLA metrics**: `domain_event_emission_duration_seconds`, `domain_event_delivery_seconds{event_type}`

**Scraping** (Prometheus config):

```yaml
scrape_configs:
  - job_name: 'django-marketing-site'
    scrape_interval: 15s
    metrics_path: '/metrics/'
    static_configs:
      - targets: ['web:8000']
```

### Sentry Integration

**Auto-configured** when `SENTRY_DSN` is set.

**Captures**:
- Uncaught exceptions
- Performance traces (slow queries, API calls)
- Frontend errors (if Sentry SDK added to frontend)

**Configuration**:
- Environment: `SENTRY_ENVIRONMENT`
- Release: `SENTRY_RELEASE`
- Sample rates: `SENTRY_TRACES_SAMPLE_RATE`, `SENTRY_PROFILES_SAMPLE_RATE`

### Audit Log Shipping

Audit logs are captured via `audit.middleware.AuditLoggingMiddleware` and can be shipped to:

- **Syslog** (remote log server)
- **AWS CloudWatch Logs**
- **Elasticsearch**
- **Custom handler**

**Configuration** (example - syslog):

```python
LOGGING = {
    "handlers": {
        "audit": {
            "class": "logging.handlers.SysLogHandler",
            "address": ("log-server.example.com", 514),
            "formatter": "json",
        },
    },
    "loggers": {
        "audit": {
            "handlers": ["audit"],
            "level": "INFO",
        },
    },
}
```

**Immutability**: Store in WORM storage or append-only databases for compliance.

## Production Deployment Checklist

- [ ] Set all required environment variables in `.env`
- [ ] Configure SSL certificates for nginx
- [ ] Update `CONTENT_SECURITY_POLICY` with your CDN domains
- [ ] Set `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`
- [ ] Configure Sentry DSN and sample rates
- [ ] Set up Prometheus scraping
- [ ] Configure audit log shipping destination
- [ ] Run `python manage.py bootstrap_roles`
- [ ] Run migrations: `docker-compose exec web python manage.py migrate`
- [ ] Collect static files: `docker-compose exec web python manage.py collectstatic`
- [ ] Create superuser: `docker-compose exec web python manage.py createsuperuser`
- [ ] Verify health checks: `curl http://localhost/healthz`

## Scaling

### Horizontal Scaling

```bash
# Scale web workers (behind nginx load balancer)
docker-compose up -d --scale web=3

# Scale celery workers
docker-compose up -d --scale celery_worker=4
```

### Load Balancer Configuration

For production, use nginx upstream with multiple web instances:

```nginx
upstream django {
    server web1:8000;
    server web2:8000;
    server web3:8000;
}
```

## Security

- **Secrets**: Use Docker secrets or secret management service (AWS Secrets Manager, HashiCorp Vault)
- **TLS**: Configure SSL certificates in nginx
- **Headers**: Security headers middleware configured
- **Rate Limiting**: Per-endpoint throttling configured
- **Metrics**: Protected by IP whitelist in nginx

## Troubleshooting

### Services Not Starting

```bash
# Check logs
docker-compose logs web
docker-compose logs db

# Verify environment variables
docker-compose exec web env | grep DJANGO

# Check health
curl http://localhost/readyz
```

### Performance Issues

- Check Prometheus metrics for slow endpoints
- Review Celery worker logs for task backlog
- Monitor Redis memory usage
- Check database connection pool settings

### Database Migrations

```bash
# Create migrations
docker-compose exec web python manage.py makemigrations

# Apply migrations
docker-compose exec web python manage.py migrate

# Check migration status
docker-compose exec web python manage.py showmigrations
```

