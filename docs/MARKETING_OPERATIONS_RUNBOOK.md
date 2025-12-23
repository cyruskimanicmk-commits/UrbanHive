# Marketing Operations Runbook

## Overview

This runbook covers operational procedures for the UrbanHive marketing ecosystem, including connector outages, webhook failures, attribution gaps, token rotation, reconciliation delays, and performance degradation.

---

## Table of Contents

1. [Connector Outages](#1-connector-outages)
2. [Webhook Failures](#2-webhook-failures)
3. [Attribution Gaps](#3-attribution-gaps)
4. [Token Rotation](#4-token-rotation)
5. [Reconciliation Delays](#5-reconciliation-delays)
6. [Performance Degradation](#6-performance-degradation)
7. [Drift Detection & Resolution](#7-drift-detection--resolution)
8. [DLQ Processing](#8-dlq-processing)
9. [Emergency Procedures](#9-emergency-procedures)

---

## 1. Connector Outages

### Symptoms
- Circuit breaker opened for connector
- Events stuck in "accepted" status
- High failure rate in connector health metrics

### Detection
```sql
-- Check connector health
SELECT connector, status, success_rate, failure_count, 
       circuit_breaker_until
FROM connector_health_metrics
WHERE status != 'healthy';
```

### Resolution Steps

#### 1.1 Meta CAPI Outage

1. **Check Meta Status Page**: https://developers.facebook.com/status/
2. **Verify Token Validity**:
   ```python
   from connectors.meta.conversions_api import MetaConversionsAPI
   api = MetaConversionsAPI()
   api.verify_token()  # Returns True/False
   ```
3. **Check Rate Limits**:
   - Meta CAPI limit: 10,000 events/second
   - Check `X-Business-Use-Case-Usage` header in responses
4. **Reset Circuit Breaker** (if Meta is back online):
   ```python
   from core.services.event_gateway import event_gateway
   event_gateway.reset_circuit_breaker(ConnectorType.META_CAPI)
   ```

#### 1.2 Google Measurement Outage

1. **Check Google Cloud Status**: https://status.cloud.google.com/
2. **Verify Measurement ID**: Confirm `MEASUREMENT_ID` and `API_SECRET` in settings
3. **Check Quota**:
   ```bash
   gcloud auth print-access-token | xargs -I {} curl -H "Authorization: Bearer {}" \
     "https://analyticsadmin.googleapis.com/v1alpha/properties/{PROPERTY_ID}/dataStreams"
   ```

#### 1.3 General Recovery

1. **Wait for auto-recovery**: Circuit breakers auto-reset after 5 minutes
2. **Process backlog**:
   ```python
   from integration_queue.tasks import process_outbox_backlog
   process_outbox_backlog.delay(connector='meta_capi')
   ```
3. **Monitor recovery**:
   ```bash
   curl https://api.urbanhive.co.ke/v1/events/health
   ```

### Escalation
- If outage persists > 30 minutes, contact Platform Support
- If affecting live campaigns, notify Marketing Manager

---

## 2. Webhook Failures

### Symptoms
- Inbound webhooks returning 4xx/5xx
- Events not appearing in Event Gateway
- Platform webhooks disabled

### Detection
```sql
-- Check recent webhook failures
SELECT source, status_code, error_message, COUNT(*)
FROM webhook_logs
WHERE created_at > NOW() - INTERVAL '1 hour'
AND status_code >= 400
GROUP BY source, status_code, error_message;
```

### Resolution Steps

#### 2.1 Signature Verification Failures

1. **Check webhook secret rotation**:
   ```bash
   # Verify current secret matches platform configuration
   echo $WEBHOOK_SECRET | sha256sum
   ```
2. **Regenerate secret in platform** (Meta Business Settings / Google Cloud Console)
3. **Update environment**:
   ```bash
   az keyvault secret set --vault-name urbanhive-vault \
     --name WEBHOOK-SECRET --value "new-secret"
   ```
4. **Restart webhook processors**:
   ```bash
   kubectl rollout restart deployment/webhook-processor
   ```

#### 2.2 Payload Parsing Errors

1. **Check logs for malformed payloads**:
   ```bash
   kubectl logs -l app=webhook-processor --tail=100 | grep "ParseError"
   ```
2. **Update schema if platform changed format**
3. **File bug with platform if unexpected

#### 2.3 Platform Disabled Webhooks

1. **Meta**: Re-enable in App Dashboard → Webhooks
2. **Google**: Check Pub/Sub subscription status
3. **Test connectivity**:
   ```bash
   curl -X POST https://api.urbanhive.co.ke/webhooks/meta/test
   ```

### Recovery
- Missed events can be recovered via platform APIs
- Trigger manual sync: `POST /v1/drift/sync`

---

## 3. Attribution Gaps

### Symptoms
- Conversions not matching platform reports
- Missing gclid/fbclid on leads
- Offline conversions not uploading

### Detection
```sql
-- Check attribution completeness
SELECT 
  DATE(created_at) as date,
  COUNT(*) as total_leads,
  COUNT(NULLIF(gclid, '')) as with_gclid,
  COUNT(NULLIF(fbclid, '')) as with_fbclid,
  ROUND(COUNT(NULLIF(gclid, ''))::numeric / COUNT(*) * 100, 2) as gclid_pct
FROM leads
WHERE created_at > NOW() - INTERVAL '7 days'
GROUP BY DATE(created_at)
ORDER BY date DESC;
```

### Resolution Steps

#### 3.1 Missing Click IDs on Leads

1. **Check landing page tracking**:
   - Verify UTM/click ID capture in JavaScript
   - Confirm hidden form fields populated
2. **Check session storage**:
   ```javascript
   // Client-side debug
   console.log(sessionStorage.getItem('gclid'));
   console.log(sessionStorage.getItem('fbclid'));
   ```
3. **Verify lead intake API**:
   ```bash
   curl -X POST https://api.urbanhive.co.ke/v1/leads \
     -d '{"email":"test@test.com","gclid":"test123"}'
   ```

#### 3.2 Offline Conversions Not Uploading

1. **Verify AFMS milestone events**:
   ```sql
   SELECT event_name, COUNT(*), MAX(created_at)
   FROM event_gateway_events
   WHERE event_name IN ('DepositCleared', 'FinalPaymentCleared')
   AND created_at > NOW() - INTERVAL '7 days'
   GROUP BY event_name;
   ```
2. **Check AFMS → Integration Layer sync**:
   ```sql
   SELECT status, COUNT(*)
   FROM outbox_messages
   WHERE event_type LIKE 'afms.%'
   AND created_at > NOW() - INTERVAL '1 day'
   GROUP BY status;
   ```
3. **Manually trigger upload**:
   ```python
   from connectors.meta.conversions_api import MetaConversionsAPI
   api = MetaConversionsAPI()
   api.upload_offline_conversions(date='2024-01-15')
   ```

#### 3.3 Attribution Mismatch with Platform

1. **Compare event counts**:
   - Internal: `SELECT COUNT(*) FROM event_gateway_events WHERE name='LeadSubmit'`
   - Meta: Check Events Manager
   - Google: Check GA4 conversions
2. **Check timing windows**: Platforms have attribution windows (7-day, 28-day)
3. **Validate entity linkage**:
   ```sql
   SELECT e.id, e.lead_id, l.deal_id, d.listing_id
   FROM event_gateway_events e
   LEFT JOIN leads l ON e.lead_id = l.id
   LEFT JOIN deals d ON l.id = d.lead_id
   WHERE e.lead_id IS NOT NULL
   AND (l.id IS NULL OR d.id IS NULL);
   ```

---

## 4. Token Rotation

### Scheduled Rotation

Tokens should be rotated:
- **Meta**: Every 60 days (before expiry)
- **Google**: When service account key rotates
- **LinkedIn**: Every 60 days

### Rotation Procedure

#### 4.1 Meta Token Rotation

1. **Initiate rotation request** (requires Admin 1 + Admin 2):
   ```
   POST /v1/platforms/meta/rotate-token
   Authorization: Bearer <admin1_token>
   X-Dual-Control: <admin2_approval_token>
   ```

2. **Generate new token in Meta Business Settings**:
   - Go to Business Settings → System Users
   - Select system user → Generate New Token
   - Select required permissions

3. **Update vault**:
   ```bash
   az keyvault secret set --vault-name urbanhive-vault \
     --name META-ACCESS-TOKEN --value "<new_token>"
   ```

4. **Verify new token**:
   ```python
   from connectors.meta.conversions_api import MetaConversionsAPI
   api = MetaConversionsAPI()
   result = api.verify_token()
   print(f"Token valid: {result}")
   ```

5. **Confirm in audit log**:
   ```sql
   SELECT * FROM marketing_token_rotation_logs
   WHERE connection_id = '<meta_connection_id>'
   ORDER BY created_at DESC LIMIT 1;
   ```

#### 4.2 Emergency Token Revocation

If token is compromised:

1. **Immediately revoke in platform**
2. **Disable connector**:
   ```python
   from core.services.event_gateway import event_gateway
   event_gateway.disable_connector(ConnectorType.META_CAPI)
   ```
3. **Generate new token** (same steps as rotation)
4. **Audit all activity** since compromise suspected:
   ```sql
   SELECT * FROM marketing_token_rotation_logs
   WHERE created_at > '<suspected_compromise_time>';
   ```

---

## 5. Reconciliation Delays

### Symptoms
- Drift reports piling up
- Platform state out of sync
- Metrics discrepancies

### Detection
```sql
-- Check reconciliation status
SELECT platform, 
       MAX(last_sync_at) as last_sync,
       COUNT(*) FILTER (WHERE status = 'detected') as pending_drifts
FROM drift_reports
GROUP BY platform;
```

### Resolution Steps

#### 5.1 Scheduled Sync Not Running

1. **Check Celery beat**:
   ```bash
   kubectl logs -l app=celery-beat --tail=50
   ```
2. **Verify schedule**:
   ```python
   from config.celery import app
   print(app.conf.beat_schedule)
   ```
3. **Trigger manual sync**:
   ```bash
   curl -X POST https://api.urbanhive.co.ke/v1/drift/sync \
     -H "Authorization: Bearer <token>" \
     -d '{"platform": "all"}'
   ```

#### 5.2 API Rate Limits

1. **Check platform rate limit headers** in connector logs
2. **Adjust sync frequency**:
   ```python
   # In settings.py
   RECONCILIATION_SYNC_INTERVAL_MINUTES = 60  # Increase if hitting limits
   ```
3. **Implement backoff**: Already built into connectors

#### 5.3 Large Drift Backlog

1. **Prioritize by impact**:
   ```sql
   SELECT drift_type, COUNT(*), 
          SUM(CASE WHEN internal_state->>'daily_budget' != platform_state->>'daily_budget' 
              THEN (platform_state->>'daily_budget')::numeric ELSE 0 END) as budget_impact
   FROM drift_reports
   WHERE status = 'detected'
   GROUP BY drift_type
   ORDER BY budget_impact DESC;
   ```
2. **Bulk resolve low-risk drifts**:
   ```python
   from marketing.services import drift_service
   drift_service.bulk_resolve(
       drift_type='metrics',
       resolution='sync_from_platform'
   )
   ```

---

## 6. Performance Degradation

### Symptoms
- Slow API responses (> 500ms)
- High queue backlog
- Memory/CPU alerts

### Detection
```sql
-- Check queue backlog
SELECT event_type, status, COUNT(*), 
       MIN(created_at) as oldest
FROM outbox_messages
WHERE status = 'pending'
GROUP BY event_type, status;
```

### Resolution Steps

#### 6.1 Event Gateway Slowdown

1. **Scale workers**:
   ```bash
   kubectl scale deployment/event-processor --replicas=5
   ```
2. **Check database connections**:
   ```sql
   SELECT COUNT(*) FROM pg_stat_activity WHERE state = 'active';
   ```
3. **Enable read replicas** for heavy queries

#### 6.2 Export Job Timeouts

1. **Check running exports**:
   ```sql
   SELECT id, name, export_type, started_at, 
          NOW() - started_at as duration
   FROM export_jobs
   WHERE status = 'processing'
   ORDER BY started_at;
   ```
2. **Increase timeout or paginate**:
   ```python
   EXPORT_TIMEOUT_SECONDS = 600  # Increase if needed
   EXPORT_BATCH_SIZE = 10000  # Reduce for memory
   ```

#### 6.3 Search Index Lag

1. **Check indexing queue**:
   ```bash
   curl localhost:9200/_cat/tasks?v
   ```
2. **Force reindex if needed**:
   ```python
   from search.services import search_service
   search_service.reindex_listings(force=True)
   ```

---

## 7. Drift Detection & Resolution

### Drift Types

| Type | Description | Resolution |
|------|-------------|------------|
| `status` | Campaign status mismatch | Sync from platform |
| `budget` | Budget differs | Review and decide |
| `targeting` | Audience changed | Review and decide |
| `creative` | Ad content differs | Accept internal or sync |
| `missing` | Exists internally, not on platform | Re-publish |
| `orphan` | Exists on platform, not internally | Import or delete |

### Resolution Workflow

1. **Review drift in REMS**:
   - Navigate to Marketing → Drift Queue
   - Filter by platform and type

2. **Evaluate difference**:
   - Compare internal vs platform state
   - Check who made changes (platform UI vs API)

3. **Choose resolution**:
   - **Accept Internal**: Keep our state, ignore platform change
   - **Sync from Platform**: Update our state to match platform
   - **Ignore**: Mark as reviewed, no action needed

4. **Document decision**:
   ```sql
   UPDATE drift_reports
   SET status = 'resolved',
       resolution_notes = 'Budget changed in Meta UI by user X, accepting platform state',
       resolved_by_id = '<user_id>',
       resolved_at = NOW()
   WHERE id = '<drift_id>';
   ```

### Preventing Drift

1. **Enforce REMS as single source**: Disable direct platform editing where possible
2. **Subscribe to webhooks**: Get real-time platform change notifications
3. **Daily reconciliation**: Run scheduled sync every 24 hours

---

## 8. DLQ Processing

### Viewing DLQ

```sql
SELECT id, event_type, error_message, retry_count, created_at
FROM outbox_messages
WHERE status = 'failed'
ORDER BY created_at DESC
LIMIT 50;
```

### Reprocessing Steps

1. **Analyze failure reason**:
   ```sql
   SELECT error_message, COUNT(*)
   FROM outbox_messages
   WHERE status = 'failed'
   GROUP BY error_message;
   ```

2. **Fix underlying issue** (e.g., token expired, schema change)

3. **Requeue messages**:
   ```python
   from integration_queue.dlq import DLQProcessor
   processor = DLQProcessor()
   processor.requeue(
       event_type='event_gateway.meta_capi',
       since=datetime(2024, 1, 1)
   )
   ```

4. **Monitor reprocessing**:
   ```bash
   watch -n 5 "curl -s localhost:8000/metrics | grep outbox"
   ```

### Permanent Failures

For messages that cannot be recovered:

1. **Archive to cold storage**:
   ```python
   processor.archive_failed(before=datetime(2024, 1, 1))
   ```
2. **Generate failure report** for audit
3. **Create Jira ticket** if data loss occurred

---

## 9. Emergency Procedures

### 9.1 Stop All Publishing

```bash
# Disable all marketing jobs
kubectl scale deployment/social-publisher --replicas=0
kubectl scale deployment/ad-publisher --replicas=0

# Mark all scheduled items as paused
psql -c "UPDATE marketing_schedules SET status='paused' WHERE status='approved';"
```

### 9.2 Emergency Takedown

For content that must be removed immediately:

1. **In REMS**: Marketing → Emergency Takedown (requires Admin role)
2. **Via API**:
   ```bash
   curl -X POST https://api.urbanhive.co.ke/v1/takedown/emergency \
     -H "Authorization: Bearer <admin_token>" \
     -H "X-StepUp-Token: <totp_token>" \
     -d '{"content_id": "<id>", "reason": "Legal compliance"}'
   ```
3. **Direct platform deletion** (if API fails):
   - Meta: Business Suite → Posts → Delete
   - Google: Google Ads → Campaigns → Remove

### 9.3 Data Breach Response

1. **Isolate affected systems**
2. **Revoke all platform tokens**
3. **Export audit logs** for investigation
4. **Notify stakeholders** per incident response policy
5. **Generate new credentials** after containment

---

## Monitoring Dashboards

### Key Metrics

| Metric | Alert Threshold | Dashboard |
|--------|-----------------|-----------|
| Event Gateway latency | > 500ms | Grafana: Event Gateway |
| Connector success rate | < 95% | Grafana: Connectors |
| Outbox backlog | > 1000 | Grafana: Queues |
| Drift count | > 50 unresolved | Grafana: Drift |
| Token expiry | < 7 days | Grafana: Platform Health |

### Grafana Queries

```promql
# Event Gateway throughput
rate(event_gateway_events_total[5m])

# Connector success rate
sum(rate(connector_requests_success[5m])) / sum(rate(connector_requests_total[5m]))

# Outbox backlog
outbox_messages_pending_count
```

---

## Contacts

| Role | Contact | When to Escalate |
|------|---------|------------------|
| On-call Engineer | PagerDuty | Any P1/P2 incident |
| Marketing Manager | marketing@urbanhive.co.ke | Campaign issues |
| Platform Support (Meta) | Meta Business Help | API issues |
| Platform Support (Google) | Google Ads Support | API issues |
| Security Team | security@urbanhive.co.ke | Token compromise |

---

## Revision History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2024-01-15 | DevOps | Initial version |









