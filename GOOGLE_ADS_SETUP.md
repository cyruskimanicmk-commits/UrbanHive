# Google Ads Conversion Tracking Setup

This guide explains how to set up and use Google Ads offline conversion tracking for converted leads.

## Overview

The Google Ads conversion tracking system sends offline conversions to Google Ads API when leads are marked as "converted". It matches conversions by GCLID (Google Click ID), allowing you to attribute conversions back to specific Google Ads clicks.

## Features

- **Automatic Conversion Upload**: Sends conversions when leads are marked as "converted"
- **GCLID Matching**: Matches conversions to Google Ads clicks using GCLID
- **Batch Processing**: Processes multiple conversions efficiently
- **Error Handling**: Tracks errors and allows retry
- **Celery Integration**: Scheduled hourly sync task
- **Django Signal Integration**: Automatic upload when status changes

## Prerequisites

### 1. Google Ads Account

- Active Google Ads account
- Access to Google Ads API

### 2. Google Cloud Project

- Create a Google Cloud Project
- Enable Google Ads API
- Create OAuth2 credentials

### 3. Google Ads Conversion Action

1. Go to Google Ads > Tools & Settings > Conversions
2. Click "+" to create a new conversion action
3. Select "Import" > "Other data sources or CRMs"
4. Choose "Offline conversion import"
5. Set up conversion action details
6. Copy the **Conversion Action ID**

### 4. Google Ads Developer Token

1. Go to Google Ads > Tools & Settings > API Center
2. Apply for API access (if not already done)
3. Copy your **Developer Token**

## Setup Instructions

### 1. Install Dependencies

```bash
pip install google-ads==23.0.0
```

### 2. Set Up OAuth2 Credentials

#### Option A: Service Account (Recommended for Server-to-Server)

1. Go to Google Cloud Console > APIs & Services > Credentials
2. Create Service Account
3. Download JSON key file
4. Grant Google Ads API access to service account
5. Use service account credentials

#### Option B: OAuth2 User Credentials

1. Go to Google Cloud Console > APIs & Services > Credentials
2. Create OAuth2 Client ID
3. Download credentials
4. Get refresh token using OAuth2 flow

### 3. Configure Environment Variables

Add to your `.env` file:

```bash
# Google Ads Customer ID (10-digit number without dashes)
GOOGLE_ADS_CUSTOMER_ID=1234567890

# Conversion Action ID
GOOGLE_ADS_CONVERSION_ACTION_ID=123456789

# Developer Token
GOOGLE_ADS_DEVELOPER_TOKEN=your_developer_token

# OAuth2 Credentials
GOOGLE_ADS_CLIENT_ID=your_client_id.apps.googleusercontent.com
GOOGLE_ADS_CLIENT_SECRET=your_client_secret
GOOGLE_ADS_REFRESH_TOKEN=your_refresh_token
```

### 4. Database Migration

Add GCLID field to Lead model:

```bash
python manage.py makemigrations leads
python manage.py migrate leads
```

## Usage

### Automatic Conversion Upload

Conversions are automatically sent when:

1. **Lead status changes to "converted"** (via Django signal)
2. **Scheduled hourly task** (via Celery Beat)
3. **Manual trigger** (via management command or function call)

### Manual Conversion Upload

#### Via Django Shell

```python
from leads.services.google_ads_conversion import send_conversion_to_google_ads, send_converted_leads_to_google_ads
from leads.models import Lead

# Send conversion for a specific lead
lead = Lead.objects.get(id=123)
send_conversion_to_google_ads(lead=lead, conversion_value=99.99)

# Send all converted leads
results = send_converted_leads_to_google_ads(batch_size=100)
print(f"Sent {results['successful']} conversions")
```

#### Via Celery Task

```python
from leads.tasks import send_google_ads_conversions_task

# Send conversions (default batch size: 50)
result = send_google_ads_conversions_task.delay()

# With custom batch size
result = send_google_ads_conversions_task.delay(batch_size=100)

# Force resend (even if already sent)
result = send_google_ads_conversions_task.delay(force_resend=True)
```

### Scheduled Automatic Sync

The system automatically sends conversions every hour via Celery Beat. Configure in `marketing_site/celery.py`:

```python
app.conf.beat_schedule = {
    "send-google-ads-conversions-hourly": {
        "task": "leads.send_google_ads_conversions",
        "schedule": crontab(minute=0),  # Every hour
    },
}
```

## Lead Model Fields

### New Fields Added

- **`gclid`**: Google Click ID (stored from UTM parameters or tracking URLs)
- **`synced_to_google_ads`**: Boolean indicating if conversion was sent
- **`google_ads_converted_at`**: Timestamp when conversion was sent
- **`google_ads_conversion_error`**: Error message if upload failed

### Storing GCLID

Capture GCLID when leads are created. You can:

1. **From URL Parameters**: Extract `gclid` from query string
2. **From Form Submission**: Include GCLID in lead creation form
3. **From Tracking Scripts**: Capture via JavaScript and include in API request

Example:

```python
# When creating a lead
lead = Lead.objects.create(
    name="John Doe",
    email="john@example.com",
    gclid=request.GET.get("gclid"),  # From URL
    lead_source="website",
)
```

## Conversion Data

### Required Data

- **GCLID**: Google Click ID (must be present)
- **Conversion DateTime**: When conversion occurred (uses lead's `updated_at` or current time)
- **Status**: Lead must be in "converted" status

### Optional Data

- **Conversion Value**: Monetary value of conversion
- **Currency Code**: Currency (default: USD)
- **Order ID**: Unique order/transaction ID

### Example

```python
from leads.services.google_ads_conversion import send_conversion_to_google_ads

lead = Lead.objects.get(id=123)

# Send with conversion value
send_conversion_to_google_ads(
    lead=lead,
    conversion_value=199.99,
    currency_code="USD",
    order_id="ORDER-12345",
)
```

## API Service

### GoogleAdsService

The `GoogleAdsService` class handles Google Ads API interactions:

```python
from leads.services.google_ads_service import GoogleAdsService

service = GoogleAdsService()

# Upload single conversion
success, conversion_action_id, error = service.upload_click_conversion(
    gclid="EAIaIQobChMI...",
    conversion_datetime=datetime.now(),
    conversion_value=99.99,
    currency_code="USD",
    order_id="ORDER-123",
)
```

### Batch Upload

```python
conversions = [
    {
        "gclid": "gclid1",
        "conversion_datetime": datetime.now(),
        "conversion_value": 99.99,
        "currency_code": "USD",
        "order_id": "ORDER-1",
    },
    # ... more conversions
]

successful, failed, errors = service.upload_click_conversions_batch(conversions)
```

## Monitoring

### Django Admin

View conversion status in Django admin:

- Navigate to **Leads**
- Filter by `synced_to_google_ads` to see sent/pending
- Check `google_ads_conversion_error` for errors
- View `google_ads_converted_at` for timestamp

### Logs

Check application logs for:

- Conversion upload attempts
- Success/failure messages
- Error details

```bash
# View Celery logs
docker-compose logs -f celery_worker

# Or in Django logs
tail -f logs/django.log | grep "Google Ads"
```

### Manual Status Check

```python
from leads.models import Lead

# Check conversion status
converted_leads = Lead.objects.filter(status="converted", gclid__isnull=False)
sent_count = converted_leads.filter(synced_to_google_ads=True).count()
pending_count = converted_leads.filter(synced_to_google_ads=False).count()

print(f"Sent: {sent_count}, Pending: {pending_count}")
```

## Troubleshooting

### "Google Ads client not initialized"

**Cause**: Missing or invalid credentials

**Solution**:
1. Verify all environment variables are set
2. Check OAuth2 credentials are valid
3. Ensure developer token is active

### "GCLID is required"

**Cause**: Lead doesn't have GCLID stored

**Solution**:
1. Ensure GCLID is captured when lead is created
2. Check URL parameters for `gclid`
3. Verify tracking implementation

### "Conversion Action ID not configured"

**Cause**: Missing `GOOGLE_ADS_CONVERSION_ACTION_ID`

**Solution**:
1. Create conversion action in Google Ads
2. Copy conversion action ID
3. Add to environment variables

### API Errors

**Common errors**:
- **Authentication failed**: Check OAuth2 credentials
- **Invalid customer ID**: Verify customer ID format (no dashes)
- **Conversion action not found**: Check conversion action ID
- **GCLID not found**: GCLID may be expired or invalid

**Solution**:
1. Check Google Ads API error messages in logs
2. Verify customer ID and conversion action ID
3. Ensure GCLID is valid and not expired
4. Check Google Ads account access permissions

## Best Practices

### 1. Capture GCLID Early

- Store GCLID when lead is first created
- Don't rely on session storage alone
- Include GCLID in all lead tracking

### 2. Send Conversions Promptly

- Use Django signals for immediate upload
- Scheduled tasks as backup
- Don't delay conversion uploads (affects attribution)

### 3. Monitor Errors

- Check `google_ads_conversion_error` regularly
- Set up alerts for high error rates
- Review failed conversions manually

### 4. Validate GCLIDs

- Ensure GCLIDs are valid format
- Don't send conversions for invalid GCLIDs
- Track GCLID validation errors

### 5. Handle Duplicates

- System prevents duplicate sends (unless `force_resend=True`)
- Use `synced_to_google_ads` flag
- Google Ads also deduplicates by order_id

## Security

### Credentials

- Store credentials in environment variables
- Never commit credentials to repository
- Rotate credentials regularly
- Use service accounts for production

### Data Privacy

- GCLID contains no PII
- Conversion data should comply with privacy policies
- Ensure GDPR compliance if applicable

## Performance

### Batch Processing

- Process conversions in batches (default: 50)
- Adjust batch size based on volume
- Use Celery for asynchronous processing

### API Limits

- Google Ads API has rate limits
- Batch uploads are more efficient
- Respect API quotas

## Additional Resources

- [Google Ads API Documentation](https://developers.google.com/google-ads/api/docs/start)
- [Offline Conversion Import](https://support.google.com/google-ads/answer/2998031)
- [Google Ads Python Client Library](https://github.com/googleads/google-ads-python)

## Support

For issues:
1. Check application logs
2. Review Google Ads API errors
3. Verify credentials and configuration
4. Consult Google Ads API documentation

