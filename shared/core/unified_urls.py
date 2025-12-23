"""
Unified URL Routing for UrbanHive Ecosystem

Provides unified URL routing that aggregates all modules.
"""

from django.urls import path, include
from django.conf import settings
from django.http import JsonResponse
from shared.core.service_registry import get_service_registry, ServiceType
from shared.core.unified_responses import success_response


def ecosystem_health_view(request):
    """Unified ecosystem health check"""
    registry = get_service_registry()
    health_status = registry.get_all_services_health(force=True)
    
    # Determine overall health
    all_healthy = all(
        health.status.value in ["healthy", "degraded"]
        for health in health_status.values()
    )
    
    return success_response(
        data={
            "ecosystem_status": "healthy" if all_healthy else "degraded",
            "services": {
                service_type.value: {
                    "status": health.status.value,
                    "response_time_ms": health.response_time_ms,
                    "last_check": health.last_check.isoformat(),
                    "error": health.error_message
                }
                for service_type, health in health_status.items()
            }
        },
        meta={
            "version": "1.0.0",
            "environment": getattr(settings, "ENVIRONMENT", "development")
        }
    )


def ecosystem_info_view(request):
    """Ecosystem information endpoint"""
    registry = get_service_registry()
    
    services_info = {}
    for service_type in ServiceType:
        endpoint = registry.get_service_endpoint(service_type)
        if endpoint:
            services_info[service_type.value] = {
                "base_url": endpoint.base_url,
                "api_version": endpoint.api_version,
                "metadata": endpoint.metadata
            }
    
    return success_response(
        data={
            "ecosystem": "UrbanHive",
            "version": "1.0.0",
            "modules": ["website", "rems", "afms", "integration_layer"],
            "services": services_info
        }
    )


# Unified URL patterns
urlpatterns = [
    # Ecosystem-wide endpoints
    path("ecosystem/health/", ecosystem_health_view, name="ecosystem_health"),
    path("ecosystem/info/", ecosystem_info_view, name="ecosystem_info"),
    
    # Module-specific routes (these will be included by each module's urls.py)
    # The integration layer acts as the main entry point
]







