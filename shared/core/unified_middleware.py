"""
Unified Middleware for UrbanHive Ecosystem

Provides consistent middleware functionality across all modules.
"""

import time
import logging
import traceback
from typing import Callable, Optional
from django.utils.deprecation import MiddlewareMixin
from django.http import JsonResponse, HttpRequest, HttpResponse
from django.conf import settings
from shared.core.unified_exceptions import handle_exception, UrbanHiveException
from shared.core.unified_responses import UnifiedResponseFormatter

logger = logging.getLogger(__name__)


class UnifiedExceptionMiddleware(MiddlewareMixin):
    """
    Unified exception handling middleware.
    
    Catches all exceptions and returns standardized error responses.
    """
    
    def process_exception(self, request: HttpRequest, exception: Exception) -> Optional[HttpResponse]:
        """Process exception and return standardized response"""
        error_info = handle_exception(exception)
        
        # Log error
        logger.error(
            f"Exception in {request.path}: {error_info['message']}",
            exc_info=exception
        )
        
        # Return JSON response
        return JsonResponse(
            {
                "success": False,
                "message": error_info["message"],
                "code": error_info.get("code", "error"),
                "errors": error_info.get("errors", []),
                "timestamp": time.time()
            },
            status=error_info.get("status_code", 500)
        )


class UnifiedLoggingMiddleware(MiddlewareMixin):
    """
    Unified logging middleware.
    
    Logs all requests with consistent format.
    """
    
    def process_request(self, request: HttpRequest):
        """Log request start"""
        request._start_time = time.time()
        request._request_id = f"{int(time.time() * 1000)}-{id(request)}"
        
        logger.info(
            f"Request started: {request.method} {request.path}",
            extra={
                "request_id": request._request_id,
                "method": request.method,
                "path": request.path,
                "user": getattr(request.user, "id", None) if hasattr(request, "user") else None,
                "ip": self._get_client_ip(request)
            }
        )
    
    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        """Log request completion"""
        duration = time.time() - getattr(request, "_start_time", 0)
        request_id = getattr(request, "_request_id", "unknown")
        
        logger.info(
            f"Request completed: {request.method} {request.path} - {response.status_code}",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.path,
                "status_code": response.status_code,
                "duration_ms": duration * 1000,
                "user": getattr(request.user, "id", None) if hasattr(request, "user") else None
            }
        )
        
        # Add request ID to response headers
        response["X-Request-ID"] = request_id
        response["X-Response-Time"] = f"{duration * 1000:.2f}ms"
        
        return response
    
    def _get_client_ip(self, request: HttpRequest) -> str:
        """Get client IP address"""
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            ip = x_forwarded_for.split(",")[0]
        else:
            ip = request.META.get("REMOTE_ADDR")
        return ip


class UnifiedCorsMiddleware(MiddlewareMixin):
    """
    Unified CORS middleware.
    
    Handles CORS headers consistently across all modules.
    """
    
    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        """Add CORS headers"""
        # Get allowed origins from settings
        allowed_origins = getattr(settings, "CORS_ALLOWED_ORIGINS", [])
        origin = request.META.get("HTTP_ORIGIN")
        
        if origin and (not allowed_origins or origin in allowed_origins):
            response["Access-Control-Allow-Origin"] = origin
            response["Access-Control-Allow-Credentials"] = "true"
        
        # Add CORS headers for preflight requests
        if request.method == "OPTIONS":
            response["Access-Control-Allow-Methods"] = "GET, POST, PUT, PATCH, DELETE, OPTIONS"
            response["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-Request-ID"
            response["Access-Control-Max-Age"] = "86400"
        
        return response


class UnifiedSecurityHeadersMiddleware(MiddlewareMixin):
    """
    Unified security headers middleware.
    
    Adds security headers consistently across all modules.
    """
    
    def process_response(self, request: HttpRequest, response: HttpResponse) -> HttpResponse:
        """Add security headers"""
        # Security headers
        response["X-Content-Type-Options"] = "nosniff"
        response["X-Frame-Options"] = "DENY"
        response["X-XSS-Protection"] = "1; mode=block"
        response["Referrer-Policy"] = "strict-origin-when-cross-origin"
        
        # HTTPS only in production
        if not getattr(settings, "DEBUG", False):
            response["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        
        return response

