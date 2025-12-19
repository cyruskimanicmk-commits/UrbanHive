# Rate Limiting (Throttling) Setup Guide

This document describes the rate limiting implementation for Django API endpoints using Django REST Framework throttling.

## Overview

Rate limiting protects API endpoints from abuse and ensures fair resource usage. The implementation uses both **user-based** and **IP-based** throttling, providing layered protection.

## Features

- **User-Based Throttling**: Limits requests per authenticated user
- **IP-Based Throttling**: Limits requests per IP address (for anonymous users)
- **Endpoint-Specific Limits**: Different rate limits for different endpoint types
- **Configurable Rates**: All rates configurable via environment variables
- **Burst Protection**: Short-window throttling to prevent sudden spikes

## Throttling Classes

### Custom Throttle Classes

Located in `marketing_site/throttling.py`:

1. **AuthRateThrottle** - For authenticated authentication endpoints
2. **AnonAuthRateThrottle** - For anonymous authentication endpoints
3. **ConsentRateThrottle** - For authenticated consent endpoints
4. **AnonConsentRateThrottle** - For anonymous consent endpoints
5. **AnalyticsRateThrottle** - For authenticated analytics endpoints
6. **AnonAnalyticsRateThrottle** - For anonymous analytics endpoints
7. **DashboardRateThrottle** - For dashboard/metrics endpoints
8. **WebhookRateThrottle** - For webhook receiver endpoints
9. **BurstRateThrottle** - For burst protection (user-based)
10. **AnonBurstRateThrottle** - For burst protection (IP-based)

## Rate Limits by Endpoint

### Authentication Endpoints (`/api/auth/`)
- **Authenticated Users**: 5 requests/minute
- **Anonymous Users**: 3 requests/minute

**Endpoints:**
- `POST /api/auth/login/` - Login (anonymous)
- `POST /api/auth/register/` - Registration (anonymous)
- `POST /api/auth/refresh/` - Token refresh (anonymous)
- `POST /api/auth/logout/` - Logout (authenticated)
- `GET /api/auth/profile/` - User profile (authenticated)

### Consent Endpoints (`/api/consent/`)
- **Authenticated Users**: 20 requests/minute
- **Anonymous Users**: 10 requests/minute

**Endpoints:**
- `GET/POST /api/consent/` - Consent operations (authenticated)
- `GET /api/consent/{type}/` - Get consent by type (authenticated)
- `GET /api/consent/{type}/active/` - Check active consent (authenticated)

### Analytics Endpoints (`/api/`)
- **Authenticated Users**: 100 requests/minute
- **Anonymous Users**: 60 requests/minute

**Endpoints:**
- `POST /api/facebook/capi/` - Facebook Conversions API (anonymous)
- `POST /api/ga4/measurement/` - GA4 Measurement Protocol (anonymous)

### Dashboard Endpoints (`/api/dashboard/`)
- **Authenticated Users**: 30 requests/minute
- **Anonymous Users**: 10 requests/minute

**Endpoints:**
- `GET /api/dashboard/metrics/` - Dashboard metrics (authenticated)

### Webhook Endpoints (`/api/webhooks/`)
- **All Users**: 200 requests/minute

**Endpoints:**
- `POST /api/webhooks/hubspot/` - HubSpot webhook receiver

### Default Rates (Fallback)
- **Anonymous Users**: 20 requests/hour
- **Authenticated Users**: 1000 requests/hour

## Configuration

### Environment Variables

All rate limits are configurable via environment variables:

```bash
# Authentication
THROTTLE_RATE_AUTH=5/minute
THROTTLE_RATE_ANON_AUTH=3/minute

# Consent
THROTTLE_RATE_CONSENT=20/minute
THROTTLE_RATE_ANON_CONSENT=10/minute

# Analytics
THROTTLE_RATE_ANALYTICS=100/minute
THROTTLE_RATE_ANON_ANALYTICS=60/minute

# Dashboard
THROTTLE_RATE_DASHBOARD=30/minute
THROTTLE_RATE_ANON_DASHBOARD=10/minute

# Webhook
THROTTLE_RATE_WEBHOOK=200/minute

# Burst Protection
THROTTLE_RATE_BURST=10/second
THROTTLE_RATE_ANON_BURST=5/second

# Default (fallback)
THROTTLE_RATE_ANON=20/hour
THROTTLE_RATE_USER=1000/hour
```

### Rate Format

Use the format: `X/period` where:
- `X` is the number of requests
- `period` is one of: `second`, `minute`, `hour`, `day`

Examples:
- `5/minute` - 5 requests per minute
- `100/hour` - 100 requests per hour
- `10/second` - 10 requests per second

## How It Works

### User-Based Throttling

For authenticated users, throttling is based on the user ID:
- Each user has a separate rate limit counter
- Counters reset after the time window expires
- Tracked in Django's cache (default: in-memory)

### IP-Based Throttling

For anonymous users, throttling is based on IP address:
- Each IP has a separate rate limit counter
- IP extracted from `HTTP_X_FORWARDED_FOR` or `REMOTE_ADDR`
- Prevents abuse from single IP addresses

### Throttle Implementation

1. **Request Arrives**: DRF checks throttle classes
2. **Identify User/IP**: Extract user ID or IP address
3. **Check Cache**: Look up current request count in cache
4. **Calculate Remaining**: Determine if request should be allowed
5. **Update Cache**: Increment counter and set expiration
6. **Return Response**: Allow request or return 429 (Too Many Requests)

## Rate Limit Headers

When a rate limit is approached or exceeded, DRF includes headers in the response:

```
X-Throttle-Limit: 5
X-Throttle-Remaining: 2
X-Throttle-Reset: 1640995200
```

- **X-Throttle-Limit**: Maximum requests allowed in the time window
- **X-Throttle-Remaining**: Number of requests remaining in current window
- **X-Throttle-Reset**: Unix timestamp when the rate limit resets

## Rate Limit Exceeded Response

When rate limit is exceeded, the API returns:

```json
{
    "detail": "Request was throttled. Expected available in 45 seconds."
}
```

**HTTP Status Code**: `429 Too Many Requests`

## Testing Rate Limits

### Using cURL

```bash
# Test authentication endpoint (should fail after 3 requests in a minute)
for i in {1..5}; do
  curl -X POST http://localhost:8000/api/auth/login/ \
    -H "Content-Type: application/json" \
    -d '{"email":"test@example.com","password":"test123"}'
  echo ""
done
```

### Using Python Requests

```python
import requests
import time

url = "http://localhost:8000/api/auth/login/"
data = {"email": "test@example.com", "password": "test123"}

# Make 5 requests quickly
for i in range(5):
    response = requests.post(url, json=data)
    print(f"Request {i+1}: Status {response.status_code}")
    if response.status_code == 429:
        print(f"Rate limited! {response.json()}")
    time.sleep(0.1)
```

### Expected Behavior

1. **First 3 requests**: Should succeed (status 200 or 400)
2. **4th request**: Should return 429 (Too Many Requests)
3. **After 1 minute**: Requests should succeed again

## Production Considerations

### Cache Backend

For production, use **Redis** as the cache backend for distributed throttling:

```python
# settings.py
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": "redis://127.0.0.1:6379/1",
    }
}
```

### Load Balancers

If using load balancers, ensure:
- **Sticky Sessions**: Not required (cache is shared)
- **X-Forwarded-For Header**: Properly configured
- **Redis**: Available to all application servers

### Rate Limit Adjustments

Adjust rates based on:
- **Traffic Volume**: Monitor API usage patterns
- **Business Needs**: Higher limits for critical endpoints
- **Attack Patterns**: Lower limits for authentication endpoints

## Monitoring

### Logging

Throttled requests are logged at WARNING level:

```
WARNING: Request was throttled. User: user@example.com, IP: 192.168.1.1
```

### Metrics

Monitor:
- **429 Responses**: Count of rate-limited requests
- **Endpoint Usage**: Requests per endpoint per time period
- **User/IP Patterns**: Identify abusive patterns

## Troubleshooting

### "Too Many Requests" on First Request

- **Check cache backend**: Ensure cache is working
- **Verify timezone**: Rate limit calculations use server timezone
- **Check environment variables**: Verify throttle rates are set correctly

### Rate Limits Not Working

- **Verify throttle classes**: Check `DEFAULT_THROTTLE_CLASSES` in settings
- **Check decorators**: Ensure `@throttle_classes` is applied to views
- **Test cache**: Verify Django cache is functional

### Inconsistent Rate Limiting

- **Multiple servers**: Use shared cache (Redis) for distributed systems
- **Cache expiration**: Verify cache TTL matches rate limit window
- **Clock sync**: Ensure server clocks are synchronized

## Best Practices

1. **Start Conservative**: Begin with strict limits and adjust upward
2. **Monitor Usage**: Track rate limit hits to identify patterns
3. **User Feedback**: Provide clear error messages when rate limited
4. **Graceful Degradation**: Consider rate limit exemptions for critical users
5. **Whitelisting**: Allow trusted IPs to bypass limits if needed

## Additional Resources

- [Django REST Framework Throttling](https://www.django-rest-framework.org/api-guide/throttling/)
- [Redis Cache Backend](https://docs.djangoproject.com/en/4.2/topics/cache/#redis)
- [Rate Limiting Best Practices](https://www.cloudflare.com/learning/bots/what-is-rate-limiting/)

