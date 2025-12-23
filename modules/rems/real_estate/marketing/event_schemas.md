# Marketing Event Schemas

This document defines the event schemas for the Meta connector marketing system.

## Event Categories

### Marketing Job Events
Events related to marketing job lifecycle.

#### JobCreated
```json
{
  "event_type": "JobCreated",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "job_id": "MJ-2025-000001",
  "job_type": "CAMPAIGN_CREATE",
  "created_by": "uuid",
  "job_data": {
    "campaign_name": "Spring Property Campaign",
    "budget": 1000.00
  },
  "listing_id": "uuid",
  "lead_id": "uuid",
  "project_id": "uuid",
  "county_scope": "nairobi"
}
```

#### JobSubmittedForReview
```json
{
  "event_type": "JobSubmittedForReview",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "job_id": "MJ-2025-000001",
  "submitted_by": "uuid",
  "approval_workflow_id": "uuid"
}
```

#### JobApproved
```json
{
  "event_type": "JobApproved",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "job_id": "MJ-2025-000001",
  "approved_by": "uuid",
  "stage_number": 2,
  "comments": "Approved for execution"
}
```

#### JobRejected
```json
{
  "event_type": "JobRejected",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "job_id": "MJ-2025-000001",
  "rejected_by": "uuid",
  "stage_number": 1,
  "comments": "Budget too high"
}
```

#### JobExecuted
```json
{
  "event_type": "JobExecuted",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "job_id": "MJ-2025-000001",
  "executed_by": "uuid",
  "execution_result": {
    "campaign_id": "23851234567890123",
    "status": "success"
  }
}
```

#### JobFailed
```json
{
  "event_type": "JobFailed",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "job_id": "MJ-2025-000001",
  "error_message": "Rate limit exceeded",
  "retry_count": 2
}
```

### Asset Management Events

#### AssetConnected
```json
{
  "event_type": "AssetConnected",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "business_portfolio_id": "123456789",
  "asset_type": "AD_ACCOUNT",
  "asset_id": "123456789012345",
  "asset_name": "UrbanHive Ad Account",
  "connected_by": "uuid"
}
```

#### AssetDisconnected
```json
{
  "event_type": "AssetDisconnected",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "business_portfolio_id": "123456789",
  "asset_type": "AD_ACCOUNT",
  "asset_id": "123456789012345",
  "disconnected_by": "uuid"
}
```

### Token Management Events

#### TokenRotated
```json
{
  "event_type": "TokenRotated",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "vault_key_id": "meta_token_001",
  "token_type": "SYSTEM_USER",
  "business_portfolio_id": "123456789",
  "rotated_by": "uuid",
  "new_expires_at": "2025-06-01T12:00:00Z"
}
```

#### TokenRevoked
```json
{
  "event_type": "TokenRevoked",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "vault_key_id": "meta_token_001",
  "token_type": "SYSTEM_USER",
  "business_portfolio_id": "123456789",
  "revoked_by": "uuid"
}
```

### Execution Events

#### ConnectorExecutionStarted
```json
{
  "event_type": "ConnectorExecutionStarted",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "job_id": "MJ-2025-000001",
  "execution_id": "uuid",
  "api_endpoint": "https://graph.facebook.com/v18.0/act_123456789/campaigns",
  "http_method": "POST"
}
```

#### ConnectorExecutionCompleted
```json
{
  "event_type": "ConnectorExecutionCompleted",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "job_id": "MJ-2025-000001",
  "execution_id": "uuid",
  "status": "success",
  "duration_ms": 1250,
  "api_calls_count": 1
}
```

#### ConnectorExecutionFailed
```json
{
  "event_type": "ConnectorExecutionFailed",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "job_id": "MJ-2025-000001",
  "execution_id": "uuid",
  "error_message": "Invalid access token",
  "status_code": 401,
  "retry_count": 0
}
```

### Conversion Events

#### ConversionBatchCreated
```json
{
  "event_type": "ConversionBatchCreated",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "batch_id": "conv_batch_001",
  "dataset_id": "123456789012345",
  "total_events": 150,
  "created_by": "uuid"
}
```

#### ConversionBatchUploaded
```json
{
  "event_type": "ConversionBatchUploaded",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "batch_id": "conv_batch_001",
  "dataset_id": "123456789012345",
  "uploaded_events": 148,
  "failed_events": 2,
  "upload_duration_ms": 5000
}
```

#### ConversionBatchFailed
```json
{
  "event_type": "ConversionBatchFailed",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "batch_id": "conv_batch_001",
  "dataset_id": "123456789012345",
  "error_message": "Dataset not found",
  "failed_events": 150
}
```

### AI Integration Events

#### AIActionProposed
```json
{
  "event_type": "AIActionProposed",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "ai_session_id": "uuid",
  "action_type": "CONTENT_GENERATION",
  "proposed_action": {
    "job_type": "CAMPAIGN_CREATE",
    "job_data": {
      "campaign_name": "AI Generated Campaign",
      "budget": 500.00
    }
  },
  "confidence_score": 0.85,
  "user_id": "uuid"
}
```

#### AIActionApproved
```json
{
  "event_type": "AIActionApproved",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "ai_session_id": "uuid",
  "action_type": "CONTENT_GENERATION",
  "approved_by": "uuid",
  "tier": "TIER_2"
}
```

#### AIActionRejected
```json
{
  "event_type": "AIActionRejected",
  "event_id": "uuid",
  "timestamp": "2025-01-01T12:00:00Z",
  "correlation_id": "uuid",
  "ai_session_id": "uuid",
  "action_type": "BUDGET_CHANGE",
  "rejected_by": "uuid",
  "reason": "Budget exceeds approval threshold"
}
```

## Event Routing

Events are published to the following topics:

- `marketing.jobs.*` - Job lifecycle events
- `marketing.assets.*` - Asset management events
- `marketing.tokens.*` - Token management events
- `marketing.execution.*` - Connector execution events
- `marketing.conversions.*` - Conversion upload events
- `marketing.ai.*` - AI integration events

## Schema Validation

All events must include:
- `event_type`: String identifier for the event type
- `event_id`: UUID for event deduplication
- `timestamp`: ISO 8601 formatted timestamp
- `correlation_id`: UUID linking related events

Event consumers should validate schemas and handle unknown event types gracefully.
