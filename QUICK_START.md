# UrbanHive Connected Ecosystem - Quick Start Guide

## Overview

This guide provides a quick overview of the UrbanHive connected business ecosystem implementation.

## What Has Been Built

### 1. Integration Layer Service
A Django REST Framework service that serves as the central hub for all integrations:
- **Master Data Model**: Unified lead/contact model with deduplication
- **RBAC System**: Role-based access control with permissions
- **REST APIs**: Endpoints for leads, events, sync, social publishing, analytics
- **Connectors**: Zoho CRM/Projects, Meta, Google Ads, LinkedIn
- **Webhook Receivers**: Secure webhook processing with signature verification
- **Async Processing**: Celery tasks with retries and dead letter queue
- **Audit Logging**: Immutable audit trail for all privileged actions

### 2. Website SDK
JavaScript SDK for lead capture and event tracking:
- Lead form submission
- Meta Pixel integration
- Google Ads integration
- Server-side event forwarding
- UTM and click ID tracking

### 3. Desktop Sync Agent Design
Offline-first sync architecture for desktop application:
- Local SQLite database
- Change log tracking
- Conflict resolution
- Real-time WebSocket updates

## Architecture Highlights

### Component Diagram
See `INTEGRATION_ARCHITECTURE.md` for complete architecture diagram.

### Data Flows
1. **Lead Capture**: Website → SDK → Integration API → Zoho CRM + Analytics
2. **Desktop Sync**: Desktop App → Sync Agent → Integration Layer → Zoho
3. **Social Publishing**: Desktop App → RBAC Check → Approval → Publish to Meta/LinkedIn

### Master Data Model
- Single source of truth for leads
- Deterministic deduplication (email + phone hash)
- External identity mapping (Zoho, Meta, Google, LinkedIn)
- Consent management with expiration

## Key Features

### Security
- ✅ JWT authentication
- ✅ RBAC with role-based permissions
- ✅ OAuth token encryption at rest (AES-256)
- ✅ PII hashing for analytics (SHA-256)
- ✅ Webhook signature verification (HMAC SHA256)
- ✅ Idempotency keys for replay protection

### Reliability
- ✅ Outbox pattern for reliable event dispatch
- ✅ Celery tasks with exponential backoff retries
- ✅ Dead letter queue for failed tasks
- ✅ Conflict resolution for sync operations
- ✅ Health checks (liveness and readiness)

### Compliance
- ✅ Consent management with expiration
- ✅ GDPR/CCPA compliance features
- ✅ Audit logs for all privileged actions
- ✅ Data retention policies

## Getting Started

### Prerequisites
- Python 3.9+
- PostgreSQL 12+
- Redis 6+
- Node.js 16+ (for website SDK)

### Integration Layer Setup

1. **Install Dependencies**
```bash
cd integration_layer
pip install -r requirements.txt
```

2. **Configure Environment**
```bash
cp env.example .env
# Edit .env with your configuration
```

3. **Run Migrations**
```bash
python manage.py migrate
```

4. **Create Superuser**
```bash
python manage.py createsuperuser
```

5. **Start Services**
```bash
# Start Django server
python manage.py runserver

# Start Celery worker (in separate terminal)
celery -A config worker -l info

# Start Celery beat (in separate terminal)
celery -A config beat -l info
```

### Website SDK Usage

1. **Include SDK in HTML**
```html
<script src="https://cdn.urbanhive.com/sdk/v1/urbanhive-sdk.js"></script>
```

2. **Initialize SDK**
```javascript
const urbanhive = new UrbanHiveSDK({
  apiUrl: 'https://api.urbanhive.com',
  pixelId: 'YOUR_META_PIXEL_ID',
  googleAdsId: 'YOUR_GOOGLE_ADS_ID',
});
```

3. **Submit Lead**
```javascript
urbanhive.submitLead({
  email: 'user@example.com',
  phone: '+254712345678',
  first_name: 'John',
  last_name: 'Doe',
  consent: { marketing: true, analytics: true },
});
```

### Desktop App Integration

See `desktop_app/SYNC_AGENT_DESIGN.md` for complete sync agent implementation details.

## API Endpoints

### Lead Management
- `POST /api/v1/leads/create/` - Create lead (public)
- `GET /api/v1/leads/` - List leads (authenticated)
- `GET /api/v1/leads/{id}/` - Get lead details (authenticated)

### Event Tracking
- `POST /api/v1/events/track/` - Track event (public)

### Desktop Sync
- `POST /api/v1/sync/push/` - Push changes from desktop (authenticated)
- `GET /api/v1/sync/pull/` - Pull changes for desktop (authenticated)

### Social Publishing
- `POST /api/v1/social/drafts/` - Create draft (authenticated, RBAC)
- `POST /api/v1/social/drafts/{id}/approve/` - Approve draft (authenticated, RBAC)
- `POST /api/v1/social/drafts/{id}/publish/` - Publish post (authenticated, RBAC)

### Analytics
- `GET /api/v1/analytics/dashboard/` - Get dashboard data (authenticated, RBAC)

### Webhooks
- `POST /api/v1/webhooks/zoho/` - Zoho webhook receiver (public, signature verified)

### Health Checks
- `GET /healthz/` - Liveness probe
- `GET /healthz/ready/` - Readiness probe

## Configuration

### Required Environment Variables
- `SECRET_KEY`: Django secret key
- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`: Database configuration
- `CELERY_BROKER_URL`: Redis URL for Celery
- `ENCRYPTION_KEY`: Key for OAuth token encryption
- `WEBHOOK_SECRET_ZOHO`: Zoho webhook signature secret
- OAuth credentials for Meta, Google Ads, LinkedIn, Zoho

See `integration_layer/env.example` for complete list.

## Testing

### Run Tests
```bash
cd integration_layer
pytest
```

### Test Plan
See `integration_layer/TEST_PLAN.md` for comprehensive test plan.

## Monitoring

### Health Checks
```bash
curl https://api.urbanhive.com/healthz/
curl https://api.urbanhive.com/healthz/ready/
```

### Metrics
- Prometheus metrics endpoint: `/metrics/`
- Key metrics: API latency, queue depth, error rates

### Runbook
See `integration_layer/RUNBOOK.md` for operational procedures and troubleshooting.

## Documentation

- **Architecture**: `INTEGRATION_ARCHITECTURE.md`
- **Implementation Summary**: `IMPLEMENTATION_SUMMARY.md`
- **Folder Structure**: `FOLDER_STRUCTURE.md`
- **Test Plan**: `integration_layer/TEST_PLAN.md`
- **Runbook**: `integration_layer/RUNBOOK.md`
- **Desktop Sync Design**: `desktop_app/SYNC_AGENT_DESIGN.md`

## Next Steps

1. **Complete Implementation**:
   - Add SocialPost model for social publishing
   - Implement OAuth token refresh logic
   - Complete WebSocket support
   - Add comprehensive error handling

2. **Testing**:
   - Write unit tests
   - Write integration tests
   - Set up CI/CD
   - Performance testing

3. **Production Deployment**:
   - Set up monitoring and alerting
   - Configure backups
   - Load testing
   - Security audit

## Support

For questions or issues, refer to:
- Architecture documentation
- API documentation (when generated)
- Runbook for operational issues
- Test plan for testing guidance















