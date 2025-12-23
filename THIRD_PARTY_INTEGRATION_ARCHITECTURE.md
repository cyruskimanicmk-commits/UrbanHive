# Secure Third-Party Integration Architecture

## Overview
This document outlines the architecture for secure integration of third-party workflow automation, iPaaS tools, and SaaS management platforms into the UrbanHive real estate ecosystem. The design preserves RBAC, auditability, offline-first behavior, and Finance separation while enabling controlled external connectivity.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                                   EXTERNAL TOOLS & PLATFORMS                                 │
│                                                                                             │
│  Zone 1: Productivity Automation        Zone 2: Enterprise Integration        Zone 3: SaaS Mgmt │
│  ┌─────────────────────────────────┐   ┌─────────────────────────────────┐   ┌─────────────────┐ │
│  │ Zapier, Power Automate, Make,   │   │ Workato, Dell Boomi, MuleSoft, │   │ Zluri, Torii,   │ │
│  │ n8n, UiPath, Tray.io, Informatica│   │ Celigo, SnapLogic, Azure Logic │   │ BetterCloud,    │ │
│  │                                 │   │ Apps                           │   │ Zylo, Productiv │ │
│  └─────────────────────────────────┘   └─────────────────────────────────┘   └─────────────────┘ │
│                                      │         │                                      │        │
│                                      ▼         ▼                                      ▼        │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
                                               │         │                                      │
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                                  INTEGRATION LAYER (SINGLE SURFACE)                          │
│                                                                                             │
│ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐            │
│ │ Command API     │ │ Event Gateway   │ │ RBAC Enforcer   │ │ Audit Logger    │            │
│ │ (CreateLead,    │ │ (Subscriptions) │ │ (Scopes, Roles) │ │ (Immutable)     │            │
│ │ UpdateCRMNote,  │ │                 │ │                 │ │                 │            │
│ │ SubmitApproval, │ │ Webhook Handler │ │ Permission Check│ │ Event Trail     │            │
│ │ etc.)           │ │ Replay Protection│ │ Service Accounts│ │ Idempotency     │            │
│ └─────────────────┘ └─────────────────┘ └─────────────────┘ └─────────────────┘            │
│                                      │         │                                      │        │
│ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐            │
│ │ Connector       │ │ Connector       │ │ Connector       │ │ Job Queue       │            │
│ │ Adapter Zone 1  │ │ Adapter Zone 2  │ │ Adapter Zone 3  │ │ (Approval WFs)   │            │
│ │ (Read Events,   │ │ (Ref Data Sync, │ │ (Identity Mgmt, │ │                 │            │
│ │ Create Drafts)  │ │ Op Requests)    │ │ Onboarding)      │ │ Finance Boundary │            │
│ └─────────────────┘ └─────────────────┘ └─────────────────┘ └─────────────────┘            │
│                                      │         │                                      │        │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
                                               │         │                                      │
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                              URBANHIVE INTERNAL ECOSYSTEM                                   │
│                                                                                             │
│ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐            │
│ │ Website & CRM   │ │ Desktop App     │ │ Finance Service │ │ Marketing/Lead │            │
│ │ (Lead Mgmt,     │ │ (Offline Sync)  │ │ (Isolated)      │ │ Services       │            │
│ │ Reservations)   │ │                 │ │                 │ │                 │            │
│ └─────────────────┘ └─────────────────┘ └─────────────────┘ └─────────────────┘            │
│                                      │         │                                      │        │
│ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐ ┌─────────────────┐            │
│ │ Outbox Pattern  │ │ Event Bus       │ │ Controlled      │ │ Search Index    │            │
│ │ (Reliable Pub)  │ │ (Internal)      │ │ Events Only     │ │ (Public/Private)│            │
│ └─────────────────┘ └─────────────────┘ └─────────────────┘ └─────────────────┘            │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Zone Descriptions

### Zone 1: Productivity Automation
- **Trust Level**: Medium
- **Capabilities**: Read canonical events, create draft records (leads, tasks, marketing jobs)
- **Restrictions**: All business record changes require approval workflows
- **Examples**: Zapier triggers on LeadCreated to create follow-up tasks

### Zone 2: Enterprise Integration
- **Trust Level**: High
- **Capabilities**: Sync reference data, submit operational requests via service accounts
- **Restrictions**: Least privilege, token rotation, dual admin control
- **Examples**: Workato syncing CRM data to ERP systems

### Zone 3: SaaS Management Governance
- **Trust Level**: Critical
- **Capabilities**: Identity provider integration, propose onboarding/offboarding
- **Restrictions**: Segregation of duties checks, integration layer executes changes
- **Examples**: Zluri managing user provisioning across Google Workspace/Microsoft 365

## Key Security Boundaries

1. **Single Surface**: All external access through Integration Layer only
2. **No Direct DB Access**: External tools never touch internal databases
3. **Finance Isolation**: External tools cannot trigger financial actions directly
4. **RBAC Enforcement**: Every request validated against roles, scopes, permissions
5. **Audit Trail**: All actions logged immutably with correlation IDs
6. **Idempotency**: Duplicate requests safely handled
7. **Approval Workflows**: Business changes require human approval
8. **Event-Only Communication**: Internal services publish/consume canonical events

## Data Flow Patterns

### Inbound (External → Integration Layer)
1. Signed request arrives at Command API
2. Signature verification
3. RBAC/scope check
4. Idempotency validation
5. Business logic execution (with approvals if needed)
6. Audit event written
7. Response with correlation ID

### Outbound (Integration Layer → External)
1. Internal service publishes canonical event to outbox
2. Event gateway processes subscriptions
3. Webhook delivery with signature/retry/DLQ
4. External tool receives event and acts accordingly

### Finance Boundary
- Finance publishes milestones (ClearedDeposit, RefundApproved)
- External tools can request financial actions via approval jobs
- Only Finance service executes financial operations after approval
