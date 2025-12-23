# UrbanHive AI Access Layer Architecture

## Overview

The AI Access Layer is a secure, constrained interface that sits behind the Integration Layer and serves as the exclusive gateway for all AI assistants interacting with the UrbanHive ecosystem. It enforces user authentication via JWT tokens, applies RBAC and row-level security, performs field masking, and logs all interactions for auditability.

## Architecture Principles

- **Single Entry Point**: All AI requests must route through this layer using the logged-in user's token
- **Tool-Based Execution**: AI assistants generate constrained query plans that are validated against policy before calling approved tools
- **Minimum Data Exposure**: Responses include only necessary fields with full audit traceability
- **Permission Awareness**: AI must explain access limitations and never imply knowledge of restricted data
- **Offline-First**: Supports cached responses when offline with clear staleness indicators
- **Immutable Audit**: All AI sessions, prompts, and actions are logged in an AI Action Ledger

## Text Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────────────────────────┐
│                                     CLIENT LAYER (AI Assistants)                                       │
├─────────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                       │
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐             │
│  │ Marketing Site   │  │ Desktop App      │  │ Finance UI       │  │ Analytics Dash   │             │
│  │ AI Assistant     │  │ AI Assistant     │  │ AI Assistant     │  │ AI Assistant     │             │
│  │                  │  │                  │  │                  │  │                  │             │
│  │ - Lead Insights  │  │ - Task Coaching  │  │ - Reconciliation │  │ - KPI Queries    │             │
│  │ - Content Drafts │  │ - Deal Pipeline  │  │ - Posting Help   │  │ - Trend Analysis │             │
│  │ - Campaign Recs  │  │ - Social Drafts  │  │ - Approval Req   │  │ - Forecasting    │             │
│  └────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘             │
│           │                     │                     │                     │                        │
│           └──────────┬──────────┘          ┌──────────┘          ┌──────────┘                        │
│                      │                     │                     │                                    │
│                      └─────────┬───────────┼─────────┬───────────┘                                    │
│                                │           │         │                                                │
└────────────────────────────────┼───────────┼─────────┼────────────────────────────────────────────────┘
                                 │           │         │
                                 │ HTTPS/REST│HTTPS/REST│
                                 │           │         │
┌────────────────────────────────▼───────────▼─────────▼─────────────────────────────────────────────────┐
│                          AI ACCESS LAYER (Django REST API)                                           │
├─────────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                       │
│  ┌─────────────────────────────────────────────────────────────────────────────────────────────────┐ │
│  │                           AI Query Processor                                                   │ │
│  │                                                                                                 │ │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐         │ │
│  │  │ Query Parser    │  │ Plan Validator  │  │ Tool Executor  │  │ Response        │         │ │
│  │  │                 │  │                 │  │                 │  │ Formatter       │         │ │
│  │  │ - Parse natural │  │ - Policy Check  │  │ - Call Tools    │  │ - Field Mask    │         │ │
│  │  │   language      │  │ - Scope Filter  │  │ - Rate Limit    │  │ - Audit Links   │         │ │
│  │  │ - Extract intent │  │ - Permission    │  │ - Async Queue   │  │ - Explain Limits│         │ │
│  │  │ - Token auth    │  │   Validation    │  │                 │  │                 │         │ │
│  │  └─────────┬───────┘  └─────────┬───────┘  └─────────┬───────┘  └─────────┬───────┘         │ │
│  │            │                     │                     │                     │                 │ │
│  └────────────┼─────────────────────┼─────────────────────┼─────────────────────┘                 │ │
│               │                     │                     │                                         │ │
│  ┌────────────▼─────────────────────▼─────────────────────▼─────────────────────────────────────┐ │ │
│  │                              SECURE TOOL LAYER                                                 │ │
│  │                                                                                                 │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │ │
│  │  │ GetListings │  │ GetLeads    │  │ GetDealPipe │  │ GetReceipts │  │ GetReconSta │         │ │
│  │  │ Tool        │  │ Tool        │  │ line Tool   │  │ Tool        │  │ tus Tool    │         │ │
│  │  │             │  │             │  │             │  │             │  │             │         │ │
│  │  │ - RBAC      │  │ - Row Scope │  │ - Field Mask│  │ - User Perm │  │ - Finance   │         │ │
│  │  │ - Row Scope │  │ - Consent   │  │ - Audit Ref │  │ - Mask PII  │  │   Scope     │         │ │
│  │  │ - Audit Log │  │ - Min Data  │  │ - Links     │  │ - Links     │  │ - Links     │         │ │
│  │  └─────┬───────┘  └─────┬───────┘  └─────┬───────┘  └─────┬───────┘  └─────┬───────┘         │ │
│  │        │                │                │                │                │                   │ │
│  │  ┌─────▼──────┐  ┌─────▼──────┐  ┌─────▼──────┐  ┌─────▼──────┐  ┌─────▼──────┐         │ │
│  │  │ GetProject │  │ GetMarket  │  │ MetricsQue │  │ TaskCoach  │  │ WritePropo  │         │ │
│  │  │ Profitabil │  │ Insights   │  │ ry Tool    │  │ Tool       │  │ sal Tool    │         │ │
│  │  │ ity Tool   │  │ Tool       │  │            │  │            │  │             │         │ │
│  │  │            │  │            │  │ - Catalog  │  │ - User Role │  │ - Draft     │         │ │
│  │  │ - Finance   │  │ - Campaign │  │ - RBAC     │  │ - Assigned │  │ - Confirm   │         │ │
│  │  │   Scope     │  │   Data     │  │ - No Emp   │  │   Tasks    │  │ - Approval  │         │ │
│  │  │ - Links     │  │ - Trends   │  │   Data     │  │ - Timeline │  │ - Audit     │         │ │
│  │  └────────────┘  └────────────┘  └─────┬──────┘  └────────────┘  └────────────┘         │ │
│  │                                        │                                                       │ │
│  └────────────────────────────────────────┼───────────────────────────────────────────────────────┘ │ │
│                                           │                                                         │ │
│  ┌────────────────────────────────────────▼───────────────────────────────────────────────────────┐ │ │
│  │                           SECURED ANALYTICS SERVICE                                            │ │ │
│  │                                                                                                 │ │ │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐         │ │ │
│  │  │ Metrics Catalog │  │ RBAC Enforced  │  │ KPI Calculator │  │ Trend Snapshots │         │ │ │
│  │  │                 │  │ Queries        │  │                 │  │                 │         │ │ │
│  │  │ - KPI Names     │  │ - User Scopes  │  │ - Formulas     │  │ - Cohorts       │         │ │ │
│  │  │ - Formulas      │  │ - No Emp Data │  │ - Dimensions   │  │ - Outcome       │         │ │ │
│  │  │ - Dimensions    │  │ - County/Loc  │  │ - Freshness    │  │   Drivers       │         │ │ │
│  │  │ - Freshness     │  └─────────┬───────┘  └─────┬───────┘  └─────┬───────┘         │ │ │
│  │  │ - Ownership     │             │                │                │                   │ │ │
│  │  └─────────────────┘             │                │                │                   │ │ │
│  └──────────────────────────────────┼────────────────┼────────────────┼───────────────────┘ │ │ │
│                                     │                │                │                       │ │ │
│  ┌──────────────────────────────────▼────────────────▼────────────────▼─────────────────────┐ │ │ │
│  │                           SECURE HISTORY LAYER                                             │ │ │ │
│  │                                                                                             │ │ │ │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐     │ │ │ │
│  │  │ Trend Storage   │  │ Cohort Builder │  │ Outcome Tracker │  │ Confidence      │     │ │ │ │
│  │  │                 │  │                 │  │                 │  │ Calculator      │     │ │ │ │
│  │  │ - Snapshots     │  │ - User Groups  │  │ - KPI History   │  │                 │     │ │ │ │
│  │  │ - Time Series   │  │ - Segmentation │  │ - Comparisons   │  │ - Statistical   │     │ │ │ │
│  │  │ - County/Loc    │  │ - Retention    │  │ - Attribution   │  │   Methods       │     │ │ │ │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────┘  └─────────────────┘     │ │ │ │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘ │ │ │
│                                                                                               │ │ │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐ │ │ │
│  │                            APPROVAL & CONFIRMATION SYSTEM                                 │ │ │ │
│  │                                                                                             │ │ │ │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐     │ │ │ │
│  │  │ Write Proposals │  │ Human Confirm  │  │ Step-Up 2FA    │  │ Admin Approval  │     │ │ │ │
│  │  │                 │  │                 │  │                 │  │                 │     │ │ │ │
│  │  │ - Draft Changes │  │ - User Ack     │  │ - Sensitive     │  │ - High Impact   │     │ │ │ │
│  │  │ - Record IDs    │  │ - Validation   │  │   Queries      │  │ - Bulk Actions  │     │ │ │ │
│  │  │ - Field Changes │  │ - Checks       │  │ - Financial     │  │ - Token Rotate  │     │ │ │ │
│  │  │ - Policy Gates  │  │ - Audit        │  │   Summaries     │  │ - Permission    │     │ │ │ │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────┘  └─────────────────┘     │ │ │ │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘ │ │ │
│                                                                                               │ │ │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐ │ │ │
│  │                               AI ACTION LEDGER                                             │ │ │ │
│  │                                                                                             │ │ │ │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐     │ │ │ │
│  │  │ Session Log     │  │ Prompt Audit   │  │ Tool Call Log  │  │ Response Audit  │     │ │ │ │
│  │  │                 │  │                 │  │                 │  │                 │     │ │ │ │
│  │  │ - User Token    │  │ - Input Text   │  │ - Tool Name     │  │ - Output Data   │     │ │ │ │
│  │  │ - Start/End     │  │ - Sanitized    │  │ - Parameters    │  │ - Field Masked  │     │ │ │ │
│  │  │ - Delegation    │  │ - Timestamp    │  │ - Result        │  │ - Timestamp     │     │ │ │ │
│  │  │ - Policy        │  │ - User ID      │  │ - Duration      │  │ - Audit Refs    │     │ │ │ │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────┘  └─────────────────┘     │ │ │ │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘ │ │ │
│                                                                                               │ │ │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐ │ │ │
│  │                              OFFLINE CACHE SYSTEM                                          │ │ │ │
│  │                                                                                             │ │ │ │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐     │ │ │ │
│  │  │ Cache Storage   │  │ Staleness       │  │ Sync Queue     │  │ Reconciliation  │     │ │ │ │
│  │  │                 │  │ Indicators      │  │                 │  │                 │     │ │ │ │
│  │  │ - Encrypted     │  │ - Timestamps    │  │ - Pending       │  │ - Conflict      │     │ │ │ │
│  │  │ - User Scoped   │  │ - Version       │  │   Queries      │  │   Resolution    │     │ │ │ │
│  │  │ - TTL           │  │ - Clear Labels  │  │ - Priority      │  │ - Merge Logic   │     │ │ │ │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────┘  └─────────────────┘     │ │ │ │
│  └───────────────────────────────────────────────────────────────────────────────────────────┘ │ │ │
└───────────────────────────────────────────────────────────────────────────────────────────────┘
                                         │
                                         │ HTTPS/REST
                                         │
┌────────────────────────────────────────▼─────────────────────────────────────────────────────────┐
│                         INTEGRATION LAYER (Existing)                                          │
├────────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │ Leads API    │  │ Finance API  │  │ Properties  │  │ Marketing    │  │ Governance   │     │
│  │              │  │              │  │ API         │  │ API          │  │ API          │     │
│  │ - CRUD       │  │ - Journals   │  │ - Listings  │  │ - Campaigns  │  │ - RBAC       │     │
│  │ - Sync       │  │ - Reconciliation│  │ - Sales    │  │ - Tags      │  │ - Audit      │     │
│  │ - Webhooks   │  │              │  │            │  │             │  │             │     │
│  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘     │
│                                                                                                │
│  ┌───────────────────────────────────────────────────────────────────────────────────────────┐ │
│  │                              DATABASE LAYER                                                 │ │
│  │                                                                                              │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐ │ │
│  │  │ Leads        │  │ Finance      │  │ Properties  │  │ Marketing    │  │ Audit        │ │
│  │  │ Tables       │  │ Tables       │  │ Tables      │  │ Tables       │  │ Tables       │ │
│  │  │              │  │              │  │              │  │              │  │              │ │
│  │  │ - Contacts   │  │ - Journals   │  │ - Listings  │  │ - Campaigns  │  │ - Logs       │ │
│  │  │ - Consent    │  │ - Receipts   │  │ - Projects  │  │ - Tags       │  │ - Events     │ │
│  │  │ - Sync       │  │ - Recon      │  │ - Closure   │  │ - Performance │  │ - AI Ledger  │ │
│  │  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘  └──────────────┘ │ │
│  └────────────────────────────────────────────────────────────────────────────────────────────┘ │
└────────────────────────────────────────────────────────────────────────────────────────────────┘
```

## Key Components

### AI Query Processor
- Parses natural language queries from AI assistants
- Validates user authentication and session context
- Generates constrained execution plans
- Enforces rate limiting and abuse prevention

### Secure Tool Layer
- **Read Tools**: GetListings, GetLeads, GetDealPipeline, GetReceipts, GetReconciliationStatus, GetProjectProfitability, GetMarketingInsights
- **MetricsQuery Tool**: Secured access to analytics with RBAC
- **TaskCoach Tool**: Role-based task recommendations
- **WriteProposal Tool**: Drafts changes requiring human confirmation

### Secured Analytics Service
- Canonical metrics catalog with formulas and dimensions
- RBAC-enforced queries preventing employee/customer data leaks
- KPI calculations for lead conversion, deal pipeline, reconciliation status

### Secure History Layer
- Trend snapshots and cohort analysis
- Outcome driver tracking
- Confidence intervals for AI insights

### Approval & Confirmation System
- Write proposal drafting with record IDs and change details
- Human confirmation workflow
- Step-up 2FA for sensitive operations
- Admin approval gates for high-impact actions

### AI Action Ledger
- Immutable audit trail of all AI interactions
- Session logs, prompt sanitization, tool calls, responses
- Admin-only explorer for investigation

### Offline Cache System
- Encrypted, user-scoped caching
- Staleness indicators and version tracking
- Sync queue for reconciliation
- Conflict resolution for offline changes

## Data Flow

1. **AI Assistant Query** → JWT Token Validation → Query Parsing
2. **Plan Generation** → Policy Validation → Scope Filtering
3. **Tool Execution** → RBAC Check → Field Masking → Response Formatting
4. **Audit Logging** → Ledger Storage → Admin Monitoring

## Security Boundaries

- **No Direct DB Access**: AI tools proxy through existing APIs
- **Token-Based Auth**: All requests use user's JWT token
- **Row-Level Security**: Tools apply user's assigned scopes
- **Field Masking**: PII and sensitive data masked by role
- **Audit Everything**: Zero-trust logging of all AI actions

## Phased Rollout

1. **Phase 1**: Read-only analytics and Task Coach
2. **Phase 2**: Draft generation for emails/messages/templates
3. **Phase 3**: Controlled write proposals with approvals
4. **Phase 4**: Automated execution for Tier 1 tasks
