# UrbanHive AI Access Layer - Operational Runbook

## Overview

This runbook provides operational procedures for managing the AI Access Layer, including incident response, access review processes, prompt injection prevention, and system maintenance.

## Incident Response Procedures

### 1. AI Access Violation Incident

#### Detection
- **Automated Alerts**: Permission violation attempts trigger alerts
- **Audit Log Monitoring**: Unusual access patterns flagged by monitoring
- **User Reports**: Users report unexpected AI behavior

#### Immediate Response (Within 15 minutes)
1. **Isolate the Incident**
   ```bash
   # Disable affected user account
   python manage.py disable_user --username=<affected_user>

   # Suspend AI sessions for affected user
   python manage.py suspend_ai_sessions --user=<affected_user>
   ```

2. **Assess Impact**
   - Review AI Action Ledger for unauthorized access
   - Check data exposure using audit logs
   - Identify compromised data scope

3. **Contain the Breach**
   - Rotate encryption keys for affected data
   - Invalidate active AI sessions
   - Block suspicious IP addresses

#### Investigation (Within 1 hour)
1. **Gather Evidence**
   ```sql
   -- Query audit logs for incident timeframe
   SELECT * FROM ai_access_layer_aiactionledger
   WHERE user_id = <user_id>
     AND started_at BETWEEN '<start_time>' AND '<end_time>'
   ORDER BY started_at DESC;
   ```

2. **Analyze Attack Vector**
   - Review prompt injection attempts
   - Check for privilege escalation
   - Examine session context and delegation

3. **Determine Root Cause**
   - RBAC configuration errors
   - Field masking failures
   - Authentication bypasses
   - System vulnerabilities

#### Recovery (Within 4 hours)
1. **Restore Secure Access**
   - Reset user credentials
   - Re-enable account with reduced permissions
   - Update RBAC policies if needed

2. **Validate System Integrity**
   ```bash
   # Run security validation tests
   python manage.py test ai_access_layer.tests.test_permissions --verbosity=2

   # Verify audit log integrity
   python manage.py check_audit_integrity
   ```

#### Post-Incident Actions (Within 24 hours)
1. **Document Incident**
   - Create incident report with timeline
   - Update threat intelligence
   - Review and improve detection rules

2. **Notify Stakeholders**
   - Inform affected users
   - Report to compliance team
   - Update executive summary

3. **Implement Fixes**
   - Deploy security patches
   - Update monitoring rules
   - Enhance access controls

### 2. Prompt Injection Attack

#### Detection Indicators
- Unusual tool execution patterns
- Access to unauthorized data categories
- Bypassed permission checks
- Malformed audit entries

#### Response Procedure
1. **Immediate Containment**
   ```python
   # Block suspicious prompts
   from ai_access_layer.services.query_processor import QueryProcessor
   QueryProcessor.add_prompt_filter("<suspicious_pattern>")
   ```

2. **Pattern Analysis**
   - Review prompt sanitization logs
   - Identify injection techniques used
   - Update prompt filters

3. **System Hardening**
   - Implement additional input validation
   - Add behavioral analysis
   - Deploy updated AI models

### 3. Data Leakage Incident

#### Detection
- Field masking failures
- Unauthorized data access
- Export of sensitive information
- Audit log anomalies

#### Response
1. **Data Assessment**
   ```sql
   -- Identify potentially exposed records
   SELECT DISTINCT record_id, table_name
   FROM ai_access_layer_aiactionledger
   WHERE field_masking_applied::text LIKE '%failed%'
      OR policy_violations IS NOT NULL;
   ```

2. **Impact Analysis**
   - Determine data sensitivity level
   - Assess regulatory compliance impact
   - Calculate breach notification requirements

3. **Containment and Notification**
   - Notify affected individuals
   - Report to regulatory authorities
   - Implement additional controls

## Access Review Procedures

### Quarterly Access Review

#### Preparation (Week 1-2)
1. **Gather Access Data**
   ```sql
   -- Generate access report
   SELECT u.username, u.email, u.date_joined,
          COUNT(al.id) as total_sessions,
          COUNT(DISTINCT al.session_type) as session_types,
          MAX(al.started_at) as last_access
   FROM auth_user u
   LEFT JOIN ai_access_layer_aiactionledger al ON u.id = al.user_id
   WHERE u.is_active = true
   GROUP BY u.id, u.username, u.email, u.date_joined
   ORDER BY last_access DESC;
   ```

2. **Review Role Assignments**
   - Verify role accuracy
   - Check for privilege creep
   - Validate scope assignments

3. **Analyze Usage Patterns**
   - Identify dormant accounts
   - Review high-risk access patterns
   - Check for anomalous behavior

#### Review Meeting (Week 3)
1. **Manager Review**
   - Department heads review direct reports
   - Verify business justification
   - Approve or deny continued access

2. **Compliance Review**
   - Legal and compliance team review
   - Check regulatory requirements
   - Validate segregation of duties

3. **System Owner Approval**
   - Technical owners review system access
   - Verify technical controls
   - Approve security settings

#### Implementation (Week 4)
1. **Access Modifications**
   ```python
   # Update user roles and scopes
   from ai_access_layer.services.rbac_validator import RBACValidator
   rbac = RBACValidator()
   rbac.update_user_permissions(user_id, new_permissions)
   ```

2. **Notification**
   - Inform users of access changes
   - Provide training if needed
   - Update documentation

3. **Audit Documentation**
   - Record review decisions
   - Document exceptions
   - File compliance reports

### Emergency Access Review

#### Trigger Conditions
- Security incident response
- Regulatory compliance audit
- Significant organizational changes
- System compromise suspicion

#### Accelerated Timeline
- **Preparation**: 1-2 days
- **Review Meeting**: Within 1 week
- **Implementation**: Within 2 weeks

#### Additional Requirements
- Executive oversight required
- External auditor involvement if regulatory
- Enhanced documentation requirements

## System Maintenance Procedures

### Daily Operations

#### Health Checks
```bash
# Run automated health checks
python manage.py check_ai_access_layer_health

# Verify service availability
curl -f https://api.urbanhive.com/v1/ai/health

# Check queue depths
python manage.py check_queue_depths
```

#### Log Rotation
```bash
# Rotate application logs
logrotate -f /etc/logrotate.d/ai_access_layer

# Archive old audit logs
python manage.py archive_audit_logs --older-than=90days
```

#### Performance Monitoring
- Response time < 500ms (95th percentile)
- Error rate < 1%
- Queue depth < 1000 messages
- Cache hit rate > 85%

### Weekly Maintenance

#### Security Updates
```bash
# Update dependencies
pip install --upgrade -r requirements.txt

# Apply security patches
python manage.py migrate ai_access_layer

# Restart services
sudo systemctl restart ai-access-layer
```

#### Metric Validation
```python
# Validate metric calculations
from ai_access_layer.models import MetricsCatalog
for metric in MetricsCatalog.objects.filter(is_active=True):
    metric.validate_calculation()
```

#### Cache Management
```python
# Clean expired cache entries
from ai_access_layer.models import OfflineCache
OfflineCache.objects.filter(expires_at__lt=timezone.now()).delete()

# Optimize cache performance
OfflineCache.objects.optimize_cache_indexes()
```

### Monthly Maintenance

#### Comprehensive Testing
```bash
# Run full test suite
python manage.py test ai_access_layer --verbosity=2

# Load testing
python manage.py load_test_ai_access_layer --duration=300

# Security scanning
python manage.py security_scan --include-ai-access-layer
```

#### Audit Log Analysis
```sql
-- Analyze access patterns
SELECT DATE_TRUNC('day', started_at) as date,
       COUNT(*) as sessions,
       COUNT(DISTINCT user_id) as unique_users
FROM ai_access_layer_aiactionledger
WHERE started_at >= CURRENT_DATE - INTERVAL '30 days'
GROUP BY DATE_TRUNC('day', started_at)
ORDER BY date;
```

#### Performance Optimization
- Review and optimize slow queries
- Update cache strategies
- Scale infrastructure as needed

### Quarterly Maintenance

#### Comprehensive Review
1. **Architecture Review**
   - Assess scalability
   - Review security controls
   - Evaluate performance

2. **Compliance Audit**
   - GDPR compliance check
   - Access control validation
   - Audit log integrity verification

3. **Technology Refresh**
   - Update AI models
   - Upgrade dependencies
   - Modernize infrastructure

## Monitoring and Alerting

### Key Metrics to Monitor

#### Security Metrics
- Failed authentication attempts
- Permission violation events
- Unusual access patterns
- Prompt injection attempts

#### Performance Metrics
- API response times
- Error rates
- Queue processing times
- Cache hit rates

#### Business Metrics
- Active AI sessions per day
- Most used tools
- User satisfaction scores
- Access request approval times

### Alert Configuration

#### Critical Alerts (Immediate Response)
```
- Authentication failures > 5/minute
- Permission violations > 10/hour
- System errors > 5/minute
- Queue depth > 5000 messages
```

#### Warning Alerts (Response within 1 hour)
```
- Response time > 2 seconds (95th percentile)
- Error rate > 5%
- Cache miss rate > 50%
- Unusual user behavior detected
```

#### Info Alerts (Response within 24 hours)
```
- High privilege access granted
- New user role assignments
- System configuration changes
- Performance degradation trends
```

## Disaster Recovery

### Data Backup Strategy

#### Daily Backups
- AI Action Ledger (immutable, full backup)
- Query plans and templates
- RBAC configurations
- Metric definitions and snapshots

#### Weekly Backups
- Offline cache data (encrypted)
- User session data
- System configurations

#### Monthly Backups
- Full system snapshots
- Long-term audit archives

### Recovery Procedures

#### Ledger Corruption Recovery
1. Identify corruption extent
2. Restore from backup
3. Validate integrity using hash chains
4. Rebuild affected indexes
5. Notify compliance team

#### Configuration Loss Recovery
1. Restore RBAC policies from backup
2. Validate against business rules
3. Test access controls
4. Update user notifications

#### Full System Recovery
1. Restore from latest backup
2. Validate data integrity
3. Test all functionality
4. Gradual user enablement

## Training and Awareness

### User Training Requirements

#### New User Onboarding
- AI Access Layer overview
- Permitted use cases
- Data handling responsibilities
- Incident reporting procedures

#### Annual Refresher Training
- Security awareness
- Access control updates
- New feature training
- Compliance requirements

### Administrator Training

#### Technical Training
- System architecture
- Configuration management
- Incident response
- Audit procedures

#### Process Training
- Access review procedures
- Change management
- Compliance reporting
- Stakeholder communication

## Compliance and Reporting

### Regulatory Compliance

#### GDPR Compliance
- Data minimization enforcement
- Consent management integration
- Right to erasure procedures
- Breach notification protocols

#### Industry Compliance
- Financial data handling (if applicable)
- Healthcare data protection (if applicable)
- Cross-border data transfer rules

### Reporting Requirements

#### Monthly Reports
- Access review summary
- Incident reports
- Performance metrics
- Compliance status

#### Quarterly Reports
- Comprehensive access analysis
- Threat intelligence updates
- System improvement recommendations

#### Annual Reports
- Full compliance audit
- Risk assessment update
- Strategic roadmap updates

## Emergency Contacts

### Technical Support
- **Primary**: DevOps Team - devops@urbanhive.com - +254 700 000 001
- **Secondary**: Security Team - security@urbanhive.com - +254 700 000 002
- **Escalation**: CTO - cto@urbanhive.com - +254 700 000 003

### Business Stakeholders
- **Legal/Compliance**: legal@urbanhive.com - +254 700 000 004
- **Risk Management**: risk@urbanhive.com - +254 700 000 005
- **Executive Team**: executives@urbanhive.com - +254 700 000 006

### External Partners
- **Security Vendor**: vendor@security.com - +1 555 000 0001
- **Compliance Consultant**: consultant@compliance.com - +1 555 000 0002

## Runbook Maintenance

### Review Schedule
- **Monthly**: Update contact information and procedures
- **Quarterly**: Comprehensive runbook review and updates
- **Annually**: Full rewrite incorporating lessons learned

### Change Management
1. Document proposed changes
2. Review impact assessment
3. Test in staging environment
4. Update training materials
5. Communicate changes to stakeholders
6. Deploy to production with rollback plan

### Version Control
- Maintain version history
- Track change approvals
- Archive obsolete versions
- Ensure accessibility during incidents
