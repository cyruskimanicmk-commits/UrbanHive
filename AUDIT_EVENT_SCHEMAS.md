Audit Event Schemas
===================

This document defines the audit event schemas for the UrbanHive integrated real estate ecosystem. All audit events are immutable, encrypted, and stored with full context for compliance, investigation, and system reconstruction.

## Core Audit Event Structure

All audit events follow this base schema:

```json
{
  "event_id": "uuid",
  "event_type": "string",
  "entity_type": "party|project|plot|listing|deal|receipt|journal|task|approval|user|system",
  "entity_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "ISO8601 datetime",
  "user_id": "uuid",
  "user_role": "string",
  "user_scopes": ["county: Nairobi", "project: abc-123"],
  "source_system": "website|desktop|finance|integration|admin",
  "source_ip": "string",
  "user_agent": "string",
  "session_id": "uuid",
  "event_data": {},
  "previous_state": {},
  "new_state": {},
  "justification": "string",
  "compliance_flags": ["gdpr", "finance_regulation"],
  "encrypted_payload": "base64",
  "hash_chain": "sha256"
}
```

## Event Categories

### 1. Authentication & Authorization Events

#### USER_LOGIN
```json
{
  "event_type": "USER_LOGIN",
  "entity_type": "user",
  "entity_id": "user_uuid",
  "event_data": {
    "login_method": "password|mfa|oauth",
    "success": true,
    "failure_reason": "invalid_credentials|account_locked",
    "mfa_used": true,
    "ip_address": "192.168.1.1",
    "device_fingerprint": "sha256_hash"
  },
  "compliance_flags": ["security"]
}
```

#### USER_LOGOUT
```json
{
  "event_type": "USER_LOGOUT",
  "entity_type": "user",
  "entity_id": "user_uuid",
  "event_data": {
    "session_duration": 3600,
    "logout_type": "manual|timeout|forced"
  }
}
```

#### PERMISSION_DENIED
```json
{
  "event_type": "PERMISSION_DENIED",
  "entity_type": "any",
  "entity_id": "entity_uuid",
  "event_data": {
    "operation": "read|create|update|delete",
    "required_permission": "project.create",
    "user_permissions": ["project.read", "plot.read"],
    "scope_violation": "county: Nairobi required, user has county: Mombasa"
  },
  "compliance_flags": ["security", "access_control"]
}
```

#### ROLE_CHANGE
```json
{
  "event_type": "ROLE_CHANGE",
  "entity_type": "user",
  "entity_id": "user_uuid",
  "previous_state": {
    "roles": ["sales_agent"],
    "scopes": ["project: abc-123"]
  },
  "new_state": {
    "roles": ["sales_manager"],
    "scopes": ["project: abc-123", "project: def-456"]
  },
  "justification": "Promotion to sales manager",
  "compliance_flags": ["access_control", "hr_compliance"]
}
```

### 2. Entity Lifecycle Events

#### ENTITY_CREATED
```json
{
  "event_type": "ENTITY_CREATED",
  "entity_type": "party|project|plot|listing|deal|receipt|journal|task|approval",
  "entity_id": "entity_uuid",
  "event_data": {
    "creation_method": "manual|api|import|system",
    "source_template": "uuid",
    "initial_values": {}
  },
  "new_state": {},
  "compliance_flags": ["data_creation"]
}
```

#### ENTITY_UPDATED
```json
{
  "event_type": "ENTITY_UPDATED",
  "entity_type": "party|project|plot|listing|deal|receipt|journal|task|approval",
  "entity_id": "entity_uuid",
  "event_data": {
    "changed_fields": ["price", "status"],
    "update_reason": "market_adjustment|correction|system_update"
  },
  "previous_state": {},
  "new_state": {},
  "compliance_flags": ["data_modification"]
}
```

#### ENTITY_DELETED
```json
{
  "event_type": "ENTITY_DELETED",
  "entity_type": "party|project|plot|listing|deal|receipt|journal|task|approval",
  "entity_id": "entity_uuid",
  "event_data": {
    "deletion_reason": "duplicate|invalid|retirement",
    "retention_period": "7_years|permanent",
    "archival_location": "encrypted_backup_uuid"
  },
  "previous_state": {},
  "compliance_flags": ["data_deletion", "retention"]
}
```

#### ENTITY_STATE_CHANGED
```json
{
  "event_type": "ENTITY_STATE_CHANGED",
  "entity_type": "project|plot|listing|deal|task|approval",
  "entity_id": "entity_uuid",
  "event_data": {
    "state_machine": "project_lifecycle|listing_publication|deal_progression",
    "transition": "draft->approved",
    "trigger": "manual|automatic|approval"
  },
  "previous_state": {"status": "draft"},
  "new_state": {"status": "approved"},
  "compliance_flags": ["state_transition"]
}
```

### 3. Financial Events

#### JOURNAL_POSTED
```json
{
  "event_type": "JOURNAL_POSTED",
  "entity_type": "journal",
  "entity_id": "journal_uuid",
  "event_data": {
    "journal_type": "sale|receipt|payment|adjustment",
    "amount": 5000000,
    "currency": "KES",
    "posting_rule": "sale_revenue",
    "period": "2024-01",
    "reversible": true
  },
  "new_state": {
    "debit_entries": [{"account": "revenue", "amount": 5000000}],
    "credit_entries": [{"account": "receivable", "amount": 5000000}]
  },
  "compliance_flags": ["finance", "double_entry", "audit_trail"]
}
```

#### RECEIPT_RECORDED
```json
{
  "event_type": "RECEIPT_RECORDED",
  "entity_type": "receipt",
  "entity_id": "receipt_uuid",
  "event_data": {
    "amount": 2000000,
    "method": "mpesa|bank|cash",
    "reference": "MPESA123456",
    "cleared": true,
    "cleared_at": "2024-01-01T10:00:00Z",
    "finance_confirmed": true
  },
  "compliance_flags": ["finance", "cash_receipt"]
}
```

#### PAYMENT_PROCESSED
```json
{
  "event_type": "PAYMENT_PROCESSED",
  "entity_type": "deal",
  "entity_id": "deal_uuid",
  "event_data": {
    "amount": 1000000,
    "installment_number": 1,
    "total_installments": 5,
    "payment_schedule": "uuid",
    "method": "mpesa",
    "processed_by": "finance_system",
    "reconciled": true
  },
  "compliance_flags": ["finance", "payment_processing"]
}
```

#### PERIOD_CLOSED
```json
{
  "event_type": "PERIOD_CLOSED",
  "entity_type": "accounting_period",
  "entity_id": "period_uuid",
  "event_data": {
    "period": "2024-01",
    "closing_balance": 50000000,
    "adjustments_count": 5,
    "reconciliations_complete": true,
    "audit_ready": true
  },
  "compliance_flags": ["finance", "period_close", "audit_ready"]
}
```

### 4. Approval & Compliance Events

#### APPROVAL_REQUESTED
```json
{
  "event_type": "APPROVAL_REQUESTED",
  "entity_type": "approval",
  "entity_id": "approval_uuid",
  "event_data": {
    "request_type": "listing_publish|price_change|deal_approve",
    "entity_type": "listing|deal|receipt",
    "entity_id": "target_entity_uuid",
    "urgency": "normal|high|critical",
    "sla_hours": 24
  },
  "new_state": {"status": "pending"},
  "compliance_flags": ["approval_workflow"]
}
```

#### APPROVAL_DECISION
```json
{
  "event_type": "APPROVAL_DECISION",
  "entity_type": "approval",
  "entity_id": "approval_uuid",
  "event_data": {
    "decision": "approved|rejected|escalated",
    "approver_role": "admin1|sales_manager|finance_director",
    "decision_time_seconds": 1800,
    "justification": "Approved based on market analysis",
    "conditions": ["additional_review_required"]
  },
  "previous_state": {"status": "pending"},
  "new_state": {"status": "approved"},
  "compliance_flags": ["approval_workflow", "decision_record"]
}
```

#### COMPLIANCE_CHECK
```json
{
  "event_type": "COMPLIANCE_CHECK",
  "entity_type": "any",
  "entity_id": "entity_uuid",
  "event_data": {
    "check_type": "kyc|legal|regulatory|data_protection",
    "result": "passed|failed|flagged",
    "severity": "low|medium|high",
    "remediation_required": true,
    "remediation_deadline": "2024-02-01",
    "automated": true
  },
  "compliance_flags": ["compliance", "regulatory"]
}
```

### 5. Integration & System Events

#### WEBHOOK_SENT
```json
{
  "event_type": "WEBHOOK_SENT",
  "entity_type": "integration",
  "entity_id": "webhook_uuid",
  "event_data": {
    "endpoint": "https://crm.zoho.com/webhook",
    "event_type": "lead_created",
    "payload_hash": "sha256",
    "signature_used": true,
    "response_status": 200,
    "retry_count": 0
  },
  "compliance_flags": ["integration", "data_transmission"]
}
```

#### API_CALLED
```json
{
  "event_type": "API_CALLED",
  "entity_type": "api",
  "entity_id": "request_uuid",
  "event_data": {
    "method": "GET|POST|PUT|DELETE",
    "endpoint": "/api/v1/listings",
    "response_status": 200,
    "response_time_ms": 150,
    "rate_limited": false,
    "cached": false
  },
  "compliance_flags": ["api_usage"]
}
```

#### SYNC_COMPLETED
```json
{
  "event_type": "SYNC_COMPLETED",
  "entity_type": "sync",
  "entity_id": "sync_uuid",
  "event_data": {
    "sync_type": "desktop_to_cloud|cloud_to_desktop",
    "entities_synced": 150,
    "conflicts_resolved": 2,
    "duration_seconds": 45,
    "success": true,
    "last_sync_version": "abc-123"
  },
  "compliance_flags": ["data_sync", "offline_sync"]
}
```

### 6. Marketing & AI Events

#### AD_PUBLISHED
```json
{
  "event_type": "AD_PUBLISHED",
  "entity_type": "marketing_campaign",
  "entity_id": "campaign_uuid",
  "event_data": {
    "platform": "facebook|instagram",
    "ad_type": "image|video|carousel",
    "target_audience": "county: Nairobi, price_range: 5M-10M",
    "budget": 50000,
    "approved_by": "admin1",
    "approval_workflow": "uuid"
  },
  "compliance_flags": ["marketing", "ad_spend"]
}
```

#### AI_INTERACTION
```json
{
  "event_type": "AI_INTERACTION",
  "entity_type": "ai_session",
  "entity_id": "session_uuid",
  "event_data": {
    "query": "Generate email for lead",
    "tools_used": ["email_draft", "lead_lookup"],
    "user_confirmation_required": true,
    "user_confirmed": true,
    "admin_approval_required": false,
    "rbac_scope_applied": ["project: abc-123"],
    "response_generated": true
  },
  "compliance_flags": ["ai_usage", "data_access"]
}
```

### 7. System & Security Events

#### BACKUP_COMPLETED
```json
{
  "event_type": "BACKUP_COMPLETED",
  "entity_type": "backup",
  "entity_id": "backup_uuid",
  "event_data": {
    "backup_type": "full|incremental|encrypted",
    "size_bytes": 1073741824,
    "duration_seconds": 1800,
    "encryption_key_version": "v2",
    "storage_location": "s3://backup-bucket",
    "verification_passed": true
  },
  "compliance_flags": ["backup", "data_protection"]
}
```

#### SECURITY_INCIDENT
```json
{
  "event_type": "SECURITY_INCIDENT",
  "entity_type": "security",
  "entity_id": "incident_uuid",
  "event_data": {
    "incident_type": "unauthorized_access|suspicious_activity|data_breach",
    "severity": "low|medium|high|critical",
    "affected_entities": 5,
    "remediation_actions": ["password_reset", "session_kill"],
    "reported_to_authorities": false,
    "containment_time_minutes": 15
  },
  "compliance_flags": ["security", "incident_response"]
}
```

## Event Storage & Processing

### Storage Architecture
- **Primary Storage**: Encrypted PostgreSQL with partitioning by month
- **Long-term Retention**: Encrypted cloud storage with immutable versioning
- **Backup**: Encrypted backups with tested restore procedures

### Hash Chain Integrity
- Each event includes `hash_chain` = SHA256(previous_event_hash + current_event_data)
- Enables tamper detection and chronological verification
- Chain validated during compliance audits

### Encryption
- **Sensitive Data**: AES-256 encryption with key rotation
- **Key Management**: HSM-backed with dual control access
- **Field-level Encryption**: SSN, financial data, personal identifiers

### Event Processing
- **Real-time**: Events streamed to monitoring systems
- **Batch**: Daily aggregation for analytics and reporting
- **Archival**: Automatic migration to cold storage after 1 year

## Query & Analysis

### Audit Queries
- **Entity History**: All changes to specific entity
- **User Activity**: All actions by specific user
- **Time Range**: Events within date range
- **Event Type**: Filter by event categories
- **Compliance Reports**: GDPR, SOX, regulatory requirements

### Analytics
- **Anomaly Detection**: Unusual patterns or access attempts
- **Compliance Monitoring**: Required audit trails and approvals
- **Performance Metrics**: System usage and approval workflows
- **Security Dashboard**: Real-time security monitoring

## Retention Policies

### Event Retention
- **Critical Events**: 7 years (legal requirement)
- **Operational Events**: 2 years
- **Debug Events**: 90 days
- **Archived Events**: 10+ years in cold storage

### Data Classification
- **Public**: Basic operational events
- **Internal**: Business-sensitive events
- **Restricted**: Financial and personal data
- **Confidential**: Security and incident events
