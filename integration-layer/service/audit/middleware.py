"""
Audit logging middleware.
"""
from django.utils.deprecation import MiddlewareMixin
from .models import AuditLog


class AuditLogMiddleware(MiddlewareMixin):
    """Middleware to log API requests."""
    
    def process_response(self, request, response):
        # Only log authenticated requests to sensitive endpoints
        if not request.user.is_authenticated:
            return response
        
        # Log specific actions (simplified)
        if request.path.startswith("/api/v1/social/") and request.method in ["POST", "PUT", "DELETE"]:
            AuditLog.objects.create(
                user=request.user,
                action=f"{request.method.lower()}_{request.path}",
                resource_type="api_request",
                resource_id=request.path,
                ip_address=self._get_client_ip(request),
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
            )
        
        return response
    
    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            ip = x_forwarded_for.split(",")[0]
        else:
            ip = request.META.get("REMOTE_ADDR")
        return ip





