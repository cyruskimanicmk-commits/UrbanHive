# Analytics and ML Data Platform Architecture
## Data Producing Platform with Three-Tier Data Lake

---

## Executive Summary

This document defines the Analytics and ML Data Platform architecture for the UrbanHive Kenya land selling ecosystem. The platform treats REMS and AFMS as primary truth sources, streams validated events through the Integration Layer into a dedicated read-only analytics platform with three data tiers (Raw, Curated, Feature), supports local/offline capture, external data ingestion, comprehensive governance, and a controlled ML workspace with MLOps pipeline.

**Key Principles:**
- **REMS and AFMS as Primary Truth**: Operations and money facts originate here
- **Read-Only Analytics Platform**: Never writes back to operational systems
- **Three-Tier Architecture**: Raw (immutable), Curated (validated), Feature (ML-ready)
- **Canonical Schema**: Shared IDs enable reliable joins across domains
- **Governance First**: RBAC, purpose-based access, data catalog, quality gates
- **Controlled ML**: Shadow mode → Assisted automation → Full automation (with approvals)

---

## 1. Text Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                    PRIMARY TRUTH SOURCES                                      │
│                                                                             │
│  ┌──────────────────────┐          ┌──────────────────────┐                │
│  │        REMS           │          │        AFMS          │                │
│  │  (Operations Truth)  │          │   (Money Truth)       │                │
│  ├──────────────────────┤          ├──────────────────────┤                │
│  │ • Listings           │          │ • Receipts           │                │
│  │ • Deals              │          │ • Invoices           │                │
│  │ • Inventory          │          │ • Journals           │                │
│  │ • Leads              │          │ • Reconciliations    │                │
│  │ • Marketing          │          │ • Payment Schedules   │                │
│  │                      │          │ • Cleared Milestones │                │
│  │ [Event Outbox]       │          │ [Append-Only Journal]│               │
│  └──────────────────────┘          └──────────────────────┘                │
│         │                                    │                                │
│         │ Canonical Events                  │ Canonical Events              │
│         │ + Snapshots                        │ + Snapshots                   │
│         │ + Idempotency Keys                 │ + Idempotency Keys            │
│         └────────────────┬───────────────────┘                                │
│                          │                                                      │
│                          │ Validated Event Stream                              │
│                          ▼                                                      │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │
┌─────────────────────────────────────────────────────────────────────────────┐
│                    INTEGRATION LAYER                                         │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │              Event Validation & Enrichment                           │  │
│  │  • Schema validation                                                │  │
│  │  • Idempotency enforcement                                          │  │
│  │  • Correlation ID propagation                                        │  │
│  │  • Canonical ID mapping                                             │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                          │                                                   │
│                          │ Validated Events                                  │
│                          ▼                                                   │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │              Event Bus (Kafka/Pulsar)                                │  │
│  │  • Topic: rems-events                                                │  │
│  │  • Topic: afms-events                                                │  │
│  │  • Topic: external-data                                              │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ Event Stream
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│          ANALYTICS AND ML DATA PLATFORM (Read-Only)                          │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                    RAW ZONE (Immutable)                               │  │
│  │                                                                     │  │
│  │  • Original event payloads (JSON)                                    │  │
│  │  • Statement lines (bank, M-Pesa)                                    │  │
│  │  • External data (property indicators, macro series)                 │  │
│  │  • Hashes for auditability (SHA-256)                                │  │
│  │  • Partitioned by: source_system, event_date                         │  │
│  │  • Retention: 7 years (financial), 3 years (operational)           │  │
│  │                                                                     │  │
│  │  Tables:                                                             │  │
│  │  • raw_rems_events                                                   │  │
│  │  • raw_afms_events                                                  │  │
│  │  • raw_bank_statements                                               │  │
│  │  • raw_mpesa_statements                                              │  │
│  │  • raw_external_property_indicators                                 │  │
│  │  • raw_external_macro_series                                         │  │
│  │  • raw_external_competitor_pricing                                   │  │
│  │  • raw_external_ad_platform_insights                                │  │
│  │  • raw_external_search_trends                                       │  │
│  │  • raw_external_google_maps_metadata                                │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                          │                                                   │
│                          │ Validation & Enrichment                          │
│                          ▼                                                   │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                  CURATED ZONE (Validated)                            │  │
│  │                                                                     │  │
│  │  • Business semantics applied                                       │  │
│  │  • Funnel stages assigned                                           │  │
│  │  • Cleared milestones linked                                        │  │
│  │  • Quality checks passed                                            │  │
│  │  • Canonical IDs mapped                                             │  │
│  │  • Partitioned by: date, project, county                            │  │
│  │                                                                     │  │
│  │  Tables:                                                             │  │
│  │  • curated_leads (with funnel_stage)                                │  │
│  │  • curated_deals (with sales_stage)                                │  │
│  │  • curated_receipts (with cleared_milestone_link)                   │  │
│  │  • curated_journals (with balance_validation)                      │  │
│  │  • curated_listings (with demand_signals)                           │  │
│  │  • curated_inventory_movements                                       │  │
│  │  • curated_marketing_performance                                    │  │
│  │  • curated_external_data (normalized)                               │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                          │                                                   │
│                          │ Feature Engineering                              │
│                          ▼                                                   │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                  FEATURE ZONE (ML-Ready)                             │  │
│  │                                                                     │  │
│  │  • Model-ready tables                                               │  │
│  │  • Pre-computed features                                            │  │
│  │  • Aggregated signals                                                │  │
│  │  • Partitioned by: date, location, entity_type                     │  │
│  │                                                                     │  │
│  │  Tables:                                                             │  │
│  │  • features_demand_signals (by listing, location)                  │  │
│  │  • features_price_elasticity (by listing, project)                 │  │
│  │  • features_lead_quality_scores (by lead, source)                  │  │
│  │  • features_arrears_risk_signals (by deal, customer)               │  │
│  │  • features_location_heat_metrics (by county, locality)            │  │
│  │  • features_inventory_sell_through (by plot, project)               │  │
│  │  • features_cash_collection_risk (by deal, customer)               │  │
│  │  • features_optimal_follow_up_timing (by lead, deal)                │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                    DATA CATALOG                                       │  │
│  │                                                                     │  │
│  │  • Dataset owners                                                    │  │
│  │  • Retention rules                                                  │  │
│  │  • Consent rules                                                    │  │
│  │  • Quality checks                                                   │  │
│  │  • Lineage tracking                                                 │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │                    GOVERNANCE LAYER                                   │  │
│  │                                                                     │  │
│  │  • RBAC enforcement                                                 │  │
│  │  • Purpose-based access control                                     │  │
│  │  • Field-level masking                                              │  │
│  │  • Quality gates                                                    │  │
│  │  • Audit logging                                                    │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
                                    │
                                    │ Read-Only Access
                                    ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    ML WORKSPACE (Isolated)                                   │
│                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │              MLOps Pipeline                                          │  │
│  │                                                                     │  │
│  │  • Dataset versioning                                               │  │
│  │  • Feature store versioning                                         │  │
│  │  • Reproducible training runs                                       │  │
│  │  • Bias and drift checks                                           │  │
│  │  • Model cards                                                      │  │
│  │  • Model registry                                                  │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                          │                                                   │
│                          │ Model Artifacts                                   │
│                          ▼                                                   │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │              MODEL GATEWAY (Read-Only)                               │  │
│  │                                                                     │  │
│  │  • Returns recommendations only                                    │  │
│  │  • Returns risk scores only                                        │  │
│  │  • Never performs direct writes                                     │  │
│  │  • Shadow mode support                                             │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                          │                                                   │
│                          │ Recommendations / Risk Scores                    │
│                          ▼                                                   │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │          CONTROLLED ACTION WORKFLOW                                 │  │
│  │                                                                     │  │
│  │  1. Model produces proposed action                                  │  │
│  │  2. User confirms action                                            │  │
│  │  3. Admin 1 or Admin 2 approves (high-impact actions)               │  │
│  │  4. Action executed in REMS/AFMS                                    │  │
│  │  5. Audit log created                                               │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
│                          │                                                   │
│                          │ Approved Actions                                  │
│                          ▼                                                   │
│  ┌─────────────────────────────────────────────────────────────────────┐  │
│  │              REMS / AFMS (Write Back)                                 │  │
│  │                                                                     │  │
│  │  • Price changes                                                     │  │
│  │  • Budget reallocations                                              │  │
│  │  • Audience changes                                                  │  │
│  │  • Refunds                                                           │  │
│  │  • Write-offs                                                        │  │
│  │  • Transfer gate updates                                            │  │
│  └─────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Canonical Schema and Shared IDs

### Shared Identifiers

All entities use canonical UUIDs that are consistent across REMS, AFMS, and the Data Platform:

| ID | Description | Source System | Used In |
|----|-------------|--------------|---------|
| `ListingId` | Listing identifier | REMS | Marketing, Sales, Inventory |
| `PlotId` | Plot identifier | REMS | Inventory, Sales |
| `DealId` | Deal identifier | REMS | Sales, Finance |
| `CustomerId` | Customer identifier | REMS | Sales, Marketing, Finance |
| `ReceiptId` | Receipt identifier | AFMS | Finance, Sales |
| `InvoiceId` | Invoice identifier | AFMS | Finance, Sales |
| `JournalId` | Journal identifier | AFMS | Finance |
| `CampaignId` | Campaign identifier | REMS | Marketing |
| `EventId` | Event identifier | Integration Layer | All zones |

### Canonical Schema Structure

```json
{
  "event_id": "uuid",
  "event_type": "LeadCreated",
  "source_system": "REMS",
  "occurred_at": "2024-01-01T10:00:00Z",
  "correlation_id": "uuid",
  "idempotency_key": "uuid",
  "canonical_ids": {
    "listing_id": "uuid",
    "plot_id": "uuid",
    "deal_id": "uuid",
    "customer_id": "uuid",
    "receipt_id": "uuid",
    "invoice_id": "uuid",
    "journal_id": "uuid",
    "campaign_id": "uuid"
  },
  "payload": { /* event-specific data */ },
  "metadata": {
    "schema_version": "1.0.0",
    "hash": "sha256-hash",
    "department_owner": "sales"
  }
}
```

---

## 3. Three-Tier Data Architecture

### Raw Zone (Immutable)

**Purpose:** Store original event payloads and external data with full auditability

**Characteristics:**
- **Immutable**: Append-only, never updated or deleted
- **Hashed**: SHA-256 hash for integrity verification
- **Partitioned**: By `source_system` and `event_date`
- **Retention**: 7 years (financial), 3 years (operational)

**Tables:**
- `raw_rems_events` (event payloads from REMS)
- `raw_afms_events` (event payloads from AFMS)
- `raw_bank_statements` (bank statement lines)
- `raw_mpesa_statements` (M-Pesa statement lines)
- `raw_external_property_indicators` (market indicators)
- `raw_external_macro_series` (macroeconomic data)
- `raw_external_competitor_pricing` (competitor data)
- `raw_external_ad_platform_insights` (Meta, Google Ads)
- `raw_external_search_trends` (Google Trends)
- `raw_external_google_maps_metadata` (place metadata)

**Schema Example:**
```sql
CREATE TABLE raw_rems_events (
  event_id UUID PRIMARY KEY,
  event_type VARCHAR(100),
  source_system VARCHAR(50) DEFAULT 'REMS',
  occurred_at TIMESTAMP,
  correlation_id UUID,
  idempotency_key UUID UNIQUE,
  payload JSONB,
  hash VARCHAR(64),  -- SHA-256
  schema_version VARCHAR(20),
  ingested_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE  -- For partitioning
);

CREATE INDEX idx_raw_rems_events_date ON raw_rems_events(partition_date);
CREATE INDEX idx_raw_rems_events_idempotency ON raw_rems_events(idempotency_key);
CREATE INDEX idx_raw_rems_events_correlation ON raw_rems_events(correlation_id);
```

---

### Curated Zone (Validated)

**Purpose:** Apply business semantics, validation rules, and quality checks

**Characteristics:**
- **Validated**: Quality checks passed
- **Enriched**: Business semantics applied (funnel stages, cleared milestones)
- **Canonical IDs**: Mapped and verified
- **Partitioned**: By `date`, `project_id`, `county_code`

**Transformation Rules:**
1. **Schema Validation**: Verify event schema matches canonical format
2. **Idempotency Check**: Ensure no duplicate events
3. **Canonical ID Mapping**: Map to shared IDs
4. **Business Semantics**: Apply funnel stages, cleared milestone links
5. **Quality Validation**: Double-entry balance, reconciliation checks

**Tables:**
- `curated_leads` (with `funnel_stage`, `qualification_score`)
- `curated_deals` (with `sales_stage`, `time_to_close`)
- `curated_receipts` (with `cleared_milestone_link`, `reconciliation_status`)
- `curated_journals` (with `balance_validation`, `reconciliation_status`)
- `curated_listings` (with `demand_signals`, `visibility_score`)
- `curated_inventory_movements` (with `state_transitions`)
- `curated_marketing_performance` (with `attribution_model`)
- `curated_external_data` (normalized external sources)

**Schema Example:**
```sql
CREATE TABLE curated_leads (
  lead_id UUID PRIMARY KEY,
  customer_id UUID,
  listing_id UUID,
  campaign_id UUID,
  funnel_stage VARCHAR(50),  -- New/Qualified/Converted/Lost
  qualification_score DECIMAL(5,2),
  source VARCHAR(100),
  channel VARCHAR(50),
  created_at TIMESTAMP,
  converted_at TIMESTAMP,
  deal_id UUID,  -- If converted
  quality_check_passed BOOLEAN DEFAULT TRUE,
  curated_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE
);

CREATE INDEX idx_curated_leads_date ON curated_leads(partition_date);
CREATE INDEX idx_curated_leads_customer ON curated_leads(customer_id);
CREATE INDEX idx_curated_leads_listing ON curated_leads(listing_id);
```

---

### Feature Zone (ML-Ready)

**Purpose:** Pre-computed features for machine learning models

**Characteristics:**
- **ML-Ready**: Features engineered and aggregated
- **Time-Series**: Historical features for trend analysis
- **Location-Aware**: Features by county and locality
- **Partitioned**: By `date`, `location_key`, `entity_type`

**Feature Tables:**
- `features_demand_signals` (listing demand by location, time)
- `features_price_elasticity` (price sensitivity by listing, project)
- `features_lead_quality_scores` (lead scoring by source, channel)
- `features_arrears_risk_signals` (payment risk by deal, customer)
- `features_location_heat_metrics` (demand heat by county, locality)
- `features_inventory_sell_through` (sell-through rate by plot, project)
- `features_cash_collection_risk` (collection risk by deal, customer)
- `features_optimal_follow_up_timing` (best contact time by lead, deal)

**Schema Example:**
```sql
CREATE TABLE features_demand_signals (
  feature_id UUID PRIMARY KEY,
  listing_id UUID,
  location_key UUID,
  date_key INTEGER,
  demand_score DECIMAL(10,4),
  view_count_7d INTEGER,
  inquiry_count_7d INTEGER,
  reservation_count_7d INTEGER,
  conversion_rate_7d DECIMAL(5,2),
  avg_time_to_reserve_days DECIMAL(5,2),
  trend_direction VARCHAR(20),  -- Increasing/Decreasing/Stable
  computed_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE
);

CREATE INDEX idx_features_demand_listing ON features_demand_signals(listing_id);
CREATE INDEX idx_features_demand_location ON features_demand_signals(location_key);
CREATE INDEX idx_features_demand_date ON features_demand_signals(partition_date);
```

---

## 4. Local and Offline Capture

### REMS Event Outbox

**Pattern:** Transactional Outbox Pattern

**Implementation:**
```python
# REMS: Event Outbox
class EventOutbox(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    event_type = models.CharField(max_length=100)
    aggregate_id = models.UUIDField()
    payload = models.JSONField()
    idempotency_key = models.UUIDField(unique=True)
    correlation_id = models.UUIDField()
    status = models.CharField(max_length=50)  # pending/published/failed
    retry_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    published_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'event_outbox'
        indexes = [
            models.Index(fields=['status', 'created_at']),
        ]
```

**Sync Process:**
1. REMS writes event to outbox (within transaction)
2. Background worker reads pending events
3. Publishes to Integration Layer Event Bus
4. Marks as published on success
5. Retries on failure (exponential backoff)

---

### AFMS Append-Only Journal

**Pattern:** Event Sourcing with Append-Only Journal

**Implementation:**
```python
# AFMS: Append-Only Journal
class FinanceJournal(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    journal_id = models.UUIDField()  # Canonical journal ID
    event_type = models.CharField(max_length=100)  # JournalPosted, ReceiptGenerated, etc.
    payload = models.JSONField()
    idempotency_key = models.UUIDField(unique=True)
    correlation_id = models.UUIDField()
    hash = models.CharField(max_length=64)  # SHA-256 of payload
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'finance_journal'
        indexes = [
            models.Index(fields=['journal_id']),
            models.Index(fields=['idempotency_key']),
        ]
```

**Sync Process:**
1. AFMS appends to journal (immutable)
2. Background worker reads new entries
3. Publishes to Integration Layer Event Bus
4. Idempotency enforced at Integration Layer

---

## 5. External Data Connectors

### Connector Architecture

**Supported Sources:**
1. **Property Market Indicators**: Kenya property price indices, market reports
2. **Macroeconomic Series**: GDP, inflation, interest rates (Central Bank of Kenya)
3. **Competitor Pricing**: Public listing prices (where legally allowed)
4. **Ad Platform Insights**: Meta Business API, Google Ads API
5. **Search Trends**: Google Trends API
6. **Google Maps Metadata**: Place API, geocoding, location metadata

**Connector Pattern:**
```python
# Integration Layer: External Data Connector
class ExternalDataConnector:
    def __init__(self, source_name, api_config):
        self.source_name = source_name
        self.api_config = api_config
    
    def fetch_data(self, date_range, location_filters):
        """Fetch external data and normalize to canonical schema"""
        raw_data = self._call_api(date_range, location_filters)
        normalized = self._normalize(raw_data)
        return normalized
    
    def _normalize(self, raw_data):
        """Normalize to canonical location hierarchy"""
        # Map to county_code, sub_county_code, ward_code
        # Map to canonical date format
        # Map to canonical schema
        return normalized_data
```

**Normalization:**
- Map to canonical location hierarchy (47 counties)
- Map to canonical date format
- Map to canonical schema with shared IDs
- Store in `raw_external_*` tables

---

## 6. Governance and Data Catalog

### Data Catalog

**Components:**
- **Dataset Owners**: Each dataset has assigned owner (department)
- **Retention Rules**: Automatic deletion after retention period
- **Consent Rules**: GDPR/Kenya DPA compliance
- **Quality Checks**: Automated validation rules
- **Lineage Tracking**: Data flow from source to consumption

**Implementation:**
```sql
CREATE TABLE data_catalog (
  dataset_id UUID PRIMARY KEY,
  dataset_name VARCHAR(200),
  dataset_type VARCHAR(50),  -- raw/curated/feature
  owner_department VARCHAR(50),
  retention_days INTEGER,
  consent_required BOOLEAN,
  quality_checks JSONB,  -- List of quality check rules
  lineage JSONB,  -- Source → transformations → consumers
  created_at TIMESTAMP,
  updated_at TIMESTAMP
);
```

### Quality Gates

**Quality Checks:**
1. **Double-Entry Balance**: Journals must balance
2. **Subledger to GL Reconciliation**: Receivables must match GL
3. **Milestone Integrity**: Cleared milestones must have receipts
4. **Data Completeness**: Critical fields must not be NULL
5. **Anomaly Detection**: Suspicious spikes in refunds, reversals

**Blocking Rules:**
- If quality check fails → Block downstream use
- Alert dataset owner and Admin 1/2
- Log to `data_quality_log`

---

## 7. ML Workspace and MLOps

### ML Workspace Isolation

**Characteristics:**
- **Isolated**: Separate from production systems
- **Read-Only**: Pulls only from Curated and Feature zones
- **Versioned**: All datasets and features versioned
- **Reproducible**: Training runs are reproducible

**Components:**
- **Feature Store**: Versioned feature storage
- **Model Registry**: Versioned model storage
- **Experiment Tracking**: MLflow or similar
- **Model Cards**: Documentation for each model

### MLOps Pipeline

**Stages:**
1. **Data Versioning**: Snapshot datasets for training
2. **Feature Engineering**: Compute features from Curated zone
3. **Training**: Reproducible training runs
4. **Validation**: Bias checks, drift detection
5. **Model Card Generation**: Document model inputs, outputs, limits
6. **Approval**: Admin 1 + Admin 2 dual control
7. **Deployment**: Deploy to Model Gateway

**Model Card Template:**
```json
{
  "model_id": "uuid",
  "model_name": "lead_conversion_probability",
  "version": "1.0.0",
  "inputs": {
    "features": ["lead_quality_score", "source", "channel", "location_heat"],
    "data_sources": ["curated_leads", "features_lead_quality_scores"]
  },
  "outputs": {
    "prediction": "conversion_probability (0-1)",
    "confidence": "confidence_interval"
  },
  "intended_use": "Predict lead conversion probability for sales prioritization",
  "limits": {
    "data_scope": "Kenya land sales only",
    "time_horizon": "30 days",
    "accuracy": "85% (validated on test set)"
  },
  "required_controls": [
    "User confirmation required",
    "Admin approval for high-value leads"
  ],
  "bias_checks": {
    "gender": "No significant bias detected",
    "location": "No significant bias detected"
  },
  "drift_monitoring": {
    "feature_drift_threshold": "0.1",
    "prediction_drift_threshold": "0.15"
  }
}
```

---

## 8. Model Gateway and Controlled Actions

### Model Gateway

**Characteristics:**
- **Read-Only**: Returns recommendations and risk scores only
- **Never Writes**: Never performs direct writes to REMS/AFMS
- **Shadow Mode**: Supports shadow mode for validation
- **Rate Limited**: Prevents abuse

**API:**
```python
# Model Gateway API
class ModelGateway:
    def predict_lead_conversion(self, lead_id, features):
        """Returns conversion probability (0-1)"""
        return {
            "prediction": 0.75,
            "confidence": 0.85,
            "model_version": "1.0.0",
            "shadow_mode": True  # If in shadow mode
        }
    
    def predict_demand(self, listing_id, location_id):
        """Returns demand forecast"""
        return {
            "demand_score": 8.5,
            "forecast_days": 30,
            "confidence": 0.80
        }
    
    def predict_arrears_risk(self, deal_id, customer_id):
        """Returns arrears risk score (0-1)"""
        return {
            "risk_score": 0.25,
            "risk_level": "low",
            "confidence": 0.90
        }
```

### Controlled Action Workflow

**Process:**
1. **Model Produces Action**: Model Gateway returns recommendation
2. **User Confirms**: User reviews and confirms action
3. **Approval Required**: High-impact actions require Admin 1 or Admin 2 approval
4. **Execution**: Action executed in REMS/AFMS via Integration Layer
5. **Audit**: Immutable audit log created

**High-Impact Actions (Require Approval):**
- Price changes (>10% variance)
- Budget reallocations (>KES 100K)
- Audience changes (major targeting changes)
- Refunds (>KES 500K)
- Write-offs (any amount)
- Transfer gate updates (legal/finance gates)

**Workflow Implementation:**
```python
# Controlled Action Workflow
class ControlledActionWorkflow:
    def propose_action(self, action_type, action_params, model_recommendation):
        """Create proposed action"""
        action = ProposedAction.objects.create(
            action_type=action_type,
            action_params=action_params,
            model_recommendation=model_recommendation,
            proposed_by=current_user,
            status="pending_confirmation"
        )
        return action
    
    def confirm_action(self, action_id, user):
        """User confirms action"""
        action = ProposedAction.objects.get(id=action_id)
        
        if self._requires_approval(action):
            action.status = "pending_approval"
            action.confirmed_by = user
            action.save()
            self._notify_admins(action)
        else:
            self._execute_action(action)
    
    def approve_action(self, action_id, admin_user):
        """Admin approves action"""
        action = ProposedAction.objects.get(id=action_id)
        action.approved_by = admin_user
        action.status = "approved"
        action.save()
        self._execute_action(action)
    
    def _execute_action(self, action):
        """Execute action in REMS/AFMS"""
        # Send command to Integration Layer
        # Integration Layer routes to REMS or AFMS
        # Audit log created
        pass
```

---

## 9. Initial Use Cases (Shadow Mode)

### Use Case 1: Listing Demand Forecasting

**Model:** Time-series forecasting model

**Inputs:**
- Historical view counts
- Inquiry counts
- Reservation counts
- Location heat metrics
- External property indicators

**Outputs:**
- Demand forecast (next 30 days)
- Confidence interval

**Shadow Mode:**
- Model predictions logged
- Compared to actual outcomes
- Accuracy measured
- No actions taken automatically

**Graduation Criteria:**
- Accuracy > 85% on test set
- Stable drift monitoring (< 0.1 drift)
- Clear rollback plan

---

### Use Case 2: Lead Conversion Probability

**Model:** Classification model (binary)

**Inputs:**
- Lead quality score
- Source and channel
- Location heat
- Historical conversion rates

**Outputs:**
- Conversion probability (0-1)
- Confidence interval

**Shadow Mode:**
- Predictions logged
- Compared to actual conversions
- Precision/recall measured

**Graduation Criteria:**
- Precision > 80%, Recall > 75%
- Stable drift monitoring
- Clear rollback plan

---

### Use Case 3: Optimal Follow-Up Timing

**Model:** Regression model

**Inputs:**
- Lead characteristics
- Historical follow-up patterns
- Response rates by time of day

**Outputs:**
- Optimal follow-up time (hours from lead creation)
- Expected response probability

**Shadow Mode:**
- Recommendations logged
- Actual follow-up times compared
- Response rates measured

**Graduation Criteria:**
- Response rate improvement > 10%
- Stable drift monitoring
- Clear rollback plan

---

### Use Case 4: Inventory Sell-Through Forecasting

**Model:** Time-series forecasting model

**Inputs:**
- Historical sell-through rates
- Project characteristics
- Location heat
- Price trends

**Outputs:**
- Sell-through forecast (days to sell)
- Confidence interval

**Shadow Mode:**
- Predictions logged
- Compared to actual sell-through
- Accuracy measured

**Graduation Criteria:**
- Accuracy > 80%
- Stable drift monitoring
- Clear rollback plan

---

### Use Case 5: Cash Collection Risk

**Model:** Classification model (risk levels)

**Inputs:**
- Deal characteristics
- Customer payment history
- Arrears patterns
- Economic indicators

**Outputs:**
- Risk score (0-1)
- Risk level (low/medium/high)

**Shadow Mode:**
- Risk scores logged
- Compared to actual arrears
- Precision/recall measured

**Graduation Criteria:**
- Precision > 75%, Recall > 70%
- Stable drift monitoring
- Clear rollback plan

---

## 10. Implementation Phases

### Phase 1: Foundation (Weeks 1-4)
- Set up Raw Zone (event ingestion)
- Set up Curated Zone (validation pipeline)
- Implement event outbox in REMS
- Implement append-only journal in AFMS
- Set up Integration Layer event streaming

### Phase 2: External Data (Weeks 5-6)
- Implement external data connectors
- Normalize to canonical location hierarchy
- Store in Raw Zone

### Phase 3: Feature Engineering (Weeks 7-8)
- Set up Feature Zone
- Implement feature computation pipelines
- Create initial feature tables

### Phase 4: Governance (Weeks 9-10)
- Implement data catalog
- Set up quality gates
- Implement RBAC and purpose-based access

### Phase 5: ML Workspace (Weeks 11-14)
- Set up isolated ML workspace
- Implement MLOps pipeline
- Set up model registry

### Phase 6: Model Gateway (Weeks 15-16)
- Implement Model Gateway
- Implement controlled action workflow
- Set up shadow mode

### Phase 7: Initial Models (Weeks 17-20)
- Develop and train initial models
- Deploy in shadow mode
- Measure accuracy and drift

### Phase 8: Graduation (Weeks 21-24)
- Graduate models to assisted automation
- Implement approval workflows
- Monitor and iterate

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: Data Platform Team  
**Approvers**: Admin 1, Admin 2







