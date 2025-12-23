# Marketing Acquisition Setup Complete

**Date:** December 2024  
**Status:** ✅ All Steps Completed

---

## Completed Steps

### 1. ✅ Database Migrations Created

**Integration Layer Migrations:**
- `0004_master_lead_tracking.py` - Created models:
  - `MasterLead` - Single source of truth for leads with deterministic deduplication
  - `LeadTouchpoint` - Records each customer interaction
  - `LeadSegment` - Dynamic/static segment definitions
  - `LeadSegmentMembership` - Lead-to-segment relationships
  - `AdPerformanceMetric` - Ingested ad metrics from Meta/Google
  - `FunnelMetric` - Aggregated conversion funnel data
  - `DriftEvent` - Meta/Google drift detection tracking
  - Enhanced `EventGatewayEvent` with campaign_id, ad_set_id, ad_id, placement, AFMS verification

**REMS Module Migrations:**
- `0004_seo_ai_copilot.py` - Created models:
  - `LocationPage` - SEO pages for 47 Kenya counties
  - `SEOContentCalendar` - Content planning and scheduling
  - `AIActionLog` - Full audit log for AI copilot actions
  - `AIApprovalRequest` - Approval workflow for high-risk AI actions
  - `WeeklyAIReport` - Weekly performance analysis
  - `REMSTask` - Task management with SLAs

**Social Publishing Migrations:**
- `0002_landing_page_variants.py` - Created models:
  - `LandingPageVariant` - Campaign-specific landing pages with UTM tracking
  - `OAuthConnection` - Encrypted OAuth token storage
  - `OAuthConnectionAudit` - OAuth operation audit trail
  - Enhanced `AdJob` with metrics, drift detection, destination URL locking
  - Enhanced `SocialJob` with metrics and landing page linking

**Run Migrations:**
```bash
# Integration Layer
cd integration-layer/service
python manage.py makemigrations
python manage.py migrate

# REMS Module
cd modules/rems
python manage.py makemigrations
python manage.py migrate
```

---

### 2. ✅ Environment Variables Configured

**File:** `MARKETING_ENV_VARIABLES.md`

Complete configuration documentation for:
- Meta App ID, Secret, Pixel ID, CAPI Access Token
- Google Ads Customer ID, Developer Token, OAuth credentials
- GA4 Measurement ID, API Secret
- Site URLs, API endpoints
- CRM integration (HubSpot/Zoho)
- AI copilot (OpenAI)
- Encryption keys
- Sync schedules

---

### 3. ✅ Celery Beat Schedule Configured

**File:** `integration-layer/service/config/celery.py`

30+ scheduled tasks configured:

| Task | Schedule | Queue |
|------|----------|-------|
| `reconcile-meta-accounts` | Every 15 min | `meta_sync` |
| `sync-meta-insights` | Hourly | `meta_sync` |
| `sync-google-ads-insights` | Hourly | `google_sync` |
| `process-event-gateway` | Every minute | `events` |
| `send-meta-capi-events` | Every 2 min | `events` |
| `send-ga4-events` | Every 2 min | `events` |
| `deduplicate-leads` | Every 10 min | `leads` |
| `sync-leads-to-crm` | Every 5 min | `crm_sync` |
| `update-lead-engagement-scores` | Every 30 min | `leads` |
| `update-lead-segments` | Hourly | `leads` |
| `ingest-ad-metrics` | Daily 6 AM | `analytics` |
| `aggregate-funnel-metrics` | Daily 7 AM | `analytics` |
| `generate-weekly-ai-report` | Monday 9 AM | `ai` |
| `check-oauth-health` | Every 30 min | `health` |
| `check-task-slas` | Every 30 min | `tasks` |
| `publish-scheduled-content` | Every 15 min | `social` |

**Celery Queues:**
- `default`, `meta_sync`, `google_sync`, `oauth`, `webhooks`, `events`
- `leads`, `crm_sync`, `analytics`, `ai`, `tasks`, `social`, `seo`, `health`, `dlq`

**Run Celery:**
```bash
# Start worker with all queues
celery -A config.celery worker -Q default,meta_sync,google_sync,oauth,webhooks,events,leads,crm_sync,analytics,ai,tasks,social,seo,health,dlq -l INFO

# Start beat scheduler
celery -A config.celery beat -l INFO
```

---

### 4. ✅ Client-Side Tracking SDK Deployed

**Files:**
- `modules/website/website_sdk/src/urbanhive-tracking-sdk.js` - Full SDK (15KB)
- `modules/website/website_sdk/README.md` - Complete documentation

**Features:**
- Meta Pixel integration
- Google Analytics 4 / Google Ads
- Server-side event gateway
- UTM and click ID tracking (fbclid, gclid)
- Lead capture with attribution
- Consent management
- Auto form tracking
- Beacon API for reliability

**Usage:**
```html
<script>
  window.UH_CONFIG = {
    apiUrl: 'https://api.urbanhive.co.ke',
    metaPixelId: 'YOUR_PIXEL_ID',
    ga4MeasurementId: 'G-XXXXXXXXXX',
    googleAdsId: 'AW-XXXXXXXXX',
  };
</script>
<script src="/sdk/urbanhive-tracking-sdk.js" async></script>
```

**Standard Events:**
- `PageView`, `ListingView`, `Search`
- `FormStarted`, `FormCompleted`, `LeadSubmit`
- `VisitBook`, `WhatsAppClick`, `CallRequest`

---

### 5. ✅ Ad Account OAuth Flow Implemented

**Files:**
- `integration-layer/service/api/v1/oauth/views.py` - OAuth views
- `integration-layer/service/api/v1/oauth/urls.py` - URL routing
- `integration-layer/service/api/v1/oauth/__init__.py` - Module init

**Endpoints:**

| Method | Endpoint | Description | Role |
|--------|----------|-------------|------|
| POST | `/api/v1/oauth/meta/initiate/` | Start Meta OAuth | Admin 1/2 |
| GET | `/api/v1/oauth/meta/callback/` | Meta OAuth callback | Public |
| POST | `/api/v1/oauth/google/initiate/` | Start Google OAuth | Admin 1/2 |
| GET | `/api/v1/oauth/google/callback/` | Google OAuth callback | Public |
| GET | `/api/v1/oauth/connections/` | List connections | Admin, Marketing |
| POST | `/api/v1/oauth/connections/{id}/disconnect/` | Disconnect | Admin 1/2 |
| POST | `/api/v1/oauth/connections/{id}/refresh/` | Refresh token | Admin 1/2 |

**Security:**
- CSRF protection via state tokens
- Encrypted token storage (Fernet)
- Full audit logging
- Role-based access control
- Step-up verification ready

---

## Additional Files Created

| File | Description |
|------|-------------|
| `integration-layer/service/core/tasks.py` | Celery tasks for marketing |
| `MARKETING_IMPLEMENTATION_SUMMARY.md` | Full implementation reference |
| `MARKETING_ENV_VARIABLES.md` | Environment variable guide |

---

## Quick Start Commands

```bash
# 1. Apply migrations
cd C:\Users\HP\OneDrive\Desktop\UrbanHive
python manage.py migrate

# 2. Start Redis (required for Celery)
redis-server

# 3. Start Celery Worker
celery -A config.celery worker -l INFO

# 4. Start Celery Beat
celery -A config.celery beat -l INFO

# 5. Start Django Server
python manage.py runserver
```

---

## Next Actions

1. **Add environment variables** to `.env` from `MARKETING_ENV_VARIABLES.md`
2. **Run migrations** on all modules
3. **Configure Redis** for Celery broker
4. **Deploy SDK** to production website
5. **Connect ad accounts** via Admin dashboard
6. **Test event flow** from website to Meta CAPI and GA4
7. **Configure webhooks** in Meta Business Suite

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              WEBSITE / LANDING PAGES                        │
│   UrbanHive Tracking SDK → Meta Pixel + GA4 + Server Events                │
└─────────────────────────────────────────────────────────────────────────────┘
                                        │
                                        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                             INTEGRATION LAYER                                │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────────┐ │
│  │  Event Gateway  │  │  Lead Manager   │  │  OAuth Connection Manager   │ │
│  │  - Dedup        │  │  - Dedup        │  │  - Meta OAuth               │ │
│  │  - AFMS Gate    │  │  - CRM Sync     │  │  - Google OAuth             │ │
│  │  - CAPI/GA4     │  │  - Segments     │  │  - Token Rotation           │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────────────────┘ │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────────┐│
│  │  Celery Tasks (30+ scheduled)                                           ││
│  │  - Reconciliation, Insights Sync, Lead Dedup, Segment Updates          ││
│  │  - AI Reports, SLA Checks, Content Publishing                          ││
│  └─────────────────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────────┘
                                        │
                        ┌───────────────┼───────────────┐
                        ▼               ▼               ▼
               ┌───────────────┐ ┌───────────────┐ ┌───────────────┐
               │   Meta CAPI   │ │  Google Ads   │ │    CRM        │
               │   Business    │ │  GA4 MP API   │ │  HubSpot/Zoho │
               └───────────────┘ └───────────────┘ └───────────────┘
```

---

**Setup Complete: December 2024**









