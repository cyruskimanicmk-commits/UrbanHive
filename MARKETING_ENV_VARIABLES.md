# Marketing Acquisition Environment Variables

Add these environment variables to your `.env` file to configure the marketing acquisition system.

## Meta (Facebook/Instagram) Configuration

```bash
# Meta App Configuration (create at https://developers.facebook.com)
META_APP_ID=your_app_id_here
META_APP_SECRET=your_app_secret_here

# Meta Pixel ID (found in Facebook Events Manager)
META_PIXEL_ID=your_pixel_id_here

# Meta Conversions API Access Token
# Generate in Events Manager > Settings > Conversions API
META_CAPI_ACCESS_TOKEN=your_capi_access_token_here

# Meta Graph API Version
META_API_VERSION=v18.0
META_GRAPH_API_URL=https://graph.facebook.com

# Meta Ad Account ID (format: act_XXXXXXXXX)
META_AD_ACCOUNT_ID=act_your_ad_account_id

# Meta Page ID (for posting organic content)
META_PAGE_ID=your_page_id_here

# Meta Webhook Configuration
META_WEBHOOK_VERIFY_TOKEN=your_random_verify_token_here
META_WEBHOOK_SECRET=your_webhook_secret_here

# Meta Business Manager ID (optional)
META_BUSINESS_MANAGER_ID=your_business_manager_id
```

## Google Ads Configuration

```bash
# Google Ads Customer ID (format: 123-456-7890 or 1234567890)
GOOGLE_ADS_CUSTOMER_ID=your_customer_id_here

# Google Ads MCC ID (if using Manager account)
GOOGLE_ADS_MCC_ID=your_mcc_id_here

# Google Ads Developer Token
GOOGLE_ADS_DEVELOPER_TOKEN=your_developer_token_here

# Google Ads Conversion Action ID
GOOGLE_ADS_CONVERSION_ACTION_ID=your_conversion_action_id

# Google Ads OAuth2 Credentials
GOOGLE_ADS_CLIENT_ID=your_client_id.apps.googleusercontent.com
GOOGLE_ADS_CLIENT_SECRET=your_client_secret_here
GOOGLE_ADS_REFRESH_TOKEN=your_refresh_token_here
```

## Google Analytics 4 (GA4) Configuration

```bash
# GA4 Measurement ID (format: G-XXXXXXXXXX)
GA4_MEASUREMENT_ID=G-XXXXXXXXXX

# GA4 Measurement Protocol API Secret
GA4_API_SECRET=your_api_secret_here

# GA4 Property ID
GA4_PROPERTY_ID=123456789
```

## Site Configuration

```bash
# Base URL for canonical URLs
SITE_URL=https://urbanhive.co.ke
CANONICAL_BASE_URL=https://urbanhive.co.ke

# API URL for client-side SDK
API_URL=https://api.urbanhive.co.ke

# Frontend URL
FRONTEND_URL=https://urbanhive.co.ke
```

## Event Tracking Configuration

```bash
# Enable tracking
ENABLE_CLIENT_TRACKING=True
ENABLE_SERVER_TRACKING=True

# Event Gateway settings
EVENT_GATEWAY_SHARED_SECRET=your_shared_secret_here
EVENT_GATEWAY_RATE=300/minute
LEAD_INTAKE_RATE=200/minute
```

## CRM Integration

```bash
# HubSpot
HUBSPOT_API_KEY=your_hubspot_api_key_here
HUBSPOT_PORTAL_ID=your_portal_id
HUBSPOT_WEBHOOK_SECRET=your_webhook_secret_here

# Zoho CRM
ZOHO_CRM_CLIENT_ID=your_client_id_here
ZOHO_CRM_CLIENT_SECRET=your_client_secret_here
ZOHO_CRM_REFRESH_TOKEN=your_refresh_token_here

# Primary CRM
PRIMARY_CRM=hubspot
```

## AI Copilot Configuration

```bash
# OpenAI API Key
OPENAI_API_KEY=sk-your_openai_api_key_here

# AI Model settings
AI_DEFAULT_MODEL=gpt-4o
AI_FALLBACK_MODEL=gpt-3.5-turbo
AI_REQUEST_TIMEOUT=30
```

## Marketing Sync Schedules

```bash
# Sync intervals (seconds)
META_RECONCILIATION_INTERVAL=900
META_INSIGHTS_SYNC_INTERVAL=3600
GOOGLE_INSIGHTS_SYNC_INTERVAL=3600

# Cron schedules
FUNNEL_AGGREGATION_SCHEDULE=0 7 * * *
WEEKLY_AI_REPORT_SCHEDULE=0 9 * * 1
LOCATION_STATS_SCHEDULE=0 0 * * 0
```

## Encryption & Security

```bash
# Fernet encryption key for OAuth tokens
ENCRYPTION_KEY=your_fernet_key_here

# PII hashing salt
PII_HASH_SALT=your_random_salt_for_hashing
```

---

## How to Generate Keys

### Fernet Encryption Key
```python
from cryptography.fernet import Fernet
print(Fernet.generate_key().decode())
```

### Random Salt/Secret
```python
import secrets
print(secrets.token_urlsafe(32))
```

---

## Setup Steps

1. Create a Meta App at [developers.facebook.com](https://developers.facebook.com)
2. Create a Google Cloud Project and enable the required APIs
3. Set up Google Ads API access
4. Configure GA4 Measurement Protocol
5. Set up CRM integrations (HubSpot/Zoho)
6. Generate encryption keys
7. Configure Redis for Celery

For detailed setup instructions, see the [OAuth Setup Guide](OAUTH_SETUP_GUIDE.md).









