# Digital Marketing Backend - Complete Architecture Guide

## 🎯 Overview

This is a comprehensive, modular Django-based marketing and land-sales backend system that provides:

- **Lead Capture** - Capture and manage marketing leads
- **Consent Tracking** - GDPR/CCPA compliant consent management
- **CRM Synchronization** - Two-way sync with HubSpot CRM
- **Analytics Event Forwarding** - GA4 & Facebook Conversions API (CAPI)
- **KPI Dashboard APIs** - Real-time metrics and reporting
- **GraphQL API** - Flexible data querying
- **Real-time Updates** - WebSocket-based live dashboard
- **A/B Testing** - Built-in experimentation framework
- **Email Automation** - Automated email workflows
- **API Contract Validation** - Schema-based API testing
\- **Land Sales Domain** - Projects, parcels, bookings, payments (Kenya-focused)
\- **M-Pesa Integration** - STK push initiation and callback endpoint

## 🏗️ Architecture

### Integration Blueprint (High-level flow)

Website (public + portal) → Django (Apps) → Services

- Public pages (/, /plots, /plots/:parcel_slug) surface catalog & parcels from `Parcel`.
- Forms (lead, visit/appointment, KYC, reservation/escrow, contract/e-sign, ticket) post to REST/GraphQL.
- Background jobs (Celery) fan out to HubSpot, GA4, Facebook CAPI, SendGrid, Segment.
- Inbound webhooks (Ops/Finance/E-Sign) update `Customer`/`Booking`/`Parcel` and push live updates via Channels/WebSockets.
- Observability & Security: Prometheus metrics, Sentry, audit logging, rate limiting, HSTS/CSP.

Journey (with SLAs): Enquiry → Visit → KYC → Reservation/Escrow → Contract/E‑Sign → Transfer/Registration → After‑Sales.

### Technology Stack

| Component | Technology | Version |
|-----------|-----------|---------|
| **Framework** | Django | 4.2.7 |
| **API** | Django REST Framework | 3.14.0 |
| **Database** | PostgreSQL | 15+ |
| **Cache/Broker** | Redis | 7+ |
| **Task Queue** | Celery | 5.3.4 |
| **WebSockets** | Django Channels | 4.0.0 |
| **GraphQL** | Graphene-Django | 3.2.0 |
| **Container** | Docker | 20.10+ |
| **Monitoring** | Sentry + Prometheus | Latest |

### System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend Applications                      │
│  (React, Vue, Mobile Apps)                                    │
└───────────────────────┬─────────────────────────────────────┘
                         │
                         │ HTTP/WebSocket
                         │
┌───────────────────────▼─────────────────────────────────────┐
│                   Django Application Layer                    │
│  ┌─────────────┐  ┌─────────────┐  ┌──────────────┐         │
│  │ REST API    │  │ GraphQL API │  │ WebSockets   │         │
│  │ (DRF)       │  │ (Graphene)  │  │ (Channels)   │         │
│  └─────────────┘  └─────────────┘  └──────────────┘         │
│                                                               │
│  ┌───────────────────────────────────────────────────┐      │
│  │              Business Logic Layer                  │      │
│  │  • Lead Management  • Consent Tracking           │      │
│  │  • Analytics Events • KPI Calculation            │      │
│  │  • CRM Sync        • Email Automation            │      │
│  └───────────────────────────────────────────────────┘      │
└───────────────────────┬─────────────────────────────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
┌───────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
│  PostgreSQL  │ │    Redis    │ │   Celery    │
│   Database   │ │   Cache/    │ │   Workers   │
│              │ │   Broker    │ │             │
└──────────────┘ └──────────────┘ └─────────────┘
        │               │               │
        └───────────────┼───────────────┘
                        │
        ┌───────────────┼───────────────┐
        │               │               │
┌───────▼──────┐ ┌──────▼──────┐ ┌──────▼──────┐
│   HubSpot    │ │ GA4 / FB    │ │  SendGrid   │
│     CRM      │ │ Conversions │ │   Email     │
└──────────────┘ └──────────────┘ └─────────────┘
```

## 📦 Core Modules

### 1. Properties & Projects (`properties/`)

**Purpose**: Manage real-estate projects and land parcels aligned to Kenyan land sales.

#### Models

```python
# properties/models.py

class Project(models.Model):
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True)
    county = models.CharField(max_length=100)
    sub_county = models.CharField(max_length=100, blank=True)
    ward = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

class Parcel(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    parcel_number = models.CharField(max_length=100)
    title_number = models.CharField(max_length=150, blank=True)
    acreage = models.DecimalField(max_digits=10, decimal_places=2)
    price_kes = models.DecimalField(max_digits=12, decimal_places=2)
    tenure = models.CharField(max_length=20, choices=("freehold","leasehold"))
    availability_status = models.CharField(max_length=20, choices=("available","reserved","sold"))
    beaconed = models.BooleanField(default=False)
    has_title_deed = models.BooleanField(default=False)
```

#### Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/projects/` | GET | Public list of active projects |
| `/api/parcels/` | GET | Public list of parcels with filters |
| `/api/site-visits/` | POST | Schedule authenticated site visits |

---

### 2. Sales & Payments (`sales/`)

**Purpose**: Manage customers, bookings/reservations, payment plans, and payments. Includes M-Pesa scaffolding.

#### Models

```python
# sales/models.py

class Customer(models.Model):
    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    national_id = models.CharField(max_length=20, blank=True)
    kra_pin = models.CharField(max_length=20, blank=True)

class PaymentPlan(models.Model):
    name = models.CharField(max_length=100)
    deposit_percent = models.DecimalField(max_digits=5, decimal_places=2)
    months = models.PositiveIntegerField()

class Booking(models.Model):
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE)
    parcel = models.ForeignKey("properties.Parcel", on_delete=models.PROTECT)
    booking_reference = models.CharField(max_length=30, unique=True)
    price_kes = models.DecimalField(max_digits=12, decimal_places=2)
    plan = models.ForeignKey(PaymentPlan, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=("pending","active","completed","cancelled"))

class Payment(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE)
    amount_kes = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=20, choices=("mpesa","bank","cash"))
    mpesa_receipt = models.CharField(max_length=50, blank=True)
```

#### Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/payment-plans/` | GET | List available payment plans |
| `/api/bookings/request_booking/` | POST | Public booking request (customer + parcel) |
| `/api/reservations` | POST | Reservation alias (same as booking request) |
| `/api/payments/mpesa/stk-push/` | POST | Initiate M-Pesa STK Push |
| `/api/payments/mpesa/callback/` | POST | Receive M-Pesa STK callback |
| `/api/payments/webhook` | POST | Generic payment/escrow webhook |
| `/api/kyc` | POST | Submit KYC details |
| `/api/appointments` | POST | Create site visit/appointment |
| `/api/contracts` | POST | Create contract record |
| `/api/esign/webhook` | POST | E-sign provider callback |

Top-level webhooks:

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/webhooks/parcel_status_changed` | POST | Update parcel availability status |
| `/webhooks/payment_confirmed` | POST | Payment confirmation (alias to payments webhook) |

### Contracts & Security for REST

- Throttling (per minute): Leads 100, KYC 30, Webhooks (Ops/Finance) 500.
- Webhooks: HMAC SHA256 in `X-Signature` header; secrets `OPS_WEBHOOK_SECRET` and `FINANCE_WEBHOOK_SECRET`.
- OpenAPI: `/api/schema` (+ `/api/docs` if UI added) – single source of truth for contracts.

#### Configuration

```env
# M-Pesa (Daraja)
MPESA_BASE_URL=https://sandbox.safaricom.co.ke
MPESA_CONSUMER_KEY=your_key
MPESA_CONSUMER_SECRET=your_secret
MPESA_SHORTCODE=174379
MPESA_PASSKEY=your_passkey
MPESA_CALLBACK_URL=https://your-domain.com/api/payments/mpesa/callback/

# Twilio (optional SMS)
TWILIO_ACCOUNT_SID=ACxxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxxx
TWILIO_FROM_NUMBER=+1xxxxxxxx
```

---

### 3. Lead Management (`leads/`)

**Purpose**: Capture, manage, and track marketing leads throughout the funnel.

#### Models

```python
# leads/models.py

class Company(models.Model):
    """Company/Organization model"""
    name = models.CharField(max_length=255)
    domain = models.CharField(max_length=255, unique=True)
    industry = models.CharField(max_length=100)
    # ... soft delete, timestamps

class Campaign(models.Model):
    """Marketing campaign model"""
    name = models.CharField(max_length=255)
    campaign_type = models.CharField(max_length=50)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    # ... soft delete, timestamps

class Lead(models.Model):
    """Main lead model"""
    name = models.CharField(max_length=255)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    company = models.ForeignKey(Company, on_delete=models.SET_NULL, null=True)
    campaign = models.ForeignKey(Campaign, on_delete=models.SET_NULL, null=True)
    lead_source = models.CharField(max_length=50)  # website, social, referral
    consent_status = models.CharField(max_length=20)  # granted, revoked, pending
    status = models.CharField(max_length=20)  # new, contacted, qualified, converted
    # Google Ads tracking
    gclid = models.CharField(max_length=255, blank=True)
    synced_to_google_ads = models.BooleanField(default=False)
    # HubSpot sync
    hubspot_contact_id = models.CharField(max_length=100, blank=True)
    synced_to_hubspot = models.BooleanField(default=False)
    # ... soft delete, timestamps
```

#### Serializers

```python
# leads/serializers.py

class LeadSerializer(serializers.ModelSerializer):
    """Full lead details"""
    company = CompanySerializer(read_only=True)
    campaign = CampaignSerializer(read_only=True)
    
class LeadCreateSerializer(serializers.ModelSerializer):
    """For creating/updating leads"""
    email = serializers.EmailField(validators=[validate_email])
    phone = serializers.CharField(validators=[validate_phone])
```

#### Views/Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/leads/` | GET | List all leads (paginated, filtered) |
| `/api/leads/` | POST | Create new lead |
| `/api/leads/{id}/` | GET | Get lead details |
| `/api/leads/{id}/` | PUT/PATCH | Update lead |
| `/api/leads/{id}/` | DELETE | Soft delete lead |

#### Features

- ✅ Email and phone validation
- ✅ Soft delete functionality
- ✅ Lead source tracking
- ✅ Status workflow (new → contacted → qualified → converted)
- ✅ Google Ads click ID (GCLID) tracking
- ✅ HubSpot CRM synchronization
- ✅ Company and campaign associations
- ✅ Automatic welcome emails (Celery)
- ✅ Cache-optimized list views

---

### 2. Consent Management (`consent/`)

**Purpose**: Track and manage user consent for GDPR/CCPA compliance.

#### Models

```python
# consent/models.py

class Consent(models.Model):
    """User consent record"""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    consent_type = models.CharField(max_length=50)  # marketing, analytics, cookies, etc.
    status = models.CharField(max_length=20)  # granted, revoked, expired, pending
    timestamp = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    # ... metadata, user agent, etc.
```

#### Serializers

```python
# consent/serializers.py

class ConsentSerializer(serializers.ModelSerializer):
    """Consent record serializer"""
    
class ConsentCreateSerializer(serializers.ModelSerializer):
    """For creating consent records"""
```

#### Views/Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/consent/` | GET | Get user's consent records |
| `/api/consent/` | POST | Create/update consent |
| `/api/consent/{type}/` | GET | Get consent by type |
| `/api/consent/{type}/active/` | GET | Check if consent is active |
| `/api/consent/export/csv/` | GET | Export consent data (admin) |

#### Features

- ✅ Multiple consent types support
- ✅ Consent expiration (12 months default)
- ✅ Automatic expiration emails
- ✅ IP address tracking
- ✅ Export for compliance audits
- ✅ Latest consent per user lookup
- ✅ Active consent validation

---

### 3. Analytics & Event Tracking (`analytics/`)

**Purpose**: Track website events and forward to analytics platforms.

#### Models

```python
# analytics/models.py

class Event(models.Model):
    """Website event tracking"""
    session_id = models.CharField(max_length=255, db_index=True)
    event_name = models.CharField(max_length=100)  # page_view, click, conversion
    user_id = models.IntegerField(null=True, blank=True, db_index=True)
    event_properties = models.JSONField(default=dict)
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)
    # ... IP, user agent, referrer

class DailyKPI(models.Model):
    """Aggregated daily metrics"""
    date = models.DateField(unique=True)
    total_leads = models.IntegerField(default=0)
    conversions = models.IntegerField(default=0)
    conversion_rate = models.FloatField(default=0.0)
    consent_rate = models.FloatField(default=0.0)
    # ... other metrics
```

#### Views/Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/facebook/capi/` | POST | Facebook Conversions API |
| `/api/ga4/measurement/` | POST | GA4 Measurement Protocol |
| `/api/events/` | GET | List tracked events (admin) |

#### Features

- ✅ Facebook Conversions API integration
- ✅ GA4 Measurement Protocol integration
- ✅ PII hashing (SHA256) for privacy
- ✅ Session tracking
- ✅ Event properties (JSON)
- ✅ Daily KPI aggregation
- ✅ Conversion tracking

---

### 4. CRM Synchronization (`leads/services/hubspot_service.py`)

**Purpose**: Two-way synchronization with HubSpot CRM.

#### Service

```python
# leads/services/hubspot_service.py

class HubSpotService:
    """HubSpot CRM integration service"""
    
    def sync_lead_to_hubspot(self, lead: Lead) -> bool:
        """Sync lead to HubSpot"""
    
    def sync_leads_batch(self, leads: List[Lead]) -> dict:
        """Batch sync leads"""
    
    def update_lead_from_hubspot(self, hubspot_data: dict) -> Lead:
        """Update local lead from HubSpot"""
```

#### Webhook Receiver

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/webhooks/hubspot/` | POST | Receive HubSpot webhooks |

#### Features

- ✅ Automatic lead sync (hourly Celery task)
- ✅ Webhook receiver for updates from HubSpot
- ✅ Signature verification
- ✅ Batch processing
- ✅ Error handling and retries
- ✅ Sync status tracking

---

### 5. KPI Dashboard APIs (`dashboard/`, `analytics/`)

**Purpose**: Provide real-time and historical metrics for dashboards.

#### Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/dashboard/metrics/` | GET | Get KPI metrics (cached) |
| `/ws/dashboard/kpis/` | WebSocket | Real-time KPI updates |
| `/graphql/` | POST | GraphQL API for flexible queries |

#### Metrics Provided

```python
{
    "leads": {
        "per_minute": 2.5,
        "total_recent": 150,
        "total_today": 45,
        "by_source": {
            "website": 30,
            "social": 10,
            "referral": 5
        }
    },
    "conversion": {
        "rate_recent": 0.15,
        "rate_today": 0.12,
        "count_today": 5,
        "time_to_convert_avg_hours": 48.5
    },
    "consent": {
        "rate_today": 0.85
    }
}
```

#### Features

- ✅ Real-time WebSocket updates
- ✅ Historical daily KPIs
- ✅ Redis caching for performance
- ✅ GraphQL for flexible queries
- ✅ Filtering and pagination
- ✅ Date range queries

---

### 6. Celery Tasks

#### Background Tasks

```python
# leads/tasks.py
- send_welcome_email_task - Send welcome email to new leads
- sync_leads_to_hubspot_task - Hourly CRM sync
- send_google_ads_conversions_task - Hourly conversion upload

# consent/tasks.py
- expire_old_consents_and_send_renewal_task - Daily consent expiration

# dashboard/tasks.py
- broadcast_kpi_updates - Real-time KPI broadcasting (every minute)

# analytics/management/commands/
- calculate_kpis - Daily KPI calculation
- sync_to_bigquery - Data warehouse sync
```

#### Periodic Schedule

```python
# marketing_site/celery.py

app.conf.beat_schedule = {
    "sync-leads-to-hubspot-hourly": {
        "task": "leads.sync_leads_to_hubspot",
        "schedule": crontab(minute=0),  # Every hour
    },
    "send-google-ads-conversions-hourly": {
        "task": "leads.send_google_ads_conversions",
        "schedule": crontab(minute=0),
    },
    "expire-old-consents-and-send-renewal": {
        "task": "consent.expire_old_consents_and_send_renewal",
        "schedule": crontab(hour=9, minute=0),  # Daily at 9 AM
    },
    "broadcast-kpi-updates": {
        "task": "dashboard.broadcast_kpi_updates",
        "schedule": crontab(minute="*"),  # Every minute
    },
}
```

---

## 🚀 Deployment

### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+
- PostgreSQL 15+ (or use Docker)
- Redis 7+ (or use Docker)

### Quick Start

#### 1. Clone and Setup

```bash
# Clone repository
git clone <repository-url>
cd "Jirani Lands Limited"

# Create .env file
cp .env.example .env
# Edit .env with your configuration
```

#### 2. Configure Environment Variables

```bash
# .env file

# Django
SECRET_KEY=your-secret-key-here
DEBUG=False  # True for development
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DJANGO_ENV=production

# Database
USE_POSTGRES=True
DB_NAME=marketing_site_db
DB_USER=postgres
DB_PASSWORD=strong-password-here
DB_HOST=db
DB_PORT=5432

# Redis/Celery
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
REDIS_CACHE_URL=redis://redis:6379/1

# Email (SendGrid)
SENDGRID_API_KEY=your-sendgrid-api-key
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
SENDGRID_FROM_NAME=Your Company

# CRM (HubSpot)
HUBSPOT_API_KEY=your-hubspot-api-key

# Analytics
GA4_MEASUREMENT_ID=G-XXXXXXXXXX
GA4_API_SECRET=your-ga4-secret
FACEBOOK_PIXEL_ID=your-pixel-id
FACEBOOK_ACCESS_TOKEN=your-access-token

# Frontend
FRONTEND_URL=https://yourdomain.com

# Monitoring
SENTRY_DSN=your-sentry-dsn
```

#### 3. Build and Start Services

```bash
# Production
docker-compose up -d --build

# Development
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up -d --build
```

#### 4. Run Migrations

```bash
docker-compose exec web python manage.py migrate
```

#### 5. Create Superuser

```bash
docker-compose exec web python manage.py createsuperuser
```

#### 6. Collect Static Files

```bash
docker-compose exec web python manage.py collectstatic --noinput
```

### Service Architecture

```
┌─────────────────────────────────────────┐
│          Docker Compose Services         │
├─────────────────────────────────────────┤
│                                          │
│  ┌──────────────┐                       │
│  │     Web      │  Django + Gunicorn     │
│  │  (Port 8000) │                       │
│  └──────┬───────┘                       │
│         │                                │
│  ┌──────▼───────┐  ┌──────────────┐    │
│  │     DB       │  │    Redis     │    │
│  │  PostgreSQL  │  │ Cache/Broker │    │
│  │  (Port 5432) │  │  (Port 6379) │    │
│  └──────────────┘  └──────┬───────┘    │
│                           │             │
│  ┌──────────────┐  ┌──────▼───────┐    │
│  │   Celery     │  │  Celery Beat  │    │
│  │   Worker     │  │  Scheduler    │    │
│  └──────────────┘  └───────────────┘    │
│                                          │
└─────────────────────────────────────────┘
```

### Docker Compose Services

| Service | Image/Base | Purpose | Port | Health Check |
|---------|------------|---------|------|--------------|
| **web** | Django (Daphne/ASGI) | Main application + Channels | 8000 (internal) | `/healthz` |
| **nginx** | Nginx Alpine | Reverse proxy, TLS, HTTP/2 | 80, 443 | `/healthz` |
| **db** | PostgreSQL 15 | Database | 5432 | `pg_isready` |
| **redis** | Redis 7 | Cache & broker | 6379 | `redis-cli ping` |
| **celery_worker** | Django | Background tasks | - | `celery inspect ping` |
| **celery_beat** | Django | Task scheduler | - | Process check |

### Production Deployment

#### 1. Update Production Settings

Ensure `.env` has production values:
- `DEBUG=False`
- `ALLOWED_HOSTS` set correctly
- Strong `SECRET_KEY`
- Production database credentials
- All API keys configured

#### 2. Build Production Image

```bash
docker-compose -f docker-compose.yml build
```

#### 3. Deploy

```bash
docker-compose up -d
```

#### 4. Verify Services

```bash
# Check all services are running
docker-compose ps

# Check logs
docker-compose logs -f

# Test API
curl http://localhost:8000/api/dashboard/metrics/
```

### Scaling

#### Horizontal Scaling

```bash
# Scale web workers
docker-compose up -d --scale web=3

# Scale celery workers
docker-compose up -d --scale celery_worker=4
```

#### Load Balancer (Nginx)

```nginx
upstream django {
    server web1:8000;
    server web2:8000;
    server web3:8000;
}

server {
    listen 80;
    server_name yourdomain.com;
    
    location / {
        proxy_pass http://django;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## 📊 API Documentation

### Authentication

All protected endpoints require JWT authentication:

```bash
# Login
POST /api/auth/login/
{
    "email": "user@example.com",
    "password": "password123"
}

# Response
{
    "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
    "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc..."
}

# Use token
Authorization: Bearer <access_token>
```

### Core Endpoints

#### Lead Management

```bash
# List leads
GET /api/leads/?status=converted&lead_source=website

# Create lead
POST /api/leads/
{
    "name": "John Doe",
    "email": "john@example.com",
    "phone": "+1234567890",
    "lead_source": "website",
    "consent_status": "granted"
}

# Get lead
GET /api/leads/{id}/

# Update lead
PATCH /api/leads/{id}/
{
    "status": "converted"
}
```

#### Consent Management

```bash
# Get user consents
GET /api/consent/

# Create/update consent
POST /api/consent/
{
    "consent_type": "marketing",
    "decision": "accept"
}

# Check active consent
GET /api/consent/marketing/active/
```

#### Analytics

```bash
# Facebook Conversions API
POST /api/facebook/capi/
{
    "event_name": "Lead",
    "user_data": {
        "em": "hash...",
        "ph": "hash..."
    }
}

# GA4 Measurement
POST /api/ga4/measurement/
{
    "client_id": "123.456",
    "events": [...]
}
```

#### Dashboard

```bash
# Get KPI metrics
GET /api/dashboard/metrics/

# Response
{
    "date_range": {...},
    "summary": {
        "total_leads": 1500,
        "conversions": 225,
        "conversion_rate": 0.15
    },
    "daily_metrics": [...]
}
```

### GraphQL API

```graphql
# Query leads
query {
  leads(first: 10, status: "converted") {
    edges {
      node {
        id
        name
        email
        status
        company {
          name
        }
      }
    }
  }
}

# Query consents
query {
  consents(first: 5, userEmail: "user@example.com") {
    edges {
      node {
        consentType
        status
        timestamp
      }
    }
  }
}
```

---

## 🔧 Development

### Local Development

```bash
# Start services
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser

# Run tests
docker-compose exec web pytest

# Access Django shell
docker-compose exec web python manage.py shell
```

### Code Structure

```
marketing_site/
├── accounts/          # User authentication
├── leads/            # Lead management
├── consent/          # Consent tracking
├── analytics/        # Event tracking & analytics
├── dashboard/        # KPI dashboard
├── ab_testing/       # A/B testing
├── marketing_tags/   # Tag management
├── api_validation/   # API contract validation
├── monitoring/       # Prometheus metrics
└── graphql_schema/   # GraphQL schema
```

---

## 📈 Monitoring & Observability

### Sentry Integration

Error tracking is automatically configured:

```python
# Logs errors to Sentry
# Configured in settings.py
SENTRY_DSN = os.getenv("SENTRY_DSN")
```

### Prometheus Metrics

```bash
# Metrics endpoint
GET /metrics/

# Available metrics
- django_http_requests_total
- django_http_request_duration_seconds
- marketing_leads_created_total
- marketing_conversions_total
```

### Logging

Logs are written to:
- Console (stdout/stderr)
- File: `logs/django.log`
- Sentry (errors)

---

## 🔐 Security

### Implemented Security Features

- ✅ JWT authentication
- ✅ CORS protection
- ✅ CSRF protection
- ✅ Rate limiting
- ✅ SQL injection protection (ORM)
- ✅ XSS protection
- ✅ PII hashing for analytics
- ✅ Audit logging
- ✅ HTTPS enforcement (production)
- ✅ Secure cookie settings

### Best Practices

1. **Environment Variables**: Never commit `.env` file
2. **Secret Management**: Use Docker secrets or secret management service
3. **Database**: Use strong passwords, limit network access
4. **API Keys**: Rotate regularly
5. **Updates**: Keep dependencies updated
6. **Monitoring**: Monitor for suspicious activity

---

## 📚 Additional Documentation

- [Docker Setup](./DOCKER_SETUP.md)
- [Environment Variables](./ENV_VARIABLES.md)
- [Consent Management](./CONSENT_EXPIRATION_SETUP.md)
- [HubSpot Sync](./HUBSPOT_SYNC_SETUP.md)
- [GraphQL API](./GRAPHQL_API_SETUP.md)
- [Real-time Dashboard](./REALTIME_DASHBOARD_SETUP.md)
- [Testing](./TESTING_SETUP.md)
- [CI/CD](./CICD_SETUP.md)
- [Environment Hardening Checklist](./HARDENING_CHECKLIST.md)
- [Payments & Contracts Rollout Playbook](./PAYMENTS_ROLLOUT_PLAYBOOK.md)

---

## 🎯 Quick Reference

### Common Commands

```bash
# Start all services
docker-compose up -d

# Stop all services
docker-compose down

# View logs
docker-compose logs -f web

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser

# Run tests
docker-compose exec web pytest

# Shell access
docker-compose exec web bash

# Database shell
docker-compose exec db psql -U postgres -d marketing_site_db
```

### Key URLs

- **API Base**: `http://localhost/api/` (via nginx) or `http://localhost:8000/api/` (direct)
- **Admin Panel**: `http://localhost/admin/`
- **GraphQL**: `http://localhost/graphql/`
- **Metrics**: `http://localhost/metrics/` (protected)
- **Health**: `http://localhost/healthz` (liveness), `http://localhost/readyz` (readiness)

### Infrastructure Configuration

#### Environment Variables (Multi-Env)

Core: `SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, `CELERY_BROKER_URL`

Auth: JWT lifetimes configured via `JWT_ACCESS_TOKEN_LIFETIME_MINUTES`, `JWT_REFRESH_TOKEN_LIFETIME_DAYS`, `JWT_COOKIE_DOMAIN`

Third-party: `HUBSPOT_API_KEY`, `GA4_MEASUREMENT_ID/SECRET`, `FACEBOOK_ACCESS_TOKEN/PIXEL_ID`, `GOOGLE_ADS_*`, `SENDGRID_API_KEY`, `SEGMENT_WRITE_KEY`

Webhooks: `OPS_WEBHOOK_SECRET`, `FINANCE_WEBHOOK_SECRET`, `HUBSPOT_WEBHOOK_SECRET`

See `.env.example` for complete reference.

#### Observability

- **Prometheus**: Metrics at `/metrics/`; SLA metrics per event type
- **Sentry**: Auto-configured if `SENTRY_DSN` set; captures exceptions + performance traces
- **Audit Logs**: Shipped via logging handlers (syslog, CloudWatch, etc.); immutable storage recommended

---

## ✨ Summary

This digital marketing backend provides:

✅ **Complete Lead Management** - Capture, track, and convert leads  
✅ **GDPR/CCPA Compliance** - Consent tracking with expiration  
✅ **CRM Integration** - Two-way HubSpot synchronization  
✅ **Analytics** - GA4 & Facebook Conversions API  
✅ **Real-time Dashboards** - WebSocket-based live updates  
✅ **GraphQL API** - Flexible data querying  
✅ **Scalable Architecture** - Docker, Celery, PostgreSQL  
✅ **Production Ready** - Monitoring, logging, security  

The system is modular, well-documented, and ready for production deployment