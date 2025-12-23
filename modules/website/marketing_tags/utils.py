"""
Utility functions for retrieving marketing tag configurations.
"""
from typing import Dict, List, Optional
from django.conf import settings
from .models import MarketingTagConfig


def get_current_environment() -> str:
    """
    Get the current environment based on Django settings.
    
    Returns:
        Environment string: 'development', 'staging', or 'production'
    """
    # Check DEBUG setting
    if settings.DEBUG:
        return "development"
    
    # Check environment variable
    django_env = getattr(settings, "DJANGO_ENV", "").lower()
    if django_env in ["development", "dev"]:
        return "development"
    elif django_env in ["staging", "stage"]:
        return "staging"
    elif django_env in ["production", "prod"]:
        return "production"
    
    # Default to production if not specified
    return "production"


def get_tag_config(
    tag_type: str,
    environment: Optional[str] = None,
    active_only: bool = True,
) -> Optional[MarketingTagConfig]:
    """
    Get a single tag configuration.
    
    Args:
        tag_type: Type of tag (e.g., 'gtm', 'facebook_pixel')
        environment: Environment (default: current environment)
        active_only: Only return active configurations (default: True)
    
    Returns:
        MarketingTagConfig instance or None
    """
    if environment is None:
        environment = get_current_environment()
    
    queryset = MarketingTagConfig.objects.filter(
        tag_type=tag_type,
        environment=environment,
    )
    
    if active_only:
        queryset = queryset.filter(is_active=True)
    
    # Return highest priority first
    return queryset.order_by("-priority").first()


def get_all_tags(
    environment: Optional[str] = None,
    active_only: bool = True,
    tag_types: Optional[List[str]] = None,
) -> List[MarketingTagConfig]:
    """
    Get all tag configurations for an environment.
    
    Args:
        environment: Environment (default: current environment)
        active_only: Only return active configurations (default: True)
        tag_types: Optional list of tag types to filter by
    
    Returns:
        List of MarketingTagConfig instances ordered by priority
    """
    if environment is None:
        environment = get_current_environment()
    
    queryset = MarketingTagConfig.objects.filter(environment=environment)
    
    if active_only:
        queryset = queryset.filter(is_active=True)
    
    if tag_types:
        queryset = queryset.filter(tag_type__in=tag_types)
    
    return list(queryset.order_by("-priority", "tag_type"))


def get_tag_dict(
    environment: Optional[str] = None,
    active_only: bool = True,
) -> Dict[str, Dict[str, any]]:
    """
    Get all tags as a dictionary organized by tag type.
    
    Args:
        environment: Environment (default: current environment)
        active_only: Only return active configurations (default: True)
    
    Returns:
        Dictionary with tag_type as key and config dict as value
    """
    tags = get_all_tags(environment=environment, active_only=active_only)
    
    result = {}
    for tag in tags:
        result[tag.tag_type] = {
            "id": tag.id,
            "name": tag.name,
            "environment": tag.environment,
            "tag_id": tag.display_id,
            "container_id": tag.container_id,
            "pixel_id": tag.pixel_id,
            "tracking_id": tag.tracking_id,
            "api_key": tag.api_key,
            "measurement_id": tag.measurement_id,
            "script_url": tag.script_url,
            "script_code": tag.script_code,
            "custom_config": tag.custom_config,
            "priority": tag.priority,
        }
    
    return result


def get_gtm_container_id(environment: Optional[str] = None) -> Optional[str]:
    """Get GTM container ID for environment."""
    config = get_tag_config("gtm", environment=environment)
    return config.container_id if config else None


def get_facebook_pixel_id(environment: Optional[str] = None) -> Optional[str]:
    """Get Facebook Pixel ID for environment."""
    config = get_tag_config("facebook_pixel", environment=environment)
    return config.pixel_id if config else None


def get_google_ads_id(environment: Optional[str] = None) -> Optional[str]:
    """Get Google Ads tracking ID for environment."""
    config = get_tag_config("google_ads", environment=environment)
    return config.tracking_id if config else None


def get_ga_measurement_id(environment: Optional[str] = None) -> Optional[str]:
    """Get Google Analytics measurement ID for environment."""
    config = get_tag_config("google_analytics", environment=environment)
    return config.measurement_id if config else None


def get_segment_key(environment: Optional[str] = None) -> Optional[str]:
    """Get Segment API key for environment."""
    config = get_tag_config("segment", environment=environment)
    return config.api_key if config else None

