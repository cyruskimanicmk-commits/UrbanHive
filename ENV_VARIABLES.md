# Environment Variables Configuration

Copy this file to `.env` and configure the values for your environment.

## Django Core Settings

```bash
# Django Secret Key (REQUIRED in production)
SECRET_KEY=your-secret-key-here

# Debug mode (False in production)
DEBUG=False

# Allowed hosts (comma-separated)
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Timezone
TIME_ZONE=UTC
```

## Database Configuration

```bash
# Use PostgreSQL (True for production, False for development)
USE_POSTGRES=True

# PostgreSQL Database Settings
DB_NAME=marketing_site_db
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=5432
```

## Security & HTTPS Settings

```bash
# HTTPS Enforcement
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_HSTS_SECONDS=31536000

# CSRF Trusted Origins (comma-separated, include https://)
CSRF_TRUSTED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
```

## CORS Configuration

```bash
# CORS Settings
CORS_ALLOW_ALL_ORIGINS=False
CORS_ALLOWED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
```

## AWS S3 Configuration

```bash
# Use S3 for static/media files (True for production)
USE_S3=True

# AWS Credentials
AWS_ACCESS_KEY_ID=your_aws_access_key_id
AWS_SECRET_ACCESS_KEY=your_aws_secret_access_key
AWS_STORAGE_BUCKET_NAME=your-bucket-name
AWS_S3_REGION_NAME=us-east-1
AWS_S3_CUSTOM_DOMAIN=your-bucket-name.s3.amazonaws.com
```

## Facebook Conversions API (CAPI) Configuration

```bash
# Facebook Pixel ID (found in Facebook Events Manager)
FACEBOOK_PIXEL_ID=your_pixel_id

# Facebook Access Token (requires manage_pages permission)
FACEBOOK_ACCESS_TOKEN=your_access_token
```

## Google Analytics 4 (GA4) Configuration

```bash
# GA4 Measurement ID (found in GA4 Admin > Data Streams)
GA4_MEASUREMENT_ID=G-XXXXXXXXXX

# GA4 API Secret (create in GA4 Admin > Data Streams > Measurement Protocol)
GA4_API_SECRET=your_api_secret
```

## HubSpot Webhook Configuration

```bash
# HubSpot Webhook Secret (found in HubSpot Settings > Integrations > Webhooks)
HUBSPOT_WEBHOOK_SECRET=your_webhook_secret
```

## Slack Notification Configuration

```bash
# Slack Webhook URL (create in Slack Apps > Incoming Webhooks)
# Used for data quality alerts and other notifications
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

## Celery Configuration

```bash
# Celery Broker URL (Redis recommended)
CELERY_BROKER_URL=redis://localhost:6379/0

# Celery Result Backend URL
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

## SendGrid Email Configuration

```bash
# SendGrid API Key (create in SendGrid Dashboard > Settings > API Keys)
SENDGRID_API_KEY=SG.your_api_key_here

# Sender email address (must be verified in SendGrid)
SENDGRID_FROM_EMAIL=noreply@yourdomain.com

# Sender name
SENDGRID_FROM_NAME=Your Company Name
```

## HubSpot CRM Configuration

```bash
# HubSpot API Key (Private App Access Token)
# Create in HubSpot Settings > Integrations > Private Apps
HUBSPOT_API_KEY=your_hubspot_api_key_here
```

## Google Ads API Configuration

```bash
# Google Ads Customer ID (10-digit number without dashes)
GOOGLE_ADS_CUSTOMER_ID=1234567890

# Google Ads Conversion Action ID
# Create in Google Ads > Tools & Settings > Conversions
GOOGLE_ADS_CONVERSION_ACTION_ID=123456789

# Google Ads Developer Token
# Get from Google Ads API Center
GOOGLE_ADS_DEVELOPER_TOKEN=your_developer_token

# OAuth2 Credentials (for service account or user authentication)
GOOGLE_ADS_CLIENT_ID=your_client_id.apps.googleusercontent.com
GOOGLE_ADS_CLIENT_SECRET=your_client_secret
GOOGLE_ADS_REFRESH_TOKEN=your_refresh_token
```

**Note**: You need to set up OAuth2 credentials in Google Cloud Console and get a refresh token for the Google Ads API.

## Django Channels Configuration

```bash
# Redis URL for Channel Layers (WebSocket backend)
# Uses a different database (1) than Celery (0) to avoid conflicts
CHANNEL_LAYERS_REDIS_HOST=redis://localhost:6379/1
```

**Note**: Channels uses Redis as the channel layer backend for WebSocket connections. Use a different Redis database number than Celery.

## Segment Analytics Configuration

```bash
# Segment Write Key
# Get from Segment Workspace > Settings > API Keys
SEGMENT_WRITE_KEY=your_segment_write_key_here

# Segment API Endpoint (optional, defaults to Segment's API)
# For RudderStack, use: https://your-rudderstack-host.com/v1
SEGMENT_API_ENDPOINT=https://api.segment.io/v1
```

**Note**: 
- Segment write key is found in your Segment workspace settings
- For RudderStack (open-source Segment alternative), use your RudderStack server URL
- Events are automatically sent when leads are created

## Google Cloud BigQuery Configuration

```bash
# Google Cloud Project ID
GOOGLE_CLOUD_PROJECT_ID=your-project-id

# BigQuery Dataset ID
GOOGLE_CLOUD_DATASET_ID=marketing_data

# Google Cloud Region (optional, default: US)
GOOGLE_CLOUD_REGION=us-central1

# Service Account JSON credentials file path
# Download from Google Cloud Console > IAM & Admin > Service Accounts
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
```

## Rate Limiting (Throttling) Configuration

```bash
# Authentication endpoints - strict limits to prevent brute force
THROTTLE_RATE_AUTH=5/minute
THROTTLE_RATE_ANON_AUTH=3/minute

# Consent endpoints - moderate limits
THROTTLE_RATE_CONSENT=20/minute
THROTTLE_RATE_ANON_CONSENT=10/minute

# Analytics endpoints (Facebook CAPI, GA4) - higher limits for event tracking
THROTTLE_RATE_ANALYTICS=100/minute
THROTTLE_RATE_ANON_ANALYTICS=60/minute

# Dashboard/metrics endpoints - moderate limits
THROTTLE_RATE_DASHBOARD=30/minute
THROTTLE_RATE_ANON_DASHBOARD=10/minute

# Webhook endpoints - higher limits for webhook receivers
THROTTLE_RATE_WEBHOOK=200/minute

# Burst protection - very short window to prevent sudden spikes
THROTTLE_RATE_BURST=10/second
THROTTLE_RATE_ANON_BURST=5/second

# Default rates (fallback for endpoints without specific throttling)
THROTTLE_RATE_ANON=20/hour
THROTTLE_RATE_USER=1000/hour
```

**Rate Format**: Use `X/minute`, `X/hour`, `X/day`, or `X/second` format.

## Audit Logging Configuration

```bash
# Enable/disable logging request bodies (default: True)
AUDIT_LOG_REQUEST_BODY=True

# Enable/disable logging response bodies (default: False)
AUDIT_LOG_RESPONSE_BODY=False

# Maximum length of body to log in characters (default: 10000)
AUDIT_LOG_MAX_BODY_LENGTH=10000
```

**Note**: Audit logging automatically filters sensitive fields like passwords, tokens, and API keys from request/response bodies.

## Development Settings (Optional)

For local development, use these values:

```bash
DEBUG=True
USE_POSTGRES=False
USE_S3=False
SECURE_SSL_REDIRECT=False
SESSION_COOKIE_SECURE=False
CSRF_COOKIE_SECURE=False
ALLOWED_HOSTS=localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=http://localhost:8000,http://127.0.0.1:8000
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000
```

## Consent Expiration Configuration

```bash
# Consent expiration period (in months, default: 12)
CONSENT_EXPIRATION_MONTHS=12

# Frontend URL for renewal links in emails
FRONTEND_URL=http://localhost:3000
# In production: FRONTEND_URL=https://yourdomain.com
```

