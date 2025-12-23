Approval Workflows
=================

This document defines the approval workflows for high-risk actions in the UrbanHive integrated real estate ecosystem. All workflows include audit trails, escalation paths, and integration with the RBAC system.

## Organizational Ownership

Every stage in the workflow structure is anchored to the required Kenya real-estate departments so that governance, SLAs, and escalation paths are unambiguous:

1. Executive & Strategy Office – Sets corporate priorities, override policies, and enterprise dashboards for approvals.
2. Sales Department – Owns deal submissions, site visit confirmations, and customer relationship checkpoints.
3. Marketing & Customer Acquisition – Curates listing content, branding assets, and campaign-driven pricing inputs.
4. Customer Service & After Sales – Provides onboarding context, customer communication history, and service escalations.
5. Land Sourcing & Acquisition – Supplies due diligence packets for new land, broker agreements, and acquisition budgets.
6. Legal & Compliance – Reviews contracts, titles, regulatory filings, dispute notes, and document custody logs.
7. Survey, Planning & Project Delivery – Confirms survey milestones, subdivision plans, utilities readiness, and handover criteria.
8. Land Inventory & Listings Management – Maintains parcel inventory, pricing versions, availability status, and publication approvals.
9. Finance & Accounting – Controls receipting, journals, reconciliations, payroll inputs, statutory reporting, and tax compliance.
10. Procurement & Administration – Handles vendor onboarding, purchasing, logistics updates, and facilities dependencies.
11. Human Resources – Supplies staffing rosters, access scopes, training records, and disciplinary outcomes that affect approvals.
12. Information Technology & Security – Operates the approval engine, RBAC, integrations, backups, and cybersecurity controls.
13. Risk, Internal Controls & Audit – Monitors policy adherence, fraud flags, approval testing, and operational risk dashboards.

### Workflow-to-Department Matrix

| Workflow / Gate | Primary Department(s) | Supporting Department(s) | Notes |
| --- | --- | --- | --- |
| Dual Control Approvals | Executive & Strategy, Risk/Internal Controls & Audit | IT & Security, Finance & Accounting | Applies to listings, state changes, high-value journals, refunds, RBAC changes, backup access |
| Single Admin Approvals | Executive & Strategy, Finance & Accounting | Legal & Compliance, Sales | Used for high-value deals, price changes, new projects, payment schedules |
| Deal Approval Workflow | Sales Department | Finance & Accounting, Land Inventory & Listings, Customer Service | Sales drives initiation; finance validates terms; inventory confirms plot availability |
| Listing Publication Workflow | Land Inventory & Listings Management | Survey/Planning & Project Delivery, Legal & Compliance, Marketing | Ensures readiness gates, legal checks, pricing validation before dual-admin release |
| Price Change Workflow | Land Inventory & Listings Management | Finance & Accounting, Marketing, Executive & Strategy | Threshold-based routing with finance/legal oversight |
| Journal Posting Workflow | Finance & Accounting | Risk/Internal Controls & Audit, IT & Security | Finance tiers review journals; dual-admin for >KES 10M |
| Refund Workflow | Finance & Accounting | Customer Service & After Sales, Legal & Compliance | Ensures customer impact review and contractual compliance |
| Period Close Workflow | Finance & Accounting | Risk/Internal Controls & Audit, Executive & Strategy | Culminates in dual-admin sign-off and audit visibility |
| Automated Pre-Approval Checks | IT & Security | Risk/Internal Controls & Audit, Land Inventory & Listings, Survey/Planning | System gates reference department-owned datasets and policies |
| Emergency Override Workflows | Executive & Strategy, IT & Security | Risk/Internal Controls & Audit, HR, Procurement & Administration | Defines continuity, backup approvers, and documentation trails |

Department ownership metadata is persisted in the workflow definitions so routing, notifications, and audit tagging all inherit the same structure as the broader ecosystem.

## Workflow Categories

### 1. Dual Control Approvals (Admin 1 + Admin 2 Required)

#### Actions Requiring Dual Control
- Publishing new listings
- Changing project states (Close/Terminate/Archive)
- Posting high-value journals (>KES 10M)
- Issuing refunds (>KES 500K)
- Reversing receipts
- Closing accounting periods
- Rotating API tokens/credentials
- Changing user roles/permissions
- Accessing encrypted backups

#### Workflow Process
1. **Initiation**: Action requested by authorized user
2. **Validation**: System validates request parameters and user permissions
3. **Admin Notification**: Both Admin 1 and Admin 2 notified simultaneously
4. **Independent Review**: Each admin reviews independently (no discussion allowed)
5. **Approval**: Both admins must approve within 24 hours
6. **Execution**: Action executed only after both approvals
7. **Audit**: Full audit trail recorded with timestamps and justifications

#### Escalation
- If one admin doesn't respond within 24 hours, request expires
- Emergency override: Either admin can reject immediately
- Audit review required for any dual-control action

### 2. Single Admin Approvals (Either Admin 1 or Admin 2)

#### Actions Requiring Single Admin Approval
- Deal approvals (>KES 5M)
- Price changes (>10% variance)
- Creating new projects
- Modifying payment schedules
- Granting elevated permissions
- Reversing journal entries (<KES 10M)

#### Workflow Process
1. **Initiation**: Request submitted by authorized user
2. **Automated Routing**: System routes to available admin (Admin 1 or Admin 2)
3. **Review**: Admin reviews request details and impact
4. **Approval/Rejection**: Admin approves or rejects with justification
5. **Execution**: Approved actions execute automatically
6. **Notification**: Requestor and stakeholders notified

### 3. Hierarchical Approvals (Department-based)

#### Deal Approval Workflow
**Trigger**: Sales Agent submits deal for approval
**Levels**:
1. **Sales Manager**: Reviews deal terms, customer qualification (<KES 2M)
2. **Sales Director**: Reviews high-value deals (KES 2M-5M) or complex terms
3. **Project Manager**: Confirms plot availability and project status
4. **Finance Manager**: Verifies payment terms and credit risk
5. **Admin**: Final approval for >KES 5M deals

**SLA**: Each level has 4 hours to respond, auto-escalates if missed

#### Listing Publication Workflow
**Trigger**: Project Manager submits listing for publication
**Levels**:
1. **Project Manager**: Confirms plot readiness and legal status
2. **County Manager**: Reviews regional compliance
3. **Legal Review**: Automated compliance check + manual review if flagged
4. **Finance Review**: Confirms pricing alignment with approved schedules
5. **Dual Admin**: Final publication approval

**Gates**: Cannot proceed unless all readiness checks pass

#### Price Change Workflow
**Trigger**: Authorized user requests price change
**Levels**:
1. **Project Manager**: Reviews market justification (<5% change)
2. **County Manager**: Reviews regional pricing strategy (5-10% change)
3. **Finance Director**: Reviews financial impact and budget alignment
4. **Admin**: Approves >10% changes or strategic pricing decisions

#### Journal Posting Workflow
**Trigger**: Accountant submits journal for posting
**Levels**:
1. **Senior Accountant**: Reviews entry accuracy and documentation (<KES 1M)
2. **Finance Manager**: Reviews transaction rationale and impact (KES 1M-10M)
3. **Finance Director**: Reviews high-value or unusual transactions
4. **Dual Admin**: Required for >KES 10M or balance sheet impacting entries

#### Refund Workflow
**Trigger**: Finance team identifies refund requirement
**Levels**:
1. **Accountant**: Documents refund reason and calculation (<KES 100K)
2. **Finance Manager**: Reviews customer impact and precedent (KES 100K-500K)
3. **Finance Director**: Reviews high-value refunds
4. **Legal Review**: Confirms contractual compliance
5. **Dual Admin**: Final approval for >KES 500K refunds

#### Period Close Workflow
**Trigger**: Finance team initiates period close
**Levels**:
1. **Senior Accountant**: Confirms all reconciliations complete
2. **Finance Manager**: Reviews period-end adjustments
3. **Finance Director**: Final review of financial statements
4. **External Audit**: Automated checks + manual review if required
5. **Dual Admin**: Final period closure approval

### 4. Automated Pre-Approval Checks

#### System Gates (No Human Approval Required)
- **Plot Readiness Gate**: Automated check before listing creation
- **Compliance Checks**: Automated legal and regulatory validation
- **Duplicate Prevention**: System blocks duplicate entries
- **Budget Controls**: Automated spending limit enforcement

#### Conditional Approvals
- **Low-Risk Actions**: Auto-approved if all automated checks pass
- **Template-Based**: Pre-approved templates for routine operations
- **Delegated Authority**: Managers can approve within predefined limits

### 5. Emergency Override Workflows

#### Business Continuity
- **System Down**: Designated backup approvers activated
- **Admin Unavailable**: Escalation to secondary approvers
- **Time-Critical**: Expedited workflows for urgent business needs

#### Override Conditions
- Documented business justification required
- Additional audit scrutiny applied
- Temporary authority granted for specific actions only

## Workflow Implementation

### Technical Architecture

#### Approval Engine
- **State Machine**: Manages workflow progression
- **Event-Driven**: Triggers based on system events
- **Integration Layer**: Communicates via standardized events
- **Audit Integration**: All decisions logged immutably

#### Notification System
- **Multi-Channel**: Email, SMS, in-app notifications
- **Escalation Alerts**: Automatic reminders for pending approvals
- **Status Updates**: Real-time progress tracking

#### Approval UI Components
- **Shared Design**: Consistent approval interfaces across systems
- **Context Display**: Full request details and impact assessment
- **Decision Tracking**: Clear audit trail of decisions

### Approval Request Schema

```json
{
  "approval_id": "uuid",
  "request_type": "listing_publish|deal_approve|price_change|journal_post|refund_issue|period_close",
  "entity_type": "listing|deal|receipt|journal|project",
  "entity_id": "uuid",
  "requester_id": "uuid",
  "request_details": {
    "amount": 5000000,
    "justification": "Market rate adjustment",
    "impact_assessment": "Revenue increase expected",
    "supporting_documents": ["doc1.pdf", "doc2.pdf"]
  },
  "workflow_definition": {
    "levels": [
      {
        "level": 1,
        "approver_roles": ["sales_manager"],
        "approval_criteria": {"amount": {"lt": 2000000}},
        "sla_hours": 4,
        "auto_escalate": true
      },
      {
        "level": 2,
        "approver_roles": ["admin1", "admin2"],
        "dual_control": true,
        "sla_hours": 24
      }
    ]
  },
  "current_level": 1,
  "status": "pending|approved|rejected|expired",
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z"
}
```

### Integration Points

#### With RBAC System
- Approval routing based on user roles and scopes
- Permission validation before approval submission
- Scope enforcement on approval actions

#### With Integration Layer
- Approval events published to all systems
- Webhook notifications for external integrations
- Event-driven workflow progression

#### With Audit System
- Complete audit trail for all approval decisions
- Immutable record of justifications and timestamps
- Compliance reporting capabilities

## Monitoring and Analytics

### Approval Metrics
- **Average Approval Time**: By workflow type and level
- **Approval Rates**: Acceptance/rejection statistics
- **Escalation Frequency**: How often SLAs are missed
- **Bottleneck Identification**: Slowest approval points

### Dashboard Views
- **Admin Console**: System-wide approval monitoring
- **Department Dashboards**: Team-specific approval queues
- **Personal Views**: Individual approval workloads

### Continuous Improvement
- **Workflow Optimization**: Regular review of approval processes
- **Automation Opportunities**: Identify auto-approvable actions
- **Training Programs**: Based on common approval issues
