# Consent Expiration and Renewal Setup Guide

This guide explains the automatic consent expiration system that expires old consents and sends renewal emails.

## Overview

The consent expiration system:
- Automatically expires consents older than 12 months (configurable)
- Sends renewal request emails to affected users
- Runs daily via Celery Beat
- Can be run manually via management command
- Supports dry-run mode for testing

## How It Works

### Automatic Expiration Process

1. **Find Expired Consents**: Queries for consents that are:
   - Status is "granted" (active)
   - Original timestamp is older than expiration period (default: 12 months)
   - OR `expires_at` date has passed
   - Not already marked as "expired"

2. **Mark as Expired**: Updates consent status to "expired" and sets `expires_at` if not already set

3. **Send Renewal Emails**: Groups consents by user and sends one email per user with:
   - List of expired consents
   - Renewal links for each consent type
   - Link to manage all consents

### Email Content

The renewal email includes:
- Clear indication that consent(s) have expired
- List of expired consent types with original grant dates
- Individual renewal buttons for each consent type
- Link to manage all consents
- Explanation of why renewal is required (compliance)

## Configuration

### Environment Variables

Add to `.env`:

```bash
# Consent expiration period (in months, default: 12)
CONSENT_EXPIRATION_MONTHS=12

# Frontend URL for renewal links (required for emails)
FRONTEND_URL=https://yourdomain.com

# SendGrid configuration (for sending emails)
SENDGRID_API_KEY=your-sendgrid-api-key
SENDGRID_FROM_EMAIL=noreply@yourdomain.com
SENDGRID_FROM_NAME=Your Company Name
```

### Settings

Located in `marketing_site/settings/base.py`:

```python
CONSENT_EXPIRATION_MONTHS = 12  # Months after which to expire
FRONTEND_URL = "http://localhost:3000"  # Frontend URL for renewal links
```

## Usage

### Automatic (Celery Beat)

The task runs automatically daily at 9:00 AM (configurable).

To start Celery Beat:

```bash
celery -A marketing_site beat -l info
```

### Manual Execution

#### Synchronous (Blocking)

```bash
# Run with default settings (12 months)
python manage.py expire_consents

# Run with custom expiration period
python manage.py expire_consents --months 6

# Dry run (no changes, just show what would happen)
python manage.py expire_consents --dry-run
```

#### Asynchronous (Celery Task)

```bash
# Queue as Celery task
python manage.py expire_consents --async
```

### Programmatic Usage

```python
from consent.tasks import expire_old_consents_and_send_renewal_task

# Run synchronously
result = expire_old_consents_and_send_renewal_task(
    expiration_months=12,
    dry_run=False
)

# Run asynchronously
task = expire_old_consents_and_send_renewal_task.delay(
    expiration_months=12,
    dry_run=False
)
```

## Scheduling

### Default Schedule

The task is scheduled to run **daily at 9:00 AM** in `marketing_site/celery.py`:

```python
"expire-old-consents-and-send-renewal": {
    "task": "consent.expire_old_consents_and_send_renewal",
    "schedule": crontab(hour=9, minute=0),  # Daily at 9:00 AM
}
```

### Custom Schedule

Modify in `marketing_site/celery.py`:

```python
# Run weekly on Mondays at 9 AM
"expire-old-consents-and-send-renewal": {
    "task": "consent.expire_old_consents_and_send_renewal",
    "schedule": crontab(hour=9, minute=0, day_of_week=1),
}

# Run monthly on the 1st at 9 AM
"expire-old-consents-and-send-renewal": {
    "task": "consent.expire_old_consents_and_send_renewal",
    "schedule": crontab(hour=9, minute=0, day_of_month=1),
}
```

## Email Template

### Renewal Email Structure

- **Subject**: "Your Consent Has Expired - Renewal Required" (single) or "Your X Consents Have Expired - Renewal Required" (multiple)
- **HTML Content**: Professional email with renewal buttons
- **Plain Text**: Fallback for email clients that don't support HTML
- **Renewal Links**: Individual links for each expired consent type

### Renewal URL Format

- Individual consent: `{FRONTEND_URL}/consent/renewal?type={consent_type}`
- All consents: `{FRONTEND_URL}/consent/renewal`

## Task Results

### Success Response

```python
{
    "status": "completed",
    "message": "Expired 15 consent(s), sent 10 email(s)",
    "expired_count": 15,
    "emails_sent": 10,
    "emails_failed": 0,
    "dry_run": False,
}
```

### Example Output

```
Starting consent expiration task (expiration_months=12, dry_run=False)
Found 15 consent(s) to expire
Renewal email sent successfully to user@example.com for 2 expired consent(s)
Consent expiration task completed: {'status': 'completed', 'expired_count': 15, 'emails_sent': 10, 'emails_failed': 0}
```

## Testing

### Dry Run Mode

Test without making changes:

```bash
python manage.py expire_consents --dry-run
```

Output shows:
- Number of consents that would be expired
- Users who would receive emails
- Which consent types would be included

### Manual Testing

1. **Create test consent older than 12 months**:
   ```python
   from django.utils import timezone
   from datetime import timedelta
   from consent.models import Consent
   from accounts.models import CustomUser
   
   user = CustomUser.objects.first()
   old_date = timezone.now() - timedelta(days=365)
   
   consent = Consent.objects.create(
       user=user,
       consent_type="marketing",
       status="granted",
       timestamp=old_date
   )
   ```

2. **Run expiration**:
   ```bash
   python manage.py expire_consents --dry-run
   ```

3. **Verify email would be sent**

4. **Run for real**:
   ```bash
   python manage.py expire_consents
   ```

## Monitoring

### Check Task Status

```python
from celery.result import AsyncResult

task_id = "your-task-id"
result = AsyncResult(task_id)
print(result.state)  # PENDING, SUCCESS, FAILURE
print(result.get())  # Get result
```

### Logs

Monitor Celery logs:

```bash
tail -f celery_worker.log
```

Look for:
- `Starting consent expiration task`
- `Found X consent(s) to expire`
- `Renewal email sent successfully`
- `Consent expiration task completed`

## Edge Cases

### User Has No Email

- Consents are still expired
- No email is sent
- Warning is logged

### Multiple Expired Consents per User

- All consents for a user are grouped
- One email is sent with all expired consents listed
- Individual renewal buttons for each type

### Already Expired Consents

- Task skips consents already marked as "expired"
- Only processes "granted" consents

### Email Sending Failure

- Task continues processing other users
- Failed emails are logged
- Failed count is included in results
- Consents are still expired (even if email fails)

## Best Practices

### 1. Expiration Period

- **12 months** is standard for most consent types
- Consider shorter periods (6 months) for sensitive data processing
- Consider longer periods (24 months) for basic marketing consent

### 2. Email Timing

- Send emails during business hours (9 AM - 5 PM)
- Consider user timezone for international users
- Send reminder emails if no response after X days

### 3. Testing

- Always test with `--dry-run` first
- Test email templates before production
- Verify renewal links work correctly

### 4. Monitoring

- Monitor email delivery rates
- Track consent renewal rates
- Alert on high failure rates

### 5. Compliance

- Ensure expiration aligns with regulations (GDPR, CCPA)
- Document expiration process
- Keep audit trail of expirations

## Renewal URL Implementation

Your frontend should handle renewal URLs:

### Example Route

```javascript
// React example
<Route path="/consent/renewal" component={ConsentRenewalPage} />
```

### Renewal Page Example

```javascript
const ConsentRenewalPage = () => {
  const [consentType] = useSearchParams().get('type');
  
  const handleRenew = async () => {
    await fetch('/api/consent/', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`,
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        consent_type: consentType,
        decision: 'accept'
      })
    });
  };
  
  return (
    <div>
      <h1>Renew Consent</h1>
      <button onClick={handleRenew}>Renew {consentType} Consent</button>
    </div>
  );
};
```

## Troubleshooting

### No Consents Expired

**Possible causes**:
- No consents older than expiration period
- All consents already expired
- Expiration period too long

**Solution**: Check database directly:
```python
from consent.models import Consent
from django.utils import timezone
from datetime import timedelta

cutoff = timezone.now() - timedelta(days=365)
old_consents = Consent.objects.filter(
    status="granted",
    timestamp__lt=cutoff
)
print(f"Found {old_consents.count()} consents older than 12 months")
```

### Emails Not Sending

**Possible causes**:
- SendGrid API key not configured
- Invalid user emails
- Email service errors

**Solution**:
1. Check `SENDGRID_API_KEY` is set
2. Verify user emails are valid
3. Check Celery/email service logs
4. Test email service directly

### Task Not Running

**Possible causes**:
- Celery Beat not running
- Task not in beat schedule
- Incorrect task name

**Solution**:
1. Check Celery Beat is running: `celery -A marketing_site beat`
2. Verify task in `celery.py` beat_schedule
3. Check task name matches exactly

## Additional Tasks

### Send Individual Reminder

Send reminder to a specific user:

```python
from consent.tasks import send_consent_renewal_reminder_task

# Send reminder
task = send_consent_renewal_reminder_task.delay(
    user_id=123,
    consent_type="marketing"  # Optional
)
```

## Integration with Frontend

### Renewal Link Handling

When users click renewal links:

1. Frontend shows renewal form
2. User accepts/rejects consent
3. Frontend calls API: `POST /api/consent/`
4. API creates new consent record with "granted" status

### Consent Status Check

Frontend can check consent status:

```javascript
// Check if user has active consent
const checkConsent = async (type) => {
  const response = await fetch(`/api/consent/${type}/active/`, {
    headers: {
      'Authorization': `Bearer ${token}`
    }
  });
  const data = await response.json();
  return data.has_active_consent;
};
```

## Compliance Notes

### GDPR Compliance

- Consent expiration aligns with GDPR requirements for periodic renewal
- Users maintain control over their data
- Clear communication about expiration and renewal

### CCPA Compliance

- Similar principles apply
- Users can renew or revoke consent
- Transparent process documented

## Additional Resources

- [GDPR Consent Requirements](https://gdpr.eu/consent/)
- [CCPA Consent Requirements](https://oag.ca.gov/privacy/ccpa)
- [Celery Periodic Tasks](https://docs.celeryproject.org/en/stable/userguide/periodic-tasks.html)

