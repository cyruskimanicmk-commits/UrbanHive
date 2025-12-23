Integration Layer Design
=====================

The Integration Layer serves as the centralized communication hub for the UrbanHive integrated real estate ecosystem. It is the ONLY approved route for APIs, webhooks, and event delivery between modules and external services, ensuring security, reliability, and observability.

## Core Principles

1. **Single Point of Integration**: All inter-system communication flows through this layer
2. **Security First**: Signed webhooks, encrypted payloads, access controls
3. **Reliability**: Idempotency, retries, dead letter handling, health monitoring
4. **Event-Driven**: Asynchronous event propagation with guaranteed delivery
5. **Observability**: Comprehensive logging, metrics, and alerting
6. **No Direct Access**: Internal systems cannot bypass this layer

## Department Ownership Metadata

All payloads (REST, events, webhooks) must include a `department_owner` slug derived from the mandated Kenya real-estate departments. This enables downstream routing, RBAC filtering, and audit tagging to stay aligned with governance.

| Domain Event / API | Department Owner | Notes |
| --- | --- | --- |
| `LeadCreated`, `LeadQualified`, `LeadConverted` | Marketing & Customer Acquisition (primary), Sales | Marketing owns acquisition metrics; Sales auto-subscribes for follow-up queues. |
| `ListingPublished`, `ListingReserved`, `ListingSold` | Land Inventory & Listings Management | Publication gates require Legal/Finance readiness but listings team remains accountable. |
| `ProjectClosed`, `PlotStatusChanged`, `SurveyMilestoneReached` | Survey, Planning & Project Delivery | Signals readiness gates to Procurement, Legal, and Customer Service. |
| `DealApproved`, `ReservationExpired`, `CustomerOffboarded` | Sales Department | Sales retains customer ownership; Customer Service receives mirrored events via subscriptions. |
| `PaymentReceived`, `PaymentCleared`, `JournalPosted`, `RefundIssued` | Finance & Accounting | Finance routes to cashbook reconciliations; Risk/Internal Controls subscribe for anomaly detection. |
| `ComplianceAlertRaised`, `AuditTrailExported` | Legal & Compliance (primary), Risk/Internal Controls & Audit | Drives statutory reporting and policy infractions. |
| `AccessScopeChanged`, `TokenRotated`, `IntegrationDown` | Information Technology & Security | Allows IT/Security dashboards to prioritize incidents per department impact. |

When emitting events, include:

```json
{
  "event_type": "ListingPublished",
  "department_owner": "land_inventory",
  "supporting_departments": ["legal", "finance"],
  "payload": { "...": "..." }
}
```

If multiple departments co-own a process, choose the accountable one for `department_owner` and list collaborators in `supporting_departments`.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    EXTERNAL SYSTEMS                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────┐ │
│  │   Zoho      │  │   Meta      │  │   Payment   │  │  Email  │ │
│  │    CRM      │  │  Business   │  │  Gateways  │  │ Service │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                 │
                                 │ (Webhooks/APIs)
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                     INTEGRATION LAYER                           │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────┐ │
│  │ Webhook     │  │   API       │  │   Event     │  │ Health  │ │
│  │ Receiver    │  │  Gateway    │  │  Bus       │  │ Monitor │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────┘ │
│                                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────┐ │
│  │ Idempotency │  │   Outbox    │  │   Retry     │  │ Dead    │ │
│  │   Keys      │  │   Pattern   │  │   Engine    │  │ Letter  │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────┘ │
│                                                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────┐ │
│  │ Encryption  │  │   RBAC      │  │   Audit     │  │ Metrics │ │
│  │   Layer     │  │   Engine    │  │   Logger    │  │ & Logs  │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                 │
                                 │ (Controlled Events)
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                    INTERNAL SYSTEMS                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────┐ │
│  │  Public     │  │   Desktop   │  │   Finance   │  │  Admin  │ │
│  │  Website    │  │    App      │  │   System    │  │ Console │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └─────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. Webhook Receiver
**Purpose**: Receive and validate incoming webhooks from external services
**Features**:
- **Signature Verification**: HMAC-SHA256 signature validation
- **Payload Encryption**: Decrypt encrypted webhook payloads
- **Idempotency Checks**: Prevent duplicate processing
- **Rate Limiting**: Protect against abuse
- **Authentication**: API key or OAuth validation

**Supported Webhooks**:
- Zoho CRM: Lead updates, contact changes
- Meta Business: Ad performance, campaign updates
- Payment Gateways: Transaction confirmations
- Google Maps: Address validation updates

### 2. API Gateway
**Purpose**: Centralized API access point for all internal systems
**Features**:
- **Request Routing**: Route to appropriate internal services
- **Authentication**: JWT token validation with RBAC
- **Rate Limiting**: Per-user, per-endpoint limits
- **Caching**: Response caching with invalidation
- **Transformation**: Request/response transformation

**API Endpoints**:
- `/api/v1/parties/{id}` - Party management
- `/api/v1/projects/{id}` - Project operations
- `/api/v1/listings/{id}` - Listing management
- `/api/v1/deals/{id}` - Deal processing
- `/api/v1/finance/journals` - Financial operations

### 3. Event Bus
**Purpose**: Asynchronous event propagation between systems
**Features**:
- **Publish-Subscribe**: Event-driven architecture
- **Guaranteed Delivery**: At-least-once delivery semantics
- **Event Filtering**: Scope-based event routing
- **Event Transformation**: Format conversion between systems
- **Event Replay**: Historical event replay for recovery

**Key Events**:
- `LeadCreated`, `LeadQualified`, `LeadConverted`
- `ListingPublished`, `ListingReserved`, `ListingSold`
- `PaymentReceived`, `PaymentCleared`, `RefundIssued`
- `ProjectClosed`, `PlotStatusChanged`
- `ApprovalRequested`, `ApprovalGranted`

### 4. Health Monitor
**Purpose**: Monitor connector health and system status
**Features**:
- **Heartbeat Checks**: Regular health pings to all connectors
- **Failure Detection**: Automatic detection of unhealthy services
- **Alerting**: Notifications for degraded services
- **Circuit Breakers**: Automatic failover for failing services
- **Status Dashboard**: Real-time health status visibility

## Reliability Patterns

### Idempotency Keys
**Implementation**:
- UUID-based idempotency keys for all requests
- 24-hour key expiration with cleanup
- Database-backed key storage with indexing
- Response caching for duplicate requests

**Usage**:
```http
POST /api/v1/deals
Idempotency-Key: 550e8400-e29b-41d4-a716-446655440000
Content-Type: application/json

{
  "party_id": "uuid",
  "plot_id": "uuid",
  "price": 5000000
}
```

### Outbox Pattern
**Implementation**:
- Database table for pending events
- Transactional event creation with business operations
- Background processor for event publishing
- Guaranteed ordering within entity streams

**Schema**:
```sql
CREATE TABLE outbox_events (
  id UUID PRIMARY KEY,
  aggregate_type VARCHAR(50),
  aggregate_id UUID,
  event_type VARCHAR(100),
  payload JSONB,
  created_at TIMESTAMP,
  processed_at TIMESTAMP NULL,
  retry_count INTEGER DEFAULT 0
);
```

### Retry Engine
**Implementation**:
- Exponential backoff: 1s, 2s, 4s, 8s, 16s, 32s, 64s
- Maximum retry count: 10 attempts
- Circuit breaker pattern for persistent failures
- Per-connector retry policies

**Retry Logic**:
```python
def retry_with_backoff(func, max_attempts=10):
    for attempt in range(max_attempts):
        try:
            return func()
        except Exception as e:
            if attempt == max_attempts - 1:
                raise e
            wait_time = 2 ** attempt  # Exponential backoff
            time.sleep(min(wait_time, 60))  # Cap at 60 seconds
```

### Dead Letter Handling
**Implementation**:
- Dead letter queue for permanently failed events
- Manual review and replay capabilities
- Failure categorization and alerting
- Archival after resolution

**Dead Letter Schema**:
```sql
CREATE TABLE dead_letter_events (
  id UUID PRIMARY KEY,
  original_event_id UUID,
  failure_reason TEXT,
  failure_count INTEGER,
  last_attempt_at TIMESTAMP,
  created_at TIMESTAMP,
  resolved_at TIMESTAMP NULL,
  resolution_notes TEXT
);
```

## Security Implementation

### Signed Webhooks
**Implementation**:
- HMAC-SHA256 signature using shared secret
- Timestamp validation (±5 minutes)
- Payload integrity verification
- Secret rotation with overlap period

**Signature Generation**:
```python
import hmac
import hashlib
import time

def generate_signature(secret, payload, timestamp):
    message = f"{timestamp}.{payload}"
    signature = hmac.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()
    return signature
```

### Encryption Layer
**Implementation**:
- AES-256-GCM for payload encryption
- Key derivation from master key + context
- Envelope encryption for key management
- HSM integration for production

**Encrypted Webhook Example**:
```json
{
  "encrypted_payload": "base64_encoded_ciphertext",
  "encryption_key_id": "key_version_2",
  "algorithm": "AES-256-GCM",
  "iv": "base64_encoded_iv"
}
```

### RBAC Integration
**Implementation**:
- JWT tokens with embedded scopes
- Scope validation on every request
- Permission caching with TTL
- Audit logging of access decisions

**Token Payload**:
```json
{
  "user_id": "uuid",
  "roles": ["sales_manager"],
  "scopes": ["county:Nairobi", "project:abc-123"],
  "permissions": ["deal.create", "listing.read"],
  "exp": 1640995200
}
```

## Monitoring & Observability

### Metrics Collection
- **Request Metrics**: Latency, throughput, error rates
- **Event Metrics**: Publish rates, delivery success, lag
- **Health Metrics**: Connector status, queue depths
- **Security Metrics**: Failed authentications, rate limit hits

### Logging
- **Structured Logging**: JSON format with correlation IDs
- **Log Levels**: DEBUG, INFO, WARN, ERROR
- **Log Aggregation**: Centralized logging with search
- **Retention**: 90 days hot, 1 year cold

### Alerting
- **Health Alerts**: Connector failures, high error rates
- **Security Alerts**: Authentication failures, suspicious activity
- **Performance Alerts**: High latency, queue backups
- **Business Alerts**: Failed critical events, data inconsistencies

## Configuration Management

### Connector Configuration
```yaml
connectors:
  zoho_crm:
    url: "https://crm.zoho.com/api/v2"
    auth_type: "oauth2"
    retry_policy:
      max_attempts: 5
      backoff_multiplier: 2
      max_backoff: 300
    webhook_secret: "${ZOHOCRM_WEBHOOK_SECRET}"
    health_check:
      endpoint: "/health"
      interval: 60

  meta_business:
    api_version: "v18.0"
    access_token: "${META_ACCESS_TOKEN}"
    retry_policy:
      max_attempts: 3
      backoff_multiplier: 1.5
      max_backoff: 120
```

### Event Routing Rules
```yaml
event_routes:
  LeadCreated:
    - target: "desktop_app"
      filter: "scope_matches_user"
      transform: "add_listing_context"
    - target: "finance_system"
      filter: "has_financial_impact"
      delay: 300  # 5 minutes

  PaymentCleared:
    - target: "desktop_app"
      priority: "high"
    - target: "website"
      transform: "anonymize_sensitive_data"
```

## Deployment Architecture

### Infrastructure
- **Kubernetes Deployment**: Containerized services
- **Service Mesh**: Istio for traffic management
- **Database**: PostgreSQL with read replicas
- **Message Queue**: Kafka for event streaming
- **Cache**: Redis for session and rate limiting

### Scaling
- **Horizontal Scaling**: Auto-scaling based on load
- **Database Sharding**: By entity type or geography
- **Event Partitioning**: By aggregate ID for ordering
- **Regional Deployment**: Multi-region for disaster recovery

### Disaster Recovery
- **Backup**: Continuous database backups
- **Failover**: Automatic failover to secondary region
- **Data Consistency**: Eventual consistency with conflict resolution
- **Recovery Testing**: Regular DR drills with metrics

## API Documentation

### OpenAPI Specification
- Complete API documentation in OpenAPI 3.0 format
- Interactive documentation with Swagger UI
- SDK generation for client libraries
- Version management with backward compatibility

### Event Catalog
- Comprehensive event documentation
- Schema definitions for all events
- Example payloads and use cases
- Subscription management APIs

## Testing Strategy

### Unit Tests
- Component-level testing with mocks
- Idempotency and retry logic validation
- Security control verification

### Integration Tests
- End-to-end event flows
- External connector testing with sandboxes
- Load testing with simulated traffic

### Chaos Engineering
- Network partition testing
- Service failure injection
- Data consistency validation under failure

This integration layer ensures secure, reliable, and observable communication across the entire UrbanHive ecosystem while maintaining strict separation of concerns and preventing unauthorized direct access between systems.
