# Power BI Workspace and Dataset Plan
## Domain-Based Workspace Structure and Dataset Design

---

## Workspace Organization

### 1. Executive Workspace

**Purpose:** C-suite dashboards and high-level KPIs

**Access:**
- C-suite executives
- Admin 1, Admin 2
- Executive assistants (view-only)

**Datasets:**
- **Executive Dataset** (Import mode, daily refresh)

**Reports:**
- Executive Scorecard
- Revenue Overview
- Pipeline Summary
- Cash Collection Efficiency

**RLS:** None (global access for workspace members)

**OLS:** Sensitive finance fields aggregated only

---

### 2. Operations Workspace

**Purpose:** Operational KPIs and throughput metrics

**Access:**
- Operations team
- Project Managers
- County Managers
- Admin 1, Admin 2

**Datasets:**
- **Operations Dataset** (Import mode, daily refresh)

**Reports:**
- Operations Throughput Dashboard
- Inventory Status
- Project Health
- Transfer Readiness Gates

**RLS:** By county and project scope

**OLS:** No restrictions (operational data only)

---

### 3. Sales Workspace

**Purpose:** Sales pipeline, conversion, and performance

**Access:**
- Sales team
- Sales Managers
- Sales Directors
- Admin 1, Admin 2

**Datasets:**
- **Sales Dataset** (Import mode, daily refresh)

**Reports:**
- Sales Pipeline Dashboard
- Conversion Funnel
- Time to Close
- Sales Performance by Agent

**RLS:** By county, project, and department scope

**OLS:** Customer PII masked for non-sales users

---

### 4. Marketing Workspace

**Purpose:** Marketing attribution, campaigns, and ROI

**Access:**
- Marketing team
- Marketing Managers
- Admin 1, Admin 2

**Datasets:**
- **Marketing Dataset** (Import mode, hourly refresh)

**Reports:**
- Marketing Attribution Dashboard
- Campaign Performance
- Funnel Conversion by Source
- Demand-Based Listing Rank

**RLS:** By campaign and channel scope

**OLS:** No restrictions (marketing data only)

---

### 5. Finance Workspace

**Purpose:** Financial integrity, receivables, and reconciliations

**Access:**
- Finance team
- Finance Managers
- Finance Directors
- Admin 1, Admin 2

**Datasets:**
- **Finance Dataset** (Import mode, hourly refresh for receivables, daily for journals)

**Reports:**
- Finance Integrity Dashboard
- Receivables Aging
- Reconciliation Backlog
- Refunds and Reversals
- Trial Balance Reconciliation

**RLS:** By county, project, and department scope

**OLS:** Full access (finance workspace only)

---

### 6. Risk and Audit Workspace

**Purpose:** Compliance, anomalies, and audit trails

**Access:**
- Risk team
- Audit team
- Internal Controls
- Admin 1, Admin 2

**Datasets:**
- **Risk Dataset** (Import mode, daily refresh)

**Reports:**
- Anomaly Detection
- Compliance Violations
- Reconciliation Breaks
- Audit Trail Views

**RLS:** Global (risk/audit need full visibility)

**OLS:** Full access (risk/audit workspace only)

---

## Dataset Design

### Executive Dataset

**Tables:**
- `fact_deals` (aggregated)
- `fact_receivables` (aggregated)
- `fact_cleared_milestones` (aggregated)
- `fact_marketing_performance` (aggregated)
- `dim_date`
- `dim_location` (county level only)
- `dim_project` (summary)

**Measures:**
- Total Revenue
- Total Deals Closed
- Pipeline Value
- Cash Collection Efficiency
- Average Deal Value
- Conversion Rate

**Refresh:** Daily at 02:00 EAT

**Mode:** Import

---

### Operations Dataset

**Tables:**
- `fact_deals`
- `fact_inventory_movements`
- `fact_payment_schedules`
- `dim_date`
- `dim_location`
- `dim_project`
- `dim_parcel`
- `dim_plot`
- `dim_listing`

**Measures:**
- Inventory Turnover
- Average Time to Reserve
- Project Completion Rate
- Transfer Readiness Score

**Refresh:** Daily at 02:00 EAT

**Mode:** Import

---

### Sales Dataset

**Tables:**
- `fact_leads`
- `fact_deals`
- `fact_qualified_actions`
- `fact_cleared_milestones`
- `dim_date`
- `dim_location`
- `dim_project`
- `dim_customer`
- `dim_employee`
- `dim_channel`
- `dim_campaign`

**Measures:**
- Lead Conversion Rate
- Pipeline Conversion Rate
- Time to Close (Days)
- Average Deal Value
- Sales Velocity
- Win Rate

**Refresh:** Daily at 02:00 EAT

**Mode:** Import

---

### Marketing Dataset

**Tables:**
- `fact_leads`
- `fact_sessions`
- `fact_qualified_actions`
- `fact_marketing_performance`
- `dim_date`
- `dim_channel`
- `dim_campaign`
- `dim_listing`
- `dim_consent_status`

**Measures:**
- Funnel Conversion Rate by Source
- Cost per Lead (CPL)
- Cost per Acquisition (CPA)
- Return on Ad Spend (ROAS)
- Demand-Based Listing Rank
- Attribution Score

**Refresh:** Hourly (for campaign performance)

**Mode:** Import (with incremental refresh)

---

### Finance Dataset

**Tables:**
- `fact_receivables`
- `fact_receipts`
- `fact_refunds`
- `fact_chargebacks`
- `fact_journals`
- `fact_cleared_milestones`
- `fact_payment_schedules`
- `dim_date`
- `dim_location`
- `dim_project`
- `dim_customer`
- `dim_department`

**Measures:**
- Total Receivables
- Outstanding Receivables
- Arrears Aging (by bucket)
- Cash Collection Efficiency
- Journal Balance (debits = credits)
- Subledger to GL Reconciliation
- Refund Rate
- Chargeback Rate

**Refresh:** 
- Hourly for `fact_receivables` and `fact_cleared_milestones`
- Daily for `fact_journals`

**Mode:** Import (with incremental refresh for receivables)

---

### Risk Dataset

**Tables:**
- `fact_journals`
- `fact_receipts`
- `fact_refunds`
- `fact_chargebacks`
- `analytics_quality_log`
- `analytics_audit_log`
- `dim_date`
- `dim_location`
- `dim_project`
- `dim_department`

**Measures:**
- Reconciliation Breaks Count
- Anomaly Detection Score
- Compliance Violation Count
- Audit Event Count
- Data Quality Failure Rate

**Refresh:** Daily at 02:00 EAT

**Mode:** Import

---

## Dataset Relationships

### Star Schema Relationships

All fact tables connect to dimension tables via foreign keys:

```
fact_leads
  → dim_date (date_key)
  → dim_customer (customer_key)
  → dim_listing (listing_key)
  → dim_channel (channel_key)
  → dim_campaign (campaign_key)

fact_deals
  → dim_date (date_key)
  → dim_customer (customer_key)
  → dim_listing (listing_key)
  → dim_plot (plot_key)
  → dim_project (project_key)
  → dim_employee (employee_key)

fact_receivables
  → dim_date (date_key)
  → dim_customer (customer_key)
  → dim_project (project_key)
  → fact_deals (deal_key)

fact_journals
  → dim_date (date_key)
  → dim_project (project_key)
  → dim_department (department_key)
```

---

## Incremental Refresh Configuration

### Partition Strategy

**Large Tables (Partitioned by Date):**
- `fact_journals`: Partition by `posting_date` (daily partitions)
- `fact_receipts`: Partition by `date_key` (daily partitions)
- `fact_receivables`: Partition by `date_key` (daily partitions)
- `fact_cleared_milestones`: Partition by `date_key` (daily partitions)

**Refresh Window:**
- Last 30 days + current month (incremental)
- Full refresh: First Sunday of each month

**Configuration:**
```dax
// Incremental refresh parameters
IncrementalRefreshStartDate = DATE(2024, 1, 1)
IncrementalRefreshEndDate = TODAY()
RefreshWindowDays = 30
```

---

## Data Source Configuration

### Analytics Store Connection

**Connection String:**
```
Server: analytics-store.urbanhive.internal
Database: analytics_store
Authentication: Service Principal
```

**Service Principal:**
- Name: `powerbi-service-principal@urbanhive.onmicrosoft.com`
- Credentials: Stored in Azure Key Vault
- Permissions: Read-only on Analytics Store

**Connection Mode:**
- Import (default)
- DirectQuery (only for `fact_cleared_milestones` last 7 days)

---

## Dataset Refresh Schedule

### Standard Schedule

| Dataset | Frequency | Time (EAT) | Mode |
|---------|-----------|------------|------|
| Executive | Daily | 02:00 | Import |
| Operations | Daily | 02:00 | Import |
| Sales | Daily | 02:00 | Import |
| Marketing | Hourly | :00 | Import (Incremental) |
| Finance (Journals) | Daily | 02:00 | Import |
| Finance (Receivables) | Hourly | :00 | Import (Incremental) |
| Risk | Daily | 02:00 | Import |

### Event-Triggered Refresh

**Micro-Batch Updates:**
- Triggered by `ClearedDepositConfirmed` or `ClearedFinalPaymentConfirmed`
- Refresh `fact_cleared_milestones` within 5 minutes
- Refresh `fact_receivables` within 5 minutes

**Implementation:**
- Power BI REST API call from Integration Layer
- Refresh specific dataset partition
- Idempotent refresh (ignore duplicates)

---

## Dataset Size Optimization

### Aggregation Tables

**Pre-aggregated Tables (for Executive Dataset):**
- `agg_deals_daily` (daily totals by project)
- `agg_receivables_daily` (daily totals by project)
- `agg_marketing_daily` (daily totals by campaign)

**Benefits:**
- Faster query performance
- Reduced dataset size
- Lower refresh time

### Column Reduction

**Exclude Unused Columns:**
- Remove verbose descriptions
- Remove internal IDs not used in reports
- Keep only essential foreign keys

---

## Data Quality Gates

### Pre-Refresh Validation

Before each dataset refresh:
1. Run data quality checks (see `POWER_BI_DATA_QUALITY_TESTS.md`)
2. Validate double-entry balance
3. Validate subledger to GL reconciliation
4. Validate milestone integrity

**Block Refresh if:**
- Any critical check fails
- Data quality score < 95%

**Alert:**
- Notify Admin 1 and Admin 2
- Log to `analytics_quality_log`

---

## Workspace Permissions

### Admin Roles

**Workspace Admin:**
- Admin 1, Admin 2
- Full control over workspace
- Can modify datasets, reports, RLS/OLS

**Member:**
- Department managers
- Can view and edit reports
- Cannot modify datasets or RLS/OLS

**Viewer:**
- Department staff
- Can view reports only
- Cannot export (unless via REMS ExportJob)

---

## Dataset Versioning

### Version Control

- All dataset changes tracked in Git
- Power BI Desktop files (.pbix) stored in repository
- Deployment via CI/CD pipeline

### Change Management

**Dataset Changes Require:**
- Admin 1 + Admin 2 approval
- Testing in development workspace
- Documentation update
- User notification

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: Power BI Admin Team







