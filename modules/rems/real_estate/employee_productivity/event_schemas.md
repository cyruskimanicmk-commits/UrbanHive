# Event Schemas and Versioning Strategy

## Versioning Strategy
- Events use semantic versioning (major.minor.patch)
- Version included in event type: e.g., SessionStarted_v1_0_0
- Breaking changes increment major version
- New fields increment minor version
- Bug fixes increment patch version
- All events include:
  - event_id: UUID for uniqueness
  - correlation_id: UUID for tracing related events
  - timestamp: ISO 8601 UTC timestamp
  - user_id: StaffUser ID
  - version: Event schema version

## Event Schemas

### Session Events
**SessionStarted_v1_0_0**
```json
{
  "event_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "2023-12-01T10:00:00Z",
  "user_id": 123,
  "version": "1.0.0",
  "device_id": "desktop-abc123",
  "ip_address": "192.168.1.1",
  "app_version": "1.2.3",
  "auth_method": "mfa"
}
```

**SessionEnded_v1_0_0**
```json
{
  "event_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "2023-12-01T18:00:00Z",
  "user_id": 123,
  "version": "1.0.0"
}
```

### Task Events
**TaskCreated_v1_0_0**
```json
{
  "event_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "2023-12-01T10:15:00Z",
  "user_id": 123,
  "version": "1.0.0",
  "task_id": "uuid",
  "work_item_id": "uuid",
  "anchor_id": 456,
  "anchor_type": "Lead"
}
```

**TaskStarted_v1_0_0**
```json
{
  "event_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "2023-12-01T10:15:00Z",
  "user_id": 123,
  "version": "1.0.0",
  "task_id": "uuid"
}
```

**TaskPaused_v1_0_0**
```json
{
  "event_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "2023-12-01T11:00:00Z",
  "user_id": 123,
  "version": "1.0.0",
  "task_id": "uuid"
}
```

**TaskCompleted_v1_0_0**
```json
{
  "event_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "2023-12-01T12:00:00Z",
  "user_id": 123,
  "version": "1.0.0",
  "task_id": "uuid"
}
```

### Approval Events
**ApprovalRequested_v1_0_0**
```json
{
  "event_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "2023-12-01T10:30:00Z",
  "user_id": 123,
  "version": "1.0.0",
  "approval_id": "uuid",
  "workflow_id": "uuid",
  "affected_record_ids": [456, 789],
  "affected_record_types": ["Listing", "Deal"]
}
```

**ApprovalGranted_v1_0_0**
```json
{
  "event_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "2023-12-01T11:00:00Z",
  "user_id": 124,
  "version": "1.0.0",
  "approval_id": "uuid",
  "decision": "approved",
  "notes": "Approved after review"
}
```

**ApprovalRejected_v1_0_0**
```json
{
  "event_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "2023-12-01T11:00:00Z",
  "user_id": 124,
  "version": "1.0.0",
  "approval_id": "uuid",
  "decision": "rejected",
  "notes": "Missing documentation"
}
```

### Module Access Events
**ModuleAccessed_v1_0_0**
```json
{
  "event_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "2023-12-01T10:45:00Z",
  "user_id": 123,
  "version": "1.0.0",
  "module_name": "FinanceSubsystem",
  "scope": "Project:123"
}
```

### AI Action Events
**AIActionLogged_v1_0_0**
```json
{
  "event_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "2023-12-01T10:50:00Z",
  "user_id": 123,
  "version": "1.0.0",
  "prompt": "Summarize this lead's activity",
  "accessed_data": ["lead:456", "deal:789"],
  "proposed_change": null,
  "user_confirmation": true,
  "admin_approval": null,
  "outcome": "summary_displayed"
}
```

### Shift Events
**ShiftStarted_v1_0_0**
```json
{
  "event_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "2023-12-01T08:00:00Z",
  "user_id": 123,
  "version": "1.0.0",
  "work_mode": "Office",
  "assignment_scope": "County:Machakos"
}
```

**ShiftEnded_v1_0_0**
```json
{
  "event_id": "uuid",
  "correlation_id": "uuid",
  "timestamp": "2023-12-01T17:00:00Z",
  "user_id": 123,
  "version": "1.0.0"
}
```
