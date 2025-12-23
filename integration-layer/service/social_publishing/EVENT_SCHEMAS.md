# Social Publishing Service Event Schemas

This document defines the JSON schemas for all events in the Social Publishing Service, including audit events and AI ledger events. All events follow CloudEvents specification for consistency.

## Event Structure

All events conform to the [CloudEvents](https://cloudevents.io/) specification:

```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.job.created",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    // Event-specific data
  }
}
```

## Audit Events

### Job Lifecycle Events

#### Job Created
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.job.created",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "job_id": "uuid",
    "channel": "x|facebook|instagram|tiktok|linkedin",
    "post_type": "text|image|video|carousel|story|reel|ad|boost",
    "target_account": "string",
    "content_length": 280,
    "business_anchor": {
      "type": "listing|project|event|campaign",
      "id": "uuid"
    },
    "risk_score": 25,
    "created_by": "uuid",
    "idempotency_key": "string",
    "correlation_ids": {
      "crm": "string",
      "analytics": "string"
    }
  }
}
```

#### Job Updated
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.job.updated",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "job_id": "uuid",
    "changes": {
      "content": {
        "old": "Old content",
        "new": "New content"
      },
      "scheduled_at": {
        "old": "2024-01-01T10:00:00Z",
        "new": "2024-01-01T14:00:00Z"
      }
    },
    "updated_by": "uuid",
    "risk_score_change": {
      "old": 25,
      "new": 30
    }
  }
}
```

#### State Transition
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.job.state_changed",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "job_id": "uuid",
    "old_state": "draft",
    "new_state": "brand_review",
    "transitioned_by": "uuid",
    "transition_reason": "Submitted for review",
    "automated": false,
    "risk_score_at_transition": 25,
    "compliance_flags": [
      {
        "type": "content_check",
        "severity": "warning",
        "description": "Content length approaching limit"
      }
    ]
  }
}
```

#### Job Published
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.job.published",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "job_id": "uuid",
    "channel": "x",
    "target_account": "urbanhive",
    "platform_post_id": "1234567890",
    "published_at": "2024-01-01T00:00:00Z",
    "published_by": "uuid",
    "stepup_verification": {
      "method": "webauthn",
      "verified_at": "2024-01-01T00:00:00Z",
      "device_fingerprint": "string"
    },
    "content_hash": "sha256-hash",
    "platform_response": {
      "status": "success",
      "post_url": "https://x.com/user/status/123"
    }
  }
}
```

#### Job Failed
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.job.failed",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "job_id": "uuid",
    "failure_reason": "Rate limit exceeded",
    "failure_code": "RATE_LIMIT_ERROR",
    "retry_count": 2,
    "max_retries": 3,
    "platform_error": {
      "code": 429,
      "message": "Too Many Requests",
      "retry_after": 900
    },
    "failed_at": "2024-01-01T00:00:00Z",
    "can_retry": true
  }
}
```

### Review and Approval Events

#### Review Submitted
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.review.submitted",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "review_id": "uuid",
    "job_id": "uuid",
    "review_type": "brand_review|compliance_review|final_approval",
    "reviewer": "uuid",
    "status": "pending|approved|rejected|escalated",
    "comments": "Review comments",
    "risk_assessment": "Detailed risk assessment notes",
    "compliance_flags": [
      {
        "type": "prohibited_claim",
        "severity": "high",
        "description": "Detected prohibited claim pattern"
      }
    ],
    "submitted_at": "2024-01-01T00:00:00Z"
  }
}
```

#### Approval Requested
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.approval.requested",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "approval_id": "uuid",
    "job_id": "uuid",
    "approval_type": "single|dual|admin",
    "workflow_id": "uuid",
    "required_approvers": ["uuid1", "uuid2"],
    "risk_score": 75,
    "approval_reason": "High risk content requires approval",
    "requested_by": "uuid",
    "expires_at": "2024-01-01T01:00:00Z"
  }
}
```

#### Approval Completed
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.approval.completed",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "approval_id": "uuid",
    "job_id": "uuid",
    "outcome": "approved|rejected|escalated",
    "approved_by": ["uuid1", "uuid2"],
    "approval_notes": {
      "uuid1": "Approved with minor concerns",
      "uuid2": "Approved for publication"
    },
    "rejection_reason": "Content violates brand guidelines",
    "completed_at": "2024-01-01T00:00:00Z",
    "processing_time_seconds": 1800
  }
}
```

### Step-up Authentication Events

#### Step-up Initiated
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.stepup.initiated",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "verification_id": "uuid",
    "job_id": "uuid",
    "user_id": "uuid",
    "method": "webauthn|totp|push",
    "challenge": "challenge-string",
    "expires_at": "2024-01-01T00:30:00Z",
    "device_fingerprint": "device-hash",
    "ip_address": "192.168.1.1",
    "user_agent": "Mozilla/5.0...",
    "initiated_at": "2024-01-01T00:00:00Z"
  }
}
```

#### Step-up Verified
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.stepup.verified",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "verification_id": "uuid",
    "job_id": "uuid",
    "user_id": "uuid",
    "method": "webauthn|totp|push",
    "verified_at": "2024-01-01T00:00:00Z",
    "content_hash": "sha256-hash-of-job-content",
    "signature": "cryptographic-signature",
    "device_fingerprint": "device-hash",
    "ip_address": "192.168.1.1",
    "time_to_verify_seconds": 45
  }
}
```

### Media Events

#### Media Uploaded
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.media.uploaded",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "asset_id": "uuid",
    "filename": "image.jpg",
    "file_size": 2048576,
    "mime_type": "image/jpeg",
    "media_type": "image",
    "sha256_hash": "file-hash",
    "uploaded_by": "uuid",
    "malware_scan_status": "clean|infected|pending",
    "platform_compliance": {
      "x": {"valid": true, "issues": []},
      "facebook": {"valid": true, "issues": []},
      "instagram": {"valid": false, "issues": ["Aspect ratio must be between 0.8 and 1.91"]}
    },
    "metadata": {
      "width": 1920,
      "height": 1080,
      "duration": null,
      "codec": null
    }
  }
}
```

#### Media Accessed
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.media.accessed",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "asset_id": "uuid",
    "accessed_by": "uuid",
    "access_type": "signed_url|direct",
    "ip_address": "192.168.1.1",
    "user_agent": "Mozilla/5.0...",
    "purpose": "job_creation|review|publishing",
    "job_id": "uuid",
    "access_granted": true,
    "denial_reason": null
  }
}
```

### AI Assistance Events

#### AI Request Initiated
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.ai.requested",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "ledger_id": "uuid",
    "job_id": "uuid",
    "user_id": "uuid",
    "tier": "tier_1|tier_2|tier_3",
    "action_type": "draft_copy|suggest_edit|generate_variants|optimize_hashtags|sentiment_analysis|compliance_check",
    "ai_model": "gpt-4|claude-3|gemini-pro",
    "prompt_length": 150,
    "estimated_cost": 0.002,
    "rate_limit_status": {
      "within_limits": true,
      "remaining_requests": 95
    },
    "requested_at": "2024-01-01T00:00:00Z"
  }
}
```

#### AI Response Generated
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.ai.responded",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "ledger_id": "uuid",
    "job_id": "uuid",
    "user_id": "uuid",
    "tier": "tier_1|tier_2|tier_3",
    "action_type": "draft_copy|suggest_edit|generate_variants|optimize_hashtags|sentiment_analysis|compliance_check",
    "ai_model": "gpt-4|claude-3|gemini-pro",
    "response_length": 450,
    "tokens_used": 180,
    "processing_time_ms": 1250,
    "cost_incurred": 0.0018,
    "safety_flags": [],
    "compliance_checks": {
      "passed": true,
      "issues": []
    },
    "content_hash": "sha256-hash-of-response",
    "signature": "ledger-signature",
    "completed_at": "2024-01-01T00:00:02Z"
  }
}
```

#### AI Suggestion Accepted/Rejected
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.ai.suggestion_handled",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "ledger_id": "uuid",
    "job_id": "uuid",
    "user_id": "uuid",
    "action_type": "draft_copy|suggest_edit|generate_variants|optimize_hashtags|sentiment_analysis|compliance_check",
    "outcome": "accepted|rejected",
    "user_modifications": "Additional changes made by user",
    "acceptance_confidence": 0.85,
    "handled_at": "2024-01-01T00:00:00Z",
    "time_to_decide_seconds": 120
  }
}
```

### Security and Operational Events

#### Emergency Stop Activated
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.emergency_stop.activated",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "stop_id": "uuid",
    "reason": "Security incident detected",
    "activated_by": "uuid",
    "duration_seconds": 3600,
    "affected_operations": ["job_publishing", "media_upload"],
    "severity": "critical",
    "auto_deactivation": false,
    "notification_sent": true,
    "activated_at": "2024-01-01T00:00:00Z"
  }
}
```

#### Rate Limit Hit
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.rate_limit.hit",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "user_id": "uuid",
    "operation": "job_create",
    "limit_type": "user_hourly",
    "current_count": 101,
    "limit": 100,
    "window_seconds": 3600,
    "retry_after_seconds": 1800,
    "ip_address": "192.168.1.1",
    "user_agent": "Mozilla/5.0...",
    "occurred_at": "2024-01-01T00:00:00Z"
  }
}
```

#### Content Takedown
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.content.takedown",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "job_id": "uuid",
    "platform_post_id": "1234567890",
    "takedown_reason": "Brand violation",
    "initiated_by": "uuid",
    "platform_deleted": true,
    "internal_archived": true,
    "deletion_attempts": 1,
    "affected_platforms": ["x", "facebook"],
    "content_hash": "sha256-hash",
    "takedown_at": "2024-01-01T00:00:00Z"
  }
}
```

#### Audit Export Requested
```json
{
  "specversion": "1.0",
  "type": "com.urbanhive.socialpublishing.audit.export_requested",
  "source": "social-publishing-service",
  "id": "uuid-string",
  "time": "2024-01-01T00:00:00Z",
  "datacontenttype": "application/json",
  "data": {
    "export_id": "uuid",
    "requested_by": "uuid",
    "export_type": "scheduled|ad_hoc|compliance|investigation",
    "date_range": {
      "start": "2024-01-01T00:00:00Z",
      "end": "2024-01-01T23:59:59Z"
    },
    "filters": {
      "event_types": ["job.published", "approval.completed"],
      "users": ["uuid1", "uuid2"],
      "severity": "high"
    },
    "record_estimate": 1500,
    "requires_approval": true,
    "approved_by": null,
    "requested_at": "2024-01-01T00:00:00Z"
  }
}
```

## Event Routing and Processing

### Event Topics/Queues

Events are categorized and routed to appropriate topics:

- `social-publishing.jobs.*` - Job lifecycle events
- `social-publishing.reviews.*` - Review and approval events
- `social-publishing.security.*` - Security and authentication events
- `social-publishing.media.*` - Media processing events
- `social-publishing.ai.*` - AI assistance events
- `social-publishing.operations.*` - Operational and monitoring events

### Event Consumers

1. **Audit Service** - Consumes all events for immutable audit trail
2. **Analytics Service** - Processes events for business intelligence
3. **Notification Service** - Sends alerts based on event patterns
4. **Compliance Service** - Monitors for compliance violations
5. **Search Indexer** - Updates search indexes for audit queries
6. **Metrics Collector** - Aggregates events for monitoring dashboards

### Event Schema Validation

All events are validated against JSON schemas before publishing:

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["specversion", "type", "source", "id", "time", "datacontenttype", "data"],
  "properties": {
    "specversion": {"const": "1.0"},
    "type": {
      "type": "string",
      "pattern": "^com\\.urbanhive\\.socialpublishing\\..+$"
    },
    "source": {"const": "social-publishing-service"},
    "id": {"type": "string", "format": "uuid"},
    "time": {"type": "string", "format": "date-time"},
    "datacontenttype": {"const": "application/json"},
    "data": {
      "type": "object",
      "required": ["event_timestamp"],
      "properties": {
        "event_timestamp": {"type": "string", "format": "date-time"}
      }
    }
  }
}
```

This ensures all events are properly formatted and contain required metadata for auditing and processing.
