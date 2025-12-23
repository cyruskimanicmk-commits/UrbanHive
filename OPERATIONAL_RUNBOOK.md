# Operational Runbook

This runbook provides procedures for handling failures, sync recovery, and audit investigations in the UrbanHive integrated real estate ecosystem.

## 1. System Health Monitoring

### Daily Health Checks
- **Integration Layer**: Check `/health` endpoint for service status
- **Database**: Verify connection and replication lag
- **External APIs**: Confirm webhook delivery and response times
- **Queue Depths**: Monitor dead letter queues and retry queues

### Alert Thresholds
- **Response Time**: > 5 seconds triggers warning
- **Error Rate**: > 5% triggers critical alert
- **Queue Depth**: > 1000 messages triggers alert
- **Sync Lag**: > 15 minutes triggers alert

### Departmental Incident Ownership

Every alert or incident is triaged through the mandated departments to keep governance aligned with SLA expectations:

| Scenario | Primary Department | Supporting Departments | Notes |
| --- | --- | --- | --- |
| Integration layer outage, webhook failures, API auth errors | Information Technology & Security | Executive & Strategy (escalations), Marketing/Sales (customer comms) | IT/Security leads service restoration; impacted business units notified for customer-facing messaging. |
| Listing/search degradation, content sync failures | Land Inventory & Listings Management | Marketing & Customer Acquisition, Survey/Planning | Listings team validates inventory correctness and coordinates with marketing for public messaging. |
| Payment reconciliation gaps, finance sync stalls, journal corruption | Finance & Accounting | Risk/Internal Controls & Audit, Sales, Customer Service | Finance freezes risky transactions while Risk/Audit monitors for fraud signals. |
| Compliance calendar misses, legal disputes, document custody alerts | Legal & Compliance | Customer Service & After Sales, Risk/Internal Controls & Audit | Legal triggers regulatory notifications; customer teams manage client communication. |
| Procurement/fleet/logistics incidents (site fuel shortages, vehicle theft) | Procurement & Administration | Survey/Planning, Executive & Strategy | Ops handles vendor coordination while project leads assess delivery impact. |
| HR/Joiner-Mover-Leaver access incidents | Human Resources | Information Technology & Security, Risk/Internal Controls | HR drives lifecycle controls; IT revokes credentials; Risk ensures audit trail completeness. |

Incident tickets must log `department_owner` and `supporting_departments` so audit reviews can trace accountability.

## 2. Failure Response Procedures

### Integration Layer Failure
**Symptoms**: Webhook failures, API timeouts, event delivery issues

**Immediate Actions**:
1. Check service health: `curl https://api.urbanhive.com/health`
2. Review error logs in monitoring dashboard
3. Check circuit breaker status for external services
4. Verify database connectivity

**Recovery Steps**:
1. **Restart Service** (if health check fails):
   ```bash
   kubectl rollout restart deployment/integration-layer
   ```

2. **Clear Dead Letter Queue**:
   ```bash
   # Manually retry dead letter events
   python manage.py retry_dead_letters --service integration
   ```

3. **Reset Circuit Breakers**:
   ```bash
   # Reset failed external service connections
   redis-cli DEL circuit_breaker:zoho_crm
   redis-cli DEL circuit_breaker:meta_business
   ```

### Database Connection Failure
**Symptoms**: Query timeouts, connection pool exhaustion

**Immediate Actions**:
1. Check database metrics: CPU, memory, connections
2. Review slow query logs
3. Verify network connectivity between services

**Recovery Steps**:
1. **Scale Database** (if overloaded):
   ```bash
   kubectl scale deployment postgres --replicas=2
   ```

2. **Kill Long-Running Queries**:
   ```sql
   SELECT pg_cancel_backend(pid)
   FROM pg_stat_activity
   WHERE state = 'active'
   AND now() - query_start > interval '5 minutes';
   ```

3. **Connection Pool Reset**:
   ```bash
   # Restart application services
   kubectl rollout restart deployment/integration-layer
   kubectl rollout restart deployment/finance-subsystem
   ```

### External API Failure
**Symptoms**: Webhook delivery failures, API timeouts

**Immediate Actions**:
1. Check external service status pages
2. Review webhook delivery logs
3. Verify API credentials and rate limits

**Recovery Steps**:
1. **Retry Failed Webhooks**:
   ```bash
   # Retry specific failed webhook
   python manage.py retry_webhook --id <webhook_id>
   ```

2. **Update API Credentials** (if expired):
   ```bash
   # Rotate credentials via Admin Console
   # Requires Admin 1 + Admin 2 approval
   ```

3. **Implement Backoff Strategy**:
   ```bash
   # Increase retry intervals for failing services
   redis-cli SET external_api_backoff:zoho_crm 300
   ```

## 3. Sync Recovery Procedures

### Desktop App Sync Failure
**Symptoms**: Offline changes not syncing, conflict errors

**User-Facing Recovery**:
1. **Check Network Connection**: Ensure stable internet
2. **Force Sync**: Use "Force Sync" button in desktop app
3. **Resolve Conflicts**: Choose server or local version
4. **Clear Cache**: Restart app to clear local cache

**Admin Recovery**:
1. **Check Sync Logs**:
   ```bash
   # Query sync audit logs
   SELECT * FROM sync_log
   WHERE user_id = '<user_id>'
   AND created_at > NOW() - INTERVAL '1 hour'
   ORDER BY created_at DESC;
   ```

2. **Manual Sync Trigger**:
   ```bash
   # Force sync for specific user
   python manage.py force_user_sync --user-id <user_id>
   ```

3. **Conflict Resolution**:
   ```bash
   # Resolve stuck conflicts
   python manage.py resolve_sync_conflicts --user-id <user_id>
   ```

### Real Estate to Finance Sync Failure
**Symptoms**: Deals created but no journal entries, payments not reconciled

**Detection**:
1. Check for orphaned deals:
   ```sql
   SELECT d.id, d.created_at
   FROM deals d
   LEFT JOIN journal_entries je ON je.source_reference = d.id::text
   WHERE je.id IS NULL
   AND d.created_at < NOW() - INTERVAL '1 hour';
   ```

**Recovery Steps**:
1. **Manual Journal Creation**:
   ```bash
   # Create missing journals
   python manage.py create_missing_journals --deal-ids <deal_ids>
   ```

2. **Event Replay**:
   ```bash
   # Replay failed events
   python manage.py replay_events --entity-type deal --entity-ids <deal_ids>
   ```

3. **Reconciliation**:
   ```bash
   # Reconcile orphaned payments
   python manage.py reconcile_orphaned_payments
   ```

### Cross-System Data Inconsistency
**Symptoms**: Different data states across systems

**Detection**:
1. Run consistency checks:
   ```bash
   # Check data consistency across systems
   python manage.py check_data_consistency --entity-type deal
   ```

**Recovery Steps**:
1. **Identify Source of Truth**:
   - Finance system has authority for monetary data
   - Real estate system has authority for deal status
   - Desktop app has authority for field data

2. **Data Synchronization**:
   ```bash
   # Sync from authoritative source
   python manage.py sync_from_authority --entity-type deal --entity-id <deal_id>
   ```

## 4. Audit Investigation Procedures

### Access Audit Logs
**Basic Investigation**:
1. **User Activity**:
   ```sql
   SELECT event_type, entity_type, entity_id, timestamp, event_data
   FROM audit_events
   WHERE user_id = '<user_id>'
   AND timestamp BETWEEN '<start_date>' AND '<end_date>'
   ORDER BY timestamp DESC;
   ```

2. **Entity History**:
   ```sql
   SELECT event_type, user_id, timestamp, previous_state, new_state
   FROM audit_events
   WHERE entity_type = 'deal'
   AND entity_id = '<deal_id>'
   ORDER BY timestamp;
   ```

3. **Permission Changes**:
   ```sql
   SELECT event_type, event_data, timestamp
   FROM audit_events
   WHERE entity_type = 'user'
   AND entity_id = '<user_id>'
   AND event_type IN ('ROLE_CHANGE', 'PERMISSION_DENIED')
   ORDER BY timestamp DESC;
   ```

### Financial Audit Trails
**Journal Investigation**:
1. **Journal Chain**:
   ```sql
   SELECT je.*, jel.account_code, jel.debit, jel.credit
   FROM journal_entries je
   JOIN journal_lines jel ON je.id = jel.journal_entry_id
   WHERE je.id = '<journal_id>';
   ```

2. **Account Balance History**:
   ```sql
   SELECT je.posting_date, jel.debit, jel.credit,
          SUM(jel.debit - jel.credit) OVER (ORDER BY je.posting_date) as balance
   FROM journal_entries je
   JOIN journal_lines jel ON je.id = jel.journal_entry_id
   WHERE jel.account_code = '1112'  -- Bank account
   AND je.status = 'posted'
   ORDER BY je.posting_date;
   ```

3. **Payment Reconciliation**:
   ```sql
   SELECT r.*, je.entry_number, je.posting_date
   FROM receipts r
   JOIN journal_entries je ON je.source_reference = r.id::text
   WHERE r.deal_id = '<deal_id>'
   ORDER BY r.paid_at;
   ```

### Approval Workflow Investigation
**Approval Chain**:
```sql
SELECT a.*, u.first_name || ' ' || u.last_name as approver_name,
       ae.event_data as decision_details
FROM approvals a
JOIN users u ON a.approved_by = u.id
LEFT JOIN audit_events ae ON ae.entity_type = 'approval'
  AND ae.entity_id = a.id
  AND ae.event_type = 'ApprovalDecision'
WHERE a.entity_type = 'deal'
AND a.entity_id = '<deal_id>'
ORDER BY a.created_at;
```

### Security Incident Investigation
**Suspicious Activity**:
1. **Failed Login Attempts**:
   ```sql
   SELECT user_id, ip_address, user_agent, timestamp, failure_reason
   FROM audit_events
   WHERE event_type = 'USER_LOGIN'
   AND event_data->>'success' = 'false'
   AND timestamp > NOW() - INTERVAL '24 hours'
   ORDER BY timestamp DESC;
   ```

2. **Permission Violations**:
   ```sql
   SELECT user_id, event_data, timestamp
   FROM audit_events
   WHERE event_type = 'PERMISSION_DENIED'
   AND timestamp > NOW() - INTERVAL '7 days'
   ORDER BY timestamp DESC;
   ```

3. **Data Access Patterns**:
   ```sql
   SELECT user_id, entity_type, COUNT(*) as access_count
   FROM audit_events
   WHERE event_type = 'API_CALLED'
   AND timestamp > NOW() - INTERVAL '30 days'
   GROUP BY user_id, entity_type
   ORDER BY access_count DESC;
   ```

## 5. Emergency Procedures

### Complete System Outage
**Critical Priority - Admin 1 & Admin 2 Required**

1. **Assess Impact**: Determine affected systems and data
2. **Communication**: Notify stakeholders via emergency channels
3. **Failover**: Activate backup systems if available
4. **Data Recovery**: Restore from encrypted backups
5. **Service Restoration**: Bring systems back online incrementally
6. **Post-Mortem**: Conduct incident review and update procedures

### Data Breach Response
**Critical Priority - Immediate Action Required**

1. **Containment**: Isolate affected systems
2. **Assessment**: Determine scope of breach
3. **Notification**: Report to authorities and affected parties
4. **Recovery**: Restore clean systems from backups
5. **Investigation**: Conduct forensic analysis
6. **Prevention**: Implement additional security measures

### Financial Data Corruption
**High Priority - Dual Control Required**

1. **Freeze Transactions**: Suspend all financial operations
2. **Data Verification**: Compare with backup and logs
3. **Reconciliation**: Reconcile all accounts manually
4. **Correction Journals**: Post correcting entries with dual approval
5. **Audit Review**: External audit of correction process

## 6. Maintenance Procedures

### Regular Maintenance
- **Database Vacuum**: Weekly defragmentation
- **Index Rebuild**: Monthly index maintenance
- **Log Rotation**: Daily log archival
- **Backup Verification**: Weekly restore testing

### Performance Optimization
- **Query Analysis**: Monthly slow query review
- **Cache Tuning**: Adjust cache sizes based on usage
- **Connection Pooling**: Optimize database connections
- **Load Balancing**: Distribute traffic across instances

### Security Updates
- **Dependency Updates**: Monthly security patches
- **Certificate Rotation**: Quarterly SSL certificate renewal
- **Access Review**: Quarterly user access review
- **Security Testing**: Monthly penetration testing

## 7. Communication Templates

### Incident Notification
```
Subject: UrbanHive System Incident - {Severity}

Incident Summary:
- Start Time: {timestamp}
- Affected Systems: {systems}
- Impact: {description}
- Status: {investigating|resolved|monitoring}

Current Status:
{details}

Next Update: {time}
Contact: {on_call_engineer}
```

### Maintenance Window
```
Subject: UrbanHive Scheduled Maintenance - {date}

Maintenance Window:
- Date: {date}
- Time: {start_time} - {end_time}
- Duration: {hours} hours
- Affected Systems: {systems}

Expected Impact:
{description}

Contact: {maintenance_lead}
```

This runbook ensures rapid response to incidents, reliable data recovery, and thorough audit investigations to maintain system integrity and regulatory compliance.
