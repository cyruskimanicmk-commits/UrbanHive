# Consent Audit Report Export Guide

This guide explains how to export consent data for legal compliance review.

## Overview

The consent export feature provides CSV exports of user consent records for legal compliance, audit trails, and regulatory reporting. The exports are secured and only accessible to staff/admin users.

## Export Endpoints

### 1. Full Audit Report

**Endpoint**: `/api/consent/export/`

**Access**: Staff/Admin users only

**Description**: Exports all consent records with complete audit trail information.

**CSV Columns** (Full Format):
- Consent ID
- User ID
- User Email
- Consent Type
- Consent Type Display
- Status
- Status Display
- Timestamp
- Timestamp (ISO)
- Expires At
- Expires At (ISO)
- Is Active
- Is Expired
- IP Address
- User Agent

**CSV Columns** (Simple Format - use `?format=simple`):
- User ID
- User Email
- Consent Type
- Status
- Timestamp
- Is Active

### 2. Summary Report

**Endpoint**: `/api/consent/export/summary/`

**Access**: Staff/Admin users only

**Description**: Exports summary of latest consent status per user per consent type. Useful for quick compliance checks.

**CSV Columns**:
- User ID
- User Email
- Consent Type
- Consent Type Display
- Latest Status
- Latest Status Display
- Latest Timestamp
- Is Active
- Expires At

## Query Parameters

### Full Audit Report Filters

| Parameter | Type | Description | Example |
|-----------|------|-------------|---------|
| `start_date` | Date (YYYY-MM-DD) | Filter consents from this date | `?start_date=2024-01-01` |
| `end_date` | Date (YYYY-MM-DD) | Filter consents to this date | `?end_date=2024-12-31` |
| `consent_type` | String | Filter by consent type | `?consent_type=marketing` |
| `status` | String | Filter by status | `?status=granted` |
| `user_id` | Integer | Filter by specific user ID | `?user_id=123` |
| `format` | String | Export format: `full` or `simple` | `?format=simple` |

### Summary Report Filters

| Parameter | Type | Description | Example |
|-----------|------|-------------|---------|
| `consent_type` | String | Filter by consent type | `?consent_type=marketing` |
| `status` | String | Filter by status | `?status=granted` |
| `active_only` | Boolean | Only include active consents | `?active_only=true` |

## Usage Examples

### Export All Consents

```bash
# Via browser (must be logged in as staff/admin)
https://yourdomain.com/api/consent/export/

# Via curl (with authentication)
curl -H "Authorization: Bearer YOUR_TOKEN" \
     https://yourdomain.com/api/consent/export/ \
     -o consent_export.csv
```

### Export Consents for Date Range

```bash
https://yourdomain.com/api/consent/export/?start_date=2024-01-01&end_date=2024-12-31
```

### Export Only Marketing Consents That Are Granted

```bash
https://yourdomain.com/api/consent/export/?consent_type=marketing&status=granted
```

### Export Simple Format

```bash
https://yourdomain.com/api/consent/export/?format=simple
```

### Export Summary of Active Consents

```bash
https://yourdomain.com/api/consent/export/summary/?active_only=true
```

## Accessing Exports

### 1. Django Admin Interface

1. Navigate to `/admin/consent/consent/`
2. You'll see export buttons at the top:
   - **Export Full Audit Report (CSV)**
   - **Export Summary Report (CSV)**
3. Click the desired button to download

### 2. API Endpoint (Programmatic)

Access via authenticated API request:

```python
import requests

headers = {
    "Authorization": "Bearer YOUR_JWT_TOKEN"
}

# Full audit report
response = requests.get(
    "https://yourdomain.com/api/consent/export/",
    headers=headers
)

with open("consent_export.csv", "wb") as f:
    f.write(response.content)
```

### 3. Custom Admin Action (Future)

You can also create custom admin actions that export filtered data.

## CSV File Format

### Character Encoding

- **Encoding**: UTF-8 with BOM (for Excel compatibility)
- **Delimiter**: Comma (`,`)
- **Line Endings**: Windows-style (`\r\n`)

### Date Format

- **Display Format**: `YYYY-MM-DD HH:MM:SS TZ` (e.g., `2024-01-15 14:30:00 UTC`)
- **ISO Format**: Full ISO 8601 format (e.g., `2024-01-15T14:30:00.123456+00:00`)

### Boolean Values

- `Yes` / `No` for boolean fields
- Empty string (`""`) for null values

## Security

### Access Control

- **Staff/Admin Only**: Only users with `is_staff=True` can access export endpoints
- **Authentication Required**: Must be authenticated via Django session or JWT
- **No Public Access**: Export endpoints are not available to anonymous users

### Data Protection

- **PII Handling**: User emails are included in exports (required for legal compliance)
- **Audit Trail**: IP addresses and user agents are included for audit purposes
- **Secure Transmission**: Use HTTPS in production
- **Access Logging**: All exports should be logged for audit purposes

## Use Cases

### Legal Compliance

Export consent records for:
- **GDPR Compliance**: Demonstrate user consent for data processing
- **CCPA Compliance**: Show user consent preferences
- **Regulatory Audits**: Provide complete audit trail
- **Legal Disputes**: Evidence of consent status

### Business Operations

- **Data Cleanup**: Identify expired or revoked consents
- **User Analysis**: Understand consent patterns
- **Reporting**: Generate compliance reports
- **Re-engagement**: Find users who revoked consent

## Best Practices

### 1. Regular Exports

Schedule regular exports for compliance:
- **Monthly**: Full audit report
- **Quarterly**: Summary report
- **On-Demand**: For specific legal requests

### 2. Secure Storage

- Store exported CSV files securely
- Encrypt sensitive exports
- Limit access to compliance/legal teams
- Retain exports according to retention policy

### 3. Data Minimization

When exporting:
- Use date filters to limit scope
- Filter by consent type if only specific types needed
- Use simple format when full audit trail not required

### 4. Documentation

- Document who accessed exports
- Note purpose of export
- Keep records of export requests
- Track data sharing agreements

## Filtering Examples

### Export Consents from Last 30 Days

```bash
# Get start date (30 days ago)
start_date=$(date -d "30 days ago" +%Y-%m-%d)
end_date=$(date +%Y-%m-%d)

# Export
curl "https://yourdomain.com/api/consent/export/?start_date=${start_date}&end_date=${end_date}"
```

### Export All Revoked Consents

```bash
curl "https://yourdomain.com/api/consent/export/?status=revoked"
```

### Export Marketing Consents for Specific User

```bash
curl "https://yourdomain.com/api/consent/export/?user_id=123&consent_type=marketing"
```

## Troubleshooting

### Permission Denied

**Error**: `403 Forbidden` or `Permission Denied`

**Solution**: 
- Ensure you're logged in as staff/admin user
- Check that your user has `is_staff=True`
- Verify JWT token includes staff permissions

### No Data in Export

**Possible Causes**:
- Filters too restrictive
- Date range incorrect
- No consents match criteria

**Solution**:
- Remove filters and check if data exists
- Verify date format (YYYY-MM-DD)
- Check consent records in admin interface

### Encoding Issues

**Problem**: CSV shows garbled characters in Excel

**Solution**:
- CSV uses UTF-8 encoding
- Open in Excel: Data > Get Data > From File > From Text/CSV
- Or use LibreOffice Calc which handles UTF-8 better

## Integration Examples

### Django Management Command

```python
# consent/management/commands/export_consents.py
from django.core.management.base import BaseCommand
from consent.export_views import export_consents_csv
from django.test import RequestFactory

class Command(BaseCommand):
    help = 'Export consents to CSV'

    def handle(self, *args, **options):
        factory = RequestFactory()
        request = factory.get('/api/consent/export/')
        request.user = User.objects.filter(is_staff=True).first()
        
        response = export_consents_csv(request)
        
        with open('consent_export.csv', 'wb') as f:
            f.write(response.content)
        
        self.stdout.write('Export completed')
```

### Scheduled Export (Celery)

```python
from celery import shared_task
import requests

@shared_task
def scheduled_consent_export():
    """Scheduled task to export consents and send to compliance team."""
    # Your implementation here
    pass
```

## Additional Resources

- [GDPR Consent Requirements](https://gdpr.eu/consent/)
- [CCPA Consent Requirements](https://oag.ca.gov/privacy/ccpa)
- [Django CSV Export Best Practices](https://docs.djangoproject.com/en/stable/howto/outputting-csv/)

