# Audit Logging Setup Guide

This document describes the audit logging middleware implementation for tracking all API requests and responses.

## Overview

The audit logging middleware automatically logs every API request and response to the `AuditLog` model, providing a comprehensive audit trail for security, debugging, and compliance purposes.

## Features

- **Automatic Logging**: Logs all API requests (`/api/*` paths) automatically
- **User Identification**: Tracks both authenticated users and anonymous requests
- **Comprehensive Data**: Captures request method, path, IP, user agent, status code, response time
- **Sensitive Data Filtering**: Automatically filters passwords, tokens, and other sensitive fields
- **Configurable**: Enable/disable request/response body logging
- **Admin Interface**: Rich admin interface for viewing and filtering audit logs
- **Performance Tracking**: Logs response time for performance monitoring

## What Gets Logged

### Request Information
- HTTP Method (GET, POST, PUT, DELETE, etc.)
- Endpoint path (`/api/...`)
- Query string parameters
- IP address
- User agent string
- User ID (if authenticated)
- Request body (optional, configurable)
- Request timestamp

### Response Information
- HTTP status code
- Response time (in milliseconds)
- Response body (optional, configurable)
- Error messages (if any)

### Additional Metadata
- Content type
- Referer header
- Custom metadata

## AuditLog Model

The `AuditLog` model stores all logged requests with the following fields:

- **user**: Foreign key to User (nullable for anonymous requests)
- **user_id**: User ID (stored separately for indexing)
- **request_method**: HTTP method
- **request_path**: API endpoint path
- **request_query_string**: Query parameters
- **request_ip**: IP address
- **request_user_agent**: User agent string
- **response_status_code**: HTTP status code
- **response_time_ms**: Response time in milliseconds
- **request_body**: Request body (JSON, filtered for sensitive data)
- **response_body**: Response body (truncated if too long)
- **error_message**: Error message if request failed
- **metadata**: Additional metadata (JSON)
- **timestamp**: Request timestamp

## Configuration

### Settings

Located in `marketing_site/settings.py`:

```python
# Enable/disable logging request bodies
AUDIT_LOG_REQUEST_BODY = True  # Default: True

# Enable/disable logging response bodies
AUDIT_LOG_RESPONSE_BODY = False  # Default: False

# Maximum length of body to log
AUDIT_LOG_MAX_BODY_LENGTH = 10000  # Default: 10000 characters

# Sensitive fields to filter from logs
AUDIT_LOG_SENSITIVE_FIELDS = [
    "password",
    "token",
    "secret",
    "api_key",
    "access_token",
    "refresh_token",
    "authorization",
    "credit_card",
    "cvv",
    "ssn",
    "social_security",
]

# Paths to exclude from logging
AUDIT_LOG_EXCLUDED_PATHS = ["/admin", "/static", "/media"]
```

### Environment Variables

Configure via `.env` file:

```bash
# Enable/disable logging request bodies
AUDIT_LOG_REQUEST_BODY=True

# Enable/disable logging response bodies
AUDIT_LOG_RESPONSE_BODY=False

# Maximum length of body to log
AUDIT_LOG_MAX_BODY_LENGTH=10000
```

## Middleware

The `AuditLoggingMiddleware` is automatically applied to all requests. It:

1. **Intercepts Requests**: Captures request data in `process_request()`
2. **Intercepts Responses**: Logs response data in `process_response()`
3. **Filters Sensitive Data**: Removes sensitive fields from request/response bodies
4. **Calculates Response Time**: Measures time between request and response
5. **Creates Audit Log**: Saves to `AuditLog` model

### Middleware Order

The middleware is placed at the end of `MIDDLEWARE` list to capture final response data after all other middleware has processed.

## Admin Interface

Access audit logs at `/admin/audit/auditlog/`

### Features

- **List View**:
  - Color-coded HTTP methods
  - Status code with color indicators (green=success, orange=4xx, red=5xx)
  - Response time with performance indicators
  - User identification (with links to user profiles)
  - IP address
  - Error indicators

- **Filters**:
  - HTTP method
  - Status code
  - Timestamp (date hierarchy)
  - User

- **Search**:
  - Path
  - Query string
  - IP address
  - User email
  - Error message
  - User agent

- **Detail View**:
  - Complete request/response information
  - Formatted JSON bodies
  - Metadata display
  - Read-only (logs are immutable)

## Usage Examples

### Viewing Recent API Requests

1. Navigate to `/admin/audit/auditlog/`
2. Filter by date, user, or status code
3. View details by clicking on a log entry

### Finding Failed Requests

1. Filter by status code (4xx or 5xx)
2. Search for specific error messages
3. View response time to identify performance issues

### Tracking User Activity

1. Filter by specific user
2. View all API requests made by that user
3. Analyze patterns and identify suspicious activity

### Performance Monitoring

1. Sort by response time
2. Identify slow endpoints
3. Filter by status code to find errors

## Sensitive Data Filtering

The middleware automatically filters sensitive fields from request/response bodies:

**Example**:
```json
// Original request
{
  "email": "user@example.com",
  "password": "secret123",
  "api_key": "abc123"
}

// Logged request
{
  "email": "user@example.com",
  "password": "[FILTERED]",
  "api_key": "[FILTERED]"
}
```

## Database Indexes

The `AuditLog` model includes optimized indexes for:

- Timestamp (descending)
- User ID + timestamp
- Request method + timestamp
- Request path + timestamp
- Response status code + timestamp
- Request IP + timestamp

This ensures fast queries even with millions of audit log entries.

## Performance Considerations

### Database Size

Audit logs can grow quickly. Consider:

1. **Archiving**: Archive old logs to separate tables or storage
2. **Retention Policy**: Delete logs older than X days
3. **Sampling**: Only log certain endpoints (not implemented by default)
4. **Separate Database**: Use a separate database for audit logs

### Query Performance

- Indexes are optimized for common queries
- Use filtering and search to narrow results
- Consider pagination for large result sets

### Response Time Impact

The middleware adds minimal overhead:
- Request data capture: ~1-5ms
- Response logging: ~5-10ms
- Total overhead: ~10-15ms per request

For high-traffic endpoints, consider:
- Async logging (not implemented by default)
- Sampling (not implemented by default)
- Separate logging service (external solution)

## Security Considerations

### GDPR Compliance

- Audit logs contain PII (user IDs, IP addresses)
- Implement data retention policies
- Allow user data deletion (anonymize audit logs)
- Consider anonymizing IP addresses after retention period

### Access Control

- Restrict admin access to audit logs (sensitive data)
- Use Django permissions to control who can view logs
- Consider separate admin interface for audit logs

### Data Protection

- Audit logs are immutable (cannot be edited)
- Use database encryption for sensitive fields
- Regular backups of audit logs
- Secure storage of archived logs

## Troubleshooting

### Audit Logs Not Being Created

1. **Check Middleware**: Verify `AuditLoggingMiddleware` is in `MIDDLEWARE`
2. **Check Paths**: Ensure request path starts with `/api/`
3. **Check Excluded Paths**: Verify path is not in `AUDIT_LOG_EXCLUDED_PATHS`
4. **Check Errors**: Look for errors in Django logs

### High Database Growth

1. **Review Logging Settings**: Disable response body logging if not needed
2. **Implement Retention**: Add management command to delete old logs
3. **Archive Old Logs**: Move old logs to archive storage

### Slow Admin Interface

1. **Add Pagination**: Increase `list_per_page` in admin
2. **Optimize Queries**: Use `select_related` for user lookups
3. **Add More Filters**: Narrow results before displaying

## Management Commands

### Cleanup Old Logs

Example management command (create if needed):

```python
# audit/management/commands/cleanup_audit_logs.py
from django.core.management.base import BaseCommand
from audit.models import AuditLog
from datetime import timedelta
from django.utils import timezone

class Command(BaseCommand):
    help = "Delete audit logs older than specified days"

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=90, help="Delete logs older than X days")

    def handle(self, *args, **options):
        days = options["days"]
        cutoff_date = timezone.now() - timedelta(days=days)
        deleted = AuditLog.objects.filter(timestamp__lt=cutoff_date).delete()
        self.stdout.write(f"Deleted {deleted[0]} audit log entries")
```

Usage:
```bash
python manage.py cleanup_audit_logs --days=90
```

## Related Features

- **Rate Limiting**: Protects against abuse (see `RATE_LIMITING_SETUP.md`)
- **GDPR Anonymization**: Anonymize user data (see `GDPR_ANONYMIZATION_SETUP.md`)
- **Data Quality Checks**: Monitor data integrity (see management commands)

## Best Practices

1. **Regular Cleanup**: Implement automated cleanup of old logs
2. **Monitoring**: Set up alerts for unusual patterns (many errors, slow responses)
3. **Privacy**: Anonymize or delete logs containing PII after retention period
4. **Backup**: Regularly backup audit logs for compliance
5. **Review**: Regularly review logs for security issues
6. **Access Control**: Restrict who can view audit logs in admin

## Additional Resources

- [Django Middleware Documentation](https://docs.djangoproject.com/en/4.2/topics/http/middleware/)
- [Django Admin Customization](https://docs.djangoproject.com/en/4.2/ref/contrib/admin/)
- [GDPR Compliance Guide](https://gdpr.eu/)

