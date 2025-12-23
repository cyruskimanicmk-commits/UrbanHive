# UrbanHive Connected Business Ecosystem - Architecture

## Executive Summary

This document describes the architecture for a connected business ecosystem that integrates:
- Landing page + funnel + marketing website
- Meta Business Suite (Pixel + Conversions API)
- Google Ads (conversion tracking + server-side events)
- Zoho CRM and Zoho Projects
- Offline-first desktop real estate management application
- Social media publishing (Meta, LinkedIn)
- Analytics and reporting with RBAC

## Architecture Decision: Tech Stack

**Integration Layer:** Python with Django REST Framework
**Rationale:**
- Consistency with existing UrbanHive Django codebase
- Mature ecosystem for REST APIs, webhooks, and async tasks
- Strong RBAC and security frameworks
- Excellent PostgreSQL integration for complex data models
- Celery for reliable async processing with retries and DLQ

**Desktop Application:** Electron + React (TypeScript) with SQLite
**Rationale:**
- Cross-platform desktop support
- Offline-first with local SQLite database
- Modern UI framework (React)
- Type safety with TypeScript

## Component Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    CLIENT LAYER                                  │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────┐ │
│  │ Landing Page     │  │ Marketing Website│  │ Desktop App  │ │
│  │ + Funnel         │  │                  │  │ (Electron)   │ │
│  │                  │  │                  │  │              │ │
│  │ - Form Capture   │  │ - Lead Forms     │  │ - Lead Inbox │ │
│  │ - Meta Pixel     │  │ - Chat Widgets   │  │ - Profiles   │ │
│  │ - Google Ads     │  │ - Event Tracking │  │ - Social     │ │
│  │ - Event SDK      │  │ - Event SDK      │  │   Publishing │ │
│  └────────┬─────────┘  └────────┬─────────┘  │ - Analytics  │ │
│           │                     │             │ - Offline    │ │
│           └──────────┬──────────┘             │   Sync       │ │
│                      │                        └──────┬───────┘ │
└──────────────────────┼───────────────────────────────┼─────────┘
                       │                               │
                       │ HTTPS/REST                    │ HTTPS/REST
                       │                               │ + WebSocket
┌──────────────────────▼───────────────────────────────▼─────────┐
│              INTEGRATION LAYER (Django REST API)               │
├────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌──────────────┐  ┌──────────────┐  ┌─────────────────────┐ │
│  │ API Gateway  │  │ Webhook      │  │ Authentication &     │ │
│  │              │  │ Receiver     │  │ RBAC Service         │ │
│  │ - Rate Limit │  │ - Signature  │  │ - JWT Auth          │ │
│  │ - CORS       │  │   Verify     │  │ - Role Mapping      │ │
│  │ - Validation │  │ - Replay     │  │ - Permission Check  │ │
│  └──────┬───────┘  │   Protection │  └──────────┬──────────┘ │
│         │          └──────┬───────┘             │             │
│         │                 │                      │             │
│  ┌──────▼─────────────────▼──────────────────────▼──────────┐ │
│  │                    Core Services                         │ │
│  │                                                           │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌──────────────┐   │ │
│  │  │ Lead        │  │ Event       │  │ Social       │   │ │
│  │  │ Service     │  │ Service     │  │ Publishing   │   │ │
│  │  │             │  │             │  │ Service      │   │ │
│  │  │ - Create    │  │ - Track     │  │ - Draft      │   │ │
│  │  │ - Update    │  │ - Forward   │  │ - Approve    │   │ │
│  │  │ - Dedupe    │  │ - Aggregate │  │ - Schedule   │   │ │
│  │  └──────┬──────┘  └──────┬──────┘  │ - Publish    │   │ │
│  │         │                │         └──────┬───────┘   │ │
│  │         │                │                │           │ │
│  │  ┌──────▼────────────────▼────────────────▼────────┐ │ │
│  │  │            Analytics Service                    │ │ │
│  │  │  - Meta Metrics                                │ │ │
│  │  │  - Google Ads Metrics                          │ │ │
│  │  │  - Role-scoped Dashboards                      │ │ │
│  │  └────────────────────────────────────────────────┘ │ │
│  └───────────────────────────────────────────────────────┘ │
│                                                             │
│  ┌───────────────────────────────────────────────────────┐ │
│  │                  Connector Layer                      │ │
│  │                                                       │ │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐          │ │
│  │  │ Zoho CRM │  │ Zoho     │  │ Meta     │          │ │
│  │  │ Connector│  │ Projects │  │ Connector│          │ │
│  │  │          │  │ Connector│  │          │          │ │
│  │  │ - Create │  │ - Tasks  │  │ - Pixel  │          │ │
│  │  │ - Update │  │ - Follow │  │ - CAPI   │          │ │
│  │  │ - Sync   │  │   Ups    │  │ - Publish│          │ │
│  │  └────┬─────┘  └────┬─────┘  │ - Metrics│          │ │
│  │       │            │         └────┬─────┘          │ │
│  │       │            │              │                 │ │
│  │  ┌────▼────────────▼──────────────▼──────────────┐ │ │
│  │  │ Google Ads Connector  │  LinkedIn Connector   │ │ │
│  │  │ - Conversion Tracking │  - Publishing         │ │ │
│  │  │ - Server Events      │  - Analytics          │ │ │
│  │  │ - Metrics            │                       │ │ │
│  │  └───────────────────────────────────────────────┘ │ │
│  └───────────────────────────────────────────────────────┘ │
│                                                             │
│  ┌───────────────────────────────────────────────────────┐ │
│  │              Message Queue (Celery + Redis)          │ │
│  │  - Async Tasks                                        │ │
│  │  - Retries with Exponential Backoff                  │ │
│  │  - Dead Letter Queue                                  │ │
│  │  - Outbox Pattern for Event Dispatch                 │ │
│  └───────────────────────────────────────────────────────┘ │
│                                                             │
│  ┌───────────────────────────────────────────────────────┐ │
│  │              Database (PostgreSQL)                    │ │
│  │  - Users, Roles, Permissions                         │ │
│  │  - Leads, Contacts, Consent                           │ │
│  │  - External Identities (Zoho, Meta, etc.)            │ │
│  │  - OAuth Tokens (encrypted)                           │ │
│  │  - Audit Logs (immutable)                             │ │
│  │  - Event Log                                          │ │
│  │  - Outbox Queue                                       │ │
│  └───────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────┘
                       │
                       │ Webhooks
┌──────────────────────▼───────────────────────────────────────┐
│              EXTERNAL SERVICES                                │
├───────────────────────────────────────────────────────────────┤
│                                                                 │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐    │
│  │ Zoho CRM │  │ Zoho     │  │ Meta     │  │ Google   │    │
│  │          │  │ Projects │  │ Business │  │ Ads      │    │
│  │          │  │          │  │ Suite    │  │          │    │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘    │
│                                                                 │
│  ┌──────────┐                                                  │
│  │ LinkedIn │                                                  │
│  │ API      │                                                  │
│  └──────────┘                                                  │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow Diagrams

### 1. Lead Capture Flow

```
User submits form on Landing Page/Website
    │
    ├─► Client SDK captures event
    │   ├─► Meta Pixel (client-side)
    │   └─► Google Ads (client-side)
    │
    ├─► POST /api/v1/leads/
    │   ├─► Validation (email, phone, spam check)
    │   ├─► Consent capture
    │   ├─► Deduplication check
    │   └─► Create Lead record
    │
    ├─► Server-side Event Tracking
    │   ├─► Meta Conversions API
    │   └─► Google Ads Server Events
    │
    ├─► Async Tasks (Celery)
    │   ├─► Sync to Zoho CRM
    │   ├─► Create Zoho Projects tasks
    │   └─► Notify Desktop App (WebSocket)
    │
    └─► Response to Client
```

### 2. Desktop App Sync Flow

```
Desktop App (Offline)
    │
    ├─► User creates/updates lead locally
    │   └─► Write to SQLite + Change Log
    │
    ├─► Sync Agent (when online)
    │   ├─► Read Change Log
    │   ├─► POST /api/v1/sync/push/
    │   │   └─► Integration Layer processes
    │   │       ├─► Update master record
    │   │       ├─► Sync to Zoho CRM
    │   │       └─► Conflict resolution
    │   │
    │   └─► GET /api/v1/sync/pull/
    │       └─► Integration Layer returns updates
    │           └─► Desktop App merges changes
    │
    └─► WebSocket (real-time updates)
        └─► Integration Layer pushes changes
```

### 3. Social Publishing Flow

```
Desktop App User (with RBAC permission)
    │
    ├─► Draft social post
    │   └─► POST /api/v1/social/drafts/
    │       ├─► RBAC Check (can_draft)
    │       └─► Store draft in DB
    │
    ├─► Request Approval (if required)
    │   └─► POST /api/v1/social/drafts/{id}/request-approval/
    │       ├─► RBAC Check (can_approve)
    │       └─► Notify approver
    │
    ├─► Approve Post
    │   └─► POST /api/v1/social/drafts/{id}/approve/
    │       ├─► RBAC Check (can_approve)
    │       ├─► Audit Log entry
    │       └─► Update status to "approved"
    │
    ├─► Schedule/Publish
    │   └─► POST /api/v1/social/drafts/{id}/publish/
    │       ├─► RBAC Check (can_publish)
    │       ├─► Async Task (Celery)
    │       │   ├─► Meta API (Facebook/Instagram)
    │       │   └─► LinkedIn API
    │       ├─► Audit Log entry
    │       └─► Update status to "published"
    │
    └─► Desktop App receives WebSocket update
```

### 4. Webhook Ingestion Flow

```
Zoho CRM/Projects sends webhook
    │
    ├─► POST /api/v1/webhooks/zoho/
    │   ├─► Signature Verification (HMAC)
    │   ├─► Replay Protection (idempotency key)
    │   └─► Parse payload
    │
    ├─► Async Task (Celery)
    │   ├─► Update master Lead/Contact record
    │   ├─► Conflict resolution
    │   └─► Fan out to Desktop App (WebSocket)
    │
    └─► Response 200 OK (acknowledge)
```

## Master Data Model

### Lead/Contact Entity

```python
class Lead:
    # Identity
    id: UUID (primary key)
    external_id: String (Zoho CRM contact ID)
    email: String (indexed, unique constraint)
    phone: String (indexed)
    
    # Attributes
    first_name: String
    last_name: String
    company: String (nullable)
    source: Enum (website, landing_page, referral, etc.)
    status: Enum (new, contacted, qualified, converted, unqualified)
    
    # Attribution
    gclid: String (Google Click ID, nullable)
    fbclid: String (Facebook Click ID, nullable)
    utm_source: String
    utm_medium: String
    utm_campaign: String
    
    # Consent
    consent_status: Enum (pending, granted, revoked, expired)
    consent_granted_at: DateTime (nullable)
    consent_expires_at: DateTime (nullable)
    
    # Sync
    last_synced_at: DateTime
    sync_status: Enum (pending, synced, error)
    sync_errors: JSON (array of error messages)
    
    # Metadata
    created_at: DateTime
    updated_at: DateTime
    created_by: ForeignKey(User)
    
    # Deduplication
    fingerprint: String (hash of email+phone, indexed)
```

### External Identity Mapping

```python
class ExternalIdentity:
    id: UUID
    lead: ForeignKey(Lead)
    provider: Enum (zoho_crm, zoho_projects, meta, google_ads, linkedin)
    external_id: String (provider's ID)
    external_data: JSON (provider-specific fields)
    last_synced_at: DateTime
    created_at: DateTime
```

### OAuth Token Storage

```python
class OAuthToken:
    id: UUID
    provider: Enum (meta, google_ads, linkedin, zoho)
    user: ForeignKey(User) (nullable, for user-specific tokens)
    access_token: EncryptedField (AES-256)
    refresh_token: EncryptedField (AES-256, nullable)
    expires_at: DateTime
    scope: String (comma-separated)
    created_at: DateTime
    updated_at: DateTime
```

## Event Naming Standard

### Format: `{entity}_{action}_{context}`

Examples:
- `lead_submitted` - Lead form submitted
- `lead_contacted` - Lead status changed to contacted
- `lead_converted` - Lead converted to customer
- `page_viewed` - Page view event
- `form_started` - User started filling form
- `form_completed` - Form submission completed
- `social_post_drafted` - Social post draft created
- `social_post_approved` - Social post approved
- `social_post_published` - Social post published to platform

### Event Properties Standard

```json
{
  "event_name": "lead_submitted",
  "event_time": "2024-01-15T10:30:00Z",
  "user_id": "uuid-or-null",
  "session_id": "session-uuid",
  "lead_id": "lead-uuid",
  "source": "landing_page",
  "utm_source": "google",
  "utm_medium": "cpc",
  "utm_campaign": "summer_sale",
  "gclid": "google-click-id",
  "fbclid": "facebook-click-id",
  "consent_granted": true,
  "properties": {
    "form_id": "contact-form-1",
    "form_name": "Contact Form"
  }
}
```

## Integration Contracts

### 1. Lead API Contract

**POST /api/v1/leads/**
```json
{
  "email": "user@example.com",
  "phone": "+254712345678",
  "first_name": "John",
  "last_name": "Doe",
  "source": "landing_page",
  "utm_source": "google",
  "utm_medium": "cpc",
  "utm_campaign": "summer_sale",
  "gclid": "google-click-id",
  "fbclid": "facebook-click-id",
  "consent": {
    "marketing": true,
    "analytics": true,
    "third_party": false
  }
}
```

**Response:**
```json
{
  "id": "uuid",
  "email": "user@example.com",
  "status": "new",
  "consent_status": "granted",
  "created_at": "2024-01-15T10:30:00Z"
}
```

### 2. Sync API Contract

**POST /api/v1/sync/push/**
```json
{
  "device_id": "desktop-app-uuid",
  "changes": [
    {
      "entity_type": "lead",
      "entity_id": "lead-uuid",
      "action": "update",
      "fields": {
        "status": "contacted",
        "notes": "Called customer"
      },
      "timestamp": "2024-01-15T10:30:00Z",
      "change_id": "change-uuid"
    }
  ]
}
```

**GET /api/v1/sync/pull/**
Query params: `last_sync_at`, `device_id`

**Response:**
```json
{
  "changes": [
    {
      "entity_type": "lead",
      "entity_id": "lead-uuid",
      "action": "update",
      "data": { /* full entity */ },
      "timestamp": "2024-01-15T10:30:00Z"
    }
  ],
  "sync_timestamp": "2024-01-15T10:35:00Z"
}
```

### 3. Webhook Contract

**POST /api/v1/webhooks/{provider}/**
Headers:
- `X-Signature`: HMAC SHA256 signature
- `X-Idempotency-Key`: Unique key for replay protection
- `X-Timestamp`: Unix timestamp

**Zoho CRM Webhook:**
```json
{
  "event": "contact.updated",
  "contact_id": "zoho-contact-id",
  "data": {
    "email": "user@example.com",
    "phone": "+254712345678",
    "status": "qualified"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### 4. Social Publishing API Contract

**POST /api/v1/social/drafts/**
```json
{
  "platforms": ["facebook", "instagram", "linkedin"],
  "content": {
    "text": "Check out our new property!",
    "media_urls": ["https://..."],
    "scheduled_at": "2024-01-20T10:00:00Z"
  },
  "requires_approval": true
}
```

## Security Architecture

### 1. Authentication
- JWT tokens (access + refresh)
- OAuth 2.0 for external services (Meta, Google, LinkedIn, Zoho)
- SSO support (SAML 2.0 / OIDC)

### 2. Authorization (RBAC)
- Roles: `admin`, `manager`, `agent`, `viewer`
- Permissions:
  - `leads:create`, `leads:read`, `leads:update`, `leads:delete`
  - `social:draft`, `social:approve`, `social:publish`
  - `analytics:read`, `analytics:export`
- Policy-based access control (Policies check roles + context)

### 3. Data Protection
- Encryption at rest for OAuth tokens (AES-256)
- Encryption in transit (TLS 1.3)
- PII hashing for analytics (SHA-256)
- Consent management with expiration

### 4. Webhook Security
- HMAC SHA256 signature verification
- Idempotency keys for replay protection
- Timestamp validation (prevent replay attacks)
- IP whitelisting (optional, for production)

## Scalability Considerations

1. **Horizontal Scaling**: Stateless API servers behind load balancer
2. **Database**: Read replicas for analytics queries
3. **Caching**: Redis for session data, rate limiting, KPI caching
4. **Message Queue**: Celery with Redis/RabbitMQ for async tasks
5. **CDN**: Static assets (landing page, website) served via CDN

## Monitoring & Observability

1. **Health Checks**: `/healthz` (liveness), `/readyz` (readiness)
2. **Metrics**: Prometheus metrics for requests, errors, queue depth
3. **Logging**: Structured JSON logs (ELK stack compatible)
4. **Tracing**: Distributed tracing for request flows
5. **Alerting**: PagerDuty/Slack alerts for critical errors

## Deployment Architecture

```
┌─────────────────────────────────────────┐
│         Load Balancer (NGINX)          │
└──────────────┬──────────────────────────┘
               │
    ┌──────────┼──────────┐
    │          │          │
┌───▼───┐  ┌───▼───┐  ┌───▼───┐
│ API 1 │  │ API 2 │  │ API 3 │  (Django Gunicorn)
└───┬───┘  └───┬───┘  └───┬───┘
    │          │          │
    └──────────┼──────────┘
               │
    ┌──────────▼──────────┐
    │   PostgreSQL (Primary + Replicas) │
    └──────────────────────┘
               │
    ┌──────────▼──────────┐
    │   Redis (Cache + Queue) │
    └──────────────────────┘
               │
    ┌──────────▼──────────┐
    │   Celery Workers    │
    └──────────────────────┘
```

## Next Steps

1. Implement integration layer core
2. Build website/landing page with SDK
3. Implement connectors (Zoho, Meta, Google, LinkedIn)
4. Build desktop sync agent
5. Implement social publishing workflows
6. Add analytics and dashboards
7. Deploy monitoring and alerting















