# Power BI Operational Runbook
## Troubleshooting and Incident Response Procedures

---

## Table of Contents

1. [Refresh Failures](#refresh-failures)
2. [Permission Issues](#permission-issues)
3. [Data Quality Failures](#data-quality-failures)
4. [Embedding Issues](#embedding-issues)
5. [Performance Issues](#performance-issues)
6. [Security Incidents](#security-incidents)
7. [Emergency Procedures](#emergency-procedures)

---

## Refresh Failures

### Symptom: Dataset Refresh Fails

**Symptoms:**
- Refresh status shows "Failed" in Power BI Service
- Error message in refresh history
- Quality checks fail

**Diagnosis:**

1. **Check Refresh Log:**
   ```sql
   SELECT * 
   FROM analytics_refresh_log 
   WHERE status = 'failed' 
   ORDER BY started_at DESC 
   LIMIT 10;
   ```

2. **Check Error Message:**
   - Review `error_message` field
   - Check Power BI Service refresh history

3. **Check Quality Checks:**
   ```sql
   SELECT * 
   FROM analytics_quality_log 
   WHERE status = 'failed' 
   ORDER BY checked_at DESC 
   LIMIT 10;
   ```

**Resolution:**

**Case 1: Quality Check Failure**
- Review quality check results
- Fix data issues in Analytics Store
- Re-run quality checks
- Retry refresh

**Case 2: Connection Failure**
- Verify Analytics Store is accessible
- Check service principal credentials
- Verify network connectivity
- Retry refresh

**Case 3: Timeout**
- Check dataset size
- Optimize queries
- Increase refresh timeout
- Retry refresh

**Case 4: Insufficient Permissions**
- Verify service principal permissions
- Check workspace permissions
- Grant required permissions
- Retry refresh

**Escalation:**
- If unresolved after 2 retries → Alert Admin 1 and Admin 2
- If data quality failure → Alert Finance team + Admin 1/2

---

## Permission Issues

### Symptom: User Cannot Access Dashboard

**Symptoms:**
- User sees "You don't have access" error
- Dashboard shows no data
- RLS filters not applied correctly

**Diagnosis:**

1. **Check User's RBAC Scopes:**
   ```sql
   SELECT * 
   FROM bridge_security 
   WHERE user_email = 'user@urbanhive.com' 
   AND is_active = TRUE;
   ```

2. **Check Workspace Permissions:**
   - Power BI Service → Workspace → Access
   - Verify user is member/viewer

3. **Check RLS Rules:**
   - Power BI Desktop → Model → Security
   - Verify RLS rules are active
   - Test with user's email

**Resolution:**

**Case 1: User Not in Security Bridge Table**
- Add user to `bridge_security` table
- Sync from RBAC Service
- User logs out and back in

**Case 2: User Not in Workspace**
- Add user to workspace (Member or Viewer)
- User logs out and back in

**Case 3: RLS Rules Not Applied**
- Verify RLS rules are active
- Test RLS rules with user's email
- Refresh dataset

**Case 4: User Scope Changed**
- Update `bridge_security` table
- Sync from RBAC Service
- User logs out and back in

**Escalation:**
- If user is Admin 1/2 and still cannot access → Alert IT Security
- If multiple users affected → Alert Admin 1 and Admin 2

---

## Data Quality Failures

### Symptom: Quality Checks Fail

**Symptoms:**
- Quality check status = "failed"
- Refresh blocked
- Alert sent to Admin 1/2

**Diagnosis:**

1. **Check Quality Log:**
   ```sql
   SELECT * 
   FROM analytics_quality_log 
   WHERE status = 'failed' 
   ORDER BY checked_at DESC;
   ```

2. **Identify Failed Check:**
   - Double-entry balance
   - Subledger to GL reconciliation
   - Milestone integrity
   - Data completeness

**Resolution:**

**Case 1: Double-Entry Balance Failure**
```sql
-- Find unbalanced journals
SELECT 
    journal_id,
    SUM(debit_amount_kes) as total_debits,
    SUM(credit_amount_kes) as total_credits,
    ABS(SUM(debit_amount_kes) - SUM(credit_amount_kes)) as variance
FROM fact_journals
WHERE status = 'posted'
GROUP BY journal_id
HAVING ABS(SUM(debit_amount_kes) - SUM(credit_amount_kes)) > 0.01;

-- Fix: Review source journal in AFMS
-- Contact Finance team to correct journal
```

**Case 2: Subledger to GL Reconciliation Failure**
```sql
-- Check variance
SELECT 
    (SELECT SUM(receivable_amount_kes) FROM fact_receivables WHERE status = 'outstanding') as subledger,
    (SELECT SUM(debit_amount_kes) - SUM(credit_amount_kes) 
     FROM fact_journals 
     WHERE account_to_code = '1200' AND status = 'posted') as gl_total;

-- Fix: Review receivables and journals in AFMS
-- Contact Finance team to reconcile
```

**Case 3: Milestone Integrity Failure**
```sql
-- Find orphaned milestones
SELECT milestone_id, receipt_id
FROM fact_cleared_milestones
WHERE receipt_id IS NOT NULL
  AND receipt_id NOT IN (SELECT receipt_id FROM fact_receipts);

-- Fix: Review source events in Integration Layer
-- Contact Integration Layer team to fix event processing
```

**Case 4: Data Completeness Failure**
```sql
-- Find incomplete rows
SELECT 'deals' as table_name, COUNT(*) as incomplete_count
FROM fact_deals
WHERE deal_id IS NULL OR customer_key IS NULL
UNION ALL
SELECT 'receivables', COUNT(*)
FROM fact_receivables
WHERE receivable_id IS NULL OR deal_key IS NULL;

-- Fix: Review event processing pipeline
-- Contact Integration Layer team
```

**Escalation:**
- All quality failures → Alert Finance team + Admin 1/2
- Critical failures (double-entry, reconciliation) → Immediate alert

---

## Embedding Issues

### Symptom: Dashboard Does Not Load

**Symptoms:**
- Dashboard shows "Loading..." indefinitely
- Error message: "Failed to load dashboard"
- Embed token request fails

**Diagnosis:**

1. **Check Embed Token Request:**
   - REMS logs: `/api/v1/powerbi/embed-token`
   - Verify user is authenticated
   - Check Power BI REST API response

2. **Check Token Expiry:**
   - Verify token is not expired
   - Check token refresh mechanism

3. **Check RLS Enforcement:**
   - Verify user's RBAC scopes
   - Check Security Bridge table

**Resolution:**

**Case 1: Token Request Fails**
- Verify service principal credentials
- Check Power BI REST API access
- Verify workspace permissions
- Retry embed token request

**Case 2: Token Expired**
- Implement token refresh
- User logs out and back in
- Clear browser cache

**Case 3: RLS Blocks Access**
- Verify user's RBAC scopes
- Update Security Bridge table
- User logs out and back in

**Case 4: Network Issues**
- Check network connectivity
- Verify firewall rules
- Check VPN connection (if required)

**Escalation:**
- If multiple users affected → Alert IT team
- If persistent → Alert Admin 1 and Admin 2

---

## Performance Issues

### Symptom: Slow Dashboard Load

**Symptoms:**
- Dashboard takes > 30 seconds to load
- Queries timeout
- High database CPU usage

**Diagnosis:**

1. **Check Dataset Size:**
   - Power BI Service → Dataset settings
   - Review dataset size
   - Check incremental refresh configuration

2. **Check Query Performance:**
   - Power BI Service → Dataset → Query insights
   - Review slow queries
   - Check query execution time

3. **Check Database Performance:**
   ```sql
   -- Check active connections
   SELECT COUNT(*) 
   FROM pg_stat_activity 
   WHERE state = 'active';
   
   -- Check slow queries
   SELECT * 
   FROM pg_stat_statements 
   ORDER BY mean_exec_time DESC 
   LIMIT 10;
   ```

**Resolution:**

**Case 1: Large Dataset**
- Enable incremental refresh
- Reduce refresh window
- Create aggregation tables
- Optimize queries

**Case 2: Slow Queries**
- Add indexes to Analytics Store
- Optimize DAX measures
- Use DirectQuery for small tables only
- Create pre-aggregated tables

**Case 3: High Database Load**
- Scale up Analytics Store
- Optimize refresh schedule
- Reduce concurrent refreshes
- Use read replicas

**Escalation:**
- If performance degrades significantly → Alert IT team
- If user experience impacted → Alert Admin 1 and Admin 2

---

## Security Incidents

### Symptom: Unauthorized Access Detected

**Symptoms:**
- Anomaly detection alert
- Unusual export volume
- After-hours access to finance dashboards
- Access from untrusted networks

**Diagnosis:**

1. **Check Audit Log:**
   ```sql
   SELECT * 
   FROM analytics_audit_log 
   WHERE user_email = 'suspicious@urbanhive.com'
   ORDER BY occurred_at DESC;
   ```

2. **Check Anomaly Details:**
   - Review anomaly detection alerts
   - Check export logs
   - Review access patterns

**Resolution:**

**Immediate Actions:**
1. **Contain:**
   - Disable user's Power BI access
   - Revoke embed tokens
   - Block user's IP address (if external)

2. **Investigate:**
   - Review audit logs
   - Check user's RBAC scopes
   - Verify access patterns
   - Contact user for clarification

3. **Remediate:**
   - Correct user's permissions (if misconfigured)
   - Update Security Bridge table
   - Restore access (if false positive)

4. **Document:**
   - Log incident details
   - Update incident log
   - Post-incident review

**Escalation:**
- All security incidents → Alert Admin 1 and Admin 2 immediately
- If data breach suspected → Alert Legal and Compliance
- If external attack → Alert IT Security team

---

## Emergency Procedures

### Dataset Corruption

**Symptoms:**
- Dataset refresh fails repeatedly
- Data appears incorrect
- Quality checks fail consistently

**Procedure:**
1. Stop all refreshes
2. Alert Admin 1 and Admin 2
3. Restore from backup (if available)
4. Rebuild dataset from Analytics Store
5. Verify data integrity
6. Resume refreshes

---

### Service Principal Credential Compromise

**Symptoms:**
- Unauthorized access detected
- Credentials exposed
- Security breach confirmed

**Procedure:**
1. **Immediate:**
   - Rotate service principal credentials
   - Revoke all existing tokens
   - Disable old credentials

2. **Investigation:**
   - Review audit logs
   - Identify compromised scope
   - Assess data exposure

3. **Remediation:**
   - Update all connections
   - Verify access controls
   - Monitor for suspicious activity

4. **Communication:**
   - Notify Admin 1 and Admin 2
   - Notify Legal and Compliance (if required)
   - Document incident

---

### Analytics Store Database Failure

**Symptoms:**
- Database unreachable
- Connection timeouts
- Data not updating

**Procedure:**
1. **Diagnosis:**
   - Check database status
   - Verify network connectivity
   - Check database logs

2. **Recovery:**
   - Restore from backup (if needed)
   - Failover to replica (if available)
   - Rebuild Analytics Store (if necessary)

3. **Data Sync:**
   - Replay events from Event Bus
   - Materialize missing data
   - Verify data completeness

4. **Resume:**
   - Resume event processing
   - Resume Power BI refreshes
   - Verify data quality

---

## Contact Information

**Admin 1:**
- Email: admin1@urbanhive.com
- Phone: +254-XXX-XXXX

**Admin 2:**
- Email: admin2@urbanhive.com
- Phone: +254-XXX-XXXX

**IT Security:**
- Email: it-security@urbanhive.com
- Phone: +254-XXX-XXXX

**Finance Team:**
- Email: finance@urbanhive.com
- Phone: +254-XXX-XXXX

**Integration Layer Team:**
- Email: integration@urbanhive.com
- Phone: +254-XXX-XXXX

---

## Escalation Matrix

| Severity | Response Time | Escalate To |
|----------|---------------|-------------|
| Critical (Data breach, system down) | Immediate | Admin 1, Admin 2, IT Security |
| High (Quality failure, refresh blocked) | 1 hour | Admin 1, Admin 2, Finance |
| Medium (Performance, permission issues) | 4 hours | Department Manager, IT Team |
| Low (Minor issues, user questions) | 1 business day | Support Team |

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: Power BI Admin Team  
**Review Frequency**: Quarterly







