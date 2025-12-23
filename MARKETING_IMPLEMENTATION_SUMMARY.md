# Marketing Acquisition Implementation Summary

**Date:** December 2024  
**Status:** Core Components Complete

---

## Overview

This implementation establishes the complete marketing acquisition architecture for UrbanHive, treating the website and landing pages as the fastest acquisition surfaces while making REMS the only place staff can create, approve, publish, and optimize listings and ads.

---

## Implemented Components

### 1. Architecture Document

**File:** `MARKETING_ACQUISITION_ARCHITECTURE.md`

Comprehensive 700+ line specification covering:
- REMS as single source of truth
- RBAC governance matrix (Admin 1, Admin 2, Marketing, Sales)
- Listing structure (Plot → ListingId → Canonical URL)
- Landing page variants with UTM tracking
- Publication pipeline steps
- Measurement model with CampaignId, AdSetId, AdId tracking
- Unified tracking system
- Lead management and CRM integration
- Meta Business Suite alignment
- SEO architecture for 47 counties
- AI copilot governance
- Implementation checklist

---

### 2. Listing Publication Pipeline

**File:** `modules/rems/core/services/publication_pipeline.py`

**Components:**
- `CanonicalURLGenerator` - Generates SEO-friendly URLs
- `TrackingTemplateGenerator` - Creates UTM tracking templates
- `LandingPageVariantGenerator` - Creates campaign-specific landing pages
- `SocialJobCreator` - Auto-generates social media posts
- `AdJobCreator` - Creates Meta/Google ad campaigns
- `PublicationPipeline` - Orchestrates the complete flow

**Key Features:**
- One Plot → One ListingId → One Canonical URL
- Automatic landing page variant generation with fbclid/gclid templates
- Publication checklist gates (due diligence, ownership, pricing, media)
- Auto-creation of SocialJob and AdJob linked to listings
- Destination URL locked to canonical or landing page

**Usage:**
```python
from modules.rems.core.services.publication_pipeline import PublicationPipeline

pipeline = PublicationPipeline()
result = pipeline.publish_listing(
    listing=listing,
    published_by=user,
    create_social_jobs=True,
    create_ad_jobs=True,
    ad_platforms=['meta', 'google'],
    ad_budget=Decimal('5000')
)
```

---

### 3. Unified Event Tracking System

**File:** `integration-layer/service/core/services/unified_events.py`

**Components:**
- `StandardEventNames` - Canonical event names enforced across platforms
- `EventMapping` - Maps to Meta/Google specific events
- `AFMSGatedEvents` - Prevents inflated ROAS from unconfirmed conversions
- `PIIHasher` - SHA256 hashing for GDPR compliance
- `EventGateway` - Server-side event dispatch
- `ClientSideTrackingConfig` - Configuration for website SDK

**Standard Events:**
| Event | Description | Platforms |
|-------|-------------|-----------|
| `ListingView` | User views listing | Web, Meta, Google |
| `LeadSubmit` | Lead form submitted | Web, Meta, Google |
| `VisitBook` | Site visit booked | Web, Meta, Google, Email, SMS |
| `ReservationRequest` | Reservation initiated | Web, Meta, Google |
| `DepositCleared` | **AFMS-only** Payment cleared | Meta, Google |
| `FinalPaymentCleared` | **AFMS-only** Final payment | Meta, Google |
| `TransferCompleted` | **AFMS-only** Title transfer | Meta, Google |

**AFMS-Gated Events:**
Only the AFMS module can emit `DepositCleared`, `FinalPaymentCleared`, and `TransferCompleted` events, preventing inflated ROAS from unconfirmed transactions.

**Usage:**
```python
from core.services.unified_events import EventGateway, StandardEventNames

gateway = EventGateway()
gateway.track_event(
    event_name=StandardEventNames.LEAD_SUBMIT,
    source='web',
    listing_id=str(listing.id),
    user_data={'email': 'user@example.com', 'phone': '+254712345678'}
)
```

---

### 4. Master Lead with Deduplication

**File:** `integration-layer/service/core/models/master_lead.py`

**Components:**
- `MasterLead` - Single source of truth for leads
- `LeadTouchpoint` - Records each interaction
- `LeadSegment` - Nurture segment definitions

**Deduplication Keys:**
1. Phone (primary - most reliable in Kenya)
2. Email (secondary)
3. National ID (tertiary)

**Key Features:**
- Deterministic deduplication using SHA256 hashes
- Full attribution tracking (fbclid, gclid, UTM parameters)
- Consent management (marketing, email, SMS, WhatsApp)
- Engagement scoring
- Nurture state management
- CRM sync status tracking

**Usage:**
```python
from core.models.master_lead import MasterLead, LeadSource

lead, created = MasterLead.deduplicate_and_get_or_create(
    phone='+254712345678',
    email='user@example.com',
    first_name='John',
    first_touch_source=LeadSource.FACEBOOK_ADS,
    first_touch_campaign='xmas_2024',
    fbclid='xxx'
)
```

---

### 5. Meta Business Suite Connector

**File:** `integration-layer/service/connectors/meta/business_suite.py`

**Components:**
- `MetaAPIClient` - Low-level Graph API client
- `DriftEvent` - Tracks state differences between REMS and Meta
- `MetaWebhookHandler` - Processes incoming webhooks
- `MetaReconciliationSync` - Scheduled sync for drift detection

**Key Features:**
- Webhook subscriptions for ad account and page events
- Scheduled reconciliation sync (every 15 minutes)
- Drift detection with audit trail
- Token rotation with dual-control (Admin 1/Admin 2)
- Automatic lead ingestion from Meta Lead Gen Forms

**Celery Tasks:**
```python
# Every 15 minutes - Reconcile remote vs local state
reconcile_meta_accounts.delay()

# Every hour - Sync ad insights
sync_meta_insights.delay()

# On webhook - Process lead from Meta form
process_meta_lead.delay(leadgen_id, form_id, page_id, ad_id)
```

---

### 6. SEO Content System

**File:** `modules/rems/core/services/seo_content.py`

**Components:**
- `KENYA_COUNTIES` - All 47 counties with sub-counties and coordinates
- `LocationPage` - SEO-optimized location pages
- `ListingSchemaMarkup` - JSON-LD schema for listings
- `SEOContentCalendar` - Content production calendar
- `LocationPageGenerator` - Generates pages for all counties

**Key Features:**
- Complete hierarchy for 47 Kenya counties
- Sub-county pages with parent relationships
- Schema.org markup for places and listings
- Content calendar integrated with REMS approval pipeline

**Usage:**
```python
from modules.rems.core.services.seo_content import LocationPageGenerator

generator = LocationPageGenerator()
pages = generator.generate_all_counties(created_by=user)
# Creates 47 county pages + 286 sub-county pages
```

---

### 7. AI Copilot System

**File:** `modules/rems/core/services/ai_copilot.py`

**Components:**
- `AIActionDefinition` - Defines actions with risk levels
- `AIActionLog` - Audit log for all AI actions
- `AIApprovalRequest` - Approval workflow for high-risk actions
- `AICopilot` - Main AI service with governance
- `WeeklyReportGenerator` - Generates performance reports

**Risk Levels:**
| Level | Approval | Examples |
|-------|----------|----------|
| Low | Auto-approved | Draft ad copy, SEO brief, weekly summary |
| Medium | Manager | Budget suggestions, audience segments |
| High | Admin 1/2 | Publish content, modify spend, change tracking |

**Usage:**
```python
from modules.rems.core.services.ai_copilot import AICopilot

copilot = AICopilot()
result = copilot.execute_action(
    user=request.user,
    action_name='draft_ad_copy',
    params={'listing_id': str(listing.id), 'platform': 'facebook'}
)
```

---

### 8. REMS Reporting Dashboard

**File:** `modules/rems/core/services/reporting_dashboard.py`

**Components:**
- `AdPerformanceMetric` - Stores ingested platform metrics
- `FunnelMetric` - Stores conversion funnel data
- `REMSDashboard` - Main analytics service
- `ReportExporter` - RBAC-scoped exports (Excel, CSV, Google Sheets)

**Dashboard Methods:**
```python
dashboard = REMSDashboard(user=request.user)

# Overview metrics
overview = dashboard.get_overview_metrics(date_from, date_to)

# Performance by source (Facebook, Instagram, Google)
source_perf = dashboard.get_source_performance(date_from, date_to)

# Funnel drop-offs (Click → Form → Visit → Deposit)
funnel = dashboard.get_funnel_dropoffs(date_from, date_to)

# Performance by listing
by_listing = dashboard.get_performance_by_listing(date_from, date_to)

# Performance by location
by_location = dashboard.get_performance_by_location(date_from, date_to)

# Trend data
trends = dashboard.get_trend_data(date_from, date_to, metric='spend')
```

---

## Database Migrations Required

After implementing these changes, create and run migrations:

```bash
# Integration Layer
cd integration-layer/service
python manage.py makemigrations core
python manage.py makemigrations social_publishing
python manage.py migrate

# REMS Module
cd modules/rems
python manage.py makemigrations core listings
python manage.py migrate
```

---

## Celery Beat Schedule

Add to your Celery Beat configuration:

```python
CELERY_BEAT_SCHEDULE = {
    # Meta reconciliation - every 15 minutes
    'reconcile-meta-accounts': {
        'task': 'connectors.meta.business_suite.reconcile_meta_accounts',
        'schedule': crontab(minute='*/15'),
    },
    
    # Meta insights sync - hourly
    'sync-meta-insights': {
        'task': 'connectors.meta.business_suite.sync_meta_insights',
        'schedule': crontab(minute=0),
    },
    
    # Ad metrics ingestion - daily
    'ingest-ad-metrics': {
        'task': 'modules.rems.core.services.reporting_dashboard.ingest_ad_metrics_task',
        'schedule': crontab(hour=6, minute=0),
    },
    
    # Funnel aggregation - daily
    'aggregate-funnel-metrics': {
        'task': 'modules.rems.core.services.reporting_dashboard.aggregate_funnel_metrics_task',
        'schedule': crontab(hour=7, minute=0),
    },
    
    # Weekly AI report - Monday 9 AM
    'generate-weekly-ai-report': {
        'task': 'modules.rems.core.services.ai_copilot.generate_weekly_ai_report',
        'schedule': crontab(day_of_week='monday', hour=9, minute=0),
    },
    
    # Location page stats - weekly
    'update-location-stats': {
        'task': 'modules.rems.core.services.seo_content.update_location_page_stats',
        'schedule': crontab(day_of_week='sunday', hour=0, minute=0),
    },
}
```

---

## Environment Variables

Add these to your `.env` file:

```env
# Meta/Facebook
META_PIXEL_ID=your_pixel_id
META_CAPI_ACCESS_TOKEN=your_access_token
META_API_VERSION=v18.0
META_APP_SECRET=your_app_secret

# Google Analytics
GA4_MEASUREMENT_ID=G-XXXXXXXXXX
GA4_API_SECRET=your_api_secret

# Google Ads
GOOGLE_ADS_CUSTOMER_ID=123-456-7890
GOOGLE_ADS_CONVERSION_ACTION_ID=your_action_id

# Site
SITE_URL=https://urbanhive.co.ke

# Social Accounts
SOCIAL_ACCOUNTS={"facebook": "page_id", "instagram": "account_id"}

# Ad Accounts
AD_ACCOUNTS={"meta": "act_123456", "google": "123-456-7890"}
```

---

## Next Steps

1. **Run Migrations** - Create database tables for new models
2. **Configure Environment** - Set up API keys and secrets
3. **Generate County Pages** - Run `generate_county_pages` task
4. **Connect Ad Accounts** - OAuth flow for Meta and Google
5. **Configure Webhooks** - Set up Meta webhook subscriptions
6. **Deploy Website SDK** - Install client-side tracking
7. **Test Funnel Tracking** - Verify events flow through gateway
8. **Train Staff** - On REMS publishing workflows

---

## Architecture Summary

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           REMS (Operational Console)                        │
│  ┌─────────────────────────────────────────────────────────────────────────┐│
│  │  Listings → Publication Pipeline → Website + Landing Pages + Ads       ││
│  │  AI Copilot → Weekly Reports → Task Automation                         ││
│  │  Analytics Dashboard → Source Attribution → Funnel Analysis            ││
│  └─────────────────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────────┐
│                          INTEGRATION LAYER                                   │
│  ┌─────────────────────────────────────────────────────────────────────────┐│
│  │  Event Gateway → Meta CAPI + Google Analytics                          ││
│  │  Master Lead → Deduplication → CRM Sync                                ││
│  │  Meta Connector → Webhook Handler → Drift Detection                    ││
│  └─────────────────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────────────────┘
                                    ↓
┌─────────────────────────────────────────────────────────────────────────────┐
│                         EXTERNAL PLATFORMS                                   │
│  Website | Landing Pages | Meta Business | Google Ads | CRM (HubSpot/Zoho) │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

**Implementation Complete:** December 2024









