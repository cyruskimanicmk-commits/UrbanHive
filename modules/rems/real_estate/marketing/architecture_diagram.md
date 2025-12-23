# Meta Connector Architecture

## Overview

The Meta connector is a server-to-server integration that enables UrbanHive's real estate management system to create and manage Facebook and Instagram ads through Meta's Marketing API. The system enforces RBAC, approval workflows, and maintains complete audit trails for all operations.

## Core Components

### 1. Marketing Django App
- **Location**: `urbanhive/marketing/`
- **Purpose**: Contains all marketing-related models, services, and API endpoints
- **Key Components**:
  - Models: MarketingJob, Approval workflows, Asset/Token registries
  - Services: MetaConnectorService for API interactions
  - APIs: REST endpoints for job management and admin functions

### 2. Integration Layer
- **Location**: `urbanhive/integration_layer/api/v1/marketing/`
- **Purpose**: REST API endpoints for marketing operations
- **Key Endpoints**:
  - `/marketing/jobs/` - Job CRUD and workflow operations
  - `/marketing/assets/` - Asset management
  - `/marketing/tokens/` - Token management
  - `/marketing/insights/` - Insights pulling
  - `/marketing/conversions/` - Conversion uploads

### 3. Meta Connector Service
- **Location**: `urbanhive/marketing/services.py`
- **Purpose**: Handles all Meta API interactions
- **Features**:
  - Idempotency with action hashing
  - Rate limiting and exponential backoff
  - Retry queues with dead letter routing
  - Payload and execution logging

### 4. Approval Engine Integration
- **Location**: `urbanhive/finance/models/workflows.py`
- **Purpose**: Unified approval workflow for marketing jobs
- **Integration**: Marketing jobs create ApprovalWorkflow instances

### 5. Vault Service
- **Purpose**: Secure token storage and rotation
- **Implementation**: Interface for external vault (HashiCorp Vault, AWS Secrets Manager, etc.)
- **Features**: Dual control rotation with audit logging

## Data Flow Architecture

### Marketing Job Creation Flow

```
User Interface / API Client
           │
           ▼
    MarketingJobViewSet.create()
           │
           ▼
    MarketingJob.objects.create()
           │
           ▼
    MarketingAuditEvent.objects.create()
           │
           ▼
    Response: Job created
```

### Job Approval Flow

```
Draft Job
    │
    ▼
MarketingJobViewSet.submit_for_review()
    │
    ▼
ApprovalWorkflow.objects.create()
    │
    ▼
Stages created with role assignments
    │
    ▼
Job status → REVIEW
    │
    ▼
Approver reviews via UI/API
    │
    ▼
ApprovalStage.approve()
    │
    ▼
Workflow.process_stage_approval()
    │
    ▼
Job status → APPROVED (when all stages complete)
```

### Job Execution Flow

```
Approved Job
    │
    ▼
MarketingJobViewSet.execute()
    │
    ▼
execute_marketing_job_task.delay()
    │
    ▼
MetaConnectorService.execute_job()
    │
    ├──► Check rate limits
    │
    ├──► Get token from vault
    │
    ├──► Validate permissions
    │
    ├──► Create ConnectorExecutionLog
    │
    ├──► Execute API operation
    │       ├──► Campaign creation/update
    │       ├──► Ad set management
    │       ├──► Ad creative handling
    │       └──► Instagram posting
    │
    └──► Update job status
        │
        └──► Log completion/failure
```

### Conversion Upload Flow

```
Finance Milestone Event
    │
    ▼
Conversion event collected
    │
    ▼
MarketingConversionsViewSet.upload_conversions()
    │
    ▼
ConversionUploadBatch.objects.create()
    │
    ▼
upload_conversion_batch_task.delay()
    │
    ▼
MetaConnectorService.upload_conversion_events()
    │
    ├──► Validate consent
    │
    ├──► Hash PII data
    │
    ├──► Call Conversions API
    │
    └──► Update batch status
```

## Security Architecture

### RBAC Integration

```
User Request
    │
    ▼
shared_rbac.permissions.has_permission()
    │
    ├──► Check Django permissions
    │
    ├──► Check role assignments
    │
    └──► Check scope restrictions
        │
        ├──► County scope
        │
        ├──► Project scope
        │
        └──► Business unit scope
```

### Token Security

```
Token Creation/Rotation
    │
    ▼
Admin 1 + Admin 2 dual approval
    │
    ▼
Vault service stores encrypted token
    │
    ▼
MetaTokenRegistry tracks metadata only
    │
    ▼
MarketingAuditEvent logs all changes
```

### API Security

```
Client Request
    │
    ▼
integration_layer middleware
    │
    ├──► Authentication (JWT)
    │
    ├──► RBAC permission check
    │
    ├──► Rate limiting
    │
    ├──► Request logging
    │
    └──► Route to marketing views
```

## Monitoring and Observability

### Metrics Collection

```
MetaConnectorService operations
    │
    ├──► Job throughput (jobs/minute)
    │
    ├──► Execution success rate (%)
    │
    ├──► API call latency (ms)
    │
    ├──► Rate limit events (count)
    │
    ├──► Retry count distribution
    │
    └──► Error rates by type
```

### Alerting

```
Token expiry warnings (7 days)
    │
Rate limit breaches
    │
Execution failure spikes
    │
Approval workflow delays
    │
Conversion upload failures
    │
Unauthorized access attempts
```

### Logging

```
Structured JSON logs for:
    │
    ├──► All API calls (request/response)
    │
    ├──► Job state changes
    │
    ├──► Approval actions
    │
    ├──► Token operations
    │
    ├──► Audit events
    │
    └──► Error conditions
```

## Deployment Architecture

### Service Boundaries

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Web Frontend  │────│ Integration API │────│ Marketing App   │
│                 │    │   (REST)        │    │   (Django)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                                       │
┌─────────────────┐    ┌─────────────────┐             │
│   Vault Service │────│  Meta APIs      │◄────────────┘
│   (External)    │    │                 │
└─────────────────┘    └─────────────────┘
```

### Async Processing

```
Job Execution Queue
    │
    ├──► Celery workers
    │       ├──► Meta API calls
    │       ├──► Retry logic
    │       └──► Dead letter handling
    │
Conversion Upload Queue
    │
    └──► Batch processing workers
```

### Database Schema

```
Core Tables:
    │
    ├──► marketing_job
    │       ├──► Job metadata and status
    │       └──► Links to business entities
    │
    ├──► approval_workflow (shared)
    │       └──► Approval stages and status
    │
    ├──► meta_token_registry
    │       └──► Token metadata (no secrets)
    │
    ├──► marketing_asset_registry
    │       └──► Connected Meta assets
    │
    ├──► connector_execution_log
    │       └──► API call execution tracking
    │
    └──► conversion_upload_batch
            └──► Offline conversion uploads
```

## AI Integration Points

### Content Generation

```
User Request → AI Assistant
    │
    ▼
Draft content/copy
    │
    ▼
User confirmation required
    │
    ▼
Create marketing job
    │
    ▼
Approval workflow
```

### Performance Analysis

```
Insights data → AI Assistant
    │
    ▼
Performance summaries
    │
    ▼
Optimization recommendations
    │
    ▼
User approval for changes
```

### Targeting Assistance

```
Audience data → AI Assistant
    │
    ▼
Targeting suggestions
    │
    ▼
Budget recommendations
    │
    ▼
Job creation with approvals
```

## Failure Modes and Recovery

### Rate Limiting

```
Rate limit hit
    │
    ▼
Exponential backoff
    │
    ▼
Queue for retry
    │
    ▼
Dead letter after max retries
```

### API Failures

```
Meta API error
    │
    ▼
Log error details
    │
    ▼
Retry with backoff
    │
    ▼
Manual intervention if needed
```

### Token Issues

```
Token expired/invalid
    │
    ▼
Alert administrators
    │
    ▼
Block operations
    │
    ▼
Require token rotation
```

This architecture ensures secure, auditable, and reliable Meta marketing operations while maintaining separation of concerns and clear data flows.
