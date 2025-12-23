# Operational Runbook for Third-Party Integrations

## Overview

This runbook provides operational procedures for managing secure third-party integrations with UrbanHive. It covers routine maintenance, incident response, emergency procedures, and recovery operations.

## Routine Operations

### Token Rotation Procedure

#### Automated Token Rotation
**Frequency:** Quarterly for service accounts, annually for user delegated tokens

**Procedure:**
1. **Preparation (Admin 1)**
   - Review upcoming rotations in admin dashboard
   - Verify no active high-priority workflows using expiring tokens
   - Schedule rotation during low-usage window (e.g., weekends 2-4 AM UTC)

2. **Dual Control Initiation (Admin 1 + Admin 2)**
   ```bash
   # Admin 1 initiates rotation request
   curl -X POST /api/admin/connectors/{connector_id}/rotate-token \
     -H "Authorization: Bearer {admin1_token}" \
     -d '{"reason": "Quarterly rotation", "scheduled_at": "2024-01-15T02:00:00Z"}'

   # Admin 2 approves rotation
   curl -X POST /api/admin/approvals/{approval_id}/approve \
     -H "Authorization: Bearer {admin2_token}"
   ```

3. **Execution**
   - System generates new token/secret
   - Updates vault with new secret reference
   - Tests new token with connector
   - Updates connector configuration

4. **Validation**
   - Monitor connector health for 24 hours
   - Check audit logs for authentication successes
   - Verify no increased error rates

5. **Completion**
   - Mark old token for deletion (7-day grace period)
   - Update rotation schedule
   - Document completion in change log

#### Emergency Token Rotation

**Trigger:** Suspected token compromise or security incident

**Procedure:**
1. **Immediate Assessment**
   - Confirm compromise indicators
   - Identify affected connector and scope

2. **Emergency Rotation (Single Admin)**
   ```bash
   # Emergency rotation bypasses dual control
   curl -X POST /api/admin/connectors/{connector_id}/emergency-rotate \
     -H "Authorization: Bearer {admin_token}" \
     -d '{"reason": "Suspected compromise", "incident_id": "INC-2024-001"}'
   ```

3. **Impact Assessment**
   - Notify affected external tool providers
   - Monitor for service disruption
   - Prepare communication to users if needed

4. **Post-Rotation**
   - Conduct security review
   - Update incident response documentation
   - Consider additional security measures

### Connector Health Monitoring

#### Daily Checks
- Review connector status dashboard
- Check error rates (>5% threshold)
- Monitor webhook delivery success rates (>99% target)
- Verify audit event completeness

#### Weekly Reviews
- Analyze approval workflow metrics
- Review access patterns for anomalies
- Check token expiration warnings
- Validate backup configurations

#### Monthly Audits
- Full connector configuration review
- Permission matrix validation
- Security control effectiveness assessment
- Compliance report generation

## Incident Response Procedures

### Security Incident Response

#### Incident Classification
- **Critical:** Unauthorized Finance access, data breach
- **High:** Authentication bypass, RBAC violation
- **Medium:** Service disruption, performance issues
- **Low:** Monitoring alerts, minor configuration issues

#### Critical Incident Response (FIN-001)

**Immediate Actions (First 15 minutes):**
1. **Isolate Threat**
   ```bash
   # Activate kill switch
   curl -X POST /api/admin/connectors/{connector_id}/kill \
     -H "Authorization: Bearer {admin_token}" \
     -d '{"reason": "Critical security incident", "incident_id": "CRIT-2024-001"}'
   ```

2. **Alert Response Team**
   - Notify security team via emergency channel
   - Escalate to executive team if Finance boundary breached

3. **Evidence Preservation**
   - Stop all logging modifications
   - Take audit log snapshots
   - Preserve system state for forensics

**Investigation (Next 2 hours):**
1. Review audit logs for incident timeline
2. Identify compromised credentials/accounts
3. Assess data exposure scope
4. Determine root cause

**Containment (Next 4 hours):**
1. Revoke all potentially compromised tokens
2. Implement additional access controls
3. Notify affected parties
4. Prepare communication plan

**Recovery (Next 24 hours):**
1. Restore secure configurations
2. Validate system integrity
3. Gradually re-enable services
4. Monitor for reoccurrence

#### Authentication Failure Incident (AUTH-001)

**Symptoms:** Multiple authentication failures, RBAC violations

**Response:**
1. **Triage**
   - Check if widespread or isolated
   - Review recent configuration changes
   - Verify certificate/key validity

2. **Investigation**
   ```sql
   -- Query recent auth failures
   SELECT * FROM integration_audit_events
   WHERE event_type = 'auth_attempt'
   AND severity = 'error'
   AND timestamp > NOW() - INTERVAL '1 hour'
   ORDER BY timestamp DESC;
   ```

3. **Resolution**
   - Rotate affected tokens
   - Update webhook secrets if compromised
   - Review and update access policies

### Service Disruption Response

#### Webhook Delivery Failure (WH-001)

**Symptoms:** Webhook delivery failures, DLQ alerts

**Response:**
1. **Assessment**
   - Check connector status
   - Verify external endpoint availability
   - Review error patterns

2. **Immediate Actions**
   ```bash
   # Check delivery status
   curl -X GET /api/admin/connectors/{connector_id}/webhooks/status \
     -H "Authorization: Bearer {admin_token}"
   ```

3. **Recovery Options**
   - **Temporary Disable:** If external service down
   - **Manual Retry:** For transient failures
   - **DLQ Processing:** For permanent failures

4. **Prevention**
   - Update retry configurations
   - Implement circuit breaker patterns
   - Review external service reliability

#### Approval Workflow Blockage (APP-001)

**Symptoms:** Stuck approval jobs, business process delays

**Response:**
1. **Diagnosis**
   ```sql
   -- Find stuck approvals
   SELECT * FROM approval_jobs
   WHERE status = 'pending'
   AND created_at < NOW() - INTERVAL '24 hours';
   ```

2. **Escalation**
   - Notify approvers via multiple channels
   - Escalate to management if critical business impact
   - Consider emergency approval procedures

3. **Resolution**
   - Manual approval if justified
   - Process cancellation if no longer needed
   - Workflow optimization for prevention

## Emergency Procedures

### Kill Switch Activation

#### When to Use
- Suspected security breach
- Compromised credentials detected
- Unauthorized Finance access attempted
- Critical system vulnerability

#### Procedure
1. **Single Admin Authorization**
   ```bash
   # Immediate kill switch
   curl -X POST /api/admin/emergency/kill-switch \
     -H "Authorization: Bearer {admin_token}" \
     -d '{
       "connector_ids": ["conn-123", "conn-456"],
       "reason": "Emergency security response",
       "incident_id": "EMERG-2024-001",
       "auto_recovery": false
     }'
   ```

2. **Verification**
   - Confirm all API calls blocked (403 responses)
   - Check audit logs for kill switch activation
   - Notify affected external providers

3. **Recovery**
   - Security review required before reactivation
   - Token rotation mandatory
   - Gradual service restoration with monitoring

### Data Breach Response

#### Detection
- Unusual access patterns
- Audit log anomalies
- External reports of suspicious activity

#### Immediate Actions
1. **Containment**
   - Kill switch affected connectors
   - Revoke all active sessions
   - Implement network-level blocks if needed

2. **Assessment**
   - Determine breach scope and data exposure
   - Identify compromised systems/accounts
   - Calculate business impact

3. **Notification**
   - Internal security team
   - Legal/compliance team
   - Affected customers (if applicable)
   - Regulatory authorities (if required)

4. **Recovery**
   - System hardening
   - Enhanced monitoring
   - User communication and support

## Workflow Recovery Procedures

### Failed Approval Job Recovery

#### Scenario: Approval job stuck in pending state

**Recovery Steps:**
1. **Diagnosis**
   ```sql
   SELECT aj.*, ae.message as last_error
   FROM approval_jobs aj
   LEFT JOIN integration_audit_events ae ON ae.correlation_id = aj.id::text
   WHERE aj.status = 'pending'
   AND aj.expires_at < NOW();
   ```

2. **Manual Resolution**
   ```bash
   # Cancel expired job
   curl -X POST /api/admin/approval-jobs/{job_id}/cancel \
     -H "Authorization: Bearer {admin_token}" \
     -d '{"reason": "Expired approval"}'

   # Or force approve if business critical
   curl -X POST /api/admin/approval-jobs/{job_id}/force-approve \
     -H "Authorization: Bearer {admin_token}" \
     -d '{"reason": "Business continuity", "incident_id": "RECOV-2024-001"}'
   ```

3. **Prevention**
   - Review approval timeout configurations
   - Implement automatic escalation
   - Add monitoring alerts for stuck jobs

### Webhook DLQ Processing

#### Scenario: Messages in dead letter queue

**Recovery Steps:**
1. **Assessment**
   ```sql
   SELECT COUNT(*) as dlq_count,
          event_type,
          error_message
   FROM webhook_delivery_attempts
   WHERE status = 'failed'
   AND next_retry_at < NOW()
   GROUP BY event_type, error_message;
   ```

2. **Manual Processing**
   ```bash
   # View DLQ messages
   curl -X GET /api/admin/dlq/webhook/messages \
     -H "Authorization: Bearer {admin_token}"

   # Retry failed deliveries
   curl -X POST /api/admin/dlq/webhook/retry \
     -H "Authorization: Bearer {admin_token}" \
     -d '{"message_ids": ["msg-123", "msg-456"]}'
   ```

3. **Bulk Operations**
   ```bash
   # Process all messages for a connector
   curl -X POST /api/admin/dlq/webhook/bulk-retry \
     -H "Authorization: Bearer {admin_token}" \
     -d '{"connector_id": "conn-123", "max_messages": 100}'
   ```

### Connector Reconnection

#### Scenario: Connector disconnected due to network issues

**Recovery Steps:**
1. **Health Check**
   ```bash
   # Check connector status
   curl -X GET /api/admin/connectors/{connector_id}/health \
     -H "Authorization: Bearer {admin_token}"
   ```

2. **Reconnection**
   ```bash
   # Trigger reconnection
   curl -X POST /api/admin/connectors/{connector_id}/reconnect \
     -H "Authorization: Bearer {admin_token}"
   ```

3. **Verification**
   - Monitor successful API calls
   - Check audit events for normal activity
   - Verify webhook delivery resumption

## Monitoring and Alerting

### Key Metrics to Monitor
- Authentication success/failure rates
- Webhook delivery latency and success rates
- Approval job completion times
- Audit event volume and completeness
- Token expiration warnings

### Alert Thresholds
- Auth failure rate >10%
- Webhook delivery failure >5%
- Approval jobs pending >24 hours
- Audit gaps detected
- Token expiration <30 days

### Dashboard Views
- Real-time connector status
- Security incident summary
- Performance metrics
- Compliance status overview

## Maintenance Procedures

### Monthly Maintenance
- Review and update connector configurations
- Validate approval workflow effectiveness
- Test disaster recovery procedures
- Update security controls

### Quarterly Reviews
- Security assessment and penetration testing
- Performance optimization
- Documentation updates
- Team training refresh

### Annual Activities
- Full security audit
- Compliance certification
- Architecture review
- Disaster recovery testing

## Contact Information

### Emergency Contacts
- Security Incident Response: security@urbanhive.com | +1-555-SECURITY
- System Administration: admin@urbanhive.com | +1-555-ADMIN
- Executive Escalation: exec@urbanhive.com | +1-555-EXEC

### Support Teams
- Integration Support: integration-support@urbanhive.com
- Finance Integration: finance-integration@urbanhive.com
- Security Operations: secops@urbanhive.com

## Change Log

| Date | Version | Changes |
|------|---------|---------|
| 2024-01-01 | 1.0 | Initial runbook creation |
| 2024-01-15 | 1.1 | Added emergency token rotation procedure |
