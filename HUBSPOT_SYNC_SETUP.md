# HubSpot CRM Sync Setup Guide

This guide explains how to set up and use the automated HubSpot CRM sync system for leads.

## Overview

The HubSpot sync system automatically syncs unsent leads from your local database to HubSpot CRM every hour using:
- **Celery Beat** for scheduled periodic tasks
- **HubSpot REST API** for contact creation/updates
- **Async processing** to avoid blocking the main application

## Prerequisites

1. **HubSpot Account**: Sign up at https://www.hubspot.com
2. **HubSpot Private App**: Create a private app with contact read/write permissions
3. **Celery Worker & Beat**: Running Celery worker and beat scheduler

## Installation

### 1. Create HubSpot Private App

1. Go to HubSpot Settings > Integrations > Private Apps
2. Click "Create a private app"
3. Give it a name (e.g., "Marketing Site Sync")
4. In the Scopes tab, grant these permissions:
   - `crm.objects.contacts.read`
   - `crm.objects.contacts.write`
5. Click "Create app"
6. Copy the **Private app access token** (this is your API key)

### 2. Configure Environment Variables

Add to your `.env` file:

```bash
# HubSpot API Key (Private App Access Token)
HUBSPOT_API_KEY=your_hubspot_api_key_here
```

### 3. Run Database Migrations

After adding the new fields to the Lead model:

```bash
python manage.py makemigrations leads
python manage.py migrate
```

### 4. Start Celery Beat

Celery Beat needs to be running to execute periodic tasks:

```bash
celery -A marketing_site beat --loglevel=info
```

**Note**: You need both Celery worker AND Celery beat running:
- Worker: `celery -A marketing_site worker --loglevel=info`
- Beat: `celery -A marketing_site beat --loglevel=info`

Or use a process manager to run both.

## How It Works

1. **Automatic Sync**: Every hour, Celery Beat triggers the sync task
2. **Finds Unsynced Leads**: Task queries for leads where `synced_to_hubspot=False`
3. **Syncs to HubSpot**: For each lead:
   - Creates new contact if `hubspot_contact_id` is empty
   - Updates existing contact if `hubspot_contact_id` exists
   - Maps lead status to HubSpot lifecycle stage
4. **Marks as Synced**: Sets `synced_to_hubspot=True` on success
5. **Error Handling**: Saves error message if sync fails (doesn't mark as synced)

## Lead Model Fields

The following fields were added to track sync status:

- **`synced_to_hubspot`** (Boolean): Whether lead has been successfully synced
- **`hubspot_contact_id`** (String): HubSpot contact ID after sync
- **`hubspot_synced_at`** (DateTime): Timestamp of last successful sync
- **`hubspot_sync_error`** (Text): Error message if sync failed

## Manual Sync

You can manually trigger the sync task:

```python
from leads.tasks import sync_leads_to_hubspot_task

# Sync leads (default batch size: 50)
result = sync_leads_to_hubspot_task.delay()

# Or with custom batch size
result = sync_leads_to_hubspot_task.delay(batch_size=100)
```

Or via Django shell:

```bash
python manage.py shell
>>> from leads.tasks import sync_leads_to_hubspot_task
>>> sync_leads_to_hubspot_task.delay()
```

## Field Mapping

The following Lead fields are mapped to HubSpot:

| Lead Field | HubSpot Property | Notes |
|------------|------------------|-------|
| `email` | `email` | Required |
| `name` | `firstname`, `lastname` | Split by space |
| `phone` | `phone` | Optional |
| `company.name` | `company` | If company exists |
| `lead_source` | `hs_lead_status` | Lead source |
| `status` | `lifecyclestage` | Mapped values: |
| | | - "new" → "lead" |
| | | - "contacted" → "lead" |
| | | - "qualified" → "marketingqualifiedlead" |
| | | - "converted" → "customer" |
| | | - "lost" → "other" |

## Monitoring

### Check Sync Status

View sync status in Django admin:
- Navigate to Leads
- Filter by `synced_to_hubspot` to see synced/unsynced leads
- Check `hubspot_sync_error` field for any errors

### View Logs

Monitor Celery worker logs for sync activity:

```bash
# Look for messages like:
# "Starting HubSpot sync task for unsent leads"
# "Found X unsynced lead(s) to sync"
# "Successfully synced lead ID X to HubSpot"
# "HubSpot sync task completed. Total: X, Successful: Y, Failed: Z"
```

### Check Celery Beat Schedule

Verify the schedule is configured correctly:

```python
from marketing_site.celery import app
print(app.conf.beat_schedule)
```

## Troubleshooting

### Sync Not Running

1. **Check Celery Beat is running**:
   ```bash
   ps aux | grep celery
   ```

2. **Check Redis is running**:
   ```bash
   redis-cli ping
   # Should return: PONG
   ```

3. **Check HubSpot API key**:
   ```python
   from django.conf import settings
   print(bool(settings.HUBSPOT_API_KEY))
   ```

### Leads Not Syncing

1. **Check if leads are marked as synced**: Filter by `synced_to_hubspot=False`
2. **Check if leads have email**: Sync only works for leads with email addresses
3. **Check for errors**: Look at `hubspot_sync_error` field in Django admin
4. **Check HubSpot API limits**: HubSpot has rate limits (typically 100 requests/10 seconds)

### API Errors

Common HubSpot API errors:

- **401 Unauthorized**: Invalid API key
- **403 Forbidden**: Missing permissions in private app
- **409 Conflict**: Contact already exists (automatically handled)
- **429 Too Many Requests**: Rate limit exceeded (task will retry)

### Resetting Sync Status

To resync a lead that failed:

```python
from leads.models import Lead

lead = Lead.objects.get(id=1)
lead.synced_to_hubspot = False
lead.hubspot_sync_error = ""
lead.save()
```

Or reset multiple leads:

```python
Lead.objects.filter(synced_to_hubspot=True).update(synced_to_hubspot=False)
```

## Production Deployment

### Using Supervisor

Example supervisor configuration (`/etc/supervisor/conf.d/celery.conf`):

```ini
[program:celery_worker]
command=C:\path\to\venv\Scripts\celery.exe -A marketing_site worker --loglevel=info
directory=C:\path\to\project
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=C:\logs\celery\worker.log

[program:celery_beat]
command=C:\path\to\venv\Scripts\celery.exe -A marketing_site beat --loglevel=info
directory=C:\path\to\project
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=C:\logs\celery\beat.log
```

### Using Systemd

Create `/etc/systemd/system/celery-beat.service`:

**Windows Service (NSSM - Non-Sucking Service Manager):**

```ini
# Install NSSM: https://nssm.cc/download
# Create service:
nssm install CeleryBeat "C:\path\to\venv\Scripts\celery.exe" "-A marketing_site beat --loglevel=info"
nssm set CeleryBeat AppDirectory "C:\path\to\project"
nssm set CeleryBeat DisplayName "Celery Beat Service"
nssm start CeleryBeat
```

**Linux Systemd (Alternative):**
```ini
[Unit]
Description=Celery Beat Service
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/project
ExecStart=/path/to/venv/bin/celery -A marketing_site beat --loglevel=info
# Note: On Windows, use: venv\Scripts\celery.exe instead of venv/bin/celery
Restart=always

[Install]
WantedBy=multi-user.target
```

## Customization

### Change Sync Frequency

Edit `marketing_site/celery.py`:

```python
app.conf.beat_schedule = {
    "sync-leads-to-hubspot-hourly": {
        "task": "leads.sync_leads_to_hubspot",
        "schedule": crontab(minute=0),  # Every hour
        # Or: crontab(minute='*/30')  # Every 30 minutes
        # Or: crontab(hour=0, minute=0)  # Daily at midnight
    },
}
```

### Change Batch Size

Edit the task call in `marketing_site/celery.py`:

```python
"sync-leads-to-hubspot-hourly": {
    "task": "leads.sync_leads_to_hubspot",
    "schedule": crontab(minute=0),
    "kwargs": {"batch_size": 100},  # Process 100 leads per run
},
```

### Add Custom Properties

Modify `leads/services/hubspot_service.py` to add custom properties:

```python
custom_properties = {
    "custom_field_name": lead.custom_value,
}
```

## Testing

### Test HubSpot Service

```python
from leads.services.hubspot_service import get_hubspot_service

service = get_hubspot_service()
contact_id = service.create_contact(
    email="test@example.com",
    first_name="Test",
    last_name="User",
    phone="+1234567890",
)
print(f"Created contact: {contact_id}")
```

### Test Sync Task

```python
from leads.tasks import sync_leads_to_hubspot_task

# Sync with small batch for testing
result = sync_leads_to_hubspot_task.delay(batch_size=5)
print(result.get())
```

## Files Created/Modified

1. `leads/models.py` - Added sync tracking fields
2. `leads/services/hubspot_service.py` - HubSpot API integration (new)
3. `leads/tasks.py` - Added sync task
4. `marketing_site/celery.py` - Added periodic schedule
5. `marketing_site/settings.py` - Added HubSpot configuration
6. `leads/admin.py` - Added sync fields to admin
7. `ENV_VARIABLES.md` - Added HubSpot configuration docs

## API Reference

### `HubSpotService`

Main service class for HubSpot integration.

**Methods:**
- `create_contact()`: Create new HubSpot contact
- `update_contact()`: Update existing HubSpot contact
- `sync_lead_to_hubspot()`: Sync Lead model instance to HubSpot

### Celery Task

- `sync_leads_to_hubspot_task(batch_size=50)`: Periodic sync task

## Rate Limits

HubSpot API has rate limits:
- **Free tier**: 100 requests per 10 seconds
- **Paid tiers**: Higher limits

The sync task processes leads in batches to avoid hitting rate limits. If you have many leads, consider:
- Increasing batch size only if you have higher rate limits
- Adding delays between API calls if needed
- Processing during off-peak hours

