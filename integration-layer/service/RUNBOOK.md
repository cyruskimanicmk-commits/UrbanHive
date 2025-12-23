# Integration Layer Runbook

## Health Checks

### Liveness Probe
```bash
curl https://api.urbanhive.com/healthz/
```
Expected: `{"status": "healthy"}`

### Readiness Probe
```bash
curl https://api.urbanhive.com/healthz/ready/
```
Expected: `{"status": "ready"}`

## Common Issues and Solutions

### 1. Database Connection Failure

**Symptoms:**
- Readiness probe fails
- 503 errors on API endpoints
- Database connection errors in logs

**Solution:**
```bash
# Check database status
psql -h $DB_HOST -U $DB_USER -d $DB_NAME -c "SELECT 1"

# Restart database if needed
sudo systemctl restart postgresql

# Check connection pool
# Review Django database settings
```

### 2. Celery Worker Not Processing Tasks

**Symptoms:**
- Tasks queued but not processed
- Leads not syncing to Zoho
- Events not forwarding

**Solution:**
```bash
# Check Celery worker status
celery -A config inspect active

# Restart Celery worker
sudo systemctl restart celery-worker

# Check Redis connection
redis-cli ping

# Check task queue
celery -A config inspect reserved
```

### 3. OAuth Token Expired

**Symptoms:**
- Connector errors: "OAuth token not available or expired"
- Sync failures to external services

**Solution:**
```bash
# Check token expiration
python manage.py shell
>>> from core.models.oauth import OAuthToken
>>> token = OAuthToken.objects.filter(provider='zoho').first()
>>> print(token.is_expired)

# Refresh token manually (if refresh token available)
# Or re-authenticate via OAuth flow
```

### 4. Webhook Signature Verification Failing

**Symptoms:**
- 401 errors on webhook endpoints
- Webhooks not processing

**Solution:**
```bash
# Verify webhook secret matches
echo $WEBHOOK_SECRET_ZOHO

# Check signature calculation
# Compare with Zoho webhook signature

# Update secret if needed
# Restart application
```

### 5. High Queue Depth

**Symptoms:**
- Tasks backing up in queue
- Slow processing

**Solution:**
```bash
# Check queue depth
celery -A config inspect reserved

# Scale workers
# Add more Celery worker processes

# Check for stuck tasks
celery -A config inspect active_queues
```

### 6. Outbox Messages Not Processing

**Symptoms:**
- Events not being dispatched
- Outbox table growing

**Solution:**
```bash
# Check outbox status
python manage.py shell
>>> from core.models.outbox import OutboxMessage
>>> OutboxMessage.objects.filter(status='pending').count()

# Manually trigger processing
python manage.py shell
>>> from integration_queue.tasks import process_outbox_messages
>>> process_outbox_messages()

# Check Celery beat schedule
celery -A config beat --loglevel=info
```

## Monitoring

### Key Metrics
- API request rate and latency
- Celery queue depth
- Database connection pool usage
- Error rates by endpoint
- Sync success/failure rates

### Alerts
- API error rate > 1%
- Queue depth > 1000
- Database connection failures
- OAuth token expiration warnings
- Webhook processing failures

## Backup and Recovery

### Database Backup
```bash
# Daily backup
pg_dump -h $DB_HOST -U $DB_USER $DB_NAME > backup_$(date +%Y%m%d).sql

# Restore
psql -h $DB_HOST -U $DB_USER $DB_NAME < backup_20240115.sql
```

### OAuth Tokens
- Tokens encrypted at rest
- Backup encryption key securely
- Store in secret management system

## Scaling

### Horizontal Scaling
- Add more API server instances behind load balancer
- Add more Celery workers for async processing
- Use database read replicas for analytics queries

### Vertical Scaling
- Increase database connection pool
- Increase Redis memory for queue
- Increase worker concurrency

## Deployment

### Pre-deployment Checklist
- [ ] Database migrations applied
- [ ] Environment variables set
- [ ] OAuth tokens configured
- [ ] Webhook secrets configured
- [ ] Health checks passing

### Deployment Steps
1. Run database migrations
2. Deploy new code
3. Restart services
4. Verify health checks
5. Monitor error rates

### Rollback
1. Revert to previous code version
2. Restart services
3. Verify functionality
4. Check for data consistency





