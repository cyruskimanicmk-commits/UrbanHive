# Social Publishing Service Architecture

## Overview
The Social Publishing Service is a governed platform for managing social media posts and ad campaigns across multiple channels (X, Facebook, Instagram, TikTok, LinkedIn) within the UrbanHive real estate ecosystem. Every action is an auditable job that must pass RBAC, risk checks, approvals, and step-up verification before execution.

## Architecture Diagram (Text)

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                    URBANHIVE INTEGRATION LAYER                                  │
│                                                                                                 │
│  ┌─────────────────────────────────┐  ┌─────────────────────────────────┐  ┌─────────────────────┐ │
│  │         WEB UI / API           │  │          DESKTOP APP           │  │   MOBILE APP (FUTURE) │ │
│  │                                 │  │                                 │  │                     │ │
│  │  • SocialJob CRUD              │  │  • Offline Drafting            │  │                     │ │
│  │  • Review Dashboard            │  │  • Queue Publishing            │  │                     │ │
│  │  • Approval Workflows          │  │  • Local Validation            │  │                     │ │
│  │  • Analytics Views             │  │                                 │  │                     │ │
│  └─────────────────┬───────────────┘  └─────────────────┬───────────────┘  └─────────────────────┘ │
│                    │                                     │                                           │
│                    └─────────────────────────────────────┼───────────────────────────────────────────┘
│                                                          │
│  ┌───────────────────────────────────────────────────────┼───────────────────────────────────────────┐
│  │                       SOCIAL PUBLISHING SERVICE       │                                           │
│  │                                                       │                                           │
│  │  ┌────────────────────────────────────────────────────┼───────────────────────────────────────────┐ │
│  │  │                    API GATEWAY / AUTH              │                                           │ │
│  │  │  • RBAC Middleware                                │                                           │ │
│  │  │  • Step-up Verification                           │                                           │ │
│  │  │  • Rate Limiting                                  │                                           │ │
│  │  └────────────────────────────────────────────────────┼───────────────────────────────────────────┘ │
│  │                                                       │                                           │
│  │  ┌─────────────────────────────────┐  ┌──────────────┼──────────────┐  ┌─────────────────────────┐ │
│  │  │         SOCIAL JOB ENGINE       │  │     RISK     │   APPROVAL   │  │       AUDIT TRAIL       │ │
│  │  │                                 │  │   SCORING    │   WORKFLOW   │  │                         │ │
│  │  │  • State Machine                │  │   ENGINE     │   ENGINE     │  │  • Immutable Events     │ │
│  │  │  • Business Logic               │  │             │              │  │  • Read-only Views       │ │
│  │  │  • Scheduling                   │  │             │              │  │  • Export Controls       │ │
│  │  └─────────────────────────────────┘  └──────────────┼──────────────┘  └─────────────────────────┘ │
│  │                                                       │                                           │
│  │  ┌─────────────────────────────────┐  ┌──────────────┼──────────────┐  ┌─────────────────────────┐ │
│  │  │       CONTENT SAFETY            │  │    MEDIA     │  HANDLING    │  │       AI ASSISTANCE      │ │
│  │  │   & COMPLIANCE ENGINE           │  │              │              │  │                         │ │
│  │  │                                 │  │  • Malware   │  Scanning    │  │  • Tiered AI Access      │ │
│  │  │  • Template Validation          │  │  • Encryption│  & Storage   │  │  • Action Ledger         │ │
│  │  │  • Link Scanning                │  │  • Signed    │  URLs        │  │  • Content Suggestions   │ │
│  │  └─────────────────────────────────┘  └──────────────┼──────────────┘  └─────────────────────────┘ │
│  │                                                       │                                           │
│  │  ┌───────────────────────────────────────────────────────────────────────────────────────────────┐ │
│  │  │                            PLATFORM CONNECTORS                                              │ │
│  │  │                                                                                               │ │
│  │  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │ │
│  │  │  │     X       │  │  FACEBOOK   │  │ INSTAGRAM   │  │   TIKTOK    │  │  LINKEDIN   │          │ │
│  │  │  │             │  │             │  │             │  │             │  │             │          │ │
│  │  │  │ • API Client │  │ • API Client│  │ • API Client│  │ • API Client│  │ • API Client│          │ │
│  │  │  │ • OAuth Vault│  │ • OAuth Vault│ • OAuth Vault│  │ • OAuth Vault│  │ • OAuth Vault│          │ │
│  │  │  │ • Retry Logic│  │ • Retry Logic│ • Retry Logic│  │ • Retry Logic│  │ • Retry Logic│          │ │
│  │  │  │ • DLQ        │  │ • DLQ        │ • DLQ        │  │ • DLQ        │ • DLQ        │          │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘          │ │
│  └───────────────────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                                 │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────────┐ │
│  │                               INFRASTRUCTURE & MONITORING                                   │ │
│  │                                                                                               │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐          │ │
│  │  │   DATABASE  │  │   REDIS     │  │   CELERY    │  │  VAULT      │  │ MONITORING  │          │ │
│  │  │             │  │   CACHE     │  │   QUEUE     │  │  (TOKENS)   │  │  & ALERTS   │          │ │
│  │  │ • PostgreSQL │  │ • Sessions  │  │ • Tasks     │  │ • OAuth      │  │ • Dashboards │          │ │
│  │  │ • Migrations │  │ • Locks     │  │ • Scheduling │  │ • Secrets    │  │ • Integrity  │          │ │
│  │  │ • Backups    │  │             │  │             │  │ • Rotation   │  │  Reports    │          │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘          │ │
└─────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Key Components

### 1. Social Job Engine
- **State Machine**: Manages job lifecycle from Draft to RolledBack
- **Business Logic**: Handles job creation, updates, scheduling
- **Validation**: Ensures all business rules are enforced

### 2. Risk Scoring & Approval Engine
- **Risk Scoring**: Evaluates posts based on reach, spend, content, links
- **Approval Routing**: Routes high-risk jobs to dual-control approval
- **Policy Engine**: Enforces compliance and safety rules

### 3. Content Safety & Media Handling
- **Content Validation**: Scans for prohibited claims, links, formatting
- **Media Processing**: Malware scanning, encryption, signed URLs
- **Template Compliance**: Ensures platform-specific requirements

### 4. AI Assistance
- **Tiered Access**: T1 (draft), T2 (suggest), T3 (admin-only)
- **Action Ledger**: Tracks all AI interactions and suggestions
- **Content Hashing**: Links AI actions to final published content

### 5. Platform Connectors
- **OAuth Vault**: Secure token storage with dual-control rotation
- **API Clients**: Platform-specific implementations with retries
- **DLQ**: Dead Letter Queue for failed operations

### 6. Audit Trail
- **Immutable Events**: All actions logged with cryptographic signatures
- **Read-only Views**: RBAC-controlled access to audit data
- **Export Controls**: Restricted to Admin1/Admin2

### 7. Operational Safeguards
- **Idempotency**: Prevents duplicate operations
- **Rate Limiting**: Platform-specific API limits
- **Emergency Stops**: Admin-controlled circuit breakers
- **Takedown Workflow**: Platform deletion with history preservation

## Repository Structure

```
integration_layer/social_publishing/
├── __init__.py
├── apps.py                          # Django app configuration
├── admin.py                         # Django admin interface
├── models/
│   ├── __init__.py
│   ├── social_job.py                # Main SocialJob model
│   ├── approval.py                  # Approval and review models
│   ├── media.py                     # Media handling models
│   ├── audit.py                     # Audit event models
│   └── ai_ledger.py                 # AI action ledger
├── serializers/
│   ├── __init__.py
│   ├── social_job_serializer.py
│   ├── approval_serializer.py
│   └── audit_serializer.py
├── services/
│   ├── __init__.py
│   ├── state_machine.py             # Job state management
│   ├── risk_scoring.py              # Risk evaluation engine
│   ├── content_safety.py            # Content validation
│   ├── media_handler.py             # Media processing
│   ├── ai_assistance.py             # AI tool integration
│   ├── stepup_auth.py               # Step-up verification
│   └── approval_workflow.py         # Approval routing
├── connectors/
│   ├── __init__.py
│   ├── base_social_connector.py     # Base connector interface
│   ├── x_connector.py               # X (Twitter) connector
│   ├── facebook_connector.py        # Facebook connector
│   ├── instagram_connector.py       # Instagram connector
│   ├── tiktok_connector.py          # TikTok connector
│   └── linkedin_connector.py        # LinkedIn connector
├── permissions/
│   ├── __init__.py
│   ├── rbac_roles.py                # Role definitions
│   └── permissions.py               # Permission matrix
├── api/
│   ├── __init__.py
│   ├── views/
│   │   ├── social_job_views.py
│   │   ├── approval_views.py
│   │   └── audit_views.py
│   └── urls.py
├── tasks/
│   ├── __init__.py
│   ├── publish_task.py              # Celery publishing task
│   ├── approval_task.py             # Approval notifications
│   └── monitoring_task.py           # Integrity monitoring
├── migrations/                      # Database migrations
├── tests/
│   ├── __init__.py
│   ├── test_models.py
│   ├── test_state_machine.py
│   ├── test_approvals.py
│   ├── test_stepup.py
│   ├── test_connectors.py
│   └── test_end_to_end.py
├── utils/
│   ├── __init__.py
│   ├── validators.py                # Content validators
│   ├── crypto.py                    # Cryptographic utilities
│   └── rate_limiter.py              # Rate limiting logic
├── templates/
│   └── admin/                       # Django admin templates
├── static/
│   └── admin/                       # Django admin static files
├── README.md                        # Service documentation
├── ARCHITECTURE.md                  # This file
├── OPENAPI_SPEC.yaml                # API specification
└── RBAC_MATRIX.md                   # Role and permission matrix
```

## Data Flow

1. **Job Creation**: User drafts job (offline possible) → Validation → Risk scoring → Initial state assignment
2. **Review Process**: Content safety checks → Reviewer approval → Compliance approval → Brand approval
3. **Publishing Preparation**: Risk re-evaluation → Step-up verification → Final approval routing
4. **Execution**: Platform connector → API call → Result capture → Audit logging
5. **Monitoring**: Integrity checks → Alerts → Admin notifications

## Security Layers

- **RBAC**: Role-based access control with segregation of duties
- **Step-up Auth**: Multi-factor verification before publishing
- **Content Safety**: Automated and manual content validation
- **Audit Trail**: Immutable logging of all actions
- **Token Vault**: Secure OAuth token management
- **Encryption**: Media and sensitive data encryption at rest/transit

## Monitoring & Alerting

- **Real-time**: Failed publishes, rate limit hits, step-up failures
- **Daily**: Publishing spikes, unusual patterns, token issues
- **Weekly**: Compliance reports, risk analysis
- **Monthly**: Performance metrics, incident summaries

This architecture ensures governed, auditable, and secure social media publishing while maintaining operational safety and compliance.
