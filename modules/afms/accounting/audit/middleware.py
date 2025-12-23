"""
Django middleware for logging API requests and responses.
"""
import json
import time
import logging
from django.utils.deprecation import MiddlewareMixin
from django.contrib.auth import get_user_model
from django.http import JsonResponse
from django.utils import timezone
from .models import AuditLog

User = get_user_model()
logger = logging.getLogger(__name__)


class AuditLoggingMiddleware(MiddlewareMixin):
    """
    Middleware that logs all API requests and responses to AuditLog model.
    
    Logs:
    - User ID (authenticated or null for anonymous)
    - Endpoint path
    - HTTP method
    - Status code
    - Request IP address
    - Response time
    - Timestamp
    - Optional: Request/response bodies (configurable)
    
    Configuration:
    - AUDIT_LOG_REQUEST_BODY: Log request bodies (default: True)
    - AUDIT_LOG_RESPONSE_BODY: Log response bodies (default: False)
    - AUDIT_LOG_SENSITIVE_FIELDS: List of fields to exclude from logs
    - AUDIT_LOG_MAX_BODY_LENGTH: Maximum length of body to log (default: 10000)
    """
    
    # Fields that should be filtered from request/response logs
    SENSITIVE_FIELDS = [
        "password",
        "token",
        "secret",
        "api_key",
        "access_token",
        "refresh_token",
        "authorization",
        "credit_card",
        "cvv",
        "ssn",
        "social_security",
    ]
    
    def __init__(self, get_response):
        self.get_response = get_response
        # Configuration from settings (with defaults)
        from django.conf import settings
        self.log_request_body = getattr(settings, "AUDIT_LOG_REQUEST_BODY", True)
        self.log_response_body = getattr(settings, "AUDIT_LOG_RESPONSE_BODY", False)
        self.max_body_length = getattr(settings, "AUDIT_LOG_MAX_BODY_LENGTH", 10000)
        self.sensitive_fields = getattr(
            settings, "AUDIT_LOG_SENSITIVE_FIELDS", self.SENSITIVE_FIELDS
        )
        # Paths to exclude from logging (optional)
        self.excluded_paths = getattr(settings, "AUDIT_LOG_EXCLUDED_PATHS", ["/admin", "/static", "/media"])
        super().__init__(get_response)
    
    def process_request(self, request):
        """Store request start time and prepare request data."""
        # Skip logging for excluded paths
        if any(request.path.startswith(path) for path in self.excluded_paths):
            return None
        
        # Only log API requests (paths starting with /api/)
        if not request.path.startswith("/api/"):
            return None
        
        # Store start time for response time calculation
        request._audit_start_time = time.time()
        
        # Store request data for logging
        request._audit_data = {
            "method": request.method,
            "path": request.path,
            "query_string": request.META.get("QUERY_STRING", ""),
            "ip": self.get_client_ip(request),
            "user_agent": request.META.get("HTTP_USER_AGENT", ""),
            "user": getattr(request, "user", None),
            "user_id": None,
        }
        
        # Get user ID
        if request._audit_data["user"] and request._audit_data["user"].is_authenticated:
            request._audit_data["user_id"] = request._audit_data["user"].id
        
        # Store request body if enabled
        if self.log_request_body:
            request._audit_data["request_body"] = self.extract_request_body(request)
        
        return None
    
    def process_response(self, request, response):
        """Log the request and response after processing."""
        # Skip logging for excluded paths
        if any(request.path.startswith(path) for path in self.excluded_paths):
            return response
        
        # Only log API requests
        if not request.path.startswith("/api/"):
            return response
        
        # Check if we have audit data (might not exist if process_request wasn't called)
        if not hasattr(request, "_audit_data"):
            return response
        
        try:
            # Calculate response time
            response_time_ms = None
            if hasattr(request, "_audit_start_time"):
                elapsed = time.time() - request._audit_start_time
                response_time_ms = elapsed * 1000  # Convert to milliseconds
            
            # Extract response body if enabled
            response_body = ""
            if self.log_response_body:
                response_body = self.extract_response_body(response)
            
            # Extract error message if applicable
            error_message = ""
            if hasattr(response, "data") and isinstance(response.data, dict):
                error_message = response.data.get("detail", "") or response.data.get("error", "")
            
            # Create audit log entry
            AuditLog.objects.create(
                user=request._audit_data.get("user") if request._audit_data.get("user_id") else None,
                user_id=request._audit_data.get("user_id"),
                request_method=request._audit_data.get("method", ""),
                request_path=request._audit_data.get("path", ""),
                request_query_string=request._audit_data.get("query_string", ""),
                request_ip=request._audit_data.get("ip"),
                request_user_agent=request._audit_data.get("user_agent", ""),
                response_status_code=response.status_code,
                response_time_ms=response_time_ms,
                request_body=self.filter_sensitive_data(
                    request._audit_data.get("request_body")
                ) if self.log_request_body else None,
                response_body=response_body[:self.max_body_length] if response_body else "",
                error_message=error_message,
                metadata={
                    "content_type": request.META.get("CONTENT_TYPE", ""),
                    "referer": request.META.get("HTTP_REFERER", ""),
                },
                timestamp=timezone.now(),
            )
        
        except Exception as e:
            # Log the error but don't break the request
            logger.error(f"Error creating audit log: {str(e)}", exc_info=True)
        
        return response
    
    def get_client_ip(self, request):
        """Extract client IP address from request."""
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            # Take the first IP if multiple (behind proxy)
            ip = x_forwarded_for.split(",")[0].strip()
        else:
            ip = request.META.get("REMOTE_ADDR")
        return ip
    
    def extract_request_body(self, request):
        """Extract and parse request body."""
        try:
            if hasattr(request, "body") and request.body:
                # Try to parse as JSON
                try:
                    body = json.loads(request.body.decode("utf-8"))
                    return body
                except (json.JSONDecodeError, UnicodeDecodeError):
                    # If not JSON, return as string (truncated)
                    body_str = request.body.decode("utf-8", errors="ignore")
                    return {"raw": body_str[:self.max_body_length]}
            return None
        except Exception as e:
            logger.warning(f"Error extracting request body: {str(e)}")
            return None
    
    def extract_response_body(self, response):
        """Extract response body."""
        try:
            if hasattr(response, "content"):
                # Try to parse as JSON
                try:
                    content = json.loads(response.content.decode("utf-8"))
                    return json.dumps(content)
                except (json.JSONDecodeError, UnicodeDecodeError, AttributeError):
                    # If not JSON or not decodable, return as string
                    content_str = str(response.content)
                    return content_str[:self.max_body_length]
            return ""
        except Exception as e:
            logger.warning(f"Error extracting response body: {str(e)}")
            return ""
    
    def filter_sensitive_data(self, data):
        """Filter sensitive fields from data dictionary."""
        if not data or not isinstance(data, dict):
            return data
        
        filtered = {}
        for key, value in data.items():
            key_lower = key.lower()
            
            # Check if this is a sensitive field
            if any(sensitive in key_lower for sensitive in self.sensitive_fields):
                filtered[key] = "[FILTERED]"
            elif isinstance(value, dict):
                # Recursively filter nested dictionaries
                filtered[key] = self.filter_sensitive_data(value)
            elif isinstance(value, list):
                # Filter list items if they're dictionaries
                filtered[key] = [
                    self.filter_sensitive_data(item) if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                filtered[key] = value
        
        return filtered

