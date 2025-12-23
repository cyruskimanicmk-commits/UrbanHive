# Social Publishing Service Database Schema

This document describes the complete database schema for the Social Publishing Service, including all tables, columns, relationships, and constraints.

## Overview

The Social Publishing Service uses PostgreSQL with Django ORM. All tables use UUID primary keys and include standard audit fields (created_at, updated_at).

## Tables

### 1. social_publishing_socialjob

Main table for social media jobs.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique job identifier |
| idempotency_key | VARCHAR(255) | UNIQUE | Prevents duplicate job creation |
| channel | VARCHAR(20) | NOT NULL | Platform (x, facebook, instagram, tiktok, linkedin) |
| target_account | VARCHAR(255) | NOT NULL | Platform account handle or page ID |
| post_type | VARCHAR(20) | NOT NULL | Type of post (text, image, video, etc.) |
| content | TEXT | NOT NULL | Main post content |
| hashtags | TEXT |  | Comma-separated hashtags |
| mentions | TEXT |  | Comma-separated user mentions |
| media_attachments | JSONB | DEFAULT [] | List of media objects |
| links | JSONB | DEFAULT [] | List of links with display text and URLs |
| scheduled_at | TIMESTAMPTZ | NULL | When to publish |
| timezone | VARCHAR(50) | DEFAULT 'UTC' | Timezone for scheduling |
| business_anchor_type | VARCHAR(20) | NOT NULL | Type of business object (listing, project, etc.) |
| business_anchor_id | UUID | NOT NULL | ID of anchored business object |
| crm_correlation_id | VARCHAR(255) |  | CRM system correlation ID |
| analytics_correlation_id | VARCHAR(255) |  | Analytics system correlation ID |
| state | VARCHAR(20) | DEFAULT 'draft' | Job state in state machine |
| risk_score | INTEGER | DEFAULT 0 | Calculated risk score (0-100) |
| stepup_token | VARCHAR(255) |  | Token for step-up verification |
| stepup_expires_at | TIMESTAMPTZ | NULL | Step-up token expiration |
| platform_post_id | VARCHAR(255) |  | ID returned by platform API |
| platform_response | JSONB | DEFAULT {} | Full platform API response |
| created_by_id | UUID | FOREIGN KEY | User who created the job |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |
| published_at | TIMESTAMPTZ | NULL | When job was published |
| published_by_id | UUID | FOREIGN KEY | User who published the job |
| failure_reason | TEXT |  | Reason for failure if any |
| retry_count | INTEGER | DEFAULT 0 | Number of retry attempts |

**Indexes:**
- PRIMARY KEY on id
- UNIQUE on idempotency_key
- INDEX on (channel, state)
- INDEX on (business_anchor_type, business_anchor_id)
- INDEX on scheduled_at
- INDEX on (created_by_id, state)

### 2. social_publishing_socialjobreview

Review records for jobs.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique review identifier |
| social_job_id | UUID | FOREIGN KEY | Related job |
| review_type | VARCHAR(20) | NOT NULL | Type of review (brand, compliance, final) |
| status | VARCHAR(20) | DEFAULT 'pending' | Review status |
| reviewer_id | UUID | FOREIGN KEY | User performing review |
| comments | TEXT |  | Review comments |
| reviewed_at | TIMESTAMPTZ | NULL | When review was completed |
| risk_assessment | TEXT |  | Detailed risk assessment |
| compliance_flags | JSONB | DEFAULT [] | Compliance issues found |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

**Indexes:**
- PRIMARY KEY on id
- UNIQUE on (social_job_id, review_type, reviewer_id)
- INDEX on -created_at

### 3. social_publishing_stepupverification

Step-up verification records.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique verification identifier |
| social_job_id | UUID | FOREIGN KEY | Related job |
| method | VARCHAR(20) | NOT NULL | Verification method (webauthn, totp, push) |
| user_id | UUID | FOREIGN KEY | User who performed verification |
| challenge | VARCHAR(255) | NOT NULL | Cryptographic challenge |
| response | TEXT | NOT NULL | Verification response |
| device_fingerprint | VARCHAR(255) |  | Device identifier |
| ip_address | INET | NULL | IP address of verification |
| user_agent | TEXT |  | User agent string |
| content_hash | VARCHAR(128) | NOT NULL | SHA256 hash of job content |
| signature | TEXT | NOT NULL | Cryptographic signature |
| verified_at | TIMESTAMPTZ | DEFAULT NOW() | Verification timestamp |
| expires_at | TIMESTAMPTZ | NOT NULL | Expiration timestamp |
| is_valid | BOOLEAN | DEFAULT TRUE | Whether verification is still valid |
| invalidation_reason | TEXT |  | Reason for invalidation if any |

**Indexes:**
- PRIMARY KEY on id
- INDEX on (social_job_id, is_valid)
- INDEX on expires_at

### 4. social_publishing_approvalworkflow

Approval workflow definitions.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique workflow identifier |
| name | VARCHAR(255) | UNIQUE | Workflow name |
| description | TEXT |  | Workflow description |
| risk_threshold_low | INTEGER | DEFAULT 0 | Low risk threshold |
| risk_threshold_medium | INTEGER | DEFAULT 50 | Medium risk threshold |
| risk_threshold_high | INTEGER | DEFAULT 80 | High risk threshold |
| single_approver_roles | JSONB | DEFAULT [] | Roles for single approval |
| dual_approver_roles | JSONB | DEFAULT [] | Roles for dual approval |
| admin_approver_roles | JSONB | DEFAULT [] | Roles for admin approval |
| special_routing_rules | JSONB | DEFAULT {} | Special routing logic |
| is_active | BOOLEAN | DEFAULT TRUE | Whether workflow is active |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

**Indexes:**
- PRIMARY KEY on id
- UNIQUE on name

### 5. social_publishing_approvalrequest

Individual approval requests.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique request identifier |
| social_job_id | UUID | FOREIGN KEY | Related job |
| workflow_id | UUID | FOREIGN KEY | Approval workflow |
| approval_type | VARCHAR(20) | NOT NULL | Type of approval needed |
| status | VARCHAR(20) | DEFAULT 'pending' | Request status |
| required_approvers | JSONB | DEFAULT [] | Required approvers |
| current_approvers | JSONB | DEFAULT [] | Who has approved |
| approval_notes | JSONB | DEFAULT {} | Approval comments |
| rejection_reason | TEXT |  | Rejection reason |
| requested_at | TIMESTAMPTZ | DEFAULT NOW() | Request timestamp |
| expires_at | TIMESTAMPTZ | NULL | Expiration timestamp |
| completed_at | TIMESTAMPTZ | NULL | Completion timestamp |
| escalated_to_id | UUID | FOREIGN KEY | Escalated to user |
| escalation_reason | TEXT |  | Escalation reason |

**Indexes:**
- PRIMARY KEY on id
- INDEX on (social_job_id, status)
- INDEX on (status, expires_at)

### 6. social_publishing_approvalpolicy

Dynamic approval policies.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique policy identifier |
| name | VARCHAR(255) | UNIQUE | Policy name |
| description | TEXT |  | Policy description |
| conditions | JSONB | DEFAULT {} | Policy trigger conditions |
| actions | JSONB | DEFAULT {} | Policy actions |
| priority | INTEGER | DEFAULT 0 | Policy priority |
| is_active | BOOLEAN | DEFAULT TRUE | Whether policy is active |
| created_by_id | UUID | FOREIGN KEY | User who created policy |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |
| activation_count | INTEGER | DEFAULT 0 | Times policy was activated |
| last_activated_at | TIMESTAMPTZ | NULL | Last activation |

**Indexes:**
- PRIMARY KEY on id
- UNIQUE on name
- INDEX on (-priority, -created_at)

### 7. social_publishing_mediaasset

Encrypted media assets.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique asset identifier |
| original_filename | VARCHAR(255) | NOT NULL | Original filename |
| file_size | BIGINT | NOT NULL | File size in bytes |
| mime_type | VARCHAR(100) | NOT NULL | MIME type |
| media_type | VARCHAR(20) | NOT NULL | Type (image, video, gif, document) |
| encrypted_file_path | VARCHAR(500) | NOT NULL | Path to encrypted file |
| encryption_key | VARCHAR(255) | NOT NULL | Encryption key |
| encryption_iv | VARCHAR(255) | NOT NULL | Initialization vector |
| sha256_hash | VARCHAR(64) | UNIQUE | File hash |
| width | INTEGER | NULL | Image/video width |
| height | INTEGER | NULL | Image/video height |
| duration | FLOAT | NULL | Video duration |
| malware_scan_status | VARCHAR(20) | DEFAULT 'pending' | Scan status |
| malware_scan_result | JSONB | DEFAULT {} | Scan results |
| platform_requirements | JSONB | DEFAULT {} | Platform compliance |
| uploaded_by_id | UUID | FOREIGN KEY | User who uploaded |
| is_approved | BOOLEAN | DEFAULT FALSE | Approved for use |
| uploaded_at | TIMESTAMPTZ | DEFAULT NOW() | Upload timestamp |
| approved_at | TIMESTAMPTZ | NULL | Approval timestamp |
| approved_by_id | UUID | FOREIGN KEY | User who approved |

**Indexes:**
- PRIMARY KEY on id
- INDEX on (media_type, is_approved)
- INDEX on malware_scan_status
- UNIQUE on sha256_hash

### 8. social_publishing_mediatemplate

Media templates for branding.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique template identifier |
| name | VARCHAR(255) | UNIQUE | Template name |
| description | TEXT |  | Template description |
| template_type | VARCHAR(20) | NOT NULL | Type (overlay, frame, watermark, filter) |
| template_assets | JSONB | DEFAULT [] | Template assets |
| config | JSONB | DEFAULT {} | Template configuration |
| created_by_id | UUID | FOREIGN KEY | User who created |
| is_public | BOOLEAN | DEFAULT FALSE | Available to all users |
| usage_count | INTEGER | DEFAULT 0 | Times used |
| last_used_at | TIMESTAMPTZ | NULL | Last usage |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

**Indexes:**
- PRIMARY KEY on id
- UNIQUE on name
- INDEX on (-usage_count, -created_at)

### 9. social_publishing_mediaprocessingjob

Background media processing jobs.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique job identifier |
| media_asset_id | UUID | FOREIGN KEY | Related media asset |
| operation | VARCHAR(20) | NOT NULL | Operation type |
| status | VARCHAR(20) | DEFAULT 'pending' | Job status |
| parameters | JSONB | DEFAULT {} | Operation parameters |
| result | JSONB | DEFAULT {} | Operation result |
| error_message | TEXT |  | Error message if failed |
| retry_count | INTEGER | DEFAULT 0 | Retry attempts |
| started_at | TIMESTAMPTZ | NULL | Start timestamp |
| completed_at | TIMESTAMPTZ | NULL | Completion timestamp |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**Indexes:**
- PRIMARY KEY on id
- INDEX on (media_asset_id, status)
- INDEX on (operation, status)

### 10. social_publishing_auditevent

Immutable audit events.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique event identifier |
| event_type | VARCHAR(100) | NOT NULL | Type of event |
| event_subtype | VARCHAR(100) |  | Event subtype |
| social_job_id | UUID | FOREIGN KEY | Related job |
| actor_id | UUID | FOREIGN KEY | User who performed action |
| actor_ip | INET | NULL | Actor IP address |
| actor_user_agent | TEXT |  | Actor user agent |
| actor_session_id | VARCHAR(255) |  | Session identifier |
| old_values | JSONB | DEFAULT {} | Previous values |
| new_values | JSONB | DEFAULT {} | New values |
| event_data | JSONB | DEFAULT {} | Additional event data |
| business_anchor_type | VARCHAR(50) |  | Business object type |
| business_anchor_id | UUID | NULL | Business object ID |
| risk_score_at_event | INTEGER | NULL | Risk score at event time |
| compliance_flags | JSONB | DEFAULT [] | Compliance flags |
| content_hash | VARCHAR(128) |  | Event content hash |
| signature | TEXT |  | Cryptographic signature |
| occurred_at | TIMESTAMPTZ | DEFAULT NOW() | Event timestamp |
| category | VARCHAR(50) | NOT NULL | Event category |
| severity | VARCHAR(20) | DEFAULT 'low' | Event severity |

**Indexes:**
- PRIMARY KEY on id
- INDEX on (event_type, occurred_at)
- INDEX on (actor_id, occurred_at)
- INDEX on (social_job_id, occurred_at)
- INDEX on (category, severity)
- INDEX on (business_anchor_type, business_anchor_id)

### 11. social_publishing_auditexport

Controlled audit data exports.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique export identifier |
| name | VARCHAR(255) | NOT NULL | Export name |
| description | TEXT |  | Export description |
| export_type | VARCHAR(20) | NOT NULL | Type of export |
| start_date | TIMESTAMPTZ | NOT NULL | Export start date |
| end_date | TIMESTAMPTZ | NOT NULL | Export end date |
| filters | JSONB | DEFAULT {} | Applied filters |
| record_count | INTEGER | DEFAULT 0 | Number of records |
| file_path | VARCHAR(500) |  | Export file path |
| file_hash | VARCHAR(128) |  | Export file hash |
| requested_by_id | UUID | FOREIGN KEY | User who requested |
| approved_by_id | UUID | FOREIGN KEY | User who approved |
| status | VARCHAR(20) | DEFAULT 'pending' | Export status |
| approval_required | BOOLEAN | DEFAULT TRUE | Requires approval |
| approval_reason | TEXT |  | Approval notes |
| requested_at | TIMESTAMPTZ | DEFAULT NOW() | Request timestamp |
| approved_at | TIMESTAMPTZ | NULL | Approval timestamp |
| completed_at | TIMESTAMPTZ | NULL | Completion timestamp |
| expires_at | TIMESTAMPTZ | NULL | Expiration timestamp |
| encryption_key | VARCHAR(255) |  | Export encryption key |
| access_log | JSONB | DEFAULT [] | Access log |

**Indexes:**
- PRIMARY KEY on id
- INDEX on (status, requested_at)
- INDEX on (export_type, status)

### 12. social_publishing_auditalert

Automated audit alerts.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique alert identifier |
| alert_type | VARCHAR(20) | NOT NULL | Type of alert |
| title | VARCHAR(255) | NOT NULL | Alert title |
| description | TEXT | NOT NULL | Alert description |
| severity | VARCHAR(20) | NOT NULL | Alert severity |
| related_events | JSONB | DEFAULT [] | Related event IDs |
| alert_data | JSONB | DEFAULT {} | Additional alert data |
| status | VARCHAR(20) | DEFAULT 'new' | Alert status |
| assigned_to_id | UUID | FOREIGN KEY | Assigned user |
| resolution_notes | TEXT |  | Resolution notes |
| detected_at | TIMESTAMPTZ | DEFAULT NOW() | Detection timestamp |
| resolved_at | TIMESTAMPTZ | NULL | Resolution timestamp |
| escalated | BOOLEAN | DEFAULT FALSE | Whether escalated |
| escalation_reason | TEXT |  | Escalation reason |

**Indexes:**
- PRIMARY KEY on id
- INDEX on (alert_type, status)
- INDEX on (severity, status)

### 13. social_publishing_aiactionledger

AI action ledger.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique entry identifier |
| social_job_id | UUID | FOREIGN KEY | Related job |
| tier | VARCHAR(10) | NOT NULL | AI tier (tier_1, tier_2, tier_3) |
| action_type | VARCHAR(20) | NOT NULL | Type of AI action |
| requested_by_id | UUID | FOREIGN KEY | User who requested |
| ai_model | VARCHAR(100) | NOT NULL | AI model used |
| prompt | TEXT | NOT NULL | Prompt sent to AI |
| system_prompt | TEXT |  | System prompt |
| ai_response | TEXT | NOT NULL | AI response |
| processed_response | JSONB | DEFAULT {} | Processed response |
| content_before | TEXT |  | Content before AI action |
| content_after | TEXT |  | Content after AI action |
| user_accepted | BOOLEAN | NULL | Whether user accepted |
| user_modifications | TEXT |  | User modifications |
| platform_post_id | VARCHAR(255) |  | Platform post ID |
| platform_result | JSONB | DEFAULT {} | Platform result |
| safety_flags | JSONB | DEFAULT [] | AI safety flags |
| compliance_checks | JSONB | DEFAULT {} | Compliance results |
| processing_time_ms | INTEGER | NULL | Processing time |
| token_count | INTEGER | NULL | Tokens used |
| content_hash | VARCHAR(128) | NOT NULL | Content hash |
| signature | TEXT | NOT NULL | Cryptographic signature |
| requested_at | TIMESTAMPTZ | DEFAULT NOW() | Request timestamp |
| completed_at | TIMESTAMPTZ | NULL | Completion timestamp |

**Indexes:**
- PRIMARY KEY on id
- INDEX on (social_job_id, tier)
- INDEX on (action_type, requested_at)
- INDEX on (requested_by_id, requested_at)
- INDEX on (tier, user_accepted)

### 14. social_publishing_aiusagemetrics

AI usage metrics.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique metrics identifier |
| period_start | TIMESTAMPTZ | NOT NULL | Period start |
| period_end | TIMESTAMPTZ | NOT NULL | Period end |
| total_requests | INTEGER | DEFAULT 0 | Total requests |
| requests_by_tier | JSONB | DEFAULT {} | Requests by tier |
| requests_by_action | JSONB | DEFAULT {} | Requests by action |
| requests_by_user | JSONB | DEFAULT {} | Requests by user |
| avg_processing_time_ms | FLOAT | NULL | Average processing time |
| total_tokens_used | INTEGER | DEFAULT 0 | Total tokens |
| cost_estimate | DECIMAL(10,4) | NULL | Cost estimate |
| acceptance_rate | FLOAT | NULL | Acceptance rate |
| user_modification_rate | FLOAT | NULL | Modification rate |
| safety_flags_count | INTEGER | DEFAULT 0 | Safety flags |
| blocked_actions_count | INTEGER | DEFAULT 0 | Blocked actions |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |

**Indexes:**
- PRIMARY KEY on id
- INDEX on (period_start, period_end)

### 15. social_publishing_aitierpolicy

AI tier policies.

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | UUID | PRIMARY KEY | Unique policy identifier |
| tier | VARCHAR(10) | UNIQUE | AI tier |
| allowed_actions | JSONB | DEFAULT [] | Allowed actions |
| restrictions | JSONB | DEFAULT {} | Tier restrictions |
| requests_per_hour | INTEGER | DEFAULT 100 | Hourly limit |
| requests_per_day | INTEGER | DEFAULT 1000 | Daily limit |
| requires_approval | BOOLEAN | DEFAULT FALSE | Requires approval |
| approver_roles | JSONB | DEFAULT [] | Approver roles |
| log_all_actions | BOOLEAN | DEFAULT TRUE | Log all actions |
| alert_on_anomalies | BOOLEAN | DEFAULT FALSE | Alert on anomalies |
| is_active | BOOLEAN | DEFAULT TRUE | Policy active |
| created_at | TIMESTAMPTZ | DEFAULT NOW() | Creation timestamp |
| updated_at | TIMESTAMPTZ | DEFAULT NOW() | Last update timestamp |

**Indexes:**
- PRIMARY KEY on id
- UNIQUE on tier

## Relationships

- `social_publishing_socialjob.created_by_id` → `core_user.id`
- `social_publishing_socialjob.published_by_id` → `core_user.id`
- `social_publishing_socialjobreview.social_job_id` → `social_publishing_socialjob.id`
- `social_publishing_socialjobreview.reviewer_id` → `core_user.id`
- `social_publishing_stepupverification.social_job_id` → `social_publishing_socialjob.id`
- `social_publishing_stepupverification.user_id` → `core_user.id`
- `social_publishing_approvalrequest.social_job_id` → `social_publishing_socialjob.id`
- `social_publishing_approvalrequest.workflow_id` → `social_publishing_approvalworkflow.id`
- `social_publishing_approvalrequest.escalated_to_id` → `core_user.id`
- `social_publishing_approvalpolicy.created_by_id` → `core_user.id`
- `social_publishing_mediaasset.uploaded_by_id` → `core_user.id`
- `social_publishing_mediaasset.approved_by_id` → `core_user.id`
- `social_publishing_mediatemplate.created_by_id` → `core_user.id`
- `social_publishing_mediaprocessingjob.media_asset_id` → `social_publishing_mediaasset.id`
- `social_publishing_auditevent.social_job_id` → `social_publishing_socialjob.id`
- `social_publishing_auditevent.actor_id` → `core_user.id`
- `social_publishing_auditexport.requested_by_id` → `core_user.id`
- `social_publishing_auditexport.approved_by_id` → `core_user.id`
- `social_publishing_auditalert.assigned_to_id` → `core_user.id`
- `social_publishing_aiactionledger.social_job_id` → `social_publishing_socialjob.id`
- `social_publishing_aiactionledger.requested_by_id` → `core_user.id`

## Constraints

- All foreign key relationships use CASCADE delete where appropriate
- Unique constraints on idempotency_key, audit export names, etc.
- Check constraints on risk_score (0-100), enum values
- JSONB fields store structured data for flexibility
- Timestamps use TIMESTAMPTZ for timezone awareness

## Performance Considerations

- UUID primary keys for distributed system compatibility
- Strategic indexes on commonly queried fields
- JSONB fields for flexible metadata storage
- Partitioning strategy for audit events by month
- Connection pooling and read replicas for high availability
