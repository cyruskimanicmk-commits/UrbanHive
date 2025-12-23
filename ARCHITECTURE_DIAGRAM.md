Integrated Real Estate Ecosystem Architecture
===========================================

┌─────────────────────────────────────────────────────────────────────────────────┐
│                           EXTERNAL SERVICES                                      │
│  ┌─────────────┐  ┌─────────────────┐  ┌─────────────┐  ┌─────────────────────┐ │
│  │   Meta      │  │     Zoho CRM    │  │   Google    │  │   Payment Gateways  │ │
│  │  Business   │  │                 │  │   Maps API  │  │   (M-Pesa, Banks)   │ │
│  └─────────────┘  └─────────────────┘  └─────────────┘  └─────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────────┘
                                    │               │                    │
                                    │               │                    │
                                    ▼               ▼                    ▼
┌─────────────────────────────────────────────────────────────────────────────────┐
│                          INTEGRATION LAYER                                     │
│  ┌─────────────────────────────────────────────────────────────────────────┐   │
│  │ Core Services:                                                          │   │
│  │ • Signed Webhooks (HMAC-SHA256)                                        │   │
│  │ • Idempotency Keys (UUID-based)                                         │   │
│  │ • Outbox Pattern (event sourcing)                                       │   │
│  │ • Retry Logic (exponential backoff)                                     │   │
│  │ • Dead Letter Queue (failed events)                                     │   │
│  │ • Connector Health Monitoring (heartbeats, alerts)                      │   │
│  │ • Event Propagation (controlled data flow)                              │   │
│  └─────────────────────────────────────────────────────────────────────────┘   │
│                                                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐           │
│  │  Webhook    │  │  Event      │  │   API       │  │  Sync       │           │
│  │  Receiver   │  │  Publisher  │  │  Gateway    │  │  Manager    │           │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘           │
└─────────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ (only approved route)
                                    │
┌─────────────────────────────────────────────────────────────────────────────────┐
│                          INTERNAL SYSTEMS                                       │
│                                                                                 │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────┐ │
│  │                 │  │                 │  │                 │  │             │ │
│  │  Public Website │  │  Desktop App    │  │  Finance        │  │  Marketing  │ │
│  │  (Next.js)      │  │  (Offline-first │  │  Subsystem      │  │  Module     │ │
│  │                 │  │   Electron)     │  │  (Django)       │  │  (Meta Int) │ │
│  │ • Listings      │  │ • Real Estate   │  │ • Double-entry  │  │ • Ads Mgmt  │ │
│  │ • Map/List      │  │   Management    │  │   Accounting    │  │ • Analytics │ │
│  │ • Demand        │  │ • Sync Engine   │  │ • Reporting     │  │             │ │
│  │   Ranking       │  │ • Hybrid Sync   │  │ • Reconciliation │  └─────────────┘ │
│  │                 │  │                 │  │                 │                    │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘                    │
│                                                                                   │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐                    │
│  │                 │  │                 │  │                 │                    │
│  │  AI Assistant   │  │  Admin Console  │  │  Shared UI/UX   │                    │
│  │  Chat Panel     │  │  (Admin 1 & 2) │  │  Design System   │                    │
│  │ • RBAC-scoped   │  │ • Dual Control  │  │ • Component Lib  │                    │
│  │ • No Direct DB  │  │ • High-risk Ops │  │ • Design Tokens │                    │
│  │ • Integration   │  │ • MFA Required  │  │ • Responsive    │                    │
│  │   Tools Only    │  │                 │  └─────────────────┘                    │
│  └─────────────────┘  └─────────────────┘                                         │
└─────────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │
┌─────────────────────────────────────────────────────────────────────────────────┐
│                           SHARED FOUNDATION                                    │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────┐ │
│  │                 │  │                 │  │                 │  │             │ │
│  │  RBAC System    │  │  Domain Model   │  │  Database       │  │  Audit      │ │
│  │ • Role-based    │  │ • Canonical IDs │  │ • PostgreSQL    │  │  Events     │ │
│  │ • Scope Rules   │  │ • Shared        │  │ • UUID PKs      │  │ • Immutable  │ │
│  │ • Admin 1 & 2   │  │   Identifiers   │  │ • Encrypted      │  │ • Encrypted  │ │
│  │ • Dual Control  │  │ • Entities:     │  │   Backups       │  │   Logs       │ │
│  │                 │  │   Party, Lead,  │  │                 │  └─────────────┘ │
│  │                 │  │   Project, etc. │  └─────────────────┘                    │
│  └─────────────────┘  └─────────────────┘                                         │
└─────────────────────────────────────────────────────────────────────────────────┘

DATA FLOW PATTERNS:
==================

1. Public Website → Integration Layer → Desktop App (listing views)
2. Desktop App → Integration Layer → Finance (deal events, controlled)
3. Desktop App → Integration Layer → CRM (lead updates, consent propagation)
4. Marketing Module → Integration Layer → Meta Business (ad management)
5. AI Assistant → Integration Layer → Any System (scoped queries only)
6. Finance → Integration Layer → Desktop App (payment confirmations)
7. Integration Layer → External Services (webhooks, API calls)
8. Admin Console → All Systems (high-risk operations with approval)

SECURITY BOUNDARIES:
===================

• Integration Layer is the ONLY API gateway
• No direct database access except through approved tools
• RBAC enforced on every read/write path
• Admin 1 & 2: separate credentials, MFA, dual control
• Encrypted backups and immutable audit trails
• Signed webhooks and idempotency for external integrations

SCALING CONSIDERATIONS:
======================

• Integration Layer handles async processing and queueing
• Desktop app uses offline-first with conflict resolution
• Finance subsystem maintains posting integrity
• Demand ranking updates dynamically without blocking
• Audit events stored immutably with partitioning
