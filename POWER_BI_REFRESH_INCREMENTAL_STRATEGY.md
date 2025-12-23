# Power BI Refresh and Incremental Strategy
## Optimized Refresh Schedules and Incremental Load Configuration

---

## Refresh Modes

### Import Mode (Default)

**Use Cases:**
- Historical data analysis
- Large fact tables
- Complex calculations
- Better query performance

**Configuration:**
- Full table import
- Incremental refresh for large tables
- Scheduled refresh windows

---

### DirectQuery Mode (Selective)

**Use Cases:**
- Near real-time data (< 5 minutes latency)
- Small aggregate tables
- Last 7 days of cleared milestones

**Configuration:**
- Only for `fact_cleared_milestones` (last 7 days)
- Connection to Analytics Store
- Real-time query execution

**Limitations:**
- Slower query performance
- Limited to simple calculations
- Higher database load

---

## Incremental Refresh Strategy

### Partition Strategy

**Large Tables (Partitioned by Date):**

1. **fact_journals**
   - Partition by: `posting_date`
   - Incremental window: Last 30 days + current month
   - Full refresh: First Sunday of each month

2. **fact_receipts**
   - Partition by: `date_key`
   - Incremental window: Last 30 days + current month
   - Full refresh: First Sunday of each month

3. **fact_receivables**
   - Partition by: `date_key`
   - Incremental window: Last 30 days + current month
   - Full refresh: First Sunday of each month

4. **fact_cleared_milestones**
   - Partition by: `date_key`
   - Incremental window: Last 7 days (DirectQuery)
   - Full refresh: Daily at 02:00 EAT

5. **fact_marketing_performance**
   - Partition by: `date_key`
   - Incremental window: Last 7 days
   - Full refresh: Daily at 02:00 EAT

---

### Incremental Refresh Configuration

**Power BI Desktop Settings:**

```dax
// Incremental refresh parameters
IncrementalRefreshStartDate = DATE(2024, 1, 1)
IncrementalRefreshEndDate = TODAY()
RefreshWindowDays = 30
FullRefreshWindowDays = 365  // For full refresh on first Sunday
```

**Table Settings:**
- Enable incremental refresh
- Set range start: `IncrementalRefreshStartDate`
- Set range end: `IncrementalRefreshEndDate`
- Set incremental window: `RefreshWindowDays`
- Set full refresh window: `FullRefreshWindowDays`

---

## Refresh Schedules

### Standard Schedule

| Dataset | Frequency | Time (EAT) | Mode | Duration (Est.) |
|---------|-----------|------------|------|-----------------|
| Executive | Daily | 02:00 | Import | 15 min |
| Operations | Daily | 02:00 | Import | 20 min |
| Sales | Daily | 02:00 | Import | 25 min |
| Marketing | Hourly | :00 | Import (Incremental) | 5 min |
| Finance (Journals) | Daily | 02:00 | Import | 30 min |
| Finance (Receivables) | Hourly | :00 | Import (Incremental) | 5 min |
| Risk | Daily | 02:00 | Import | 15 min |

---

### Event-Triggered Refresh

**Micro-Batch Updates:**

Triggered by critical events:
- `ClearedDepositConfirmed`
- `ClearedFinalPaymentConfirmed`
- `PaymentCleared`

**Process:**
1. Event received by Integration Layer
2. Analytics Pipeline materializes data
3. Quality checks pass
4. Power BI REST API call to refresh dataset
5. Refresh specific partition (last 7 days)

**Implementation:**
```python
# Integration Layer: Event-triggered refresh
import requests

def trigger_powerbi_refresh(dataset_id, refresh_type="incremental"):
    """
    Trigger Power BI dataset refresh via REST API
    """
    access_token = get_service_principal_token()
    
    url = f"https://api.powerbi.com/v1.0/myorg/groups/{workspace_id}/datasets/{dataset_id}/refreshes"
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "notifyOption": "MailOnFailure",
        "type": refresh_type  # "Full" or "Incremental"
    }
    
    response = requests.post(url, headers=headers, json=payload)
    return response.json()
```

**Refresh Window:**
- Within 5 minutes of event
- Only affected partitions
- Idempotent (ignore duplicate refresh requests)

---

## Refresh Idempotency

### Idempotency Key

**Implementation:**
- Refresh request includes `refresh_id` (UUID)
- Stored in `analytics_refresh_log` table
- Duplicate refresh requests ignored

**Schema:**
```sql
CREATE TABLE analytics_refresh_log (
  id UUID PRIMARY KEY,
  refresh_id UUID UNIQUE,
  dataset_name VARCHAR(100),
  refresh_type VARCHAR(50),
  status VARCHAR(50),
  started_at TIMESTAMP,
  completed_at TIMESTAMP,
  duration_seconds INTEGER,
  rows_processed INTEGER,
  error_message TEXT,
  quality_checks_passed BOOLEAN,
  created_at TIMESTAMP
);
```

**Check Logic:**
```python
def is_refresh_duplicate(refresh_id):
    """
    Check if refresh_id already exists
    """
    return analytics_refresh_log.objects.filter(
        refresh_id=refresh_id
    ).exists()
```

---

## Data Quality Gates

### Pre-Refresh Validation

**Checks:**
1. Double-entry balance (journals)
2. Subledger to GL reconciliation
3. Milestone integrity
4. Data completeness

**Implementation:**
```python
def run_quality_checks():
    """
    Run all data quality checks before refresh
    """
    checks = [
        check_double_entry_balance(),
        check_subledger_gl_reconciliation(),
        check_milestone_integrity(),
        check_data_completeness()
    ]
    
    all_passed = all(check["status"] == "passed" for check in checks)
    
    if not all_passed:
        log_quality_failures(checks)
        alert_admin1_admin2(checks)
        return False
    
    return True
```

**Block Refresh if:**
- Any critical check fails
- Data quality score < 95%
- Reconciliation breaks detected

---

## Refresh Monitoring

### Refresh Status Tracking

**Metrics:**
- Refresh duration
- Rows processed
- Success/failure rate
- Quality check results

**Alerts:**
- Refresh failure → Admin 1, Admin 2
- Quality check failure → Admin 1, Admin 2
- Long duration (> 1 hour) → IT Team

---

## Performance Optimization

### Aggregation Tables

**Pre-aggregated Tables:**
- `agg_deals_daily` (daily totals by project)
- `agg_receivables_daily` (daily totals by project)
- `agg_marketing_daily` (daily totals by campaign)

**Benefits:**
- Faster query performance
- Reduced dataset size
- Lower refresh time

**Refresh:**
- Daily at 02:00 EAT
- Full refresh (small tables)

---

### Column Reduction

**Exclude Unused Columns:**
- Remove verbose descriptions
- Remove internal IDs not used in reports
- Keep only essential foreign keys

**Impact:**
- Reduced dataset size
- Faster refresh
- Lower storage costs

---

## Refresh Failure Handling

### Retry Logic

**Exponential Backoff:**
- Attempt 1: Immediate
- Attempt 2: 5 minutes
- Attempt 3: 15 minutes
- Attempt 4: 30 minutes
- Max attempts: 4

**Failure Actions:**
1. Log to `analytics_refresh_log`
2. Alert Admin 1 and Admin 2
3. Notify dataset owner
4. Retry with backoff

---

### Manual Refresh

**Trigger:**
- Power BI Service UI
- Power BI REST API
- Admin 1 or Admin 2 approval required

**Process:**
1. Admin initiates refresh
2. Quality checks run
3. Refresh executes
4. Results logged

---

## Refresh Logging

### Audit Trail

**Logged Events:**
- Refresh start
- Refresh completion
- Refresh failure
- Quality check results
- Rows processed
- Duration

**Storage:**
- `analytics_refresh_log` table
- Immutable audit trail
- 7-year retention

---

## Refresh Best Practices

### Do's

- ✅ Use incremental refresh for large tables
- ✅ Schedule refreshes during off-peak hours
- ✅ Run quality checks before refresh
- ✅ Monitor refresh duration
- ✅ Log all refresh events

### Don'ts

- ❌ Don't refresh during business hours (unless event-triggered)
- ❌ Don't skip quality checks
- ❌ Don't refresh without idempotency keys
- ❌ Don't refresh all datasets simultaneously
- ❌ Don't ignore refresh failures

---

## Refresh Runbook

See `POWER_BI_OPERATIONAL_RUNBOOK.md` for detailed refresh troubleshooting procedures.

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: Power BI Admin Team







