# Power BI Integration Architecture
## Kenya Land Selling Ecosystem - Secure, Near Real-Time Reporting

---

## Executive Summary

This document defines the complete Power BI integration architecture for the UrbanHive Kenya land selling ecosystem. Power BI provides secure, near real-time reporting across the Website, REMS, and AFMS modules, with strict data boundaries, RBAC enforcement, and comprehensive audit trails.

**Key Principles:**
- **Analytics Store as Single Source**: Power BI reads exclusively from the Analytics Store, never from operational databases
- **Event-Driven Pipeline**: Canonical events from REMS and AFMS materialize into star schema
- **Security by Design**: Row Level Security (RLS) and Object Level Security (OLS) mirror RBAC scopes
- **Near Real-Time**: Event-triggered micro-batch updates for critical metrics
- **Data Quality Gates**: Automated validation blocks refresh on integrity failures
- **Deep Linking**: Every metric drillable to source records in REMS/AFMS

---

## 1. Text Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         OPERATIONAL SYSTEMS                                 │
│                                                                             │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                │
│  │   Website    │    │     REMS     │    │     AFMS     │                │
│  │  (Public)    │    │ (Operations) │    │  (Finance)   │                │
│  └──────────────┘    └──────────────┘    └──────────────┘                │
│         │                   │                   │                         │
│         │                   │                   │                         │
│         └───────────────────┴───────────────────┘                         │
│                             │                                               │
│                             │ Canonical Events                              │
│                             │ (LeadCreated, ListingPublished,              │
│                             │  PaymentCleared, JournalPosted, etc.)        │
│                             ▼                                               │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │
┌─────────────────────────────────────────────────────────────────────────────┐
│                      INTEGRATION LAYER                                      │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                    Event Bus (Kafka/Pulsar)                          │  │
│  │  • Canonical event ingestion                                         │  │
│  │  • Event versioning and schema validation                           │  │
│  │  • Idempotency key enforcement                                      │  │
│  │  • Correlation ID propagation                                       │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                             │                                               │
│                             │ Event Stream                                  │
│                             ▼                                               │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │              Analytics Pipeline (Event Consumer)                      │  │
│  │  • Consumes canonical events from Event Bus                         │  │
│  │  • Transforms to star schema dimensions/facts                        │  │
│  │  • Materializes into Analytics Store                                │  │
│  │  • Handles late-arriving events and updates                          │  │
│  │  • Emits data quality validation events                              │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                             │                                               │
│                             │ Materialized Data                              │
│                             ▼                                               │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │
┌─────────────────────────────────────────────────────────────────────────────┐
│                    ANALYTICS STORE (PostgreSQL)                              │
│                    (Owned by Integration Layer)                             │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                    STAR SCHEMA                                      │  │
│  │                                                                     │  │
│  │  FACT TABLES:                                                       │  │
│  │  • fact_leads                                                       │  │
│  │  • fact_sessions                                                    │  │
│  │  • fact_qualified_actions                                           │  │
│  │  • fact_deals                                                        │  │
│  │  • fact_payment_schedules                                            │  │
│  │  • fact_receivables                                                  │  │
│  │  • fact_cleared_milestones                                           │  │
│  │  • fact_receipts                                                     │  │
│  │  • fact_refunds                                                      │  │
│  │  • fact_chargebacks                                                  │  │
│  │  • fact_journals                                                     │  │
│  │  • fact_inventory_movements                                          │  │
│  │  • fact_commissions                                                  │  │
│  │  • fact_procurement_spend                                            │  │
│  │  • fact_payroll_summaries                                            │  │
│  │  • fact_marketing_performance                                        │  │
│  │                                                                     │  │
│  │  DIMENSION TABLES:                                                  │  │
│  │  • dim_date                                                          │  │
│  │  • dim_location (47 counties hierarchy)                             │  │
│  │  • dim_project                                                       │  │
│  │  • dim_parcel                                                        │  │
│  │  • dim_plot                                                          │  │
│  │  • dim_listing                                                       │  │
│  │  • dim_customer                                                      │  │
│  │  • dim_employee                                                       │  │
│  │  • dim_department                                                    │  │
│  │  • dim_channel                                                       │  │
│  │  • dim_campaign                                                      │  │
│  │  • dim_consent_status                                                │  │
│  │                                                                     │  │
│  │  BRIDGE TABLES:                                                     │  │
│  │  • bridge_security (RBAC scope mapping)                             │  │
│  │  • bridge_attribution (multi-touch attribution)                     │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │              Data Quality Validation Layer                          │  │
│  │  • Double-entry balance checks                                      │  │
│  │  • Subledger to GL reconciliation                                   │  │
│  │  • Milestone integrity validation                                   │  │
│  │  • Refresh gate enforcement                                         │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ Read-Only Connection
                                    │ (Service Principal)
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    POWER BI SERVICE                                         │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │              Workspace Structure (Domain-Based)                      │  │
│  │                                                                     │  │
│  │  • Executive Workspace                                              │  │
│  │  • Operations Workspace                                              │  │
│  │  • Sales Workspace                                                   │  │
│  │  • Marketing Workspace                                               │  │
│  │  • Finance Workspace                                                 │  │
│  │  • Risk and Audit Workspace                                          │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │              Dataset Structure                                       │  │
│  │                                                                     │  │
│  │  • Executive Dataset (aggregated metrics)                           │  │
│  │  • Operations Dataset (operational KPIs)                            │  │
│  │  • Sales Dataset (pipeline, conversion)                             │  │
│  │  • Marketing Dataset (attribution, campaigns)                       │  │
│  │  • Finance Dataset (receivables, journals, reconciliations)           │  │
│  │  • Risk Dataset (anomalies, compliance)                             │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │              Security Layer                                          │  │
│  │                                                                     │  │
│  │  • Row Level Security (RLS) by county/project/department            │  │
│  │  • Object Level Security (OLS) for sensitive fields                  │  │
│  │  • Field masking (finance/payroll aggregation)                       │  │
│  │  • Security Bridge table (RBAC scope mapping)                       │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │              Refresh Strategy                                         │  │
│  │                                                                     │  │
│  │  • Scheduled refresh (daily/hourly)                                 │  │
│  │  • Event-triggered micro-batch (cleared milestones, receivables)   │  │
│  │  • Incremental refresh (partitioned by date/project)                │  │
│  │  • Data quality gate (blocks refresh on failures)                   │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ Embedded Dashboards
                                    │ (Secure Embedding)
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         REMS (Embedded Views)                                │
│                                                                             │
│  • Executive Scorecard Dashboard                                           │
│  • Sales Pipeline Dashboard                                                │
│  • Marketing Attribution Dashboard                                         │
│  • Operations Throughput Dashboard                                         │
│  • Finance Integrity Dashboard                                             │
│  • Reconciliation Backlog Dashboard                                        │
│  • Refunds and Reversals Dashboard                                         │
│  • Transfer Readiness Gates Dashboard                                      │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ Audit Events
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    AUDIT & MONITORING                                        │
│                                                                             │
│  • Dataset refresh events                                                  │
│  • Report view events                                                      │
│  • Export attempt events                                                   │
│  • Embed token issuance events                                             │
│  • Anomaly detection (unusual exports, after-hours access)                 │
│  • Alert routing (Admin 1, Admin 2, role-based)                            │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Data Flow Architecture

### 2.1 Event-Driven Pipeline

**Source Events (Canonical):**
- **REMS Events**: `LeadCreated`, `LeadQualified`, `ListingPublished`, `ListingReserved`, `ListingSold`, `DealApproved`, `ReservationExpired`, `CustomerOffboarded`, `PlotStatusChanged`, `ProjectClosed`
- **AFMS Events**: `PaymentReceived`, `PaymentCleared`, `JournalPosted`, `RefundIssued`, `ReceiptGenerated`, `InvoiceCreated`, `ReconciliationCompleted`, `PeriodClosed`, `ClearedDepositConfirmed`, `ClearedFinalPaymentConfirmed`

**Pipeline Stages:**
1. **Event Ingestion**: Integration Layer Event Bus receives canonical events
2. **Event Validation**: Schema validation, idempotency check, correlation ID extraction
3. **Transformation**: Map event payload to star schema dimensions/facts
4. **Materialization**: Upsert into Analytics Store (idempotent by event_id)
5. **Quality Validation**: Run data quality checks after materialization
6. **Refresh Trigger**: Emit refresh signal to Power BI if quality passes

### 2.2 Analytics Store Ownership

- **Owner**: Integration Layer
- **Database**: Dedicated PostgreSQL instance (separate from REMS/AFMS)
- **Access**: Read-only service principal for Power BI; write access only via Analytics Pipeline
- **Backup**: Daily full backups, hourly incremental backups
- **Retention**: 7 years for financial data, 3 years for operational data

### 2.3 Data Contracts

**Stable Shared IDs (Primary Keys):**
- `ListingId`, `PlotId`, `DealId`, `CustomerId`, `ReceiptId`, `InvoiceId`, `JournalId`, `PaymentScheduleId`, `DocumentPackId`, `CampaignId`, `AdId`, `EventId`

**Correlation IDs:**
- Every fact row includes `correlation_id` linking to source event
- Deep links: `https://rems.urbanhive.com/deals/{DealId}`, `https://afms.urbanhive.com/journals/{JournalId}`

---

## 3. Security Architecture

### 3.1 Authentication

- **Method**: Microsoft Entra ID (Azure AD)
- **Service Principal**: `powerbi-service-principal@urbanhive.onmicrosoft.com`
- **Credential Storage**: Azure Key Vault
- **Dual Control**: Admin 1 + Admin 2 approval required for credential changes
- **MFA**: Required for all Power BI admin operations

### 3.2 Row Level Security (RLS)

**Implementation:**
- RLS rules mirror RBAC scopes (county, project, department)
- Security Bridge table maps `user_id` → allowed `county_codes`, `project_ids`, `department_codes`
- RLS filters applied at query time:
  ```dax
  [County Access] = 
  VAR UserCounties = 
    CALCULATETABLE(
      VALUES(bridge_security[county_code]),
      bridge_security[user_id] = USERPRINCIPALNAME()
    )
  RETURN
    COUNTROWS(
      FILTER(
        VALUES(dim_location[county_code]),
        dim_location[county_code] IN UserCounties
      )
    ) > 0
  ```

**Scope Rules:**
- **County Scope**: Filter by `dim_location.county_code IN user_counties`
- **Project Scope**: Filter by `dim_project.project_id IN user_projects`
- **Department Scope**: Filter by `dim_department.department_code IN user_departments`
- **Admin Override**: Admin 1 and Admin 2 bypass all RLS filters

### 3.3 Object Level Security (OLS)

**Sensitive Objects:**
- Finance tables: `fact_journals`, `fact_payroll_summaries`, `fact_receivables`
- Payroll fields: `employee_salary`, `commission_rate`, `tax_withheld`
- Customer PII: `customer_email`, `customer_phone`, `national_id`

**OLS Rules:**
- Finance tables: Only Finance department + Admin 1/2
- Payroll fields: Only HR + Finance + Admin 1/2
- Customer PII: Only Sales + Customer Service + Admin 1/2 (with consent flags)

### 3.4 Field Masking

**Aggregation Rules:**
- Non-finance users: See aggregated totals only (no line-item details)
- Example: Sales users see `Total Receivables` but not individual `InvoiceId` details
- Finance users: Full access to all fields

---

## 4. Workspace and Dataset Structure

### 4.1 Workspace Organization

| Workspace | Purpose | Datasets | Access |
|-----------|---------|----------|--------|
| **Executive** | C-suite dashboards | Executive Dataset | C-suite, Admin 1/2 |
| **Operations** | Operational KPIs | Operations Dataset | Operations, Project Managers |
| **Sales** | Sales pipeline, conversion | Sales Dataset | Sales, Sales Managers |
| **Marketing** | Attribution, campaigns | Marketing Dataset | Marketing, Marketing Managers |
| **Finance** | Financial integrity | Finance Dataset | Finance, Finance Managers, Admin 1/2 |
| **Risk and Audit** | Compliance, anomalies | Risk Dataset | Risk, Audit, Admin 1/2 |

### 4.2 Dataset Design

**Executive Dataset:**
- Aggregated metrics only
- No drill-through to sensitive details
- KPIs: Revenue, Deals Closed, Pipeline Value, Cash Collection Efficiency

**Operations Dataset:**
- Operational metrics: Throughput, Inventory Status, Project Health
- Drill-through to REMS records

**Sales Dataset:**
- Pipeline stages, conversion rates, time to close
- Attribution by channel/campaign
- Drill-through to deals and customers

**Marketing Dataset:**
- Campaign performance, attribution, ROI
- Funnel conversion by source
- Drill-through to leads and sessions

**Finance Dataset:**
- Receivables, journals, reconciliations
- Trial balance reconciliation
- Drill-through to AFMS records

**Risk Dataset:**
- Anomalies, compliance violations
- Reconciliation breaks
- Audit trail views

---

## 5. Refresh Strategy

### 5.1 Refresh Modes

**Import Mode (Default):**
- Full table import for historical data
- Incremental refresh for large tables (partitioned by `posting_date`, `project_id`)
- Refresh window: Last 2 years (configurable)

**DirectQuery Mode (Selective):**
- Only for small, near real-time aggregates
- Example: `fact_cleared_milestones` (last 7 days)
- Use sparingly due to performance impact

### 5.2 Refresh Schedule

**Standard Refresh:**
- **Daily**: 02:00 EAT (full refresh of all datasets)
- **Hourly**: Finance dataset (receivables, cleared milestones)
- **Event-Triggered**: Micro-batch updates for critical events:
  - `ClearedDepositConfirmed` → Update `fact_cleared_milestones`
  - `PaymentCleared` → Update `fact_receivables`
  - `JournalPosted` → Update `fact_journals`

**Incremental Refresh:**
- Partition by `posting_date` (daily partitions)
- Refresh only last 30 days + current month
- Full refresh monthly (first Sunday of month)

### 5.3 Refresh Idempotency

- Refresh uses idempotent loads from Analytics Store
- Power BI refresh logs stored in `analytics_refresh_log` table
- Duplicate refresh attempts are ignored (idempotency key: `refresh_id`)

---

## 6. Data Quality Layer

### 6.1 Validation Rules

**Double-Entry Balance:**
```sql
-- All journals must balance (debits = credits)
SELECT journal_id
FROM fact_journals
GROUP BY journal_id
HAVING SUM(debit_amount) != SUM(credit_amount);
```

**Subledger to GL Reconciliation:**
```sql
-- Receivables subledger must match GL receivables account
SELECT 
  SUM(receivable_amount) as subledger_total,
  (SELECT SUM(debit_amount) - SUM(credit_amount) 
   FROM fact_journals 
   WHERE account_code = '1200') as gl_total
FROM fact_receivables
WHERE status = 'outstanding';
```

**Milestone Integrity:**
```sql
-- Cleared milestones must have corresponding receipts
SELECT milestone_id
FROM fact_cleared_milestones
WHERE receipt_id NOT IN (SELECT receipt_id FROM fact_receipts);
```

### 6.2 Quality Gate Enforcement

- **Pre-Refresh Check**: Run all validation rules before Power BI refresh
- **Block on Failure**: If any critical check fails, block dataset refresh
- **Alerting**: Notify Admin 1 and Admin 2 on quality failures
- **Logging**: Store validation results in `analytics_quality_log`

---

## 7. Embedding Architecture

### 7.1 Secure Embedding

**Method**: Power BI Embedded with Entra ID authentication

**Implementation:**
1. User authenticates to REMS (Entra ID)
2. REMS requests embed token from Power BI API (using service principal)
3. Power BI validates user's RBAC scopes (via Security Bridge table)
4. Embed token issued with RLS filters applied
5. Dashboard embedded in REMS iframe

**Token Lifetime**: 1 hour (configurable)

### 7.2 Embedded Dashboards

**Executive Scorecard:**
- Revenue, deals, pipeline, cash collection
- Embedded in REMS: `/dashboard/executive`

**Sales Pipeline:**
- Deal stages, conversion rates, time to close
- Embedded in REMS: `/dashboard/sales`

**Marketing Attribution:**
- Campaign performance, funnel conversion
- Embedded in REMS: `/dashboard/marketing`

**Operations Throughput:**
- Inventory status, project health
- Embedded in REMS: `/dashboard/operations`

**Finance Integrity:**
- Receivables, journals, reconciliations
- Embedded in REMS: `/dashboard/finance` (Finance users only)

**Reconciliation Backlog:**
- Pending reconciliations, breaks
- Embedded in REMS: `/dashboard/reconciliation` (Finance users only)

**Refunds and Reversals:**
- Refund status, reversal audit trail
- Embedded in REMS: `/dashboard/refunds` (Finance users only)

**Transfer Readiness Gates:**
- Transfer checklist status
- Embedded in REMS: `/dashboard/transfers`

### 7.3 Export Controls

**Restrictions:**
- Exports from Power BI are logged and restricted
- Alternative: Use REMS `ExportJob` workflow for approved exports
- Export formats: Excel, CSV, Google Sheets (via audited workflow)

---

## 8. Monitoring and Audit

### 8.1 Audit Events

**Logged Events:**
- Dataset refresh (start, completion, failure)
- Report view (user, report, timestamp, filters applied)
- Export attempt (user, report, format, row count)
- Embed token issuance (user, dashboard, scopes)
- RLS filter application (user, tables filtered)

**Storage:**
- Immutable audit log in `analytics_audit_log` table
- Linked to user identity, device identity, scope
- Retention: 7 years

### 8.2 Anomaly Detection

**Monitored Anomalies:**
- Unusual export volume (>1000 rows, >10 exports/day)
- After-hours access to finance dashboards (outside 08:00-18:00 EAT)
- Refresh failures (>3 consecutive failures)
- Reconciliation breaks (subledger ≠ GL)
- Drift between REMS statuses and AFMS milestones

**Alert Routing:**
- **High Risk**: Admin 1 + Admin 2
- **Medium Risk**: Department Manager + IT Security
- **Low Risk**: Department Manager only

---

## 9. Deep Linking and Drill-Through

### 9.1 Correlation IDs

Every fact row includes:
- `correlation_id`: Links to source event
- `source_system`: `REMS` or `AFMS`
- `source_record_id`: UUID of source record
- `deep_link_url`: Pre-constructed URL to source record

### 9.2 Drill-Through Targets

**From Power BI → REMS:**
- Deal → `https://rems.urbanhive.com/deals/{DealId}`
- Listing → `https://rems.urbanhive.com/listings/{ListingId}`
- Customer → `https://rems.urbanhive.com/customers/{CustomerId}`

**From Power BI → AFMS:**
- Journal → `https://afms.urbanhive.com/journals/{JournalId}`
- Receipt → `https://afms.urbanhive.com/receipts/{ReceiptId}`
- Invoice → `https://afms.urbanhive.com/invoices/{InvoiceId}`

**Implementation:**
- Power BI drill-through actions configured with dynamic URLs
- URLs include authentication token (SSO) for seamless navigation

---

## 10. Implementation Phases

### Phase 1: Foundation (Weeks 1-2)
- Analytics Store schema creation
- Event pipeline setup
- Basic fact/dimension tables

### Phase 2: Power BI Setup (Weeks 3-4)
- Workspace creation
- Dataset design and import
- RLS/OLS configuration

### Phase 3: Security and Quality (Weeks 5-6)
- Security Bridge table population
- Data quality validation layer
- Refresh automation

### Phase 4: Embedding (Weeks 7-8)
- Dashboard creation
- REMS embedding integration
- Export controls

### Phase 5: Monitoring (Weeks 9-10)
- Audit logging
- Anomaly detection
- Alerting setup

---

## 11. Dependencies

**External:**
- Microsoft Power BI Premium (or Pro with capacity)
- Azure Key Vault (credential storage)
- Microsoft Entra ID (authentication)
- PostgreSQL (Analytics Store)

**Internal:**
- Integration Layer Event Bus (canonical events)
- RBAC Service (scope mapping)
- REMS (embedding host)
- AFMS (finance data source)

---

## 12. Success Criteria

- ✅ Power BI reads exclusively from Analytics Store
- ✅ RLS/OLS enforces RBAC scopes correctly
- ✅ Near real-time updates (<5 minutes) for critical metrics
- ✅ Data quality gates prevent bad data refresh
- ✅ All metrics drillable to source records
- ✅ Audit trail captures all access and exports
- ✅ Zero direct Power BI queries to operational databases

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: Integration Layer Team  
**Approvers**: Admin 1, Admin 2







