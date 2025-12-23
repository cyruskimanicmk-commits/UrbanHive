# UrbanHive Marketing Architecture Implementation

## Executive Summary

This document describes the comprehensive marketing architecture implementation for the UrbanHive real estate platform, covering the complete data flow from acquisition surfaces through REMS orchestration to AFMS-confirmed conversions.

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         ACQUISITION SURFACES                                │
│                    (Read-Optimized, Fast Loading)                           │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐             │
│  │   Public Website │  │  Landing Pages  │  │   Mobile App    │             │
│  │  (Next.js/CDN)  │  │  (UTM + gclid)  │  │  (Future)       │             │
│  └────────┬────────┘  └────────┬────────┘  └────────┬────────┘             │
│           │ Meta Pixel + gtag  │                     │                      │
│           └───────────┬────────┴─────────────────────┘                      │
│                       ▼                                                      │
└─────────────────────────────────────────────────────────────────────────────┘
                        │
                        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        INTEGRATION LAYER                                    │
│         (Signed Webhooks, Idempotency, Outbox, Retries, DLQ)               │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                     EVENT GATEWAY SERVICE                            │   │
│  │  • Idempotent event acceptance (dedup_key)                          │   │
│  │  • Fan-out to Meta CAPI + Google Measurement                        │   │
│  │  • Connector health scoring                                          │   │
│  │  • Circuit breaker pattern                                           │   │
│  │  • DLQ routing for failed events                                     │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
│  ┌─────────────────────────────────────────────────────────────────────┐   │
│  │                   CANONICAL ENTITY REGISTRY                          │   │
│  │  • Shared IDs: ListingId, PlotId, DealId, CustomerId, etc.          │   │
│  │  • Ownership boundaries (REMS_OWNED, AFMS_OWNED)                    │   │
│  │  • Correlation metadata for drill-downs                             │   │
│  └─────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
                        │
          ┌─────────────┴─────────────┐
          ▼                           ▼
┌─────────────────────────┐  ┌─────────────────────────┐
│          REMS           │  │          AFMS           │
│  (Operational Console)  │  │  (Source of Truth)      │
├─────────────────────────┤  ├─────────────────────────┤
│ • Listings Management   │  │ • Receipts & Journals   │
│ • Sales Workflow        │  │ • Reconciliations       │
│ • Marketing Orchestration│ │ • Period Controls       │
│ • Lead Assignment       │  │ • Payment Schedules     │
│ • Approvals             │  │ • Milestone Events      │
│                         │  │                         │
│ REQUESTS:               │  │ CONFIRMS:               │
│ • ReservationRequested  │  │ • DepositCleared        │
│ • DepositRequested      │  │ • FinalPaymentCleared   │
│ • PaymentRequested      │  │ • PaymentReconciled     │
└─────────────────────────┘  └─────────────────────────┘
          │                           │
          └───────────┬───────────────┘
                      ▼
         ┌────────────────────────┐
         │  INVENTORY STATUS      │
         │ (Driven by AFMS Only)  │
         ├────────────────────────┤
         │ Available → Reserved   │
         │   (after DepositCleared)
         │ Reserved → Sold        │
         │   (after FinalPaymentCleared)
         └────────────────────────┘
```

---

## Implementation Components

### 1. Canonical Data Model (`shared/core_domain/models/`)

**Location:** `shared/core_domain/models/canonical_ids.py`

```python
# Entity types with ownership boundaries
CanonicalEntityType:
  - LISTING, PLOT, PARCEL, PROJECT (REMS_OWNED)
  - DEAL, RESERVATION, LEAD (REMS_OWNED)
  - RECEIPT, INVOICE, JOURNAL, REFUND (AFMS_OWNED)
  - CAMPAIGN, AD_SET, AD, SOCIAL_JOB (REMS_OWNED)

# Shared ID registry
CanonicalEntity:
  - entity_type + entity_id (unique)
  - source_system
  - ownership_boundary
  - correlation_ids (metadata)
  - checksum (drift detection)
```

### 2. Unified Event Contract (`shared/core_domain/events/`)

**Location:** `shared/core_domain/events/event_contracts.py`

```python
# Standardized events across all channels
EventName:
  # Tracking
  - ListingView, PageView, SearchPerformed
  
  # Lead
  - LeadSubmit, LeadQualified, LeadAssigned
  
  # Sales (REMS requests)
  - VisitBooked, ReservationRequested, DepositRequested
  
  # Finance (AFMS only)
  - DepositCleared, InstallmentCleared, FinalPaymentCleared
  
  # Inventory (triggered by AFMS)
  - PlotReserved, SaleCompleted, TransferCompleted

# AFMS-only events (enforced)
AFMS_ONLY_EVENTS = {
    DepositCleared,
    FinalPaymentCleared,
    PaymentReconciled,
    RefundProcessed
}
```

### 3. Server-Side Event Gateway (`integration-layer/service/core/services/`)

**Location:** `integration-layer/service/core/services/event_gateway.py`

Features:
- Idempotent event ingestion with dedup_key
- HMAC signature verification
- Atomic outbox message creation
- Fan-out to Meta CAPI and Google Measurement
- Circuit breaker with 5-failure threshold
- Health scoring per connector

### 4. AdJob Model (`integration-layer/service/social_publishing/models/`)

**Location:** `integration-layer/service/social_publishing/models/ad_job.py`

Mirrors Meta/Google objects:
- Campaign → Ad Set → Ad hierarchy
- State machine with governance gates
- Risk scoring (0-100)
- Step-up verification for publishing
- Drift detection with checksum comparison

### 5. Kenya Location Hierarchy (`modules/rems/core/models/`)

**Location:** `modules/rems/core/models/kenya_location.py`

Structure:
- Country → County → Sub-County → Ward → Area → Locality
- Verified coordinates + Google Place ID
- SEO-optimized canonical URLs
- Cached listing counts

### 6. Marketing Orchestration (`modules/rems/real_estate/marketing/`)

**Location:** `modules/rems/real_estate/marketing/models.py`

Components:
- AssetLibrary with brand approval
- BrandRule enforcement
- ContentBrief workflow
- CreativeTemplate management
- MarketingSchedule with approvals
- TakedownRequest (normal + emergency)
- DriftReport with resolution workflow
- PlatformConnection with token vault
- TokenRotationLog (immutable audit)

### 7. Omnichannel Messaging (`modules/rems/real_estate/marketing/`)

**Location:** `modules/rems/real_estate/marketing/messaging_models.py`

Features:
- MessageTemplate with approval
- Segment (listing, county, budget band, engagement)
- SuppressionList and SuppressionEntry
- MessageCampaign with delivery tracking
- ContactPreference with frequency limits

### 8. Export Jobs (`modules/rems/real_estate/marketing/`)

**Location:** `modules/rems/real_estate/marketing/export_models.py`

Features:
- RBAC-scoped exports
- CSV, Excel, Google Sheets support
- ExportAuditEvent (immutable)
- ShareLink with access control
- Scheduled exports

---

## API Specifications

### OpenAPI Spec Location
`integration-layer/service/api/MARKETING_ORCHESTRATION_OPENAPI.yaml`

### Key Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/events/ingest` | POST | Server-side event ingestion |
| `/events/health` | GET | Connector health status |
| `/leads` | POST | Lead submission with dedup |
| `/leads/{id}/timeline` | GET | Unified customer timeline |
| `/campaigns` | GET/POST | Campaign management |
| `/campaigns/{id}/publish` | POST | Publish with step-up |
| `/exports` | POST | Create RBAC-scoped export |
| `/drift/reports` | GET | View drift reports |
| `/drift/sync` | POST | Trigger reconciliation |

---

## RBAC & Approval Matrix

### Documentation Location
`docs/MARKETING_RBAC_APPROVAL_MATRIX.md`

### Role Hierarchy

| Role | Trust Level | Key Permissions |
|------|-------------|-----------------|
| Super Admin | 10 | Full access |
| Admin 1/2 | 9 | Dual control for high-risk |
| Marketing Manager | 7 | Campaign approval |
| Marketing Specialist | 5 | Campaign creation |
| Content Creator | 4 | Content drafts |
| Sales Manager | 6 | Lead access, analytics |

### Approval Thresholds

| Risk Level | Score | Required Approval |
|------------|-------|-------------------|
| Low | 0-30 | Single (Marketing Manager) |
| Medium | 31-60 | Dual (2x Manager or Admin) |
| High | 61-100 | Admin 1 + Admin 2 |

### Dual Control Actions

1. High-risk campaign approval
2. Spend changes > KES 50,000
3. Platform connections
4. Token rotation
5. Sensitive exports

---

## Operations Runbook

### Documentation Location
`docs/MARKETING_OPERATIONS_RUNBOOK.md`

### Key Procedures

1. **Connector Outages**
   - Check platform status
   - Verify token validity
   - Reset circuit breaker
   - Process backlog

2. **Webhook Failures**
   - Verify signature secret
   - Check payload parsing
   - Re-enable in platform

3. **Attribution Gaps**
   - Verify click ID capture
   - Check AFMS sync
   - Validate entity linkage

4. **Token Rotation**
   - Requires Admin 1 + Admin 2
   - Update in vault
   - Verify and audit

5. **Drift Resolution**
   - Review in REMS queue
   - Accept internal or sync
   - Document decision

---

## Database Migrations

### Migration Files

1. `shared/core_domain/migrations/0001_canonical_entities.py`
   - CanonicalEntity table
   - CanonicalRelationship table

2. `integration-layer/service/social_publishing/models/` (existing migrations)
   - SocialJob
   - AdJob
   - Reviews and approvals

3. `modules/rems/real_estate/marketing/` (new migrations needed)
   - AssetLibrary
   - BrandRule
   - ContentBrief
   - MarketingSchedule
   - TakedownRequest
   - DriftReport
   - PlatformConnection
   - MessageCampaign
   - ExportJob

---

## End-to-End Tests

### Test File Location
`tests/e2e/test_marketing_integration.py`

### Test Coverage

| Test Suite | Coverage |
|------------|----------|
| Canonical URLs | Listing uniqueness, variant inheritance |
| Attribution | Click ID persistence, deal linkage |
| Idempotent Delivery | Duplicate handling, dedup keys |
| AFMS-Gated Conversions | Source enforcement, milestones |
| Lead Deduplication | Fingerprint matching |
| Drift Detection | Budget drift, state matching |
| RBAC Enforcement | Ownership validation, approval flows |

---

## Platform Connectors

### Meta CAPI
**Location:** `integration-layer/service/connectors/meta/conversions_api.py`
- Server-side event tracking
- PII hashing (SHA256)
- Token management

### Google Measurement
**Location:** `integration-layer/service/connectors/google/measurement.py`
- GA4 Measurement Protocol
- Offline conversion upload
- Credential verification

### Adapter Stubs
**Location:** `integration-layer/service/connectors/adapters/`
- LinkedIn (stub)
- TikTok (stub)
- X/Twitter (stub)

---

## Key Design Decisions

### 1. AFMS as Single Source of Truth for Money

All financial events (DepositCleared, FinalPaymentCleared) originate exclusively from AFMS. This ensures:
- Inventory status reflects actual cleared funds
- ROAS calculations use reconciled outcomes
- Offline conversion uploads are accurate

### 2. REMS as Operational Console

All marketing execution happens in REMS:
- Campaign creation and approval
- Publishing with step-up verification
- Lead assignment and follow-up
- Content governance

### 3. Integration Layer for All Writes

Every write from acquisition surfaces routes through the Integration Layer:
- Signed webhooks for verification
- Idempotency keys prevent duplicates
- Outbox pattern for reliability
- DLQ for failed messages

### 4. Dual Control for High-Risk Actions

Admin 1 AND Admin 2 must approve:
- Large spend changes
- Platform connections
- Token rotations
- Sensitive exports

### 5. Immutable Audit Logs

All high-impact actions generate immutable audit events:
- Publishing
- Spend changes
- Token operations
- Export downloads

---

## Future Enhancements

1. **AI Assistant Integration**
   - Embed in REMS for querying
   - Propose workflow actions
   - Generate weekly performance reports

2. **Advanced Segmentation**
   - ML-based engagement scoring
   - Predictive lead qualification

3. **Real-time Dashboards**
   - Funnel visualization
   - Live campaign performance

4. **WhatsApp Business API**
   - Click-to-chat tracking
   - Automated responses

---

## Quick Start

### 1. Run Migrations

```bash
# Core domain
python manage.py migrate shared.core_domain

# Integration layer
cd integration-layer/service
python manage.py migrate

# REMS marketing
cd modules/rems
python manage.py migrate real_estate.marketing
```

### 2. Configure Environment

```bash
# Meta
META_PIXEL_ID=<pixel_id>
META_ACCESS_TOKEN=<token>
META_API_URL=https://graph.facebook.com/v18.0

# Google
GA_MEASUREMENT_ID=G-XXXXXXX
GA_API_SECRET=<secret>

# Webhooks
WEBHOOK_SECRET=<hmac_secret>
OUTBOUND_WEBHOOK_SECRET=<hmac_secret>
```

### 3. Run Tests

```bash
pytest tests/e2e/test_marketing_integration.py -v
```

---

## Contact

For questions about this implementation:
- Architecture: architecture@urbanhive.co.ke
- Marketing: marketing@urbanhive.co.ke
- DevOps: devops@urbanhive.co.ke









