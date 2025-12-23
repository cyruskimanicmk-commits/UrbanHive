"""
Unified Core Components for UrbanHive Ecosystem

This package provides unified components that integrate all modules
in the UrbanHive ecosystem for seamless operation.
"""

from .service_registry import (
    ServiceRegistry,
    ServiceType,
    ServiceStatus,
    get_service_registry,
    registry
)

from .unified_config import (
    UnifiedConfig,
    DatabaseConfig,
    RedisConfig,
    CeleryConfig,
    SecurityConfig,
    LoggingConfig,
    get_config,
    config
)

from .unified_responses import (
    UnifiedResponseFormatter,
    APIResponse,
    success_response,
    error_response,
    formatter
)

from .unified_exceptions import (
    UrbanHiveException,
    ServiceUnavailableException,
    ValidationException,
    NotFoundException,
    UnauthorizedException,
    ForbiddenException,
    ConflictException,
    RateLimitException,
    IntegrationException,
    handle_exception
)

from .unified_middleware import (
    UnifiedExceptionMiddleware,
    UnifiedLoggingMiddleware,
    UnifiedCorsMiddleware,
    UnifiedSecurityHeadersMiddleware
)

from .unified_urls import (
    ecosystem_health_view,
    ecosystem_info_view,
    urlpatterns
)

__all__ = [
    # Service Registry
    "ServiceRegistry",
    "ServiceType",
    "ServiceStatus",
    "get_service_registry",
    "registry",
    
    # Configuration
    "UnifiedConfig",
    "DatabaseConfig",
    "RedisConfig",
    "CeleryConfig",
    "SecurityConfig",
    "LoggingConfig",
    "get_config",
    "config",
    
    # Responses
    "UnifiedResponseFormatter",
    "APIResponse",
    "success_response",
    "error_response",
    "formatter",
    
    # Exceptions
    "UrbanHiveException",
    "ServiceUnavailableException",
    "ValidationException",
    "NotFoundException",
    "UnauthorizedException",
    "ForbiddenException",
    "ConflictException",
    "RateLimitException",
    "IntegrationException",
    "handle_exception",
    
    # Middleware
    "UnifiedExceptionMiddleware",
    "UnifiedLoggingMiddleware",
    "UnifiedCorsMiddleware",
    "UnifiedSecurityHeadersMiddleware",
    
    # URLs
    "ecosystem_health_view",
    "ecosystem_info_view",
    "urlpatterns",
]







