"""
Cache utilities for Django views.
"""
from functools import wraps
from django.core.cache import cache
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_headers
from django.conf import settings


def cache_page_per_user(timeout, key_prefix="", cache_alias="default"):
    """
    Decorator that caches a view per user.
    
    This decorator creates separate cache entries for each authenticated user
    by including the user ID in the cache key.
    
    Args:
        timeout: Cache timeout in seconds
        key_prefix: Optional prefix for cache keys
        cache_alias: Cache backend alias
        
    Usage:
        @cache_page_per_user(timeout=60, key_prefix="consent")
        def my_view(request):
            ...
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            # Get user identifier
            if request.user.is_authenticated:
                user_id = request.user.id
            else:
                user_id = "anonymous"
            
            # Build cache key
            cache_key_prefix = f"{key_prefix}_user_{user_id}" if key_prefix else f"user_{user_id}"
            
            # Use vary_on_headers to ensure cache varies by user
            # Apply cache_page with custom key function
            from django.views.decorators.cache import cache_page
            
            @vary_on_headers("Authorization")
            @cache_page(timeout=timeout, key_prefix=cache_key_prefix, cache=cache_alias)
            @wraps(view_func)
            def _cached_view(request, *args, **kwargs):
                return view_func(request, *args, **kwargs)
            
            return _cached_view(request, *args, **kwargs)
        
        return _wrapped_view
    return decorator


def invalidate_cache_pattern(pattern):
    """
    Invalidate all cache keys matching a pattern.
    
    Args:
        pattern: Pattern to match (e.g., "lead_list_*")
    """
    try:
        from django_redis import get_redis_connection
        
        redis_client = get_redis_connection("default")
        prefix = settings.CACHES["default"].get("KEY_PREFIX", "")
        full_pattern = f"{prefix}:{pattern}" if prefix else pattern
        
        # Use SCAN to find matching keys
        cursor = 0
        deleted_count = 0
        
        while True:
            cursor, keys = redis_client.scan(cursor, match=full_pattern, count=100)
            if keys:
                deleted_count += redis_client.delete(*keys)
            if cursor == 0:
                break
        
        return deleted_count
    except Exception:
        # If Redis is unavailable or error occurs, fail silently
        return 0


def invalidate_lead_list_cache():
    """Invalidate all lead list cache entries."""
    return invalidate_cache_pattern("lead_list_*")


def invalidate_dashboard_cache():
    """Invalidate all dashboard metrics cache entries."""
    return invalidate_cache_pattern("dashboard_metrics_*")


def invalidate_user_consent_cache(user_id=None):
    """
    Invalidate consent cache for a specific user or all users.
    
    Args:
        user_id: User ID to invalidate. If None, invalidates all user consent caches.
    """
    if user_id:
        pattern = f"consent_user_{user_id}_*"
    else:
        pattern = "consent_user_*"
    
    return invalidate_cache_pattern(pattern)

