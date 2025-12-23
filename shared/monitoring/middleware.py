"""
Prometheus metrics middleware for Django.
"""
import time
import logging
from prometheus_client import Counter, Histogram, Gauge
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)

# Request metrics
http_requests_total = Counter(
    "django_http_requests_total",
    "Total number of HTTP requests",
    ["method", "status", "endpoint"],
)

http_request_duration_seconds = Histogram(
    "django_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=(0.01, 0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, float("inf")),
)

# Error metrics
http_errors_total = Counter(
    "django_http_errors_total",
    "Total number of HTTP errors",
    ["method", "status", "endpoint"],
)

# Business metrics
leads_created_total = Counter(
    "marketing_leads_created_total",
    "Total number of leads created",
    ["lead_source"],
)

conversions_total = Counter(
    "marketing_conversions_total",
    "Total number of conversions",
    ["conversion_type"],
)

api_requests_total = Counter(
    "marketing_api_requests_total",
    "Total number of API requests",
    ["endpoint", "method"],
)

# Active connections gauge
active_connections = Gauge(
    "django_active_connections",
    "Number of active connections",
)


class PrometheusMetricsMiddleware(MiddlewareMixin):
    """
    Middleware to collect Prometheus metrics for HTTP requests.
    
    Tracks:
    - Request count by method, status, endpoint
    - Request latency by method, endpoint
    - Error count by method, status, endpoint
    """
    
    def process_request(self, request):
        """Record request start time."""
        request._prometheus_start_time = time.time()
        active_connections.inc()
        return None
    
    def process_response(self, request, response):
        """Record metrics for response."""
        # Calculate duration
        if hasattr(request, "_prometheus_start_time"):
            duration = time.time() - request._prometheus_start_time
        else:
            duration = 0
        
        # Get endpoint name (path without query string)
        endpoint = request.path
        # Simplify endpoint for grouping (e.g., /api/leads/123 -> /api/leads/:id)
        endpoint = self._simplify_endpoint(endpoint)
        
        # Get method and status
        method = request.method
        status_code = response.status_code
        status_class = f"{status_code // 100}xx"
        
        # Record request count
        http_requests_total.labels(
            method=method,
            status=status_class,
            endpoint=endpoint,
        ).inc()
        
        # Record request duration
        http_request_duration_seconds.labels(
            method=method,
            endpoint=endpoint,
        ).observe(duration)
        
        # Record errors (4xx and 5xx)
        if 400 <= status_code < 600:
            http_errors_total.labels(
                method=method,
                status=status_class,
                endpoint=endpoint,
            ).inc()
        
        # Record API requests
        if endpoint.startswith("/api/"):
            api_requests_total.labels(
                endpoint=endpoint,
                method=method,
            ).inc()
        
        active_connections.dec()
        
        return response
    
    def process_exception(self, request, exception):
        """Record exception as error."""
        endpoint = self._simplify_endpoint(request.path)
        method = request.method
        
        # Record as 5xx error
        http_errors_total.labels(
            method=method,
            status="5xx",
            endpoint=endpoint,
        ).inc()
        
        if hasattr(request, "_prometheus_start_time"):
            active_connections.dec()
        
        return None
    
    def _simplify_endpoint(self, path):
        """
        Simplify endpoint path for better metric grouping.
        
        Replaces IDs and specific values with placeholders.
        Example: /api/leads/123 -> /api/leads/:id
        """
        # Remove trailing slash
        path = path.rstrip("/")
        
        # Replace UUIDs and numeric IDs with placeholders
        import re
        
        # Replace UUIDs
        path = re.sub(
            r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
            ":id",
            path,
            flags=re.IGNORECASE,
        )
        
        # Replace numeric IDs
        path = re.sub(r"/\d+/", "/:id/", path)
        path = re.sub(r"/\d+$", "/:id", path)
        
        return path or "/"


def record_lead_created(lead_source: str = "unknown"):
    """
    Record a lead creation metric.
    
    Args:
        lead_source: Source of the lead
    """
    leads_created_total.labels(lead_source=lead_source).inc()


def record_conversion(conversion_type: str = "general"):
    """
    Record a conversion metric.
    
    Args:
        conversion_type: Type of conversion (e.g., "lead_conversion", "purchase")
    """
    conversions_total.labels(conversion_type=conversion_type).inc()

