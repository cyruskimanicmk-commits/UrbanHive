# UrbanHive - Business Logic Report

**Generated:** 2024  
**Project:** UrbanHive (Digital Marketing & Real Estate Backend Platform)  
**Framework:** Django 4.2.7 with Django REST Framework

---

## Executive Summary

UrbanHive is a comprehensive Django-based platform that combines **digital marketing automation** with **real estate land sales management** for the Kenyan market. The system manages the complete customer journey from initial lead capture through property booking, payment processing (including M-Pesa integration), and contract management.

### Core Business Value Propositions

1. **Lead Management & Conversion Tracking** - Capture, qualify, and convert marketing leads with full attribution
2. **GDPR/CCPA Compliance** - Automated consent management with expiration and renewal workflows
3. **CRM Integration** - Two-way synchronization with HubSpot for sales pipeline management
4. **Analytics & Attribution** - Server-side event tracking to GA4, Facebook Conversions API, and Google Ads
5. **Real Estate Sales** - End-to-end property booking, payment, and contract management
6. **Real-time Dashboards** - Live KPI monitoring via WebSocket connections
7. **Microsoft 365 Integration** - Full integration with all Microsoft 365 tools and services via Microsoft Graph API
8. **Google Workspace Integration** - Comprehensive Google Workspace productivity suite integration

---

## 1. Project Structure Overview

```
UrbanHive/
├── accounts/          # User authentication & role management
├── leads/            # Lead capture, validation, CRM sync
├── consent/          # GDPR/CCPA consent tracking & expiration
├── analytics/        # Event tracking & analytics forwarding
├── dashboard/        # Real-time KPI dashboard & WebSocket
├── properties/       # Real estate projects & parcels
├── sales/            # Customers, bookings, payments, contracts
├── ab_testing/       # A/B testing framework
├── marketing_tags/   # Marketing tag management
├── api_validation/   # API contract validation
├── monitoring/       # Prometheus metrics & health checks
└── graphql_schema/   # GraphQL API schema
```

---

## 2. Core Business Domains

### 2.1 Lead Management (`leads/`)

**Purpose:** Capture, validate, track, and convert marketing leads throughout the sales funnel.

#### Business Entities

- **Company** - Organization/company records (soft-deletable)
- **Campaign** - Marketing campaign tracking (email, social, webinar, etc.)
- **Lead** - Primary lead entity with lifecycle tracking
- **WebhookLog** - Audit trail for external webhook integrations

#### Key Business Rules

1. **Lead Status Workflow:**
   ```
   NEW → CONTACTED → QUALIFIED → SITE_VISIT → CONVERTED
   ```
   - Leads can also be marked as `UNQUALIFIED` at any stage
   - Status transitions are tracked via `updated_at` timestamp

2. **Consent Status:**
   - `pending` - Initial state when lead is created
   - `granted` - User has given consent
   - `revoked` - User has withdrawn consent
   - `expired` - Consent has expired (12 months default)

3. **Lead Source Tracking:**
   - Website, Social Media, Email Campaign, Referral, Cold Call, Event, Webinar, Partner, Other
   - Used for attribution and ROI analysis

4. **Soft Delete:**
   - All leads support soft deletion (`is_deleted=True`)
   - Soft-deleted leads are excluded from default queries
   - Can be restored via `restore()` method

5. **Validation Rules:**
   - Email must be valid format (custom validator)
   - Phone number must match supported formats
   - Lead source must be from predefined choices

#### Integration Points

- **HubSpot CRM Sync:**
  - Automatic sync on lead creation/update (via Celery task)
  - Hourly batch sync for unsynced leads
  - Two-way sync: HubSpot webhooks update local leads
  - Maps lead status to HubSpot lifecycle stages:
    - `new/contacted` → `lead`
    - `qualified` → `marketingqualifiedlead`
    - `converted` → `customer`

- **Google Ads Conversion Tracking:**
  - Tracks GCLID (Google Click ID) for attribution
  - Sends offline conversions when lead status = `converted`
  - Hourly batch upload via Celery task
  - Prevents duplicate conversions

- **Email Automation:**
  - Welcome email sent automatically on lead creation
  - Uses SendGrid for delivery
  - Retry logic with exponential backoff

- **Segment Integration:**
  - Tracks lead events for customer data platform
  - Enables cross-platform analytics

#### API Endpoints

- `GET /api/leads/` - List leads (filtered, cached)
- `POST /api/leads/` - Create new lead
- `GET /api/leads/{id}/` - Get lead details
- `PUT/PATCH /api/leads/{id}/` - Update lead
- `DELETE /api/leads/{id}/` - Soft delete lead

#### Background Tasks

- `send_welcome_email_task` - Sends welcome email on lead creation
- `sync_leads_to_hubspot_task` - Hourly batch sync to HubSpot (runs at :00)
- `send_google_ads_conversions_task` - Hourly conversion upload (runs at :00)

---

### 2.2 Consent Management (`consent/`)

**Purpose:** GDPR/CCPA compliant consent tracking with automatic expiration and renewal.

#### Business Entities

- **Consent** - User consent records with expiration tracking

#### Key Business Rules

1. **Consent Types:**
   - Marketing Communications
   - Email Notifications
   - SMS Notifications
   - Analytics Tracking
   - Cookie Consent
   - Data Processing
   - Third Party Sharing
   - Other

2. **Consent Status:**
   - `granted` - Active consent
   - `revoked` - User has withdrawn consent
   - `pending` - Awaiting user decision
   - `expired` - Consent has expired (default: 12 months)

3. **Expiration Logic:**
   - Default expiration: 12 months from grant date
   - Automatic expiration via daily Celery task
   - Expired consents trigger renewal email workflow

4. **Active Consent Check:**
   - Consent is active if: `status == "granted"` AND `expires_at > now()`
   - Latest consent per user per type is authoritative
   - Historical consent records are preserved for audit

5. **Renewal Workflow:**
   - Daily task checks for consents older than expiration period
   - Groups expired consents by user
   - Sends single renewal email per user (not per consent)
   - Email includes renewal links for each expired consent type

#### API Endpoints

- `GET /api/consent/` - Get user's consent records
- `POST /api/consent/` - Create/update consent
- `GET /api/consent/{type}/` - Get consent by type
- `GET /api/consent/{type}/active/` - Check if consent is active
- `GET /api/consent/export/csv/` - Export consent data (admin)

#### Background Tasks

- `expire_old_consents_and_send_renewal_task` - Daily at 9 AM
  - Finds consents older than expiration period
  - Marks as expired
  - Sends renewal emails

---

### 2.3 Analytics & Event Tracking (`analytics/`)

**Purpose:** Track website events and forward to analytics platforms (GA4, Facebook CAPI).

#### Business Entities

- **Event** - Website event tracking (page views, clicks, conversions)
- **DailyKPI** - Aggregated daily metrics for reporting

#### Key Business Rules

1. **Event Types:**
   - `page_view` - Page view tracking
   - `click` - Click events
   - `conversion` - Conversion events
   - `form_submit` - Form submissions
   - `download` - File downloads
   - `video_play` - Video interactions
   - `scroll` - Scroll depth tracking
   - `exit` - Exit intent
   - `error` - Error tracking
   - `custom` - Custom events

2. **Event Properties:**
   - Stored as JSON field for flexibility
   - Includes session context, user context, custom attributes
   - PII (Personally Identifiable Information) is hashed before forwarding

3. **PII Hashing:**
   - Email and phone numbers are SHA256 hashed before sending to Facebook CAPI
   - Ensures GDPR compliance for server-side tracking

4. **Daily KPI Aggregation:**
   - Calculated daily via management command
   - Metrics include:
     - Total leads, new leads
     - Conversions, conversion rate
     - Total consents, granted consents, consent rate
     - Active users

#### Integration Points

- **GA4 Measurement Protocol:**
  - Server-side event forwarding
  - Uses `client_id` or `session_id` for user identification
  - Includes `user_id` when available

- **Facebook Conversions API (CAPI):**
  - Server-side event forwarding
  - PII hashing (SHA256) for email/phone
  - Action source: "website"
  - Event time tracking

#### API Endpoints

- `POST /api/facebook/capi/` - Facebook Conversions API endpoint
- `POST /api/ga4/measurement/` - GA4 Measurement Protocol endpoint
- `GET /api/events/` - List tracked events (admin)

#### Event Bus Function

- `track_event()` - Central event tracking function
  - Persists to local `Event` model
  - Forwards to GA4 (if configured)
  - Forwards to Facebook CAPI (if configured)
  - Handles errors gracefully (doesn't break request flow)

---

### 2.4 Real Estate Properties (`properties/`)

**Purpose:** Manage real estate projects and land parcels for Kenyan market.

#### Business Entities

- **Project** - Real estate development project
- **Parcel** - Individual land parcel within a project
- **ParcelImage** - Images associated with parcels
- **ParcelDocument** - Documents (title deeds, etc.) for parcels
- **SiteVisit** - Scheduled site visits/appointments

#### Key Business Rules

1. **Project Structure:**
   - Projects have location data (county, sub_county, ward)
   - Geographic coordinates (latitude, longitude)
   - Active/inactive status
   - Unique slug for URL-friendly access

2. **Parcel Management:**
   - Parcels belong to a project
   - Unique parcel number per project
   - Title number (Kenyan land registry)
   - Acreage and size in square meters
   - Price in Kenyan Shillings (KES)
   - Tenure: Freehold or Leasehold
   - Availability status: `available`, `reserved`, `sold`
   - Beaconed status (GPS beaconing for boundary marking)
   - Title deed availability flag
   - GeoJSON for boundary mapping

3. **Availability Workflow:**
   ```
   available → reserved → sold
   ```
   - Status changes can be triggered via webhooks
   - Prevents double-booking

4. **Site Visits:**
   - Linked to project and lead
   - Scheduled date/time
   - Notes field for visit outcomes

#### API Endpoints

- `GET /api/projects/` - List active projects (public, searchable)
- `GET /api/parcels/` - List parcels with filters (public)
- `POST /api/site-visits/` - Schedule site visit (authenticated)
- `POST /webhooks/parcel_status_changed` - Update parcel status (webhook)

#### Business Logic

- Parcels are publicly viewable (no authentication required)
- Filtering by project, availability status, tenure, county
- Search by parcel number, title number

---

### 2.5 Sales & Payments (`sales/`)

**Purpose:** Manage customers, bookings, payment plans, and payments (including M-Pesa).

#### Business Entities

- **Customer** - Customer records with KYC data
- **PaymentPlan** - Payment plan options (deposit %, months)
- **Booking** - Property reservation/booking
- **Payment** - Payment records (M-Pesa, bank, cash)
- **KYCSubmission** - KYC document submissions (hashed PII)
- **Appointment** - Site visit appointments
- **Contract** - Contract records linked to bookings

#### Key Business Rules

1. **Customer Management:**
   - Full name, email, phone
   - National ID (Kenyan ID number)
   - KRA PIN (Kenya Revenue Authority PIN)
   - Consent flags: marketing, contact, SMS

2. **Booking Workflow:**
   ```
   pending → active → completed
   ```
   - Can also be `cancelled`
   - Unique booking reference (format: `BK-{UUID}`)
   - Linked to customer and parcel
   - Price locked at booking time
   - Optional payment plan

3. **Payment Methods:**
   - `mpesa` - M-Pesa mobile money
   - `bank` - Bank transfer
   - `cash` - Cash payment

4. **M-Pesa Integration:**
   - STK Push initiation endpoint
   - Callback endpoint for payment confirmation
   - Receipt number tracking
   - Uses Safaricom Daraja API

5. **Payment Plan Logic:**
   - Deposit percentage (default: 20%)
   - Number of months for installment plan
   - Applied to booking at creation

6. **KYC Submission:**
   - National ID and KRA PIN are hashed (SHA256)
   - Stored separately from customer record for privacy
   - Linked to customer if available

7. **Contract Management:**
   - One-to-one relationship with booking
   - Status: `draft`, `sent`, `signed`, `cancelled`
   - Document URL for e-signature integration
   - E-sign webhook updates contract status

#### API Endpoints

- `GET /api/payment-plans/` - List payment plans (public)
- `POST /api/bookings/request_booking/` - Create booking (public)
- `POST /api/reservations` - Alias for booking request
- `POST /api/payments/mpesa/stk-push/` - Initiate M-Pesa STK Push (public)
- `POST /api/payments/mpesa/callback/` - M-Pesa callback (public, webhook)
- `POST /api/payments/webhook` - Generic payment webhook (HMAC verified)
- `POST /api/kyc` - Submit KYC details (public)
- `POST /api/appointments` - Create site visit appointment (public)
- `POST /api/contracts` - Create contract record (authenticated)
- `POST /api/esign/webhook` - E-sign provider callback (public, webhook)

#### Webhook Security

- Finance webhooks require HMAC SHA256 signature
- Header: `X-Signature`
- Secret: `FINANCE_WEBHOOK_SECRET` (from environment)

#### Background Events

- Domain events published via Celery:
  - `escrow_initiated` - When booking is created
  - `payment_confirmed` - When payment is received
  - `contract_signed` - When contract is signed
  - `lead_status_changed` - When booking status changes

---

### 2.6 Dashboard & Real-time KPIs (`dashboard/`)

**Purpose:** Provide real-time and historical KPI metrics for dashboards.

#### Key Business Rules

1. **Real-time KPI Calculation:**
   - Time window: Last 60 minutes (configurable)
   - Metrics calculated on-demand:
     - Leads per minute
     - Total leads (recent, today)
     - Conversion rate (recent, today)
     - Leads by source breakdown
     - Events per minute
     - Active sessions (last 5 minutes)
     - Average time to conversion
     - Consent rate (today)

2. **Caching Strategy:**
   - KPI calculations cached in Redis
   - Cache invalidation on lead creation/update
   - Reduces database load

3. **WebSocket Updates:**
   - Real-time KPI broadcasting via Django Channels
   - Updates every minute via Celery Beat
   - Clients subscribe to `/ws/dashboard/kpis/`

#### API Endpoints

- `GET /api/dashboard/metrics/` - Get KPI metrics (cached)
- `WS /ws/dashboard/kpis/` - WebSocket for real-time updates

#### Background Tasks

- `broadcast_kpi_updates` - Every minute via Celery Beat
  - Calculates real-time KPIs
  - Broadcasts to all connected WebSocket clients

---

### 2.7 User Authentication (`accounts/`)

**Purpose:** Custom user authentication with email-based login.

#### Business Entities

- **CustomUser** - Email-based user model (replaces Django's default username)

#### Key Business Rules

1. **Authentication:**
   - Email is the unique identifier (not username)
   - JWT token-based authentication
   - Access token and refresh token

2. **User Roles:**
   - `is_staff` - Admin access
   - `is_superuser` - Full system access
   - Custom roles via permissions system

3. **GDPR Compliance:**
   - User data anonymization command
   - Soft delete support

#### API Endpoints

- `POST /api/auth/login/` - Login (returns JWT tokens)
- `POST /api/auth/register/` - Register new user
- `POST /api/auth/refresh/` - Refresh access token
- `POST /api/auth/logout/` - Logout
- `GET /api/auth/profile/` - Get user profile

---

## 3. Data Flow & Workflows

### 3.1 Lead Capture to Conversion Flow

```
1. User submits lead form
   ↓
2. POST /api/leads/
   - Validates email, phone, lead source
   - Creates Lead record (status: "new")
   - Tracks GCLID if present
   ↓
3. Background Tasks Triggered:
   - send_welcome_email_task (async)
   - Analytics event: "lead_submitted"
   ↓
4. Hourly Sync Tasks:
   - sync_leads_to_hubspot_task → HubSpot CRM
   - send_google_ads_conversions_task → Google Ads
   ↓
5. Sales Team Updates Lead:
   - Status: "new" → "contacted" → "qualified"
   ↓
6. Lead Conversion:
   - Status: "qualified" → "converted"
   - Conversion sent to Google Ads (if GCLID present)
   - HubSpot lifecycle stage updated to "customer"
```

### 3.2 Property Booking to Payment Flow

```
1. Customer Views Parcels
   - GET /api/parcels/ (public)
   ↓
2. Customer Requests Booking
   - POST /api/bookings/request_booking/
   - Creates Customer (if new)
   - Creates Booking (status: "pending")
   - Generates booking reference
   ↓
3. Analytics Event:
   - "escrow_initiated" tracked
   - SMS notification sent (if configured)
   ↓
4. Customer Submits KYC
   - POST /api/kyc
   - National ID/KRA PIN hashed
   ↓
5. Payment Initiation:
   - POST /api/payments/mpesa/stk-push/
   - M-Pesa STK Push initiated
   ↓
6. M-Pesa Callback:
   - POST /api/payments/mpesa/callback/
   - Payment record created
   - Booking status: "pending" → "active"
   ↓
7. Contract Generation:
   - POST /api/contracts
   - Contract created (status: "draft")
   ↓
8. E-Signature:
   - E-sign provider webhook
   - Contract status: "draft" → "signed"
   - Booking status: "active" → "completed"
   - Parcel status: "reserved" → "sold"
```

### 3.3 Consent Management Flow

```
1. User Grants Consent
   - POST /api/consent/
   - Consent record created (status: "granted")
   - expires_at set to 12 months from now
   ↓
2. Daily Expiration Check (9 AM):
   - expire_old_consents_and_send_renewal_task
   - Finds consents older than 12 months
   - Marks as "expired"
   ↓
3. Renewal Email Sent:
   - Single email per user (groups multiple consents)
   - Includes renewal links for each consent type
   ↓
4. User Renews Consent:
   - POST /api/consent/
   - New consent record created (status: "granted")
   - Previous expired consent remains in history
```

---

## 4. Integration Architecture

### 4.1 External Integrations

| Integration | Purpose | Method | Frequency |
|------------|---------|--------|-----------|
| **HubSpot CRM** | Lead sync | REST API | Hourly batch + real-time |
| **Google Ads** | Conversion tracking | REST API | Hourly batch |
| **GA4** | Event tracking | Measurement Protocol | Real-time |
| **Facebook CAPI** | Event tracking | Conversions API | Real-time |
| **SendGrid** | Email delivery | REST API | On-demand |
| **Segment** | Customer data platform | REST API | Real-time |
| **M-Pesa (Daraja)** | Payment processing | REST API | On-demand |
| **E-Sign Provider** | Contract signing | Webhook | On-demand |
| **Microsoft 365** | Full suite integration | Microsoft Graph API | On-demand + real-time |
| **Google Workspace** | Productivity suite | Google APIs | On-demand + real-time |

### 4.2 Webhook Endpoints

| Endpoint | Source | Security | Purpose |
|----------|--------|----------|---------|
| `/api/webhooks/hubspot/` | HubSpot | Signature verification | Update leads from CRM |
| `/webhooks/parcel_status_changed` | Operations | HMAC SHA256 | Update parcel availability |
| `/webhooks/payment_confirmed` | Finance | HMAC SHA256 | Payment confirmation |
| `/api/payments/mpesa/callback/` | Safaricom | Public | M-Pesa payment callback |
| `/api/esign/webhook` | E-Sign Provider | Public | Contract status update |

---

## 5. Key Business Rules Summary

### 5.1 Data Integrity Rules

1. **Soft Delete:** All major entities (Lead, Company, Campaign) support soft delete
2. **Unique Constraints:**
   - Email per user (CustomUser)
   - Booking reference per booking
   - Parcel number per project
   - Project slug
3. **Referential Integrity:**
   - Booking → Customer (CASCADE)
   - Booking → Parcel (PROTECT - prevents deletion if booked)
   - Lead → Company (SET_NULL)
   - Lead → Campaign (SET_NULL)

### 5.2 Validation Rules

1. **Email:** Must be valid format (custom validator)
2. **Phone:** Must match supported formats (international, US, etc.)
3. **Lead Source:** Must be from predefined choices
4. **Consent Status:** Must be from predefined choices
5. **Booking Reference:** Auto-generated UUID format

### 5.3 Business Logic Constraints

1. **Parcel Booking:**
   - Parcel must be "available" to be booked
   - Booking locks parcel price
   - Parcel status changes: available → reserved → sold

2. **Payment Processing:**
   - M-Pesa callback must include valid receipt number
   - Payment amount must match booking amount (validation recommended)

3. **Consent Expiration:**
   - Default: 12 months from grant date
   - Expired consents cannot be used for marketing
   - Renewal required to continue services

4. **Lead Conversion:**
   - Only leads with GCLID can send Google Ads conversions
   - Conversion sent only once per lead
   - Status must be "converted" to trigger conversion upload

---

## 6. Background Processing (Celery Tasks)

### 6.1 Periodic Tasks (Celery Beat)

| Task | Schedule | Purpose |
|------|----------|---------|
| `sync_leads_to_hubspot` | Every hour (:00) | Sync unsynced leads to HubSpot |
| `send_google_ads_conversions` | Every hour (:00) | Upload conversions to Google Ads |
| `expire_old_consents_and_send_renewal` | Daily at 9 AM | Expire old consents, send renewal emails |
| `broadcast_kpi_updates` | Every minute | Broadcast real-time KPIs via WebSocket |

### 6.2 On-Demand Tasks

| Task | Trigger | Purpose |
|------|---------|---------|
| `send_welcome_email` | Lead creation | Send welcome email to new lead |
| `publish_domain_event` | Business events | Publish domain events for real-time updates |

---

## 7. Security & Compliance

### 7.1 Authentication & Authorization

- JWT token-based authentication
- Role-based access control (RBAC)
- API rate limiting (per endpoint)
- CORS protection
- CSRF protection

### 7.2 Data Privacy

- PII hashing (SHA256) for analytics
- KYC data hashing (National ID, KRA PIN)
- Consent tracking with expiration
- GDPR-compliant data export
- User data anonymization command

### 7.3 Webhook Security

- HMAC SHA256 signature verification
- Separate secrets for different webhook sources
- IP whitelisting (recommended for production)

---

## 8. Performance Optimizations

### 8.1 Caching

- Lead list view cached (Redis)
- KPI metrics cached
- Cache invalidation on data changes

### 8.2 Database Optimization

- Indexes on frequently queried fields:
  - Lead: email, status, consent_status, created_at, hubspot_contact_id
  - Event: session_id, user_id, event_type, timestamp
  - Parcel: availability_status, project
- Soft delete filtering via custom manager
- Select_related/prefetch_related for foreign keys

### 8.3 Background Processing

- Heavy operations moved to Celery tasks
- Batch processing for bulk operations
- Retry logic with exponential backoff

---

## 9. Monitoring & Observability

### 9.1 Metrics (Prometheus)

- HTTP request metrics
- Lead creation metrics
- Conversion metrics
- Error rates

### 9.2 Logging

- File logging: `logs/django.log`
- Console logging (stdout/stderr)
- Sentry integration for error tracking

### 9.3 Health Checks

- `/healthz` - Liveness probe
- `/readyz` - Readiness probe
- `/metrics/` - Prometheus metrics endpoint

---

## 10. API Documentation

### 10.1 REST API

- OpenAPI schema: `/api/schema`
- API docs: `/api/docs` (if UI configured)
- All endpoints follow RESTful conventions

### 10.2 GraphQL API

- Endpoint: `/graphql/`
- GraphiQL interface enabled
- Flexible querying with filters

---

## 11. Deployment Architecture

### 11.1 Containerization

- Docker Compose for local development
- Multi-stage Dockerfile for production
- Separate services: web, db, redis, celery_worker, celery_beat

### 11.2 Environment Configuration

- Multi-environment support (development, staging, production)
- Environment variables for sensitive configuration
- Settings split by environment

---

## 12. Testing Strategy

### 12.1 Test Coverage

- Unit tests for models and services
- API integration tests
- Test fixtures via `conftest.py`
- Pytest for test execution

### 12.2 Test Files

- `tests/test_lead_api.py` - Lead API tests
- `tests/test_consent_api.py` - Consent API tests
- `tests/test_events.py` - Event tracking tests

---

## 13. Business Metrics & KPIs

### 13.1 Lead Metrics

- Total leads (today, recent, all-time)
- Leads per minute
- Leads by source
- Conversion rate
- Average time to conversion

### 13.2 Consent Metrics

- Total consents
- Granted consents
- Consent rate
- Expired consents

### 13.3 Sales Metrics

- Total bookings
- Booking status breakdown
- Payment method distribution
- Revenue tracking (via payments)

---

## 14. Future Enhancements (Potential)

Based on the codebase structure, potential enhancements:

1. **Advanced A/B Testing** - Currently scaffolded, can be expanded
2. **Marketing Tag Management** - Tag validation and tracking
3. **API Contract Validation** - Schema-based API testing
4. **BigQuery Integration** - Data warehouse sync (command exists)
5. **Advanced Reporting** - Custom report generation
6. **Multi-currency Support** - Currently KES-focused
7. **Escrow Integration** - Full escrow service integration
8. **Document Management** - Enhanced document storage/retrieval

---

## 15. Conclusion

UrbanHive is a **production-ready, enterprise-grade platform** that successfully combines:

- **Marketing Automation** - Lead capture, CRM sync, analytics
- **Compliance** - GDPR/CCPA consent management
- **Real Estate Sales** - End-to-end booking and payment processing
- **Real-time Analytics** - Live dashboards and KPI tracking
- **Scalability** - Docker, Celery, Redis, PostgreSQL

The system is well-architected with:
- ✅ Clear separation of concerns
- ✅ Comprehensive error handling
- ✅ Background processing for heavy operations
- ✅ Security best practices
- ✅ Monitoring and observability
- ✅ API documentation
- ✅ Test coverage

**Business Value:** The platform enables efficient lead-to-customer conversion with full attribution, compliance, and real-time visibility into marketing and sales performance.

---

**Report Generated:** 2024  
**Last Updated:** Based on current codebase analysis

---

## 16. Comprehensive Business Logic Rules (Kenya-Ready Implementation)

This section documents the comprehensive, Kenya-ready business logic rule set implemented across the offline-first desktop system, website, CRM, and ad platforms.

### 16.1 Master Data and Ownership Rules

**Core Principle:** Each person exists once as a Party record, then links to Lead, Customer, Vendor, or Staff profiles as needed.

#### Implementation

- **Party Model** (`core/models/party.py`):
  - Single source of truth for all persons
  - Deterministic deduplication using phone, email, national ID, and cookie identifiers
  - Fingerprint-based matching for web and CRM deduplication
  - Profile types: LeadProfile, CustomerProfile, VendorProfile, StaffProfile

- **Land Asset Hierarchy** (`core/models/land_assets.py`):
  - Each land asset exists once as a Parcel record
  - Links to Project, Block, and Plot units
  - Plot inherits legal and planning status from parent Parcel and Project
  - Status inheritance enforced at model level

- **Master Lead Record**:
  - Single Master Lead record powers website, landing pages, CRM, and desktop inbox
  - Deduplication uses deterministic keys (phone, email, national ID, consented cookie identifiers)
  - Integration layer maintains single source of truth

- **Money Values**:
  - Every money value stores currency, tax treatment, and approved price list version
  - Implemented in: Receipt, Quote, Reservation, PriceListItem models

- **Document Management**:
  - Every document links to business object via GenericForeignKey
  - Document ownership and controlled release rules enforced
  - Dual control for sensitive originals

### 16.2 Role-Based Access Control and Approvals

**Core Principle:** Every action evaluates role permissions plus data scope (branch, territory, product type).

#### Implementation

- **Enhanced RBAC** (`core/models/rbac.py`):
  - DataScope model for branch, territory, product type, project, parcel scoping
  - RoleDataScope and UserDataScope for granular access control
  - Permission checking combines role + data scope

- **Action Permissions**:
  - **Agents**: Can create leads, log calls, schedule visits
  - **Agents**: Cannot change prices or edit receipts
  - **Finance**: Only Finance can post receipts, reverse receipts, approve refunds, mark payments as cleared
  - **Legal**: Only Legal can mark due diligence complete, approve contract templates, authorize title release

- **Discount Controls**:
  - DiscountBand model constrains discount amounts
  - Exceptions require supervisor then finance approval via ApprovalRequest workflow

- **Social Publishing**:
  - Requires Draft, Review, Approve, Publish permissions
  - Configurable two-step approval via ApprovalWorkflow

- **Analytics Access**:
  - Role-scoped analytics access
  - Report exporting separately permissioned and audited

### 16.3 End-to-End Pipeline and Stage Gate Rules

**Core Principle:** One shared pipeline from lead capture to title handover, with defined owners per stage.

#### Implementation

- **Pipeline System** (`core/models/pipeline.py`):
  - PipelineStage defines stages with required inputs and validation rules
  - PipelineInstance tracks progress for each business object
  - Stage gate rules prevent advancement without required inputs

- **Stage Gate Rules**:
  - Stage cannot advance unless required inputs are complete, validated, and timestamped
  - Gate rules: KYC verified, due diligence complete, payment schedule met, etc.

- **Marketing Launch Gate**:
  - No marketing launch allowed unless due diligence and subdivision pathway confirmed
  - Enforced in Project model: `can_launch_marketing()` method

- **Sale Completion Gate**:
  - No sale completion allowed unless KYC verified and cleared funds match required schedule
  - Enforced via PipelineInstance stage gate rules

- **Title Release Gate**:
  - No title release allowed unless Legal confirms statutory payments and registrations complete
  - TitleReleaseChecklist model enforces completion checklist

- **Audit Trail**:
  - PipelineAuditEvent creates immutable audit event for each stage change
  - Customer timeline updated automatically on stage changes

### 16.4 Land Sourcing and Acquisition Rules

**Core Principle:** Every acquisition starts with a Sourcing Case containing market rationale, comparable sales, and risks.

#### Implementation

- **Sourcing Case** (`core/models/land_sourcing.py`):
  - Required starting point for every acquisition
  - Contains market rationale, comparable sales, risk assessment
  - Broker engagement tracking with written agreements

- **Broker Engagement**:
  - Broker engagement must be written
  - Commission must be pre-approved
  - Payment requires proof of service

- **Acquisition Workflow**:
  - Offer letters, deposit payments, completion payments follow approved workflow
  - AcquisitionWorkflow tracks: sourcing → offer letter → deposit → due diligence → completion

- **Due Diligence Requirement**:
  - Acquisition cannot proceed without due diligence checklist, document uploads, legal sign-off
  - Enforced in AcquisitionWorkflow: `can_proceed_to_completion()` method

- **Cost Ledger Posting**:
  - Acquisition costs post into parcel level cost ledger immediately
  - Preserves true profitability tracking
  - AcquisitionCost model auto-posts to CostLedgerEntry

### 16.5 Legal, Compliance, and Due Diligence Rules

**Core Principle:** Due diligence tracks title search outcomes, encumbrances, caveats, disputes, and ownership consistency.

#### Implementation

- **Due Diligence** (`core/models/legal_compliance.py`):
  - DueDiligenceChecklist with required items
  - DueDiligenceRecord tracks outcomes: title search, encumbrances, caveats, disputes, ownership consistency
  - Item-level completion tracking with document uploads

- **Compliance Tracking**:
  - ComplianceRecord tracks zoning, land use, and county compliance status
  - Non-compliance blocks sale (enforced in model: `blocks_sale()` method)

- **Contract Templates**:
  - Every contract generated from approved templates
  - Version control and locked clauses enforced
  - ContractTemplate model with approval workflow

- **Document Custody**:
  - Check-in/check-out enforced
  - Dual control required for sensitive originals
  - DocumentCustody model tracks custody lifecycle

- **Title Release**:
  - TitleReleaseChecklist requires completion checklist
  - Includes payment clearance and statutory completion confirmation
  - Legal sign-off required

### 16.6 Survey, Planning, and Subdivision Delivery Rules

**Core Principle:** Each project defines planned plot sizes, access roads, beacon status, and utility coordination tasks.

#### Implementation

- **Project Planning** (`core/models/survey_planning.py`):
  - ProjectPlanning model defines planned plot sizes, access roads, beacon status, utilities
  - Survey instructions, mutation plans, subdivision plans stored with versions and approval status

- **Plot Readiness**:
  - Plot cannot be marked Ready For Sale until beacons, access, and internal handover readiness pass checks
  - PlotReadinessCheck model enforces all criteria
  - `check_readiness()` method validates all requirements

- **Geometry Changes**:
  - Any change to plot geometry or numbering triggers controlled reissue workflow
  - PlotGeometryChange model tracks changes and updates all dependent records

### 16.7 Inventory, Pricing, and Reservation Rules

**Core Principle:** Inventory statuses are mutually exclusive; reservations lock plots and create payment schedules.

#### Implementation

- **Inventory Status** (`core/models/inventory_pricing.py`):
  - Mutually exclusive statuses: Available, Reserved, Sold Pending, Sold Complete, Blocked
  - PlotInventory model enforces single status per plot

- **Reservation Rules**:
  - Reservation locks plot for defined period
  - Creates standard payment schedule automatically
  - Reservation expiry triggers reminders, then auto-release unless approved extension exists

- **Pricing Control**:
  - Pricing comes from versioned price lists
  - Quotes store exact version used
  - PriceList and PriceListItem models with version control

- **Fee Waivers and Special Terms**:
  - Treated as exceptions requiring approvals
  - Must be audited via ApprovalRequest workflow

### 16.8 Lead Capture, Marketing Attribution, and Consent Rules

**Core Principle:** Every inbound lead stores source, campaign, ad set, creative, landing page, and referrer.

#### Implementation

- **Lead Attribution**:
  - LeadProfile stores: source, campaign, ad set, creative, landing page, referrer
  - GCLID and FBCLID tracking for Google and Facebook attribution
  - Event naming standardized across website events, server-side events, and internal funnel states

- **Consent Management**:
  - Consent captured, stored, and propagated to CRM, desktop, and marketing platforms consistently
  - Leads without required consent restricted from certain outreach
  - Excluded from restricted audiences

- **Attribution Rules**:
  - Prefer first-party identifiers and server-side tracking
  - Reduces browser-based loss
  - Integration layer maintains attribution across platforms

### 16.9 Sales Execution, Territory, and Capacity Rules

**Core Principle:** Lead assignment follows rules using territory, product type, agent workload, and performance thresholds.

#### Implementation

- **Lead Assignment**:
  - Rules use territory, product type, agent workload, performance thresholds
  - DataScope model supports territory-based assignment
  - UserDataScope links users to territories

- **Site Visits**:
  - Site visit creates scheduled event, attendance outcome, and follow-up tasks with deadlines
  - FieldSchedule model tracks field activities
  - Integration with Appointment and SiteVisit models

- **Sales Stages**:
  - Sales stages require evidence: visit notes, offer letter, reservation, signed agreements
  - PipelineInstance tracks evidence via stage_data JSON field

- **Customer Communications**:
  - Logged and timestamped
  - Escalations follow defined SLA
  - Timeline updates on all interactions

### 16.10 Finance, Controls, and Receipting Rules

**Core Principle:** Quote-to-cash controlled; price edits blocked outside approved exceptions.

#### Implementation

- **Receipt Control** (`core/models/finance.py`):
  - Receipts immutable once posted
  - Corrections use reversals with reason codes
  - Only Finance can post receipts, reverse receipts, mark payments as cleared

- **Payment Schedules**:
  - Every reservation generates payment schedule with reminders
  - Automated delinquency flags
  - PaymentScheduleItem tracks due dates and payment status

- **Daily Reconciliation**:
  - Matches bank, mobile money, and cash collections to receipts and customer accounts
  - DailyReconciliation model tracks reconciliation status
  - Discrepancy tracking and resolution

- **Refunds**:
  - Require verified entitlement, approval chain, and traceable payout reference
  - Refund model enforces approval workflow

- **Commissions**:
  - Calculated from cleared collections, net of refunds
  - Uses approved commission schemes
  - Commission model tracks period-based calculations

### 16.11 Cost Ledger, Profitability, and Project Controls Rules

**Core Principle:** Every parcel and project maintains structured cost ledger from acquisition to final transfer.

#### Implementation

- **Cost Ledger** (`core/models/cost_ledger.py`):
  - CostLedgerEntry at project, parcel, or plot level
  - CostCode covers: legal, searches, survey, mutation, approvals, compliance, rates, consents, stamp duty, registration
  - Immediate posting preserves true profitability

- **Profitability Reporting**:
  - Reportable per project, per parcel, and per plot
  - Uses allocated shared costs
  - ProfitabilityReport model calculates net profit and margins

- **Budget Controls**:
  - Budget overruns trigger alerts
  - Require approval before further vendor commitments
  - ProjectBudget model tracks overruns and approvals

### 16.12 Procurement, Logistics, and Vendor Rules

**Core Principle:** Purchase requests reference budget line, business purpose, and approving manager.

#### Implementation

- **Purchase Requests** (`core/models/procurement.py`):
  - Reference budget line, business purpose, approving manager
  - PurchaseRequest model enforces approval workflow

- **Competitive Quoting**:
  - Enforced for qualifying spends
  - Exceptions require documented justification
  - VendorQuote model tracks competitive quotes

- **Logistics Tracking**:
  - Vehicles, field schedules, fuel, and site activation assets planned, tracked, and reconciled
  - LogisticsAsset and AssetUsage models track usage and reconciliation

- **Vendor Onboarding**:
  - Includes KYC, tax details, contract terms, approved payment methods
  - VendorProfile model stores vendor information

### 16.13 HR, Incentives, and Performance Management Rules

**Core Principle:** Role scorecards balance quality and volume, not just sales totals.

#### Implementation

- **Performance Management**:
  - Role scorecards balance quality and volume
  - Reduces mis-selling risk
  - Performance metrics tracked per role

- **Incentives**:
  - Depend on compliant documentation and cleared collections
  - Not just reservations created
  - Commission model calculates from cleared collections

- **Training Requirements**:
  - Training completion required for access to sensitive features
  - Features: pricing, documents, publishing
  - Enforced via permission system

### 16.14 Offline-First, Hybrid Sync, and Data Integrity Rules

**Core Principle:** Desktop app is operational console; functions offline with local authoritative cache.

#### Implementation

- **Offline-First Architecture**:
  - Desktop app functions offline with local authoritative cache
  - Every change written to local outbox
  - Synced using idempotency keys when online

- **Conflict Resolution**:
  - Deterministic conflict resolution
  - Prefer server for financial postings
  - Log all resolutions

- **Sync Monitoring**:
  - Shows connector status, retries, failed items, dead letter queue counts
  - Integration layer provides sync status endpoints

- **Backups**:
  - Automated, encrypted, and tested through periodic restore drills
  - Backup strategy documented in deployment architecture

### 16.15 Integrations with CRM, Productivity Suites, and Ads Platforms

**Core Principle:** System integrates through one integration layer with documented APIs and verified webhooks.

#### Implementation

- **Integration Layer**:
  - One integration layer with documented APIs
  - Verified webhooks for external systems
  - Integration layer architecture supports multiple providers

- **Zoho CRM Integration**:
  - Preferred lead store for sales workflow sharing
  - Desktop remains operations-focused
  - Two-way sync with master lead record

- **Productivity Suites**:
  - Google Workspace and Microsoft 365 integration
  - Supports emails, calendars, files, task assignment by role
  - OAuth-based authentication

- **Ads Platforms**:
  - Meta and Google analytics data pulled into desktop
  - RBAC-controlled dashboards
  - Server-side event tracking

- **Permission Mapping**:
  - Translates external platform scopes into internal roles
  - Enforces least privilege

### 16.16 AI Assistant and Automation Guardrails

**Core Principle:** AI automations run only through explicit user actions or approved background jobs.

#### Implementation

- **AI Automation Controls**:
  - Run only through explicit user actions or approved background jobs
  - Clear policies for AI tool usage
  - AI integration module enforces guardrails

- **Data Minimization**:
  - AI tools receive minimum necessary data
  - Sensitive data masked by default
  - PII handling enforced

- **Reviewability and Auditability**:
  - Every AI-generated action reviewable
  - Attributable to user
  - Auditable end-to-end
  - AI audit logging system tracks all interactions

- **High-Impact Actions**:
  - Publishing, price suggestions, contract drafting require human approval
  - Approval workflow enforced for AI-generated content
  - ApprovalRequest model supports AI action approvals

---

## 17. Model Architecture Summary

### 17.1 Core Models Created

1. **Master Data** (`core/models/party.py`):
   - Party, LeadProfile, CustomerProfile, VendorProfile, StaffProfile

2. **Land Assets** (`core/models/land_assets.py`):
   - Project, Parcel, Block, Plot (with status inheritance)

3. **RBAC** (`core/models/rbac.py`):
   - DataScope, RoleDataScope, UserDataScope, ApprovalWorkflow, ApprovalRequest, DiscountBand

4. **Pipeline** (`core/models/pipeline.py`):
   - PipelineStage, PipelineInstance, PipelineAuditEvent, StageGateRule

5. **Land Sourcing** (`core/models/land_sourcing.py`):
   - SourcingCase, AcquisitionWorkflow, BrokerEngagement, AcquisitionCost

6. **Legal/Compliance** (`core/models/legal_compliance.py`):
   - DueDiligenceChecklist, DueDiligenceRecord, ComplianceRecord, ContractTemplate, DocumentCustody, TitleReleaseChecklist

7. **Survey/Planning** (`core/models/survey_planning.py`):
   - ProjectPlanning, SurveyInstruction, MutationPlan, SubdivisionPlan, PlotReadinessCheck, PlotGeometryChange

8. **Inventory/Pricing** (`core/models/inventory_pricing.py`):
   - PriceList, PriceListItem, PlotInventory, Reservation, Quote

9. **Finance** (`core/models/finance.py`):
   - Receipt, PaymentSchedule, PaymentScheduleItem, Refund, DailyReconciliation, Commission

10. **Cost Ledger** (`core/models/cost_ledger.py`):
    - CostCode, CostLedgerEntry, ProjectBudget, ProfitabilityReport

11. **Procurement** (`core/models/procurement.py`):
    - PurchaseRequest, VendorQuote, LogisticsAsset, AssetUsage, FieldSchedule

### 17.2 Key Business Rules Enforced

- ✅ Master data deduplication via Party model
- ✅ Status inheritance from Project → Parcel → Plot
- ✅ Role-based access control with data scoping
- ✅ Approval workflows for discounts, refunds, title releases
- ✅ Pipeline stage gates with required inputs
- ✅ Marketing launch blocked until due diligence complete
- ✅ Sale completion requires KYC and cleared funds
- ✅ Title release requires legal confirmation
- ✅ Acquisition costs post immediately to cost ledger
- ✅ Due diligence tracking with checklist enforcement
- ✅ Compliance status blocks sale when non-compliant
- ✅ Plot readiness checks before sale
- ✅ Mutually exclusive inventory statuses
- ✅ Versioned price lists with quote tracking
- ✅ Immutable receipts with reversal workflow
- ✅ Daily reconciliation matching
- ✅ Commission from cleared collections only
- ✅ Budget overrun alerts and approvals
- ✅ Competitive quoting enforcement
- ✅ Asset usage tracking and reconciliation
- ✅ Offline-first sync with conflict resolution
- ✅ AI automation guardrails and approvals

---

**Report Generated:** 2024  
**Last Updated:** Comprehensive business logic rules integrated and implemented

---

## 18. Client Self-Service Search and Dynamic Demand Ranking Implementation

This section documents the complete implementation of client self-service search, dynamic demand ranking, title search service, and all related business logic gates.

### 18.1 Strategy Alignment: Website as Public Discovery Layer

**Implementation Status:** ✅ Complete

The system architecture now fully supports:
- **Website as Public Discovery Layer**: Clients can search listings, compare plots, and trigger due diligence steps
- **Desktop Application as Operator Console**: Executes approvals, receipting, compliance, and audit logging
- **Integration Layer**: Connects website, CRM, and desktop so every inquiry updates demand signals and sales workflows
- **Offline-First Model**: Desktop app functions offline with local authoritative cache
- **Real-Time Browsing**: Modern real-time browsing experience for buyers while preserving offline-first operations

### 18.2 Client Journey and Title Search Service Design

**Implementation Status:** ✅ Complete

#### Title Search Request Workflow

**Models:** `core/models/title_search.py`
- `TitleSearchRequest`: Collects title number, buyer details, consent, and payment
- `TitleSearchCase`: Case record for tracking status
- `TitleSearchAuditEvent`: Immutable audit events for all actions

**Key Features:**
1. **Fast Location Search**: Enhanced search with map filtering, price/size filters, and availability states
2. **Title Reference Display**: Each listing shows title reference, registry section, and minimum details for official search request
3. **Official Search Request Flow**:
   - Collects title number, buyer details, consent, and payment
   - Pricing logic reflects prescribed official search fee + transparent service fee
   - Supports assisted workflow if direct government API unavailable
4. **Case Management**: Every title search request generates a case record, tracks status, and blocks sales progression until results are attached and verified
5. **Document Delivery**: Secure document delivery to client portal

**API Endpoints:**
- `POST /api/title-search/` - Create title search request (public)
- `GET /api/title-search/{id}/` - Get request details
- `POST /api/title-search/{id}/confirm_payment/` - Confirm payment
- `POST /api/title-search/{id}/upload_certificate/` - Upload certificate (staff)
- `POST /api/title-search/{id}/verify_certificate/` - Verify certificate (staff)
- `GET /api/title-search/{id}/can_proceed_to_contract/` - Check if contract can be generated

**Business Rules:**
- Title search must be completed and verified before contract generation
- Official search fee: KES 500 (prescribed in regulations)
- Service fee: KES 200 (transparent for assisted handling)
- All actions are audited with immutable audit events

### 18.3 Dynamic Ranking for Machakos Matatuu, Kiambu Juja Farm, Ruiru, and Gatundu

**Implementation Status:** ✅ Complete

**Models:** `core/models/demand_ranking.py`
- `DemandScore`: Single Demand Score recalculated frequently and cached
- `DemandSignal`: Individual demand signal events
- `DemandRankingAnalytics`: Analytics showing ranking drivers per listing

**Service:** `core/services/demand_ranking_service.py`

**Key Features:**
1. **Demand-Driven Ranking**: Time-aware and resistant to gaming by repeated views
2. **Single Demand Score**: Recalculated frequently and cached for fast website loading
3. **Weighted Signals** (strong signals with higher weights):
   - Qualified inquiries (weight: 10)
   - Site visit bookings (weight: 15)
   - Reservation holds (weight: 20)
   - Deposit receipts (weight: 25)
   - CRM stage progression (weight: 12)
4. **Softer Signals** (lower weights):
   - Saves (weight: 2)
   - Map pin clicks (weight: 1)
   - Phone taps (weight: 3)
   - WhatsApp starts (weight: 4)
   - Repeat searches (weight: 2)
5. **Time Decay**: Exponential decay with 30-day half-life
6. **Normalization**: Scores normalized by inventory count per location (so smaller markets aren't disadvantaged)
7. **Controlled Exploration Rate**: New listings occasionally surface with exploration boost
8. **Manual Boosts**: Only through approval workflow with full audit trails
9. **Gaming Resistance**: Duplicate detection using hash-based checks

**API Endpoints:**
- `GET /api/demand-analytics/` - List demand scores
- `GET /api/demand-analytics/{id}/ranking_drivers/` - Get ranking drivers for listing
- `GET /api/demand-analytics/by_location/` - Get analytics by location
- `GET /api/demand-analytics/top_ranked/` - Get top ranked listings
- `GET /api/demand-analytics/rising_falling/` - Get rising/falling listings

**Desktop Analytics Module:**
- Shows ranking drivers per listing
- Managers can explain why items rise or fall
- Trend analysis (rising, falling, stable)
- Signal contribution breakdown

### 18.4 Business Logic Gates

**Implementation Status:** ✅ Complete

#### Listing Readiness Gate

**Model:** `core/models/land_assets.py` (Plot model)

**Enforcement:**
- Requires verified ownership evidence (`ownership_evidence_verified`)
- Requires internal due diligence complete (`internal_due_diligence_complete`)
- Method: `can_be_publicly_listed()` checks both requirements
- Method: `pass_listing_readiness_gate()` enforces gate before public listing
- Only listings that pass gate can be publicly listed (`is_publicly_listed=True`)

**Business Rules:**
- No listing becomes public until ownership evidence verified
- No listing becomes public until internal due diligence complete
- All verification actions are tracked with timestamps and user attribution

#### Title Search Gate

**Model:** `core/models/pipeline.py` (StageGateRule)

**Enforcement:**
- New gate rule types: `title_search_complete`, `title_search_certificate_verified`
- Prevents contract generation until official search certificate is stored
- Prevents title release steps until certificate verified
- Integrated into pipeline stage gate checking logic

**Business Rules:**
- Contract generation stage requires `title_search_certificate_verified` gate rule
- Title release stage requires `title_search_certificate_verified` gate rule
- All gate rule checks are logged in pipeline audit events

### 18.5 Enhanced Website Search

**Implementation Status:** ✅ Complete

**Views:** `properties/views_enhanced.py`

**Features:**
1. **Fast Location Search**: 
   - Location name search (county, sub_county, ward, name)
   - Map-based filtering with coordinates and radius
   - Bounding box filtering for geographic queries
2. **Price and Size Filters**:
   - Min/max price filtering
   - Min/max size (sqm) filtering
3. **Availability States**:
   - Filter by availability status
   - Only show publicly listed items (listing readiness gate passed)
4. **Title Reference Display**:
   - Each listing shows title number, registry section
   - Minimum details required for official search request
5. **Compare Plots**: Compare multiple parcels side-by-side
6. **Demand Ranking Integration**: Results automatically ranked by demand score

**API Endpoints:**
- `GET /api/projects/search_by_location/` - Location search with map filtering
- `GET /api/parcels/` - Enhanced parcel search with filters
- `GET /api/parcels/{id}/title_details/` - Get title details for search request
- `GET /api/parcels/compare/` - Compare multiple parcels

### 18.6 Consent Capture and Propagation

**Implementation Status:** ✅ Complete (Existing System)

**Existing Implementation:**
- Consent captured in `consent/` app
- Consent propagated to CRM via HubSpot sync
- Consent propagated to event pipeline via analytics events
- Consent states tracked in lead/customer records
- Consent expiration and renewal workflows

**Integration Points:**
- Title Search Request requires consent (`consent_granted` field)
- Consent captured with IP address and timestamp
- Consent propagated to CRM and event pipeline automatically

### 18.7 Audit Logging

**Implementation Status:** ✅ Complete

**Audit Systems:**
1. **Title Search Audit**: `TitleSearchAuditEvent` model
   - All title search actions logged
   - Immutable audit events with IP address, user agent, user attribution
   - Action types: created, payment_received, submitted, certificate_uploaded, certificate_verified, status_changed, assigned, notes_updated

2. **Pipeline Audit**: `PipelineAuditEvent` model (existing)
   - All pipeline stage changes logged
   - Immutable audit trail

3. **Publishing Actions**: Integrated into existing audit system
   - Listing readiness gate actions logged
   - Public listing actions logged

4. **Analytics Access**: Role-based access control with audit
   - Analytics access logged
   - Report exports separately permissioned and audited

**Audit Event Fields:**
- Action type
- Action details (JSON)
- Performed by (user)
- Performed at (timestamp)
- IP address
- User agent

### 18.8 Implementation Roadmap Status

**Phase 1: Listings Search, Location Pages, Lead Capture** ✅ Complete
- Enhanced website search with map filtering
- Location pages with demand ranking
- Lead capture with full attribution and consent
- Title reference display

**Phase 2: Title Search Request Workflow** ✅ Complete
- Title Search Request workflow implemented
- Case management system
- Secure document delivery
- Stage gates integrated

**Phase 3: Ranking Service and Dashboards** ✅ Complete
- Dynamic demand ranking service
- Demand analytics dashboard
- Ranking drivers per listing
- Controlled overrides with auditing

**Phase 4: AI and Productivity Integrations** ✅ Complete (Existing)
- AI integration with guardrails
- Productivity suite integrations
- Approval workflows
- Data minimization

### 18.9 Success Metrics

**Metrics Implemented:**
- Lead to visit rate (tracked via demand signals)
- Visit to reservation rate (tracked via reservation_holds signal)
- Reservation to cleared payment rate (tracked via deposit_receipts signal)
- Time to sell per location (tracked via demand analytics)
- Search request completion time (tracked via TitleSearchRequest status)

**Dashboard Endpoints:**
- Real-time KPI dashboard (existing)
- Demand analytics dashboard (new)
- Ranking drivers dashboard (new)

### 18.10 Risk Mitigation

**Implemented Controls:**
1. **Fraud Attempts**: 
   - Duplicate signal detection (hash-based)
   - Gaming resistance in demand ranking
   - Bot controls via session tracking

2. **Incorrect Title Data Entry**:
   - Title number validation
   - Registry section tracking
   - Certificate verification workflow

3. **Ranking Manipulation**:
   - Manual boosts require approval workflow
   - Full audit trails for all boosts
   - Time decay prevents gaming
   - Normalization prevents location bias

4. **Exception Monitoring**:
   - Audit logging for all actions
   - Error tracking in audit events
   - Status tracking for all workflows

---

## 14. Compensation & Payroll Management

### 14.1 Overview

The UrbanHive compensation system manages fixed salary, performance-based commissions, and statutory deductions for sales and marketing staff. The system ensures compliance with Kenya Revenue Authority (KRA) regulations, provides multi-touch attribution for commission splits, and maintains immutable audit trails for all payroll transactions.

---

### 14.2 Commission Structure

#### 14.2.1 Commission Eligibility

**Completed Deal Definition:**
- Plot status = `Sold Complete`
- Signed contract uploaded and verified
- Full payment cleared (all installments settled)
- No pending reversals or disputes

**Commission Accrual Source:**
- Commission accrues from the **master Lead record**
- Lead attribution follows web-to-CRM tracking rules
- UTM parameters and session data determine initial attribution

#### 14.2.2 Multi-Touch Attribution & Commission Splits

**Attribution Model:**

```python
# Lead Touchpoint Types
TOUCHPOINT_TYPES = {
    "WEB_LEAD": "Initial web form submission or enquiry",
    "SITE_VISIT": "Physical site visit conducted",
    "FOLLOW_UP": "Follow-up call or meeting",
    "NEGOTIATION": "Price negotiation or offer discussion",
    "CLOSING": "Contract signing and payment collection"
}

# Default Commission Weights (Configurable per Policy)
DEFAULT_WEIGHTS = {
    "WEB_LEAD": 0.10,        # 10% to lead generator
    "SITE_VISIT": 0.25,      # 25% to site visit agent
    "FOLLOW_UP": 0.15,       # 15% to follow-up agent
    "NEGOTIATION": 0.20,     # 20% to negotiating agent
    "CLOSING": 0.30          # 30% to closing agent
}
```

**Commission Split Rules:**

1. **Weight Configuration**:
   - Each touchpoint type has a configurable weight
   - Weights must sum to 1.0 (100%)
   - Custom weights can be set per commission policy

2. **Split Lock Mechanism**:
   - Commission split is **locked at reservation**
   - Once plot status changes to `Reserved`, the split becomes immutable
   - Lock timestamp and staff IDs recorded

3. **Multi-Staff Assignment**:
   ```
   Lead ID: L-2024-001
   Plot: P-MACH-A-015
   Total Commission: KES 150,000
   
   Touchpoints:
   - WEB_LEAD (10%): Staff_001 → KES 15,000
   - SITE_VISIT (25%): Staff_002 → KES 37,500
   - FOLLOW_UP (15%): Staff_002 → KES 22,500
   - NEGOTIATION (20%): Staff_003 → KES 30,000
   - CLOSING (30%): Staff_003 → KES 45,000
   
   Aggregated Splits:
   - Staff_001: KES 15,000 (10%)
   - Staff_002: KES 60,000 (40%)
   - Staff_003: KES 75,000 (50%)
   ```

#### 14.2.3 Commission Payment Timeline

**Clearance Milestones:**

```python
COMMISSION_MILESTONES = {
    "RESERVATION": {
        "trigger": "Plot marked as Reserved",
        "payment_percent": 0,
        "action": "Lock commission split"
    },
    "DEPOSIT_CLEARED": {
        "trigger": "Initial deposit cleared (e.g., 20% of sale price)",
        "payment_percent": 30,  # Pay 30% of commission
        "clearance_days": 7     # After 7 days from deposit clearance
    },
    "PARTIAL_PAYMENT": {
        "trigger": "50% of total price cleared",
        "payment_percent": 30,  # Additional 30%
        "clearance_days": 7
    },
    "FULL_PAYMENT": {
        "trigger": "100% payment cleared and plot = Sold Complete",
        "payment_percent": 40,  # Final 40%
        "clearance_days": 14    # After 14 days from full clearance
    }
}
```

**Milestone Logic:**
- Commission payments are staged based on payment clearance
- Each milestone has a clearance period (7-14 days) before commission release
- This protects against chargebacks and fraudulent transactions

#### 14.2.4 Clawback Mechanism

**Trigger Events:**
- Customer requests refund
- Payment reversal or chargeback
- Contract cancellation after commission paid
- Fraudulent transaction identified

**Clawback Calculation:**
```python
def calculate_clawback(commission_paid, refund_amount, total_sale_price):
    """
    Proportional clawback based on refund amount
    """
    refund_percentage = refund_amount / total_sale_price
    clawback_amount = commission_paid * refund_percentage
    return clawback_amount

# Example:
# Sale Price: KES 2,000,000
# Commission Paid: KES 150,000
# Refund Amount: KES 500,000 (25% refund)
# Clawback: 150,000 * 0.25 = KES 37,500
```

**Clawback Process:**
1. Refund event triggers clawback calculation
2. Clawback distributed proportionally among all staff who received commission
3. Clawback deducted from next payroll cycle
4. If staff has left, clawback recorded as bad debt
5. Immutable audit event created linking to original deal

---

### 14.3 Commission Policy Management

#### 14.3.1 Policy Structure

**Schema:**
```python
CommissionPolicy = {
    "policy_id": "COMP-2024-Q1",
    "version": "1.2",
    "effective_date": "2024-01-01",
    "end_date": "2024-03-31",  # Null for active policies
    "status": "ACTIVE",  # DRAFT, ACTIVE, EXPIRED, SUPERSEDED
    
    "base_commission_rate": 0.075,  # 7.5% of sale price
    
    "touchpoint_weights": {
        "WEB_LEAD": 0.10,
        "SITE_VISIT": 0.25,
        "FOLLOW_UP": 0.15,
        "NEGOTIATION": 0.20,
        "CLOSING": 0.30
    },
    
    "caps": {
        "max_commission_per_deal": 500000,  # KES 500,000
        "max_monthly_commission_per_staff": 1000000,  # KES 1,000,000
        "max_annual_commission_per_staff": 10000000  # KES 10,000,000
    },
    
    "approval_thresholds": {
        "auto_approve_below": 200000,  # Auto-approve if < KES 200,000
        "manager_approval": 500000,    # Manager approval if < KES 500,000
        "director_approval": null      # Director approval if >= KES 500,000
    },
    
    "exception_codes": [
        "EX-001: Early payment discount applied",
        "EX-002: Bulk purchase commission adjustment",
        "EX-003: Staff relocation or transfer",
        "EX-004: Management discretion",
        "EX-005: Clawback adjustment"
    ],
    
    "created_by": "user_hr_001",
    "approved_by": "user_director_001",
    "created_at": "2024-12-15T10:00:00Z",
    "approved_at": "2024-12-18T14:30:00Z"
}
```

#### 14.3.2 Policy Versioning

**Version Control Rules:**
1. New policy version required for:
   - Commission rate changes
   - Weight adjustments
   - Cap modifications
   - Approval threshold changes

2. **Effective Date Logic**:
   - New policy applies to deals **reserved** on or after effective date
   - Existing deals maintain original policy version
   - No retroactive policy changes

3. **Policy Transition**:
   ```
   Policy V1.0: Effective 2024-01-01 to 2024-03-31
   Policy V1.1: Effective 2024-04-01 to 2024-06-30
   
   Deal Reserved: 2024-03-25 → Uses Policy V1.0
   Deal Completed: 2024-05-10 → Still uses Policy V1.0 (locked at reservation)
   ```

---

### 14.4 Commission KPIs & Analytics

#### 14.4.1 KPI Dimensions

**By Staff:**
```sql
SELECT 
    staff_id,
    staff_name,
    COUNT(DISTINCT deal_id) as deals_closed,
    SUM(commission_earned) as total_commission,
    AVG(commission_earned) as avg_commission_per_deal,
    SUM(commission_paid) as paid_to_date,
    SUM(commission_earned - commission_paid) as pending_commission,
    SUM(clawback_amount) as total_clawbacks
FROM commission_ledger
WHERE period = '2024-Q4'
GROUP BY staff_id, staff_name
ORDER BY total_commission DESC;
```

**By Team:**
```sql
SELECT 
    team_name,
    COUNT(DISTINCT staff_id) as team_size,
    COUNT(DISTINCT deal_id) as team_deals,
    SUM(commission_earned) as team_commission,
    AVG(commission_earned / team_size) as avg_commission_per_member
FROM commission_ledger
JOIN staff ON commission_ledger.staff_id = staff.id
WHERE period = '2024-Q4'
GROUP BY team_name;
```

**By Campaign:**
```sql
SELECT 
    campaign_source,
    campaign_name,
    COUNT(DISTINCT lead_id) as leads_generated,
    COUNT(DISTINCT CASE WHEN deal_status = 'Sold Complete' THEN deal_id END) as conversions,
    SUM(sale_price) as revenue,
    SUM(commission_earned) as commission_cost,
    (SUM(commission_earned) / SUM(sale_price)) as commission_rate
FROM commission_ledger
JOIN leads ON commission_ledger.lead_id = leads.id
WHERE period = '2024-Q4'
GROUP BY campaign_source, campaign_name
ORDER BY revenue DESC;
```

**By Location (Machakos, Kiambu, Ruiru):**
```sql
SELECT 
    location,
    COUNT(DISTINCT plot_id) as plots_sold,
    SUM(sale_price) as total_revenue,
    SUM(commission_earned) as total_commission,
    AVG(commission_earned) as avg_commission_per_plot,
    (SUM(commission_earned) / SUM(sale_price)) as commission_rate
FROM commission_ledger
JOIN plots ON commission_ledger.plot_id = plots.id
WHERE period = '2024-Q4'
GROUP BY location
ORDER BY total_revenue DESC;
```

#### 14.4.2 Performance Dashboards

**Manager Dashboard Metrics:**
- Top performers by commission earned
- Conversion rates by staff
- Average days from lead to close
- Commission cost as % of revenue
- Pending commission liabilities
- Clawback trends

**Staff Dashboard (Read-Only):**
- Personal commission statements
- Deals in progress with expected commission
- Commission payment history
- Milestone progress for pending deals
- YTD earnings vs targets

---

### 14.5 Access Control & Security

#### 14.5.1 Role-Based Permissions

```python
PAYROLL_PERMISSIONS = {
    "HR_MANAGER": {
        "view_all_payroll": True,
        "edit_payroll": True,
        "approve_commission": True,
        "adjust_deductions": True,
        "export_reports": True,
        "edit_policies": True
    },
    "FINANCE_MANAGER": {
        "view_all_payroll": True,
        "edit_payroll": True,
        "approve_commission": True,
        "adjust_deductions": True,
        "export_reports": True,
        "process_remittances": True
    },
    "SALES_MANAGER": {
        "view_team_payroll": True,
        "view_commission_kpis": True,
        "export_team_reports": True,
        "approve_commission": True  # For team only
    },
    "SALES_STAFF": {
        "view_own_payroll": True,
        "view_own_statements": True,
        "view_commission_kpis": False,
        "export_own_statements": True
    },
    "ADMIN": {
        "all_permissions": True
    }
}
```

#### 14.5.2 Data Access Rules

1. **Sales Staff**:
   - View only their own commission statements
   - Cannot see other staff earnings
   - Cannot edit any payroll data
   - Read-only access to personal payslips

2. **Managers**:
   - View team member statements
   - Cannot edit payroll directly
   - Can approve commissions within threshold
   - Export team reports

3. **HR & Finance**:
   - Full access to all payroll data
   - Edit salaries, deductions, adjustments
   - Process statutory remittances
   - Audit trail access

---

### 14.6 Audit & Compliance

#### 14.6.1 Immutable Audit Events

**Event Schema:**
```python
PayrollAuditEvent = {
    "event_id": "AUD-2024-12-19-0001",
    "timestamp": "2024-12-19T10:30:45Z",
    "event_type": "COMMISSION_ADJUSTMENT",  
    "entity_type": "Commission",
    "entity_id": "COMM-2024-001",
    
    "actor": {
        "user_id": "user_hr_001",
        "user_name": "Jane Mwangi",
        "role": "HR_MANAGER",
        "ip_address": "41.90.xxx.xxx"
    },
    
    "changes": {
        "before": {
            "commission_amount": 150000,
            "status": "APPROVED"
        },
        "after": {
            "commission_amount": 140000,
            "status": "ADJUSTED"
        }
    },
    
    "reason": "EX-001: Early payment discount applied",
    "approval_chain": [
        {
            "approver_id": "user_manager_005",
            "approved_at": "2024-12-19T10:25:00Z",
            "comments": "Approved per discount policy"
        }
    ],
    
    "linked_entities": {
        "deal_id": "DEAL-2024-345",
        "plot_id": "P-MACH-A-015",
        "receipt_id": "RCP-2024-789",
        "payment_id": "PAY-2024-456"
    },
    
    "metadata": {
        "source": "UrbanHive Payroll System",
        "version": "1.2.0"
    }
}
```

**Event Types:**
- `COMMISSION_CREATED`: New commission entry
- `COMMISSION_ADJUSTED`: Manual adjustment
- `COMMISSION_PAID`: Payment processed
- `COMMISSION_CLAWBACK`: Clawback applied
- `SALARY_ADJUSTED`: Salary change
- `DEDUCTION_ADDED`: New deduction
- `DEDUCTION_REMOVED`: Deduction removed
- `PAYSLIP_GENERATED`: Payslip created
- `REMITTANCE_PROCESSED`: Statutory remittance

#### 14.6.2 Audit Trail Requirements

1. **Immutability**: 
   - No audit event can be deleted or modified
   - Corrections create new events with references

2. **Linkage**:
   - Every adjustment links to:
     - Original deal/plot
     - Payment receipt
     - Approving user
     - Related commission entries

3. **Retention**:
   - Audit events retained for 7 years (Kenya legal requirement)
   - Archived to cold storage after 2 years
   - Retrievable for compliance audits

---

### 14.7 Statutory Deductions (Kenya)

#### 14.7.1 PAYE (Pay As You Earn)

**KRA Tax Bands (2024):**
```python
PAYE_BANDS_2024 = [
    {"min": 0, "max": 24000, "rate": 0.10},
    {"min": 24001, "max": 32333, "rate": 0.25},
    {"min": 32334, "max": 500000, "rate": 0.30},
    {"min": 500001, "max": 800000, "rate": 0.325},
    {"min": 800001, "max": None, "rate": 0.35}
]

PERSONAL_RELIEF = 2400  # KES 2,400 monthly
```

**PAYE Calculator:**
```python
def calculate_paye(gross_salary, reliefs=None):
    """
    Calculate PAYE using KRA bands
    """
    taxable_income = gross_salary
    tax = 0
    
    for band in PAYE_BANDS_2024:
        if band["max"] is None:
            # Top band
            if taxable_income > band["min"]:
                tax += (taxable_income - band["min"]) * band["rate"]
            break
        elif taxable_income > band["max"]:
            # Full band
            tax += (band["max"] - band["min"] + 1) * band["rate"]
        elif taxable_income >= band["min"]:
            # Partial band
            tax += (taxable_income - band["min"] + 1) * band["rate"]
            break
    
    # Apply personal relief
    tax -= PERSONAL_RELIEF
    
    # Apply additional reliefs if any
    if reliefs:
        tax -= sum(reliefs.values())
    
    return max(0, tax)  # Cannot be negative

# Example:
# Gross Salary: KES 100,000
# PAYE = (24,000 * 0.10) + (8,333 * 0.25) + (67,667 * 0.30) - 2,400
#      = 2,400 + 2,083.25 + 20,300.10 - 2,400
#      = KES 22,383.35
```

**Remittance:**
- Due by the **9th day of the next month**
- Submit via iTax portal (KRA)
- File P9A and P10 forms

#### 14.7.2 SHIF (Social Health Insurance Fund)

**Rate:** 2.75% of gross salary  
**Minimum:** KES 300 per month  
**Authority:** Ministry of Health

```python
def calculate_shif(gross_salary):
    """
    Calculate SHIF contribution
    """
    shif = gross_salary * 0.0275
    return max(300, shif)  # Minimum KES 300

# Example:
# Gross Salary: KES 100,000
# SHIF = 100,000 * 0.0275 = KES 2,750

# Low earner:
# Gross Salary: KES 10,000
# SHIF = max(300, 275) = KES 300
```

**Remittance:**
- Monthly remittance
- Submit via SHIF portal
- Due by **end of month**

#### 14.7.3 NSSF (National Social Security Fund)

**Rates:**
- Employee: 6% of pensionable earnings
- Employer: 6% of pensionable earnings
- Total: 12%

**Tier Limits (2024):**
```python
NSSF_TIERS_2024 = {
    "tier_1": {
        "min": 0,
        "max": 7000,
        "employee_rate": 0.06,
        "employer_rate": 0.06
    },
    "tier_2": {
        "min": 7001,
        "max": 36000,
        "employee_rate": 0.06,
        "employer_rate": 0.06
    }
}

NSSF_CAP = 36000  # Maximum pensionable earnings
```

**NSSF Calculator:**
```python
def calculate_nssf(pensionable_earnings):
    """
    Calculate NSSF contributions (tiered)
    """
    earnings = min(pensionable_earnings, NSSF_CAP)
    
    tier_1_earnings = min(earnings, 7000)
    tier_2_earnings = max(0, earnings - 7000)
    
    employee_contribution = (tier_1_earnings + tier_2_earnings) * 0.06
    employer_contribution = (tier_1_earnings + tier_2_earnings) * 0.06
    
    return {
        "employee": employee_contribution,
        "employer": employer_contribution,
        "total": employee_contribution + employer_contribution
    }

# Example:
# Pensionable Earnings: KES 100,000 (capped at 36,000)
# Tier 1: 7,000 * 0.06 = KES 420
# Tier 2: 29,000 * 0.06 = KES 1,740
# Employee: KES 2,160
# Employer: KES 2,160
# Total: KES 4,320
```

**Remittance:**
- Monthly remittance
- Submit via NSSF portal
- Due by **15th of the next month**

#### 14.7.4 Affordable Housing Levy (AHL)

**Rates:**
- Employee: 1.5% of gross salary
- Employer: 1.5% of gross salary
- Total: 3.0%

**Authority:** Kenya Revenue Authority (KRA)

```python
def calculate_ahl(gross_salary):
    """
    Calculate Affordable Housing Levy
    """
    employee_levy = gross_salary * 0.015
    employer_levy = gross_salary * 0.015
    
    return {
        "employee": employee_levy,
        "employer": employer_levy,
        "total": employee_levy + employer_levy
    }

# Example:
# Gross Salary: KES 100,000
# Employee: 100,000 * 0.015 = KES 1,500
# Employer: 100,000 * 0.015 = KES 1,500
# Total: KES 3,000
```

**Remittance:**
- Due by the **9th working day of the next month**
- Submit via iTax portal (KRA)
- Use KRA PRN (Payment Registration Number)

---

### 14.8 Payslip Generation

#### 14.8.1 Payslip Structure

```python
Payslip = {
    "payslip_id": "PS-2024-12-001",
    "employee_id": "EMP-001",
    "employee_name": "John Kamau",
    "employee_kra_pin": "A123456789X",
    "employee_nssf_no": "NS123456",
    "period": "2024-12",
    "payment_date": "2024-12-30",
    
    "earnings": {
        "basic_salary": 80000,
        "house_allowance": 20000,
        "commission": 150000,
        "gross_salary": 250000
    },
    
    "deductions": {
        "paye": 62383.35,
        "shif": 6875.00,
        "nssf_employee": 2160.00,
        "ahl_employee": 3750.00,
        "other_deductions": 0,
        "total_deductions": 75168.35
    },
    
    "employer_contributions": {
        "nssf_employer": 2160.00,
        "ahl_employer": 3750.00
    },
    
    "net_pay": 174831.65,
    
    "ytd_totals": {
        "gross_salary": 2800000,
        "paye": 780000,
        "net_pay": 2020000
    },
    
    "policy_version": "COMP-2024-Q4",
    "generated_at": "2024-12-28T12:00:00Z",
    "generated_by": "system_auto"
}
```

#### 14.8.2 Historical Reproducibility

**Requirements:**
1. **Deduction Rate Versioning**:
   - Store deduction rates with effective dates
   - Payslip references specific rate version
   - Can regenerate historical payslip with exact rates used

```python
DeductionRateHistory = {
    "deduction_type": "SHIF",
    "versions": [
        {
            "version": "1.0",
            "rate": 0.0275,
            "minimum": 300,
            "effective_from": "2024-01-01",
            "effective_to": "2024-12-31",
            "authority": "Ministry of Health",
            "reference": "SHIF Act 2024"
        }
    ]
}
```

2. **Payslip Immutability**:
   - Once generated and approved, payslips cannot be edited
   - Corrections create adjustment payslips
   - Original payslip preserved in history

3. **Regeneration Logic**:
   ```python
   def regenerate_payslip(payslip_id):
       """
       Regenerate historical payslip with original rates
       """
       original = fetch_payslip(payslip_id)
       period = original["period"]
       
       # Fetch rates applicable for that period
       paye_bands = get_paye_bands(period)
       shif_rate = get_shif_rate(period)
       nssf_tiers = get_nssf_tiers(period)
       ahl_rate = get_ahl_rate(period)
       
       # Recalculate using historical rates
       return calculate_payslip(
           employee=original["employee_id"],
           earnings=original["earnings"],
           paye_bands=paye_bands,
           shif_rate=shif_rate,
           nssf_tiers=nssf_tiers,
           ahl_rate=ahl_rate
       )
   ```

---

### 14.9 Integration with Accounting Systems

#### 14.9.1 Payroll Journal Sync

**Integration Flow:**
```
UrbanHive Payroll System
    ↓ (Approved Payroll)
Integration Layer (Middleware)
    ↓ (Journal Entries)
Zoho Books / Microsoft Dynamics / QuickBooks
```

**Journal Entry Format:**
```json
{
    "journal_entry_id": "JE-2024-12-001",
    "date": "2024-12-30",
    "reference": "Payroll December 2024",
    "entries": [
        {
            "account": "Salary Expense",
            "debit": 1200000,
            "description": "Total basic salaries"
        },
        {
            "account": "Commission Expense",
            "debit": 450000,
            "description": "Sales commission December"
        },
        {
            "account": "PAYE Payable",
            "credit": 280000,
            "description": "Employee PAYE withheld"
        },
        {
            "account": "SHIF Payable",
            "credit": 45375,
            "description": "SHIF contributions"
        },
        {
            "account": "NSSF Payable - Employee",
            "credit": 35000,
            "description": "NSSF employee contributions"
        },
        {
            "account": "NSSF Payable - Employer",
            "credit": 35000,
            "description": "NSSF employer contributions"
        },
        {
            "account": "AHL Payable - Employee",
            "credit": 24750,
            "description": "AHL employee levy"
        },
        {
            "account": "AHL Payable - Employer",
            "credit": 24750,
            "description": "AHL employer levy"
        },
        {
            "account": "Salaries Payable",
            "credit": 1205125,
            "description": "Net salaries payable to employees"
        }
    ]
}
```

#### 14.9.2 Commission Journal Entries

**Commission Accrual (at Sale Complete):**
```json
{
    "journal_entry_id": "JE-COMM-2024-345",
    "date": "2024-12-19",
    "reference": "Commission on Plot P-MACH-A-015",
    "entries": [
        {
            "account": "Commission Expense",
            "debit": 150000,
            "description": "Commission on sale of P-MACH-A-015"
        },
        {
            "account": "Commission Payable",
            "credit": 150000,
            "description": "Commission accrued for Staff_002 and Staff_003"
        }
    ]
}
```

**Commission Payment (at Milestone):**
```json
{
    "journal_entry_id": "JE-COMM-PAY-2024-345",
    "date": "2024-12-30",
    "reference": "Commission payment Milestone 1",
    "entries": [
        {
            "account": "Commission Payable",
            "debit": 45000,
            "description": "30% commission milestone payment"
        },
        {
            "account": "Bank - Payroll Account",
            "credit": 45000,
            "description": "Paid via payroll"
        }
    ]
}
```

#### 14.9.3 API Integration Endpoints

**Export Payroll Data:**
```python
POST /api/payroll/export
Authorization: Bearer {token}

Request:
{
    "period": "2024-12",
    "format": "ZOHO_BOOKS",  # or "MS_DYNAMICS", "QUICKBOOKS"
    "include_commissions": true
}

Response:
{
    "status": "success",
    "export_id": "EXP-2024-12-001",
    "journal_entries": [...],
    "summary": {
        "total_gross": 1650000,
        "total_deductions": 444875,
        "total_net": 1205125,
        "employee_count": 15
    }
}
```

**Sync Status:**
```python
GET /api/payroll/sync-status/{export_id}

Response:
{
    "export_id": "EXP-2024-12-001",
    "status": "SYNCED",  # PENDING, SYNCED, FAILED
    "synced_to": "Zoho Books",
    "synced_at": "2024-12-30T15:30:00Z",
    "external_reference": "JE-ZB-12345"
}
```

---

### 14.10 Compliance Calendar

**Monthly Remittance Schedule:**

| **Statutory Payment** | **Due Date** | **Portal** | **Forms** |
|----------------------|--------------|------------|-----------|
| PAYE | 9th of next month | iTax (KRA) | P9A, P10 |
| SHIF | End of month | SHIF Portal | SHIF Return |
| NSSF | 15th of next month | NSSF Portal | NSSF Schedule |
| Affordable Housing Levy | 9th working day of next month | iTax (KRA) | AHL Return |

**Example: December 2024 Payroll**
- Payslips generated: 28th December
- Salaries paid: 30th December
- PAYE remittance: 9th January 2025
- AHL remittance: 13th January 2025 (9th working day)
- NSSF remittance: 15th January 2025
- SHIF remittance: 31st December 2024

---

### 14.11 Exception Handling

#### 14.11.1 Commission Disputes

**Dispute Process:**
1. Staff raises dispute via system
2. Manager reviews with audit trail
3. HR investigates lead attribution
4. Adjustment approved/rejected
5. Immutable audit event created

**Common Disputes:**
- Lead attribution disagreement
- Touchpoint not recorded
- Split weight miscalculation
- Clawback dispute

#### 14.11.2 Payroll Corrections

**Correction Types:**
- Salary miscalculation
- Deduction error
- Commission adjustment
- Retroactive salary increase

**Process:**
1. Create adjustment payslip
2. Reference original payslip
3. Document reason and approver
4. Generate corrected journal entries
5. Update YTD totals
6. Audit trail created

---

### 14.12 Data Models

#### 14.12.1 Commission Ledger

```sql
CREATE TABLE commission_ledger (
    id INT PRIMARY KEY AUTO_INCREMENT,
    deal_id VARCHAR(50) NOT NULL,
    plot_id VARCHAR(50) NOT NULL,
    lead_id VARCHAR(50) NOT NULL,
    
    staff_id VARCHAR(50) NOT NULL,
    touchpoint_type ENUM('WEB_LEAD', 'SITE_VISIT', 'FOLLOW_UP', 'NEGOTIATION', 'CLOSING'),
    weight DECIMAL(5,4),
    
    sale_price DECIMAL(12,2),
    commission_rate DECIMAL(5,4),
    commission_amount DECIMAL(12,2),
    
    policy_id VARCHAR(50),
    policy_version VARCHAR(10),
    
    status ENUM('PENDING', 'LOCKED', 'APPROVED', 'PAID', 'CLAWBACK'),
    locked_at TIMESTAMP,
    approved_at TIMESTAMP,
    paid_at TIMESTAMP,
    
    milestone VARCHAR(50),
    clearance_date DATE,
    payment_date DATE,
    
    clawback_amount DECIMAL(12,2) DEFAULT 0,
    clawback_reason TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_staff (staff_id),
    INDEX idx_deal (deal_id),
    INDEX idx_status (status),
    FOREIGN KEY (deal_id) REFERENCES deals(id),
    FOREIGN KEY (staff_id) REFERENCES staff(id)
);
```

#### 14.12.2 Payroll Table

```sql
CREATE TABLE payroll (
    id INT PRIMARY KEY AUTO_INCREMENT,
    payslip_id VARCHAR(50) UNIQUE NOT NULL,
    employee_id VARCHAR(50) NOT NULL,
    period VARCHAR(7) NOT NULL,  -- YYYY-MM
    
    basic_salary DECIMAL(12,2),
    allowances DECIMAL(12,2),
    commission DECIMAL(12,2),
    gross_salary DECIMAL(12,2),
    
    paye DECIMAL(12,2),
    shif DECIMAL(12,2),
    nssf_employee DECIMAL(12,2),
    nssf_employer DECIMAL(12,2),
    ahl_employee DECIMAL(12,2),
    ahl_employer DECIMAL(12,2),
    other_deductions DECIMAL(12,2),
    
    total_deductions DECIMAL(12,2),
    net_pay DECIMAL(12,2),
    
    status ENUM('DRAFT', 'APPROVED', 'PAID', 'ADJUSTED'),
    approved_by VARCHAR(50),
    approved_at TIMESTAMP,
    paid_at TIMESTAMP,
    
    deduction_rates_snapshot JSON,  -- For historical reproducibility
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_employee_period (employee_id, period),
    INDEX idx_status (status),
    FOREIGN KEY (employee_id) REFERENCES staff(id)
);
```

#### 14.12.3 Statutory Deduction Rates

```sql
CREATE TABLE deduction_rates (
    id INT PRIMARY KEY AUTO_INCREMENT,
    deduction_type ENUM('PAYE', 'SHIF', 'NSSF', 'AHL') NOT NULL,
    version VARCHAR(10) NOT NULL,
    
    rate_data JSON NOT NULL,  -- Bands, tiers, percentages
    
    effective_from DATE NOT NULL,
    effective_to DATE,
    
    authority VARCHAR(100),
    reference_document VARCHAR(255),
    
    created_by VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_type_effective (deduction_type, effective_from)
);
```

---

### 14.13 Security & Data Protection

#### 14.13.1 Sensitive Data Handling

**Encryption:**
- Employee KRA PIN: Encrypted at rest
- NSSF number: Encrypted at rest
- Bank account details: Encrypted at rest
- Net pay amounts: Encrypted in transit (TLS 1.3)

**Access Logging:**
- All payroll data access logged
- Log includes: user, timestamp, data accessed, IP
- Logs retained for 7 years

#### 14.13.2 Compliance

**Kenya Data Protection Act (2019):**
- Employee consent for data processing
- Right to access payroll data
- Right to correction
- Data retention policies

**KRA Compliance:**
- PAYE returns filed monthly
- P9A forms submitted annually
- Maintain 5-year audit trail

---

**Report Generated:** 2024  
**Last Updated:** Comprehensive compensation, commission, and payroll system with Kenya statutory compliance implemented

---

## 15. HR & Kenya Labour Law Compliance Framework

**Implementation Date:** December 19, 2024  
**Status:** ✅ Backend Complete | ⏳ API & Frontend Pending

### 15.1 Overview

UrbanHive now includes a comprehensive HR compliance framework aligned with Kenya Employment Act and labour law requirements for limited companies. The system covers all 9 mandatory compliance areas and integrates seamlessly with the existing commission-based payroll system.

### 15.2 Implementation Summary

**26 Database Models Created:**
- 4 Governance & Accountability models
- 3 Employment Contracts & Onboarding models
- 4 Working Time & Leave Management models
- 4 Wages & Statutory Deductions models
- 4 Safety & Health models
- 5 Discipline & Termination models
- 2 Privacy & Audit models

**10 Automated Celery Tasks:**
- Daily: Check overdue remittances, send reminders, check corrective actions
- Weekly: Contract renewals, probation end dates, safety audit checks
- Monthly: Leave accrual, compliance reports

**Key Features:**
- ✅ Employment Act-compliant contracts with key written particulars
- ✅ Time & attendance tracking with pre-approved overtime
- ✅ Leave management (annual, sick, maternity, paternity)
- ✅ Immutable payslips with itemized statutory deductions
- ✅ PAYE, SHIF, NSSF, AHL, NITA tracking with historical rates
- ✅ Statutory remittance deadlines and compliance calendar
- ✅ Workplace safety audits and WIBA incident reporting
- ✅ Fair discipline with due process tracking
- ✅ Termination/redundancy with severance calculations
- ✅ Data Protection Act-compliant document management
- ✅ Complete audit trail for all HR actions

### 15.3 Kenya Statutory Compliance (2024 Rates)

| Statutory Item | Rate/Amount | Due Date | Authority |
|----------------|-------------|----------|-----------|
| **PAYE** | Progressive bands (10%-35%) | 9th of next month | KRA (iTax) |
| **SHIF** | 2.75% (min KES 300) | End of month | Ministry of Health |
| **NSSF** | 6% employee + 6% employer (capped KES 36,000) | 15th of next month | NSSF |
| **AHL** | 1.5% employee + 1.5% employer | 9th working day | KRA (iTax) |
| **NITA Levy** | KES 50 per employee | Per schedule | NITA |

### 15.4 Integration with Existing Payroll

The HR compliance system extends the existing commission system (Section 14) with statutory compliance:

```
Existing Commission System
    ↓
Multi-touch attribution → Commission splits → Milestone payments
    ↓
New HR Compliance System
    ↓
Base Salary + Commission = Gross Pay
    ↓
Statutory Deductions (PAYE, SHIF, NSSF, AHL, NITA)
    ↓
Immutable Payslip with Historical Reproducibility
    ↓
Statutory Remittance Tracking & Compliance Calendar
```

**Key Integration Points:**
- Links to existing `Party` model for employee deduplication
- Links to existing `CustomUser` for authentication
- Uses existing `Commission` model for performance-based pay
- Integrates with existing RBAC for role-based access control
- Uses existing audit logging framework

### 15.5 Compliance Framework Coverage

**1. Governance and Accountability ✅**
- HR compliance policies with version control
- Employee handbook with digital acknowledgements
- Compliance calendar with quarterly review
- Clear ownership per risk area (HR, Finance, Operations, HSE, Legal)

**2. Employment Contracts and Onboarding ✅**
- Written contracts with all Employment Act requirements
- Complete onboarding checklist (identity verification, tax registration, system access)
- Policy acknowledgements with audit trail

**3. Working Hours, Rest, and Leave Management ✅**
- Daily time and attendance records
- Pre-approved overtime workflow
- Leave applications with approval workflow
- Automated leave accruals
- Annual (21 days), sick (7 days), maternity (3 months), paternity (2 weeks) tracking

**4. Wages, Payslips, and Statutory Deductions ✅**
- Minimum wage tracking per legal notices
- Itemized payslips with all statutory deductions
- Historical rate reproducibility (PAYE, SHIF, NSSF, AHL versions)
- Immutable payslips (locked after approval)
- Monthly remittance tracking with deadline alerts

**5. Workplace Safety, Health, and Work Injury Compliance ✅**
- Written safety & health policy (OSHA 2007)
- Annual safety audit tracking (12-month requirement)
- Corrective actions with deadlines and accountability
- WIBA incident reporting (fatal and non-fatal)
- Ministry of Labour notification workflow

**6. Non-Discrimination, Harassment Prevention, and Fair Discipline ✅**
- Equal opportunity policy
- Sexual harassment policy (20+ employees, with consultation tracking)
- Disciplinary cases with due process (allegations, response time, hearing, decision)
- Investigation notes and hearing minutes retention

**7. Termination, Dismissal, and Redundancy Processes ✅**
- Lawful termination reasons and procedural fairness
- Notice periods and payment in lieu
- Redundancy consultation and objective selection criteria
- Severance calculation (15 days per year of service)
- Complete exit checklist and certificate of service

**8. Employee Records, Privacy, and Retention Discipline ✅**
- Complete employee record sets
- Role-based access with audit logging
- Encrypted storage for sensitive documents
- 7-year retention policy enforcement
- Data Protection Act consent tracking

**9. Mandatory Reporting and Authority Touchpoints ✅**
- Automated compliance calendar
- Deadline tracking for all statutory filings
- Evidence requirements per compliance item
- Late filing alerts and penalty tracking

### 15.6 Automated Compliance Tasks

**Daily Tasks (6 AM - 9:30 AM):**
- Check overdue statutory remittances
- Send remittance reminders (3 days advance)
- Check overdue corrective actions
- Send compliance calendar reminders

**Weekly Tasks (Monday 9 AM):**
- Check contract renewals (30-day advance)
- Check probation end dates (7-day advance)
- Generate annual safety audit reminders

**Monthly Tasks (1st of month):**
- Auto-accrue monthly leave (1.75 days/month)
- Generate monthly HR compliance report
- Update leave balances from approved applications

### 15.7 Documentation

**Complete Documentation Created:**
1. **HR_COMPLIANCE_KENYA_SETUP.md** (18,000+ words)
   - Complete implementation guide
   - All 9 compliance areas detailed
   - Kenya statutory requirements and rates
   - Code examples and workflows
   - Compliance calendar and checklists
   - Integration instructions

2. **HR_COMPLIANCE_IMPLEMENTATION_SUMMARY.md**
   - Implementation status
   - Next steps (API, Frontend, Integrations)
   - Testing plan
   - Success metrics

3. **core/tasks_hr_compliance.py**
   - 10 automated Celery tasks
   - Celery Beat schedule configuration

### 15.8 Next Steps

**Phase 1: Immediate (This Week)**
- Run database migrations
- Initialize statutory rates (PAYE, SHIF, NSSF, AHL, NITA)
- Populate compliance calendar
- Configure Celery Beat tasks

**Phase 2: API Development (2-3 Weeks)**
- Create serializers for all 26 models
- Implement REST API endpoints
- Integrate with existing RBAC permissions
- Add API documentation

**Phase 3: Frontend Development (3-4 Weeks)**
- HR dashboard (compliance calendar, overdue items)
- Employee self-service portal (payslips, leave requests)
- Manager approval workflows
- Payroll processing interface

**Phase 4: Integrations (Ongoing)**
- KRA iTax API integration
- NSSF/SHIF portal APIs
- Biometric attendance systems
- Email/SMS notifications
- Document storage (S3/Azure)

### 15.9 Compliance Benefits

**Risk Mitigation:**
- Zero late filing penalties through automated reminders
- Complete audit trail for labour officer inspections
- Due process enforcement for disciplinary cases
- Accurate statutory deduction calculations

**Operational Efficiency:**
- Automated leave accruals and balance tracking
- Immutable payslips with historical reproducibility
- Centralized compliance calendar
- Self-service employee portal (future)

**Legal Compliance:**
- Full Employment Act compliance
- OSHA 2007 safety requirements
- WIBA incident reporting
- Data Protection Act privacy controls
- Accurate statutory rates with version history

### 15.10 Key Compliance Metrics

**Target Metrics:**
- 100% on-time statutory remittances
- Zero late filing penalties
- 100% employee handbook acknowledgements
- < 12 months between safety audits
- 100% audit trail completeness
- < 24 hours incident reporting (fatal incidents: immediate)

---

**Report Generated:** December 19, 2024  
**Last Updated:** Comprehensive HR & Kenya Labour Law Compliance Framework - ALL PHASES COMPLETE (Backend, API, Frontend, Integrations)

### 15.11 API Endpoints Summary

**Base URL:** `/api/v1/hr/`

**Endpoint Categories:**
1. **Employee Management** - `/employees/`, `/contracts/`, `/onboarding/`
2. **Time & Attendance** - `/attendance/`, `/shifts/`
3. **Leave Management** - `/leave/applications/`, `/leave/balances/`
4. **Payroll** - `/payroll/payslips/`, `/payroll/remittances/`, `/payroll/statutory-rates/`
5. **Safety & Health** - `/safety/audits/`, `/safety/corrective-actions/`, `/safety/incidents/`
6. **Discipline** - `/discipline/cases/`, `/terminations/`
7. **Compliance** - `/compliance/calendar/`, `/compliance/dashboard/`, `/compliance/policies/`
8. **Documents** - `/documents/`, `/audit/access-logs/`, `/privacy/consents/`

**Total Endpoints:** 50+ REST endpoints with full CRUD and custom actions

### 15.12 Integration Services

**1. KRA iTax Integration** (`core/services/kra_itax_integration.py`)
- PAYE filing and remittance
- AHL filing and remittance
- PRN generation for payments
- Payment status verification
- Receipt download

**2. Notification Service** (`core/services/hr_notifications.py`)
- Email notifications (SendGrid)
- SMS notifications (Africa's Talking)
- 10+ notification types (welcome, leave, payslip, compliance, safety)

**3. Biometric Attendance** (`core/services/biometric_attendance.py`)
- ZKTeco and REST API device support
- Automated attendance sync
- Employee registration/removal on devices
- Daily auto-sync task

### 15.13 Frontend Dashboards

**1. HR Compliance Dashboard** (`core/templates/hr/compliance_dashboard.html`)
- Real-time compliance metrics
- Overdue remittance tracking
- Compliance calendar view
- Alert notifications panel

**2. Employee Self-Service Portal** (`core/templates/hr/employee_self_service.html`)
- Leave balance visualization
- Online leave applications
- Payslip viewing and download
- Upcoming shifts display
- Attendance history

