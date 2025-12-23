"""
Unified Response Formatting for UrbanHive Ecosystem

Provides consistent API response formatting across all modules.
"""

from typing import Any, Dict, Optional, List
from dataclasses import dataclass
from datetime import datetime
from rest_framework.response import Response
from rest_framework import status
import logging

logger = logging.getLogger(__name__)


@dataclass
class APIResponse:
    """Standardized API response structure"""
    success: bool
    data: Any = None
    message: Optional[str] = None
    errors: Optional[List[Dict[str, Any]]] = None
    meta: Optional[Dict[str, Any]] = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        response = {
            "success": self.success,
            "timestamp": self.timestamp,
        }
        
        if self.data is not None:
            response["data"] = self.data
        
        if self.message:
            response["message"] = self.message
        
        if self.errors:
            response["errors"] = self.errors
        
        if self.meta:
            response["meta"] = self.meta
        
        return response


class UnifiedResponseFormatter:
    """
    Unified response formatter for consistent API responses.
    """
    
    @staticmethod
    def success(
        data: Any = None,
        message: Optional[str] = None,
        meta: Optional[Dict[str, Any]] = None,
        status_code: int = status.HTTP_200_OK
    ) -> Response:
        """Create a successful response"""
        response = APIResponse(
            success=True,
            data=data,
            message=message,
            meta=meta
        )
        return Response(response.to_dict(), status=status_code)
    
    @staticmethod
    def error(
        message: str,
        errors: Optional[List[Dict[str, Any]]] = None,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        meta: Optional[Dict[str, Any]] = None
    ) -> Response:
        """Create an error response"""
        if errors is None:
            errors = [{"message": message}]
        
        response = APIResponse(
            success=False,
            message=message,
            errors=errors,
            meta=meta
        )
        return Response(response.to_dict(), status=status_code)
    
    @staticmethod
    def validation_error(
        errors: Dict[str, List[str]],
        message: str = "Validation failed"
    ) -> Response:
        """Create a validation error response"""
        error_list = [
            {"field": field, "messages": messages}
            for field, messages in errors.items()
        ]
        return UnifiedResponseFormatter.error(
            message=message,
            errors=error_list,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY
        )
    
    @staticmethod
    def not_found(
        resource: str = "Resource",
        message: Optional[str] = None
    ) -> Response:
        """Create a not found response"""
        if message is None:
            message = f"{resource} not found"
        return UnifiedResponseFormatter.error(
            message=message,
            status_code=status.HTTP_404_NOT_FOUND
        )
    
    @staticmethod
    def unauthorized(
        message: str = "Authentication required"
    ) -> Response:
        """Create an unauthorized response"""
        return UnifiedResponseFormatter.error(
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED
        )
    
    @staticmethod
    def forbidden(
        message: str = "Permission denied"
    ) -> Response:
        """Create a forbidden response"""
        return UnifiedResponseFormatter.error(
            message=message,
            status_code=status.HTTP_403_FORBIDDEN
        )
    
    @staticmethod
    def paginated(
        data: List[Any],
        page: int,
        page_size: int,
        total: int,
        message: Optional[str] = None
    ) -> Response:
        """Create a paginated response"""
        meta = {
            "pagination": {
                "page": page,
                "page_size": page_size,
                "total": total,
                "pages": (total + page_size - 1) // page_size if total > 0 else 0
            }
        }
        return UnifiedResponseFormatter.success(
            data=data,
            message=message,
            meta=meta
        )


# Global instance
formatter = UnifiedResponseFormatter()


def success_response(*args, **kwargs) -> Response:
    """Convenience function for success responses"""
    return formatter.success(*args, **kwargs)


def error_response(*args, **kwargs) -> Response:
    """Convenience function for error responses"""
    return formatter.error(*args, **kwargs)







