# Data Platform Database Schemas
## Three-Tier Data Lake Schema Definitions

---

## Overview

This document defines the complete database schemas for the three-tier data platform: Raw Zone (immutable), Curated Zone (validated), and Feature Zone (ML-ready).

---

## 1. Raw Zone Schemas

### raw_rems_events

```sql
CREATE TABLE raw_rems_events (
  event_id UUID PRIMARY KEY,
  event_type VARCHAR(100) NOT NULL,
  source_system VARCHAR(50) DEFAULT 'REMS',
  occurred_at TIMESTAMP NOT NULL,
  correlation_id UUID,
  idempotency_key UUID UNIQUE NOT NULL,
  payload JSONB NOT NULL,
  hash VARCHAR(64) NOT NULL,  -- SHA-256
  schema_version VARCHAR(20) DEFAULT '1.0.0',
  ingested_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE NOT NULL
);

CREATE INDEX idx_raw_rems_events_date ON raw_rems_events(partition_date);
CREATE INDEX idx_raw_rems_events_idempotency ON raw_rems_events(idempotency_key);
CREATE INDEX idx_raw_rems_events_correlation ON raw_rems_events(correlation_id);
CREATE INDEX idx_raw_rems_events_type ON raw_rems_events(event_type, partition_date);
```

### raw_afms_events

```sql
CREATE TABLE raw_afms_events (
  event_id UUID PRIMARY KEY,
  event_type VARCHAR(100) NOT NULL,
  source_system VARCHAR(50) DEFAULT 'AFMS',
  occurred_at TIMESTAMP NOT NULL,
  correlation_id UUID,
  idempotency_key UUID UNIQUE NOT NULL,
  payload JSONB NOT NULL,
  hash VARCHAR(64) NOT NULL,  -- SHA-256
  schema_version VARCHAR(20) DEFAULT '1.0.0',
  ingested_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE NOT NULL
);

CREATE INDEX idx_raw_afms_events_date ON raw_afms_events(partition_date);
CREATE INDEX idx_raw_afms_events_idempotency ON raw_afms_events(idempotency_key);
CREATE INDEX idx_raw_afms_events_correlation ON raw_afms_events(correlation_id);
```

### raw_bank_statements

```sql
CREATE TABLE raw_bank_statements (
  statement_line_id UUID PRIMARY KEY,
  bank_name VARCHAR(100),
  account_number VARCHAR(50),
  transaction_date DATE NOT NULL,
  transaction_reference VARCHAR(100),
  description TEXT,
  debit_amount_kes DECIMAL(15,2),
  credit_amount_kes DECIMAL(15,2),
  balance_kes DECIMAL(15,2),
  raw_line_text TEXT,
  hash VARCHAR(64) NOT NULL,  -- SHA-256 of raw line
  ingested_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE NOT NULL
);

CREATE INDEX idx_raw_bank_statements_date ON raw_bank_statements(partition_date);
CREATE INDEX idx_raw_bank_statements_reference ON raw_bank_statements(transaction_reference);
```

### raw_external_data

```sql
CREATE TABLE raw_external_data (
  data_id UUID PRIMARY KEY,
  source_name VARCHAR(100) NOT NULL,  -- property_indicators, macro_series, etc.
  data_type VARCHAR(100) NOT NULL,
  date_key INTEGER,
  location_key UUID,
  payload JSONB NOT NULL,
  hash VARCHAR(64) NOT NULL,  -- SHA-256
  ingested_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE NOT NULL
);

CREATE INDEX idx_raw_external_data_source ON raw_external_data(source_name, partition_date);
CREATE INDEX idx_raw_external_data_location ON raw_external_data(location_key);
CREATE INDEX idx_raw_external_data_date ON raw_external_data(partition_date);
```

---

## 2. Curated Zone Schemas

### curated_leads

```sql
CREATE TABLE curated_leads (
  lead_id UUID PRIMARY KEY,
  customer_id UUID NOT NULL,
  listing_id UUID,
  campaign_id UUID,
  channel_key UUID,
  date_key INTEGER NOT NULL,
  source VARCHAR(100),
  funnel_stage VARCHAR(50),  -- New/Qualified/Converted/Lost
  qualification_score DECIMAL(5,2),
  converted_to_deal BOOLEAN DEFAULT FALSE,
  deal_id UUID,
  created_at TIMESTAMP,
  converted_at TIMESTAMP,
  quality_check_passed BOOLEAN DEFAULT TRUE,
  curated_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE NOT NULL
);

CREATE INDEX idx_curated_leads_date ON curated_leads(partition_date);
CREATE INDEX idx_curated_leads_customer ON curated_leads(customer_id);
CREATE INDEX idx_curated_leads_listing ON curated_leads(listing_id);
CREATE INDEX idx_curated_leads_funnel_stage ON curated_leads(funnel_stage);
```

### curated_journals

```sql
CREATE TABLE curated_journals (
  journal_id UUID PRIMARY KEY,
  posting_date DATE NOT NULL,
  date_key INTEGER NOT NULL,
  project_key UUID,
  department_key UUID,
  journal_type VARCHAR(50),
  account_from_code VARCHAR(50),
  account_to_code VARCHAR(50),
  debit_amount_kes DECIMAL(15,2) NOT NULL,
  credit_amount_kes DECIMAL(15,2) NOT NULL,
  description TEXT,
  source_document_id UUID,
  source_document_type VARCHAR(50),
  status VARCHAR(50),  -- draft/posted/reversed
  balance_validation_passed BOOLEAN DEFAULT FALSE,
  reconciliation_status VARCHAR(50),
  approved_by UUID,
  curated_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE NOT NULL
);

CREATE INDEX idx_curated_journals_date ON curated_journals(partition_date);
CREATE INDEX idx_curated_journals_posting_date ON curated_journals(posting_date);
CREATE INDEX idx_curated_journals_project ON curated_journals(project_key);
CREATE INDEX idx_curated_journals_status ON curated_journals(status);
```

### curated_receivables

```sql
CREATE TABLE curated_receivables (
  receivable_id UUID PRIMARY KEY,
  deal_id UUID NOT NULL,
  customer_id UUID NOT NULL,
  project_id UUID,
  invoice_id UUID,
  schedule_id UUID,
  date_key INTEGER NOT NULL,
  receivable_amount_kes DECIMAL(15,2) NOT NULL,
  paid_amount_kes DECIMAL(15,2) DEFAULT 0,
  outstanding_amount_kes DECIMAL(15,2) NOT NULL,
  due_date DATE,
  days_overdue INTEGER DEFAULT 0,
  aging_bucket VARCHAR(50),  -- Current/1-30/31-60/61-90/90+
  status VARCHAR(50),  -- outstanding/paid/overdue/written_off
  curated_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE NOT NULL
);

CREATE INDEX idx_curated_receivables_date ON curated_receivables(partition_date);
CREATE INDEX idx_curated_receivables_deal ON curated_receivables(deal_id);
CREATE INDEX idx_curated_receivables_customer ON curated_receivables(customer_id);
CREATE INDEX idx_curated_receivables_status ON curated_receivables(status);
CREATE INDEX idx_curated_receivables_aging ON curated_receivables(aging_bucket);
```

---

## 3. Feature Zone Schemas

### features_demand_signals

```sql
CREATE TABLE features_demand_signals (
  feature_id UUID PRIMARY KEY,
  listing_id UUID NOT NULL,
  location_key UUID NOT NULL,
  date_key INTEGER NOT NULL,
  demand_score DECIMAL(10,4),
  view_count_7d INTEGER DEFAULT 0,
  inquiry_count_7d INTEGER DEFAULT 0,
  reservation_count_7d INTEGER DEFAULT 0,
  conversion_rate_7d DECIMAL(5,2),
  avg_time_to_reserve_days DECIMAL(5,2),
  trend_direction VARCHAR(20),  -- Increasing/Decreasing/Stable
  computed_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE NOT NULL
);

CREATE INDEX idx_features_demand_listing ON features_demand_signals(listing_id);
CREATE INDEX idx_features_demand_location ON features_demand_signals(location_key);
CREATE INDEX idx_features_demand_date ON features_demand_signals(partition_date);
```

### features_lead_quality_scores

```sql
CREATE TABLE features_lead_quality_scores (
  feature_id UUID PRIMARY KEY,
  lead_id UUID NOT NULL,
  customer_id UUID NOT NULL,
  date_key INTEGER NOT NULL,
  quality_score DECIMAL(5,2),
  source_score DECIMAL(5,2),
  engagement_score DECIMAL(5,2),
  location_heat_score DECIMAL(5,2),
  historical_conversion_rate DECIMAL(5,2),
  overall_score DECIMAL(5,2),
  computed_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE NOT NULL
);

CREATE INDEX idx_features_lead_quality_lead ON features_lead_quality_scores(lead_id);
CREATE INDEX idx_features_lead_quality_customer ON features_lead_quality_scores(customer_id);
CREATE INDEX idx_features_lead_quality_date ON features_lead_quality_scores(partition_date);
```

### features_arrears_risk_signals

```sql
CREATE TABLE features_arrears_risk_signals (
  feature_id UUID PRIMARY KEY,
  deal_id UUID NOT NULL,
  customer_id UUID NOT NULL,
  date_key INTEGER NOT NULL,
  risk_score DECIMAL(5,2),  -- 0-1
  risk_level VARCHAR(20),  -- low/medium/high
  payment_history_score DECIMAL(5,2),
  current_arrears_days INTEGER,
  economic_indicator_score DECIMAL(5,2),
  confidence DECIMAL(5,2),
  computed_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE NOT NULL
);

CREATE INDEX idx_features_arrears_risk_deal ON features_arrears_risk_signals(deal_id);
CREATE INDEX idx_features_arrears_risk_customer ON features_arrears_risk_signals(customer_id);
CREATE INDEX idx_features_arrears_risk_date ON features_arrears_risk_signals(partition_date);
```

### features_location_heat_metrics

```sql
CREATE TABLE features_location_heat_metrics (
  feature_id UUID PRIMARY KEY,
  location_key UUID NOT NULL,
  date_key INTEGER NOT NULL,
  heat_score DECIMAL(10,4),
  demand_index DECIMAL(10,4),
  supply_index DECIMAL(10,4),
  price_trend DECIMAL(5,2),
  search_volume_index DECIMAL(10,4),
  competitor_count INTEGER,
  avg_days_on_market DECIMAL(5,2),
  computed_at TIMESTAMP DEFAULT NOW(),
  partition_date DATE NOT NULL
);

CREATE INDEX idx_features_location_heat_location ON features_location_heat_metrics(location_key);
CREATE INDEX idx_features_location_heat_date ON features_location_heat_metrics(partition_date);
```

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: Data Platform Team







