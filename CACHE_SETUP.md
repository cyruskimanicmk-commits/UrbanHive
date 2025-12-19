# Redis Caching Setup Guide

This guide explains how Redis caching is configured and used in the Django marketing site.

## Overview

Redis caching is implemented for frequently accessed API endpoints to improve performance and reduce database load. The caching strategy uses:

- **Redis Backend**: Fast in-memory cache storage
- **Per-Endpoint Timeouts**: Different cache durations based on data freshness requirements
- **User-Specific Caching**: Separate cache entries for authenticated users
- **Cache Invalidation**: Automatic cache invalidation on data updates

## Configuration

### Settings

Located in `marketing_site/settings.py`:

```python
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": os.getenv("REDIS_CACHE_URL", "redis://localhost:6379/1"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
            "COMPRESSOR": "django_redis.compressors.zlib.ZlibCompressor",
            "IGNORE_EXCEPTIONS": True,  # Don't crash if Redis is unavailable
        },
        "KEY_PREFIX": "marketing_site",
        "TIMEOUT": 300,  # 5 minutes default
        "VERSION": 1,
    }
}

# Cache timeouts (seconds)
CACHE_DEFAULT_TIMEOUT = 300  # 5 minutes
CACHE_DASHBOARD_TIMEOUT = 60  # 1 minute for dashboard metrics
CACHE_LEAD_LIST_TIMEOUT = 30  # 30 seconds for lead lists
CACHE_CONSENT_TIMEOUT = 60  # 1 minute for consent status
```

### Environment Variables

Add to `.env`:

```bash
# Redis Cache URL (defaults to Celery broker URL on DB 1)
REDIS_CACHE_URL=redis://localhost:6379/1

# Cache timeouts (seconds)
CACHE_DEFAULT_TIMEOUT=300
CACHE_DASHBOARD_TIMEOUT=60
CACHE_LEAD_LIST_TIMEOUT=30
CACHE_CONSENT_TIMEOUT=60

# Cache version (increment to invalidate all cache)
CACHE_VERSION=1
```

## Cached Endpoints

### 1. Dashboard Metrics

**Endpoint**: `GET /api/dashboard/metrics/`

**Cache Duration**: 60 seconds

**Strategy**: Public cache (all users see same data)

**Cache Key**: `marketing_site:dashboard_metrics:*`

**Example**:
```python
@cache_page(timeout=60, key_prefix="dashboard_metrics")
def dashboard_metrics_endpoint(request):
    # Returns aggregated KPI metrics
    ...
```

### 2. Lead List

**Endpoint**: `GET /api/leads/`

**Cache Duration**: 30 seconds

**Strategy**: Public cache (filtering handled by query params)

**Cache Key**: `marketing_site:lead_list:*`

**Cache Invalidation**: Automatically invalidated when:
- New lead is created
- Lead is updated
- Lead is deleted

**Example**:
```python
@cache_page(timeout=30, key_prefix="lead_list")
def lead_list_view(request):
    # Returns list of leads
    ...
```

### 3. Consent Status

**Endpoints**:
- `GET /api/consent/` - Get all consent records
- `GET /api/consent/{type}/` - Get consent by type
- `GET /api/consent/{type}/active/` - Check active consent

**Cache Duration**: 60 seconds

**Strategy**: User-specific cache (varies by Authorization header)

**Cache Key**: `marketing_site:consent_user_{user_id}:*`

**Cache Invalidation**: Automatically invalidated when:
- User creates/updates consent

**Example**:
```python
@vary_on_headers("Authorization")
@cache_page(timeout=60, key_prefix=f"consent_user_{user.id}")
def consent_endpoint(request):
    # Returns user-specific consent data
    ...
```

## Cache Utilities

### Location

`marketing_site/cache_utils.py`

### Available Functions

#### `invalidate_cache_pattern(pattern)`

Invalidate all cache keys matching a pattern.

```python
from marketing_site.cache_utils import invalidate_cache_pattern

# Invalidate all keys matching pattern
invalidate_cache_pattern("lead_list_*")
```

#### `invalidate_lead_list_cache()`

Invalidate all lead list cache entries.

```python
from marketing_site.cache_utils import invalidate_lead_list_cache

invalidate_lead_list_cache()
```

#### `invalidate_dashboard_cache()`

Invalidate all dashboard metrics cache entries.

```python
from marketing_site.cache_utils import invalidate_dashboard_cache

invalidate_dashboard_cache()
```

#### `invalidate_user_consent_cache(user_id=None)`

Invalidate consent cache for a specific user or all users.

```python
from marketing_site.cache_utils import invalidate_user_consent_cache

# Invalidate for specific user
invalidate_user_consent_cache(user_id=123)

# Invalidate for all users
invalidate_user_consent_cache()
```

## Cache Invalidation

Cache is automatically invalidated when data changes:

### Lead Cache Invalidation

- **On Lead Creation**: Signal handler invalidates lead list cache
- **On Lead Update**: View handler invalidates cache
- **On Lead Delete**: View handler invalidates cache

### Consent Cache Invalidation

- **On Consent Create/Update**: View handler invalidates user-specific cache

### Manual Invalidation

Invalidate cache manually when needed:

```python
from marketing_site.cache_utils import (
    invalidate_lead_list_cache,
    invalidate_dashboard_cache,
    invalidate_user_consent_cache,
)

# Invalidate all lead lists
invalidate_lead_list_cache()

# Invalidate dashboard metrics
invalidate_dashboard_cache()

# Invalidate consent for user ID 123
invalidate_user_consent_cache(user_id=123)
```

## Cache Keys Format

Cache keys follow this format:

```
{KEY_PREFIX}:{key_prefix}:{version}:{hash}
```

Examples:
- `marketing_site:dashboard_metrics:1:hash`
- `marketing_site:lead_list:1:hash`
- `marketing_site:consent_user_123:1:hash`

## Testing Cache

### Check if Cache is Working

1. **Make first request** (cache miss - slower):
   ```bash
   curl -H "Authorization: Bearer YOUR_TOKEN" \
        http://localhost:8000/api/dashboard/metrics/
   ```

2. **Make second request** (cache hit - faster):
   ```bash
   curl -H "Authorization: Bearer YOUR_TOKEN" \
        http://localhost:8000/api/dashboard/metrics/
   ```

3. **Check Redis**:
   ```bash
   redis-cli
   > KEYS marketing_site:*
   ```

### Verify Cache Invalidation

1. Create a new lead:
   ```bash
   curl -X POST http://localhost:8000/api/leads/ \
        -H "Authorization: Bearer YOUR_TOKEN" \
        -H "Content-Type: application/json" \
        -d '{"name": "Test", "email": "test@example.com"}'
   ```

2. Check Redis - lead list cache should be cleared:
   ```bash
   redis-cli
   > KEYS marketing_site:lead_list:*
   # Should return empty or only new entries
   ```

## Monitoring

### Redis Commands

**View all cache keys:**
```bash
redis-cli KEYS "marketing_site:*"
```

**Get cache key value:**
```bash
redis-cli GET "marketing_site:dashboard_metrics:1:hash"
```

**Get cache key TTL:**
```bash
redis-cli TTL "marketing_site:dashboard_metrics:1:hash"
```

**Clear all cache:**
```bash
redis-cli FLUSHDB
```

**Get cache statistics:**
```bash
redis-cli INFO stats
```

### Prometheus Metrics

Cache performance is tracked via Prometheus:

- `marketing_cache_hits_total` - Total cache hits
- `marketing_cache_misses_total` - Total cache misses

## Best Practices

### 1. Cache Timeouts

Choose appropriate timeouts based on:
- **Data Freshness Requirements**: How often data changes
- **User Expectations**: How fresh data should be
- **Load**: Higher traffic = longer cache times

Recommended:
- **Dashboard Metrics**: 60 seconds (data updates every minute)
- **Lead Lists**: 30 seconds (can change frequently)
- **Consent Status**: 60 seconds (rarely changes)

### 2. Cache Invalidation

Always invalidate cache when:
- Creating new records
- Updating existing records
- Deleting records

### 3. User-Specific Caching

Use `vary_on_headers("Authorization")` for user-specific endpoints:
```python
@vary_on_headers("Authorization")
@cache_page(timeout=60, key_prefix="user_specific")
def my_view(request):
    ...
```

### 4. Cache Versioning

Increment `CACHE_VERSION` in settings to invalidate all cache:
```python
CACHE_VERSION = 2  # All cache invalidated
```

### 5. Error Handling

Cache failures should not break the application. The `IGNORE_EXCEPTIONS` option ensures the app continues if Redis is unavailable.

## Troubleshooting

### Cache Not Working

1. **Check Redis Connection**:
   ```bash
   redis-cli PING
   # Should return: PONG
   ```

2. **Check Configuration**:
   ```python
   from django.core.cache import cache
   cache.set("test", "value", 60)
   assert cache.get("test") == "value"
   ```

3. **Check Cache Keys**:
   ```bash
   redis-cli KEYS "marketing_site:*"
   ```

### Cache Always Miss

- Check cache timeout hasn't expired
- Verify cache key is correct
- Check if cache was invalidated

### Stale Data

- Reduce cache timeout
- Ensure cache invalidation is working
- Check cache invalidation triggers

## Performance Impact

### Expected Improvements

- **Dashboard Metrics**: 80-90% faster response times
- **Lead Lists**: 70-85% faster response times
- **Consent Status**: 75-90% faster response times

### Database Load Reduction

- **Dashboard Metrics**: ~95% reduction in queries
- **Lead Lists**: ~90% reduction in queries
- **Consent Status**: ~95% reduction in queries

## Additional Resources

- [Django Cache Framework](https://docs.djangoproject.com/en/4.2/topics/cache/)
- [django-redis Documentation](https://django-redis.readthedocs.io/)
- [Redis Documentation](https://redis.io/documentation)

