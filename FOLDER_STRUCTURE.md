# UrbanHive Connected Ecosystem - Folder Structure

## Complete Project Structure

```
UrbanHive/
├── INTEGRATION_ARCHITECTURE.md          # Architecture documentation
├── IMPLEMENTATION_SUMMARY.md            # Implementation summary
├── FOLDER_STRUCTURE.md                  # This file
│
├── integration_layer/                   # Integration Layer Service (Django)
│   ├── README.md
│   ├── requirements.txt
│   ├── env.example
│   ├── manage.py
│   ├── TEST_PLAN.md
│   ├── RUNBOOK.md
│   │
│   ├── config/                           # Django configuration
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   └── celery.py
│   │
│   ├── core/                             # Core business logic
│   │   ├── __init__.py
│   │   ├── apps.py
│   │   │
│   │   ├── models/                        # Master data models
│   │   │   ├── __init__.py
│   │   │   ├── user.py                   # User, Role, Permission
│   │   │   ├── lead.py                   # Lead, ExternalIdentity, Consent
│   │   │   ├── oauth.py                  # OAuthToken (encrypted)
│   │   │   ├── events.py                 # Event, EventLog
│   │   │   └── outbox.py                 # OutboxMessage
│   │   │
│   │   ├── services/                     # Business services
│   │   │   ├── __init__.py
│   │   │   ├── lead_service.py
│   │   │   ├── event_service.py
│   │   │   └── deduplication_service.py
│   │   │
│   │   └── permissions/                  # RBAC
│   │       ├── __init__.py
│   │       ├── rbac.py
│   │       └── permissions.py
│   │
│   ├── api/                              # REST API endpoints
│   │   ├── __init__.py
│   │   │
│   │   ├── v1/                           # API v1
│   │   │   ├── __init__.py
│   │   │   ├── urls.py
│   │   │   │
│   │   │   ├── leads/                    # Lead API
│   │   │   │   ├── __init__.py
│   │   │   │   ├── urls.py
│   │   │   │   ├── views.py
│   │   │   │   └── serializers.py
│   │   │   │
│   │   │   ├── events/                   # Event API
│   │   │   │   ├── __init__.py
│   │   │   │   ├── urls.py
│   │   │   │   └── views.py
│   │   │   │
│   │   │   ├── sync/                     # Desktop sync API
│   │   │   │   ├── __init__.py
│   │   │   │   ├── urls.py
│   │   │   │   └── views.py
│   │   │   │
│   │   │   ├── social/                   # Social publishing API
│   │   │   │   ├── __init__.py
│   │   │   │   ├── urls.py
│   │   │   │   └── views.py
│   │   │   │
│   │   │   ├── analytics/                # Analytics API
│   │   │   │   ├── __init__.py
│   │   │   │   ├── urls.py
│   │   │   │   └── views.py
│   │   │   │
│   │   │   └── auth/                     # Authentication API
│   │   │       ├── __init__.py
│   │   │       ├── urls.py
│   │   │       └── views.py
│   │   │
│   │   ├── webhooks/                     # Webhook receivers
│   │   │   ├── __init__.py
│   │   │   ├── urls.py
│   │   │   └── views.py
│   │   │
│   │   └── health/                       # Health checks
│   │       ├── __init__.py
│   │       ├── urls.py
│   │       └── views.py
│   │
│   ├── connectors/                       # External service connectors
│   │   ├── __init__.py
│   │   │
│   │   ├── zoho/                         # Zoho connectors
│   │   │   ├── __init__.py
│   │   │   ├── crm.py                    # Zoho CRM connector
│   │   │   ├── projects.py              # Zoho Projects connector
│   │   │   └── webhook.py               # Zoho webhook processing
│   │   │
│   │   ├── meta/                         # Meta (Facebook/Instagram)
│   │   │   ├── __init__.py
│   │   │   ├── conversions_api.py       # Meta Conversions API
│   │   │   └── publisher.py             # Meta social publishing
│   │   │
│   │   ├── google/                       # Google connectors
│   │   │   ├── __init__.py
│   │   │   └── ads.py                    # Google Ads connector
│   │   │
│   │   └── linkedin/                     # LinkedIn connector
│   │       ├── __init__.py
│   │       └── publisher.py
│   │
│   ├── queue/                            # Celery tasks
│   │   ├── __init__.py
│   │   └── tasks.py                      # Async task definitions
│   │
│   ├── sync/                             # Desktop sync logic
│   │   ├── __init__.py
│   │   └── conflict_resolution.py        # Conflict resolution
│   │
│   └── audit/                            # Audit logging
│       ├── __init__.py
│       ├── apps.py
│       ├── models.py                     # AuditLog model
│       └── middleware.py                 # Audit middleware
│
├── website_sdk/                          # Website SDK (JavaScript)
│   ├── README.md
│   └── src/
│       └── urbanhive-sdk.js              # SDK implementation
│
├── desktop_app/                          # Desktop App Design
│   └── SYNC_AGENT_DESIGN.md             # Sync agent architecture
│
└── [existing UrbanHive Django project files]
    ├── accounts/
    ├── leads/
    ├── consent/
    ├── analytics/
    ├── properties/
    ├── sales/
    └── ...
```

## Key Files by Component

### Integration Layer Core
- `integration_layer/core/models/`: Master data models
- `integration_layer/core/services/`: Business logic services
- `integration_layer/core/permissions/`: RBAC implementation

### API Endpoints
- `integration_layer/api/v1/leads/`: Lead management API
- `integration_layer/api/v1/events/`: Event tracking API
- `integration_layer/api/v1/sync/`: Desktop sync API
- `integration_layer/api/v1/social/`: Social publishing API
- `integration_layer/api/v1/analytics/`: Analytics API
- `integration_layer/api/webhooks/`: Webhook receivers

### Connectors
- `integration_layer/connectors/zoho/`: Zoho CRM and Projects
- `integration_layer/connectors/meta/`: Meta Conversions API and Publishing
- `integration_layer/connectors/google/`: Google Ads
- `integration_layer/connectors/linkedin/`: LinkedIn Publishing

### Supporting Components
- `integration_layer/queue/tasks.py`: Celery async tasks
- `integration_layer/sync/`: Desktop sync conflict resolution
- `integration_layer/audit/`: Audit logging

### Documentation
- `INTEGRATION_ARCHITECTURE.md`: Complete architecture documentation
- `IMPLEMENTATION_SUMMARY.md`: Implementation summary and rationale
- `integration_layer/TEST_PLAN.md`: Comprehensive test plan
- `integration_layer/RUNBOOK.md`: Operational runbook

## Database Tables

### Core Tables
- `users`: User accounts
- `roles`: RBAC roles
- `permissions`: RBAC permissions
- `user_roles`: User-role assignments
- `leads`: Master lead/contact data
- `external_identities`: External system ID mappings
- `consents`: Consent records
- `oauth_tokens`: Encrypted OAuth tokens
- `events`: Event tracking
- `event_logs`: Event forwarding logs
- `outbox_messages`: Outbox pattern for reliable dispatch
- `audit_logs`: Immutable audit trail

## Next Steps for Full Implementation

1. **Database Migrations**: Create Django migrations for all models
2. **Admin Interface**: Set up Django admin for data management
3. **OpenAPI Spec**: Generate OpenAPI specification from views
4. **Unit Tests**: Implement comprehensive test suite
5. **CI/CD**: Set up continuous integration and deployment
6. **Monitoring**: Configure Prometheus metrics and Grafana dashboards
7. **Documentation**: Generate API documentation site















