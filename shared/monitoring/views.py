"""
Views for Prometheus metrics endpoint.
"""
from django.http import HttpResponse
from django.views.decorators.http import require_http_methods
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST
import logging

logger = logging.getLogger(__name__)


@require_http_methods(["GET"])
def metrics_view(request):
    """
    Prometheus metrics endpoint.
    
    Returns metrics in Prometheus format.
    Access at: /metrics/
    """
    try:
        metrics = generate_latest()
        return HttpResponse(metrics, content_type=CONTENT_TYPE_LATEST)
    except Exception as e:
        logger.error(f"Error generating Prometheus metrics: {str(e)}", exc_info=True)
        return HttpResponse(
            f"Error generating metrics: {str(e)}",
            status=500,
            content_type="text/plain",
        )


@require_http_methods(["GET"])
def healthz_view(request):
    """Kubernetes/Docker liveness probe: basic process health."""
    return HttpResponse("OK", content_type="text/plain", status=200)


@require_http_methods(["GET"])
def readyz_view(request):
    """Kubernetes/Docker readiness probe: checks DB and Redis connectivity."""
    from django.db import connection
    from django.core.cache import cache
    
    try:
        # Check database
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
        
        # Check Redis/cache
        cache.set("health_check", "ok", 5)
        cache.get("health_check")
        
        return HttpResponse("OK", content_type="text/plain", status=200)
    except Exception as e:
        logger.error(f"Readiness check failed: {e}", exc_info=True)
        return HttpResponse(f"Not ready: {e}", content_type="text/plain", status=503)
