# Meta Connector Operations Runbook

## Overview

This runbook provides operational procedures for managing the Meta connector in the UrbanHive real estate management system. The connector enables server-to-server integration with Meta's Marketing API for Facebook and Instagram advertising operations.

## Roles and Responsibilities

### Admin 1 and Admin 2
- **Token Management**: Create, rotate, and revoke Meta system user access tokens
- **Asset Assignment**: Connect and manage Meta business portfolio assets (Ad Accounts, Pages, Instagram accounts, Pixels, Datasets)
- **High-Risk Approvals**: Approve marketing jobs with significant budget changes or broad targeting
- **Security Monitoring**: Monitor token expiry, access patterns, and security alerts

### Marketing Users
- **Content Roles** (ContentCreator): Create and edit marketing job drafts
- **Review Roles** (Reviewer): Submit jobs for approval and review basic campaigns
- **Publishing Roles** (Publisher): Execute approved marketing jobs
- **Analysis Roles** (Analyst): Access insights and performance data

### System Administrators
- **Infrastructure**: Monitor system health, queues, and error rates
- **Integration**: Manage API endpoints, rate limiting, and retry configurations
- **Compliance**: Ensure GDPR compliance and data minimization

## Token Management

### Initial Token Setup

1. **Meta Business Manager Setup**
   - Create Business Portfolio in Meta Business Manager
   - Assign Admin 1 and Admin 2 as portfolio admins
   - Create System User with "Manage ads" permissions
   - Assign required assets to System User:
     - Ad Accounts
     - Facebook Pages
     - Instagram Business Accounts
     - Pixels
     - Conversion Datasets

2. **UrbanHive Token Registration**
   ```bash
   # Run management command to set up permissions
   python manage.py setup_marketing_permissions

   # Create initial token registry entry
   # Use admin interface or API to create MetaTokenRegistry
   POST /api/v1/marketing/tokens/
   {
     "vault_key_id": "meta_system_token_001",
     "token_type": "SYSTEM_USER",
     "business_portfolio_id": "123456789",
     "expires_at": "2025-06-01T00:00:00Z",
     "scopes": ["ads_management", "pages_read_engagement", "instagram_basic", "instagram_content_publish"],
     "is_active": true
   }
   ```

3. **Vault Configuration**
   - Store actual token in secure vault (HashiCorp Vault, AWS Secrets Manager, etc.)
   - Ensure vault key matches `vault_key_id` in registry

### Token Rotation Procedure

**Frequency**: Every 60 days or immediately upon suspected compromise

**Required**: Admin 1 + Admin 2 dual approval

1. **Initiate Rotation**
   ```bash
   # Check current token status
   GET /api/v1/marketing/tokens/validate_token/
   {
     "vault_key_id": "meta_system_token_001"
   }
   ```

2. **Generate New Token in Meta**
   - Login to Meta Business Manager as Admin 1
   - Navigate to Business Settings > System Users
   - Generate new access token with same permissions
   - Record new token expiry date

3. **Dual Control Approval**
   - Admin 1 initiates rotation request
   - Admin 2 must approve via separate session
   ```bash
   POST /api/v1/marketing/tokens/rotate_token/
   {
     "vault_key_id": "meta_system_token_001",
     "new_token": "EAAG...",  # New token from Meta
     "approval_code": "ADMIN2_APPROVAL_CODE"
   }
   ```

4. **Update Vault**
   - Store new token in vault under same key
   - Old token becomes invalid automatically

5. **Verification**
   ```bash
   # Test new token
   GET /api/v1/marketing/tokens/validate_token/
   {
     "vault_key_id": "meta_system_token_001"
   }

   # Should return valid status
   ```

### Token Revocation

**Trigger**: Security incident, employee termination, suspected compromise

1. **Immediate Revocation**
   ```bash
   POST /api/v1/marketing/tokens/revoke_token/
   {
     "vault_key_id": "meta_system_token_001"
   }
   ```

2. **Meta Business Manager**
   - Login to Business Manager
   - Revoke system user token
   - Reassign assets if needed

3. **System Impact Assessment**
   - Check active jobs that may fail
   - Notify marketing team of service interruption
   - Monitor error rates and queue depths

## Asset Management

### Connecting New Assets

1. **Meta Business Manager**
   - Assign new asset to Business Portfolio
   - Grant System User access to asset

2. **UrbanHive Registration**
   ```bash
   POST /api/v1/marketing/assets/connect_asset/
   {
     "business_portfolio_id": "123456789",
     "asset_type": "AD_ACCOUNT",
     "asset_id": "123456789012345",
     "asset_name": "New Ad Account",
     "metadata": {
       "currency": "USD",
       "timezone": "America/New_York"
     }
   }
   ```

3. **Verification**
   ```bash
   GET /api/v1/marketing/assets/
   # Should list the new asset
   ```

### Asset Access Review

**Frequency**: Monthly

1. **List All Assets**
   ```bash
   GET /api/v1/marketing/assets/
   ```

2. **Verify Meta Permissions**
   - Login to Business Manager
   - Confirm System User has access to all listed assets
   - Check for any unassigned assets

3. **Audit Report**
   - Document asset ownership
   - Review access patterns
   - Update asset registry if needed

## Job Management

### Creating Marketing Jobs

1. **Draft Creation**
   ```bash
   POST /api/v1/marketing/jobs/
   {
     "job_type": "CAMPAIGN_CREATE",
     "job_data": {
       "campaign_name": "Spring Property Campaign",
       "objective": "CONVERSIONS",
       "budget": 1000.00,
       "business_portfolio_id": "123456789"
     },
     "human_summary": "Launch Q2 property marketing campaign",
     "listing_id": "uuid",
     "project_id": "uuid"
   }
   ```

2. **Edit Draft**
   ```bash
   PUT /api/v1/marketing/jobs/{id}/
   {
     "job_data": { ... updated data ... }
   }
   ```

3. **Submit for Review**
   ```bash
   POST /api/v1/marketing/jobs/{id}/submit_for_review/
   {
     "comments": "Ready for review"
   }
   ```

### Approval Workflow

1. **Review Pending Jobs**
   ```bash
   GET /api/v1/marketing/jobs/?status=REVIEW
   ```

2. **Approve/Reject**
   ```bash
   POST /api/v1/marketing/jobs/{id}/approve/
   {
     "comments": "Approved for execution"
   }

   # Or reject
   POST /api/v1/marketing/jobs/{id}/reject/
   {
     "comments": "Budget too high"
   }
   ```

3. **Execute Approved Jobs**
   ```bash
   POST /api/v1/marketing/jobs/{id}/execute/
   # Returns task_id for tracking
   ```

### Emergency Operations

#### Pause Campaign
```bash
POST /api/v1/marketing/jobs/{id}/pause/
# Creates new pause job that needs approval
```

#### Cancel Job
```bash
POST /api/v1/marketing/jobs/{id}/cancel/
# Immediately cancels if not executed
```

## Monitoring and Alerting

### Key Metrics to Monitor

- **Job Throughput**: Jobs processed per minute
- **Execution Success Rate**: Percentage of jobs completing successfully
- **API Latency**: Response times for Meta API calls
- **Rate Limit Events**: Number of rate limit hits
- **Queue Depths**: Pending jobs in Celery queues
- **Token Expiry**: Days until token expiration

### Alert Conditions

- Token expires in < 7 days
- Execution failure rate > 5%
- Queue depth > 100 jobs
- API rate limits exceeded > 10 times/hour
- Unauthorized access attempts

### Log Locations

- **Application Logs**: `/var/log/urbanhive/marketing/`
- **API Logs**: Integration layer request/response logs
- **Audit Logs**: All user actions and system events
- **Error Logs**: Failed executions and exceptions

## Incident Response

### Execution Failures

1. **Detection**
   - Monitor error rates and alert thresholds
   - Check Celery task states

2. **Initial Assessment**
   ```bash
   # Check failed executions
   SELECT * FROM connector_execution_log
   WHERE status = 'FAILED'
   AND created_at > NOW() - INTERVAL '1 hour';

   # Check queue status
   celery inspect active
   celery inspect stats
   ```

3. **Root Cause Analysis**
   - Review error messages in execution logs
   - Check Meta API status page
   - Verify token validity
   - Check rate limiting status

4. **Recovery Actions**
   - **Token Issues**: Rotate token following procedure above
   - **Rate Limiting**: Wait for reset or reduce job frequency
   - **API Changes**: Update connector code for API changes
   - **Transient Errors**: Clear queues and retry failed jobs

### Dead Letter Queue Handling

1. **Check DLQ Depth**
   ```bash
   # Monitor dead letter queue
   celery inspect stats | grep dead
   ```

2. **Replay Failed Messages**
   ```bash
   # Manual replay of specific jobs
   python manage.py shell
   >>> from marketing.tasks import execute_marketing_job_task
   >>> execute_marketing_job_task.apply_async(args=['job_id'])
   ```

3. **Bulk Replay**
   ```bash
   # For systemic issues, replay all failed jobs
   # Use admin interface or custom script
   ```

### Data Recovery

1. **Audit Trail Recovery**
   - All actions logged in `marketing_audit_event`
   - Payloads logged in `connector_payload_log`
   - Execution history in `connector_execution_log`

2. **State Reconciliation**
   ```bash
   # Compare local state with Meta API state
   python manage.py marketing_reconcile_meta_state
   ```

## Conversion Uploads

### Batch Upload Process

1. **Create Upload Batch**
   ```bash
   POST /api/v1/marketing/conversions/upload/
   {
     "dataset_id": "123456789012345",
     "events": [
       {
         "event_name": "Purchase",
         "event_time": 1640995200,
         "user_data": {
           "em": "hashed_email",
           "ph": "hashed_phone"
         },
         "custom_data": {
           "value": 50000.00,
           "currency": "USD"
         }
       }
     ]
   }
   ```

2. **Monitor Upload Status**
   ```bash
   GET /api/v1/marketing/conversions/status/?batch_id=conv_batch_001
   ```

3. **Handle Failures**
   - Review error details in batch record
   - Correct data issues
   - Resubmit failed events

### Consent and Compliance

1. **Check User Consent**
   ```sql
   SELECT * FROM consent_consent
   WHERE user_id = ?
   AND consent_type = 'analytics'
   AND status = 'granted';
   ```

2. **Data Minimization**
   - Hash all PII before upload
   - Only upload consented users
   - Regular consent audits

## Performance Tuning

### Rate Limiting Configuration

```python
# In settings.py
META_RATE_LIMIT_REQUESTS = 200  # per hour
META_RATE_LIMIT_WINDOW = 3600   # seconds
```

### Queue Optimization

- **Worker Count**: Scale based on job volume
- **Prefetch Settings**: Adjust based on API latency
- **Retry Policies**: Configure per job type

### Database Optimization

- **Indexes**: Monitor slow queries
- **Partitioning**: For large audit tables
- **Archiving**: Move old logs to cold storage

## Backup and Recovery

### Data Backup

- **Database**: Daily snapshots of all marketing tables
- **Vault**: Encrypted backups of token data
- **Logs**: Compressed log archives for 90 days

### Disaster Recovery

1. **Service Failure**
   - Restart Celery workers
   - Check database connectivity
   - Verify vault access

2. **Data Loss**
   - Restore from latest backup
   - Reconcile state with Meta APIs
   - Notify affected users

3. **Security Breach**
   - Immediately revoke all tokens
   - Change vault credentials
   - Conduct full security audit
   - Notify Meta support

## Compliance and Auditing

### Access Reviews

**Frequency**: Quarterly

1. **User Access Review**
   - Verify all marketing users have appropriate roles
   - Remove access for departed employees
   - Confirm dual control for admin functions

2. **Token and Asset Audit**
   - Review all active tokens and assets
   - Confirm Meta permissions match local registry
   - Document any discrepancies

### GDPR Compliance

- **Data Minimization**: Only store necessary audit data
- **Consent Verification**: Check consent before conversion uploads
- **Right to Erasure**: Implement data deletion procedures
- **Audit Logging**: Complete trail of all data processing

### SOX Compliance

- **Approval Workflows**: Documented dual approval processes
- **Audit Trails**: Immutable logs of all financial impacts
- **Access Controls**: Role-based restrictions on sensitive operations

This runbook should be reviewed and updated quarterly or after significant system changes.
