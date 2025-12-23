"""
Unified API Gateway for UrbanHive Ecosystem

Routes requests to appropriate modules based on URL patterns.
"""
import logging
from typing import Optional
from django.http import JsonResponse, HttpRequest, HttpResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from shared.core.service_registry import get_service_registry, ServiceType
from shared.core.unified_responses import error_response
from shared.core.unified_exceptions import ServiceUnavailableException
import requests

logger = logging.getLogger(__name__)


@csrf_exempt
@require_http_methods(["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
def unified_gateway_view(request: HttpRequest) -> HttpResponse:
    """
    Unified API gateway that routes requests to appropriate modules.
    
    Routing rules:
    - /api/v1/leads/* -> Website module
    - /api/v1/listings/* -> REMS module
    - /api/v1/finance/* -> AFMS module
    - /api/v1/events/* -> Integration Layer
    - /api/v1/integration/* -> Integration Layer
    - /ecosystem/* -> Current module (ecosystem endpoints)
    """
    registry = get_service_registry()
    
    # Get path from request
    path = request.path.lstrip("/")
    
    # Determine target service based on path
    target_service = _determine_target_service(path)
    
    if not target_service:
        return error_response(
            message=f"No service found for path: {path}",
            status_code=404
        )
    
    # Check if service is available
    if not registry.is_service_available(target_service):
        raise ServiceUnavailableException(
            f"Service {target_service.value} is not available"
        )
    
    # Get service URL
    service_url = registry.get_service_url(target_service, path)
    if not service_url:
        return error_response(
            message=f"Could not construct URL for service {target_service.value}",
            status_code=500
        )
    
    # Forward request to target service
    try:
        # Prepare headers
        headers = {
            "Content-Type": request.content_type or "application/json",
        }
        
        # Forward authorization header if present
        if "Authorization" in request.headers:
            headers["Authorization"] = request.headers["Authorization"]
        
        # Forward request ID if present
        if hasattr(request, "_request_id"):
            headers["X-Request-ID"] = request._request_id
        
        # Prepare request data
        data = None
        if request.body:
            try:
                import json
                data = json.loads(request.body)
            except json.JSONDecodeError:
                data = request.body
        
        # Make request to target service
        response = registry.route_request(
            service_type=target_service,
            path=path,
            method=request.method,
            data=data if isinstance(data, dict) else None,
            headers=headers,
            timeout=30
        )
        
        # Return response
        return JsonResponse(
            response.json() if response.content else {},
            status=response.status_code,
            safe=False
        )
        
    except Exception as e:
        logger.error(f"Gateway routing error: {str(e)}", exc_info=True)
        return error_response(
            message=f"Gateway error: {str(e)}",
            status_code=500
        )


def _determine_target_service(path: str) -> Optional[ServiceType]:
    """Determine target service based on URL path"""
    path_lower = path.lower()
    
    # Website module routes
    if any(path_lower.startswith(prefix) for prefix in [
        "api/v1/leads",
        "api/v1/consent",
        "api/v1/analytics",
        "api/v1/webhooks",
    ]):
        return ServiceType.WEBSITE
    
    # REMS module routes
    if any(path_lower.startswith(prefix) for prefix in [
        "api/v1/listings",
        "api/v1/properties",
        "api/v1/sales",
        "api/v1/projects",
        "api/v1/parcels",
        "api/v1/plots",
        "api/v1/parties",
    ]):
        return ServiceType.REMS
    
    # AFMS module routes
    if any(path_lower.startswith(prefix) for prefix in [
        "api/v1/finance",
        "api/v1/accounting",
        "api/v1/receipts",
        "api/v1/invoices",
        "api/v1/journals",
    ]):
        return ServiceType.AFMS
    
    # Integration Layer routes (default)
    if any(path_lower.startswith(prefix) for prefix in [
        "api/v1/events",
        "api/v1/integration",
        "api/v1/sync",
        "api/v1/social",
        "api/v1/google",
        "api/v1/microsoft365",
    ]):
        return ServiceType.INTEGRATION_LAYER
    
    # Ecosystem endpoints are handled by current module
    if path_lower.startswith("ecosystem/"):
        return None  # Handle locally
    
    # Default to integration layer for unknown paths
    return ServiceType.INTEGRATION_LAYER

