# Power BI Integration Quick Reference
## Quick Access Guide for Common Tasks

---

## Document Quick Links

| Task | Document | Section |
|------|----------|---------|
| Understand architecture | `POWER_BI_INTEGRATION_ARCHITECTURE.md` | All |
| Map events to tables | `POWER_BI_EVENT_TABLE_MAPPINGS.md` | Event Processing |
| Set up workspaces | `POWER_BI_WORKSPACE_DATASET_PLAN.md` | Workspace Organization |
| Configure RLS/OLS | `POWER_BI_RLS_OLS_DESIGN.md` | RLS Rules, OLS Rules |
| Create measures | `POWER_BI_SEMANTIC_MODEL_MEASURES.md` | All Measures |
| Schedule refreshes | `POWER_BI_REFRESH_INCREMENTAL_STRATEGY.md` | Refresh Schedules |
| Embed dashboards | `POWER_BI_EMBEDDING_APPROACH.md` | Implementation |
| Troubleshoot issues | `POWER_BI_OPERATIONAL_RUNBOOK.md` | All Sections |
| Security hardening | `POWER_BI_SECURITY_HARDENING_PLAN.md` | All Sections |

---

## Common SQL Queries

### Check Data Quality

```sql
-- Double-entry balance check
SELECT journal_id, 
       SUM(debit_amount_kes) as debits,
       SUM(credit_amount_kes) as credits,
       ABS(SUM(debit_amount_kes) - SUM(credit_amount_kes)) as variance
FROM fact_journals
WHERE status = 'posted'
GROUP BY journal_id
HAVING ABS(SUM(debit_amount_kes) - SUM(credit_amount_kes)) > 0.01;

-- Subledger to GL reconciliation
SELECT 
  (SELECT SUM(receivable_amount_kes) FROM fact_receivables WHERE status = 'outstanding') as subledger,
  (SELECT SUM(debit_amount_kes) - SUM(credit_amount_kes) 
   FROM fact_journals 
   WHERE account_to_code = '1200' AND status = 'posted') as gl_total;
```

### Check User Scopes

```sql
-- User's RBAC scopes
SELECT * 
FROM bridge_security 
WHERE user_email = 'user@urbanhive.com' 
AND is_active = TRUE;
```

### Check Refresh Status

```sql
-- Recent refresh history
SELECT * 
FROM analytics_refresh_log 
ORDER BY started_at DESC 
LIMIT 10;

-- Failed refreshes
SELECT * 
FROM analytics_refresh_log 
WHERE status = 'failed' 
ORDER BY started_at DESC;
```

### Check Quality Logs

```sql
-- Recent quality checks
SELECT * 
FROM analytics_quality_log 
ORDER BY checked_at DESC 
LIMIT 10;

-- Failed quality checks
SELECT * 
FROM analytics_quality_log 
WHERE status = 'failed' 
ORDER BY checked_at DESC;
```

---

## Common DAX Measures

### Revenue Metrics

```dax
Total Revenue = SUM(fact_deals[total_price_kes])
Pipeline Value = CALCULATE(SUM(fact_deals[total_price_kes]), fact_deals[status] IN {"pending", "active"})
```

### Conversion Metrics

```dax
Lead Conversion Rate = DIVIDE(COUNTROWS(FILTER(fact_leads, fact_leads[converted_to_deal] = TRUE)), COUNTROWS(fact_leads), 0)
Time to Close (Days) = AVERAGE(fact_deals[time_to_close_days])
```

### Finance Metrics

```dax
Outstanding Receivables = SUM(fact_receivables[outstanding_amount_kes])
Cash Collection Efficiency = DIVIDE(SUM(fact_cleared_milestones[amount_kes]), SUM(fact_receivables[receivable_amount_kes]), 0)
```

---

## Common RLS Rules

### County Access

```dax
[County Access] = 
VAR UserCounties = CALCULATETABLE(VALUES(bridge_security[county_code]), 
    bridge_security[user_email] = USERPRINCIPALNAME(), 
    bridge_security[is_active] = TRUE)
VAR IsAdmin = CALCULATE(COUNTROWS(bridge_security), 
    bridge_security[user_email] = USERPRINCIPALNAME(), 
    bridge_security[is_admin] = TRUE) > 0
RETURN IF(IsAdmin, TRUE(), COUNTROWS(FILTER(VALUES(dim_location[county_code]), 
    dim_location[county_code] IN UserCounties)) > 0)
```

---

## Power BI REST API Endpoints

### Refresh Dataset

```bash
POST https://api.powerbi.com/v1.0/myorg/groups/{workspace_id}/datasets/{dataset_id}/refreshes
Authorization: Bearer {access_token}
Content-Type: application/json

{
  "notifyOption": "MailOnFailure",
  "type": "Full"
}
```

### Get Embed Token

```bash
POST https://api.powerbi.com/v1.0/myorg/groups/{workspace_id}/reports/{report_id}/GenerateToken
Authorization: Bearer {service_principal_token}
Content-Type: application/json

{
  "accessLevel": "View",
  "identities": [{
    "username": "user@urbanhive.com",
    "roles": ["sales_manager"],
    "datasets": ["dataset_id"]
  }]
}
```

---

## Emergency Contacts

| Role | Contact | Escalation |
|------|---------|------------|
| Admin 1 | admin1@urbanhive.com | Critical issues |
| Admin 2 | admin2@urbanhive.com | Critical issues |
| IT Security | it-security@urbanhive.com | Security incidents |
| Finance Team | finance@urbanhive.com | Data quality failures |
| Integration Layer | integration@urbanhive.com | Event processing issues |

---

## Quick Troubleshooting

| Issue | Quick Fix | Document |
|-------|-----------|----------|
| Refresh fails | Check quality logs, retry refresh | `POWER_BI_OPERATIONAL_RUNBOOK.md` |
| User cannot access | Check Security Bridge table, workspace permissions | `POWER_BI_OPERATIONAL_RUNBOOK.md` |
| Data quality failure | Review quality log, fix data issues | `POWER_BI_OPERATIONAL_RUNBOOK.md` |
| Dashboard won't load | Check embed token, RLS rules | `POWER_BI_OPERATIONAL_RUNBOOK.md` |
| Slow performance | Enable incremental refresh, optimize queries | `POWER_BI_REFRESH_INCREMENTAL_STRATEGY.md` |

---

**Last Updated**: 2024-01-15







