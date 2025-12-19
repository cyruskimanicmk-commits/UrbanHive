# Segment Integration Setup Guide

This guide explains how to set up and use Segment (or RudderStack) integration for sending lead events.

## Overview

The Segment integration automatically sends lead data to Segment HTTP API when leads are created. This enables:
- Real-time event tracking
- User profile building
- Data warehouse sync (via Segment)
- Marketing automation triggers
- Analytics and reporting

## Features

- **Automatic Event Tracking**: Sends "Lead Created" event when new leads are added
- **User Identification**: Sends identify events to build user profiles
- **Comprehensive Data**: Includes all lead fields, company, campaign, and tracking IDs
- **Error Handling**: Graceful error handling that doesn't block lead creation
- **RudderStack Compatible**: Works with both Segment and RudderStack (open-source alternative)

## Prerequisites

### Segment Account

1. **Create Segment Account** (if using Segment)
   - Go to https://segment.com
   - Create a free account or workspace

2. **Get Write Key**
   - Go to Segment Workspace > Settings > API Keys
   - Copy your **Write Key**

### RudderStack (Alternative)

If using RudderStack instead:

1. **Set up RudderStack Server**
   - Deploy RudderStack (self-hosted or cloud)
   - Get your RudderStack server URL

2. **Get Write Key**
   - Use RudderStack source write key

## Setup Instructions

### 1. Configure Environment Variables

Add to your `.env` file:

```bash
# Segment Write Key
SEGMENT_WRITE_KEY=your_write_key_here

# Segment API Endpoint (optional)
# Default: https://api.segment.io/v1
# For RudderStack: https://your-rudderstack-host.com/v1
SEGMENT_API_ENDPOINT=https://api.segment.io/v1
```

### 2. Segment Service

The `SegmentService` class handles:
- HTTP API calls to Segment
- Track events (user actions)
- Identify events (user traits)
- Batch event processing

### 3. Automatic Signal

The Django signal `send_lead_to_segment_on_creation` automatically:
- Triggers on lead creation
- Sends "Lead Created" track event
- Sends identify event (if email available)
- Handles errors gracefully

## Usage

### Automatic (Default)

Leads are automatically sent to Segment when created:

```python
# Create a lead - automatically sent to Segment
lead = Lead.objects.create(
    name="John Doe",
    email="john@example.com",
    lead_source="website",
    gclid="EAIaIQobChMI...",  # Optional
)
# Signal automatically sends to Segment
```

### Manual

#### Send Lead Event

```python
from leads.services.segment_lead_tracker import send_lead_to_segment

lead = Lead.objects.get(id=123)

# Send "Lead Created" event
send_lead_to_segment(lead=lead, event_name="Lead Created")

# Send custom event
send_lead_to_segment(lead=lead, event_name="Lead Qualified")
```

#### Identify User

```python
from leads.services.segment_lead_tracker import identify_lead_in_segment

lead = Lead.objects.get(id=123)

# Send identify event to build user profile
identify_lead_in_segment(lead=lead)
```

#### Direct Segment Service

```python
from leads.services.segment_service import get_segment_service

service = get_segment_service()

# Send custom track event
service.track(
    user_id="user@example.com",
    event="Custom Event",
    properties={
        "property1": "value1",
        "property2": "value2",
    }
)

# Identify user
service.identify(
    user_id="user@example.com",
    traits={
        "name": "John Doe",
        "email": "john@example.com",
    }
)
```

## Event Data Structure

### Track Event ("Lead Created")

```json
{
  "userId": "lead@example.com",
  "event": "Lead Created",
  "properties": {
    "lead_id": 123,
    "lead_name": "John Doe",
    "lead_email": "john@example.com",
    "lead_phone": "+1234567890",
    "lead_source": "website",
    "lead_status": "new",
    "consent_status": "granted",
    "company_name": "Acme Corp",
    "campaign_name": "Summer 2024",
    "gclid": "EAIaIQobChMI...",
    "hubspot_contact_id": "12345",
    "created_at": "2024-01-15T10:30:00Z"
  },
  "timestamp": "2024-01-15T10:30:00Z",
  "context": {
    "library": {
      "name": "django-marketing-site",
      "version": "1.0.0"
    },
    "source": "django-backend"
  }
}
```

### Identify Event

```json
{
  "userId": "lead@example.com",
  "traits": {
    "email": "lead@example.com",
    "name": "John Doe",
    "phone": "+1234567890",
    "lead_source": "website",
    "lead_status": "new",
    "consent_status": "granted",
    "company": "Acme Corp",
    "campaign": "Summer 2024"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

## Segment Destinations

Segment can forward events to:

- **Analytics**: Google Analytics, Mixpanel, Amplitude
- **Warehouses**: Snowflake, BigQuery, Redshift
- **CRM**: Salesforce, HubSpot
- **Email**: Mailchimp, SendGrid
- **Advertising**: Facebook Pixel, Google Ads
- **Custom**: Webhooks, custom destinations

Configure destinations in Segment Workspace > Destinations.

## RudderStack Integration

RudderStack is an open-source alternative to Segment with the same API.

### Setup for RudderStack

```bash
# Use RudderStack server URL
SEGMENT_API_ENDPOINT=https://your-rudderstack-host.com/v1
SEGMENT_WRITE_KEY=your_rudderstack_write_key
```

### RudderStack Benefits

- **Self-hosted**: Full control over data
- **Open-source**: No vendor lock-in
- **Same API**: Drop-in replacement for Segment
- **GDPR Compliant**: Data stays in your infrastructure

## Testing

### Test Segment Integration

```python
from leads.services.segment_lead_tracker import send_lead_to_segment
from leads.models import Lead

# Create test lead
lead = Lead.objects.create(
    name="Test Lead",
    email="test@example.com",
    lead_source="website",
)

# Send to Segment
success = send_lead_to_segment(lead)
print(f"Sent to Segment: {success}")
```

### Verify Events in Segment

1. Go to Segment Workspace > Debugger
2. Create a test lead
3. Check Debugger for incoming events
4. Verify event structure and properties

### Test with cURL

```bash
curl -X POST https://api.segment.io/v1/track \
  -H "Content-Type: application/json" \
  -H "Authorization: Basic YOUR_WRITE_KEY" \
  -d '{
    "userId": "test@example.com",
    "event": "Lead Created",
    "properties": {
      "lead_id": 123,
      "lead_name": "Test Lead"
    }
  }'
```

## Monitoring

### Logs

Check application logs for:
- Segment API calls
- Success/failure messages
- Error details

```bash
# View logs
tail -f logs/django.log | grep Segment
```

### Segment Debugger

Use Segment's Debugger tool:
- Real-time event monitoring
- Event validation
- Destination debugging

### Error Handling

Errors are logged but don't block lead creation:
- Missing write key: Warning logged, event skipped
- API errors: Error logged, lead still created
- Network errors: Error logged, automatic retry not implemented (can add Celery task)

## Customization

### Custom Event Properties

Modify `send_lead_to_segment()` in `leads/services/segment_lead_tracker.py`:

```python
properties = {
    "lead_id": lead.id,
    "custom_field": "custom_value",
    # Add your custom properties
}
```

### Custom Event Names

```python
# Send with custom event name
send_lead_to_segment(lead=lead, event_name="Lead Qualified")
```

### Additional Context

Add context to events:

```python
context = {
    "ip": request.META.get("REMOTE_ADDR"),
    "user_agent": request.META.get("HTTP_USER_AGENT"),
    "url": request.build_absolute_uri(),
}
```

## Best Practices

### 1. User Identification

- Use email as `userId` when available
- Use consistent user IDs across events
- Send identify events for profile building

### 2. Event Naming

- Use clear, descriptive event names
- Follow naming conventions (PascalCase)
- Be consistent across your application

### 3. Properties

- Include all relevant lead data
- Don't send PII unless necessary (GDPR)
- Use standardized property names

### 4. Error Handling

- Don't block core functionality on Segment failures
- Log errors for monitoring
- Implement retry logic for production

### 5. Testing

- Test in Segment Debugger first
- Verify events reach destinations
- Check data quality in warehouses

## Troubleshooting

### Events Not Appearing in Segment

1. **Check Write Key**: Verify `SEGMENT_WRITE_KEY` is correct
2. **Check API Endpoint**: Verify endpoint URL
3. **Check Logs**: Look for error messages
4. **Check Debugger**: Use Segment Debugger to see incoming events

### Authentication Errors

- Verify write key is correct
- Check write key has not expired
- Ensure API endpoint is correct

### Missing Data

- Check lead has required fields (email recommended)
- Verify signal is triggered (check logs)
- Check Segment Debugger for received events

### Slow Performance

- Segment calls are synchronous (blocking)
- Consider making async (Celery task)
- Use batch API for multiple events

## Production Considerations

### Async Processing

For high-volume applications, consider async processing:

```python
from leads.tasks import send_lead_to_segment_task

@shared_task
def send_lead_to_segment_task(lead_id):
    lead = Lead.objects.get(id=lead_id)
    send_lead_to_segment(lead)
```

### Rate Limiting

- Segment has rate limits (check documentation)
- Implement batching for high volume
- Use Segment's batch API when possible

### Data Privacy

- Only send necessary data
- Consider GDPR compliance
- Anonymize PII if required
- Use Segment's data residency options

## Additional Resources

- [Segment HTTP API Documentation](https://segment.com/docs/connections/sources/catalog/libraries/server/http-api/)
- [RudderStack Documentation](https://www.rudderstack.com/docs/)
- [Segment Best Practices](https://segment.com/docs/guides/best-practices/)

## Support

For issues:
1. Check application logs
2. Check Segment Debugger
3. Verify configuration
4. Review Segment API documentation

