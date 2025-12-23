# RBAC Matrix for External Tool Actions

## Overview

This matrix defines permissions for external tools connecting to the UrbanHive Integration Layer. Permissions are organized by authentication type (Service Account vs User Delegated), zone trust level, and specific actions.

## Authentication Types

### Service Account Authentication
- **Use Case**: Automated integrations, scheduled jobs, enterprise systems
- **Security**: API key + signature verification, stored in vault with rotation
- **RBAC**: Role-based with predefined scopes, no personal delegation

### User Delegated Authentication
- **Use Case**: Personal productivity tools, user-initiated workflows
- **Security**: OAuth 2.0 flow with user consent, personal tokens prohibited
- **RBAC**: User's permissions delegated with tool restrictions

## Permission Model

### Roles
- **Zone1_Productivity**: Read events, create drafts, basic automation
- **Zone2_Integration**: Data synchronization, operational requests, enterprise workflows
- **Zone3_Governance**: Identity management, organizational changes, compliance actions

### Scopes
- **read:leads**: Access to lead data
- **read:listings**: Access to property listings
- **read:finance**: Access to financial events (restricted)
- **write:drafts**: Create draft records requiring approval
- **write:operations**: Submit operational requests
- **admin:identity**: Manage user provisioning/deprovisioning

## Permission Matrix

### Command Endpoints

| Command | Service Account Roles | User Delegated Roles | Required Scopes | Approval Required | Notes |
|---------|----------------------|---------------------|-----------------|------------------|-------|
| create-lead | Zone1_Productivity, Zone2_Integration | Zone1_Productivity | write:drafts | Yes | Draft created, enters approval workflow |
| update-crm-note | Zone1_Productivity, Zone2_Integration | Zone1_Productivity, Zone2_Integration | write:drafts, read:leads | No | Direct update if within scope |
| create-marketing-job-draft | Zone1_Productivity | Zone1_Productivity | write:drafts | Yes | Marketing jobs always require approval |
| submit-for-approval | Zone1_Productivity, Zone2_Integration | Zone1_Productivity, Zone2_Integration | write:operations | N/A | Submit existing drafts for approval |
| request-reconciliation-suggestion | Zone2_Integration | None | write:operations | Yes | Finance requests require approval |
| generate-report-export | Zone1_Productivity, Zone2_Integration | Zone1_Productivity | read:* (scoped) | No | Exports limited by assigned scopes |
| create-task | Zone1_Productivity, Zone2_Integration | Zone1_Productivity, Zone2_Integration | write:drafts | Conditional | May require approval based on task type |
| notify-user | Zone1_Productivity, Zone2_Integration | Zone1_Productivity, Zone2_Integration | write:operations | No | Notification within allowed user scopes |

### Finance Boundary Restrictions

| Action Type | Allowed Roles | Direct Finance Access | Notes |
|-------------|---------------|----------------------|-------|
| Post Journals | None | No | Finance actions only by Finance service |
| Clear Reconciliations | None | No | Must request via approval workflow |
| Issue Credit Notes | None | No | Requires Finance approval |
| Process Refunds | None | No | RefundApproved event only after Finance action |
| Close Periods | None | No | Finance isolation maintained |

### Event Subscription Permissions

| Event Type | Service Account Roles | User Delegated Roles | Required Scopes |
|------------|----------------------|---------------------|-----------------|
| LeadCreated | Zone1_Productivity, Zone2_Integration | Zone1_Productivity, Zone2_Integration | read:leads |
| LeadQualified | Zone1_Productivity, Zone2_Integration | Zone1_Productivity, Zone2_Integration | read:leads |
| ListingPublished | Zone1_Productivity, Zone2_Integration | Zone1_Productivity, Zone2_Integration | read:listings |
| ReservationCreated | Zone1_Productivity, Zone2_Integration | Zone1_Productivity, Zone2_Integration | read:leads |
| ClearedDepositConfirmed | Zone1_Productivity, Zone2_Integration | Zone1_Productivity | read:finance (restricted) |
| ClearedFinalPaymentConfirmed | Zone1_Productivity, Zone2_Integration | Zone1_Productivity | read:finance (restricted) |
| RefundApproved | Zone1_Productivity, Zone2_Integration | Zone1_Productivity | read:finance (restricted) |
| ProjectClosed | Zone1_Productivity, Zone2_Integration | Zone1_Productivity, Zone2_Integration | read:listings |
| UserProvisioned | Zone3_Governance | None | admin:identity |
| UserDeprovisioned | Zone3_Governance | None | admin:identity |

### Zone-Specific Capabilities

#### Zone 1: Productivity Automation
**Service Accounts:**
- Read canonical events
- Create draft records (leads, tasks, marketing jobs)
- Submit for approval workflows
- Generate scoped reports
- Send notifications

**User Delegated:**
- Same as service accounts but limited to user's data scope
- Cannot access finance events
- Cannot create operational requests

#### Zone 2: Enterprise Integration
**Service Accounts:**
- All Zone 1 capabilities
- Sync reference data (read/write within scopes)
- Submit operational requests (e.g., bulk updates)
- Request reconciliation suggestions
- Access to finance events for integration purposes

**User Delegated:**
- Not supported (enterprise integrations use service accounts)

#### Zone 3: SaaS Management Governance
**Service Accounts:**
- Identity provider integration (Google Workspace, Microsoft 365)
- Propose user provisioning/deprovisioning
- Organizational structure changes
- Access review and compliance actions

**User Delegated:**
- Not supported (governance requires service accounts)

## Scope Assignment Rules

### Data Scopes
- **Project-based**: Limit to specific projects/properties
- **Regional**: Geographic restrictions
- **Role-based**: Align with internal user roles
- **Time-based**: Temporary access with expiration

### Service Account Scopes
- Assigned during creation by Admin 1 + Admin 2
- Stored in encrypted vault
- Audited on every access
- Rotated quarterly minimum

### User Delegated Scopes
- Limited to user's current permissions
- Cannot exceed user's access level
- Additional restrictions for sensitive data
- Consent required for each tool

## Segregation of Duties

### Dual Control Requirements
- **Token Creation**: Admin 1 + Admin 2 approval
- **Scope Changes**: Admin 1 + Admin 2 approval
- **Kill Switch**: Any admin can disable instantly
- **Secret Rotation**: Automated or manual with dual control

### Approval Workflows
- **Business Records**: Zone 1 creates drafts, requires approval
- **Finance Requests**: Any finance-related action requires Finance approval
- **Identity Changes**: Zone 3 proposals require HR/Admin approval
- **High-Risk Actions**: Additional approvers based on risk level

## Audit and Monitoring

### Access Logging
- Every API call logged with correlation ID
- RBAC violations logged as security events
- Failed authentication attempts tracked
- Scope usage monitored for anomalies

### Permission Reviews
- Quarterly access reviews for service accounts
- Automated alerts for unused permissions
- User delegated consent refreshes annually
- Integration health dashboards

## Implementation Notes

### Permission Enforcement
- Pre-flight checks on every request
- Runtime validation during execution
- Post-action audit logging
- Real-time permission revocation support

### Error Handling
- Clear error messages for permission violations
- Correlation IDs for troubleshooting
- Graceful degradation for partial permissions
- No information leakage in error responses
