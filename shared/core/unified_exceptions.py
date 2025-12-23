"""
Unified Exception Handling for UrbanHive Ecosystem

Provides consistent exception handling across all modules.
"""

from typing import Any, Dict, Optional, List
from rest_framework.exceptions import APIException
from rest_framework import status
import logging

logger = logging.getLogger(__name__)


class UrbanHiveException(APIException):
    """Base exception for UrbanHive ecosystem"""
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    default_detail = "An error occurred"
    default_code = "error"
    
    def __init__(self, detail=None, code=None, errors=None):
        self.detail = detail or self.default_detail
        self.code = code or self.default_code
        self.errors = errors or []
        super().__init__(detail=self.detail, code=self.code)


class ServiceUnavailableException(UrbanHiveException):
    """Service unavailable exception"""
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "Service temporarily unavailable"
    default_code = "service_unavailable"


class ValidationException(UrbanHiveException):
    """Validation exception"""
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "Validation failed"
    default_code = "validation_error"
    
    def __init__(self, detail=None, code=None, errors=None, field_errors=None):
        super().__init__(detail=detail, code=code, errors=errors)
        self.field_errors = field_errors or {}


class NotFoundException(UrbanHiveException):
    """Resource not found exception"""
    status_code = status.HTTP_404_NOT_FOUND
    default_detail = "Resource not found"
    default_code = "not_found"


class UnauthorizedException(UrbanHiveException):
    """Unauthorized exception"""
    status_code = status.HTTP_401_UNAUTHORIZED
    default_detail = "Authentication required"
    default_code = "unauthorized"


class ForbiddenException(UrbanHiveException):
    """Forbidden exception"""
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "Permission denied"
    default_code = "forbidden"


class ConflictException(UrbanHiveException):
    """Conflict exception"""
    status_code = status.HTTP_409_CONFLICT
    default_detail = "Resource conflict"
    default_code = "conflict"


class RateLimitException(UrbanHiveException):
    """Rate limit exception"""
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = "Rate limit exceeded"
    default_code = "rate_limit_exceeded"


class IntegrationException(UrbanHiveException):
    """Integration layer exception"""
    status_code = status.HTTP_502_BAD_GATEWAY
    default_detail = "Integration error"
    default_code = "integration_error"


def handle_exception(exc: Exception) -> Dict[str, Any]:
    """
    Handle exception and return standardized error response.
    
    Args:
        exc: Exception to handle
        
    Returns:
        Dictionary with error details
    """
    if isinstance(exc, UrbanHiveException):
        return {
            "success": False,
            "message": exc.detail,
            "code": exc.code,
            "errors": exc.errors,
            "status_code": exc.status_code
        }
    
    # Log unexpected exceptions
    logger.exception(f"Unexpected exception: {type(exc).__name__}: {str(exc)}")
    
    # Return generic error
    return {
        "success": False,
        "message": "An unexpected error occurred",
        "code": "internal_error",
        "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR
    }







