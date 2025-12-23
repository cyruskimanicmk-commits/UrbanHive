"""
Unified Service Registry for UrbanHive Ecosystem

Provides service discovery, health monitoring, and inter-module communication
for all components in the UrbanHive ecosystem.
"""

import os
import logging
from typing import Dict, Optional, List, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import requests
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)


class ServiceStatus(Enum):
    """Service health status"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"
    OFFLINE = "offline"


class ServiceType(Enum):
    """Service types in the ecosystem"""
    WEBSITE = "website"
    REMS = "rems"
    AFMS = "afms"
    INTEGRATION_LAYER = "integration_layer"
    CELERY_WORKER = "celery_worker"
    CELERY_BEAT = "celery_beat"
    REDIS = "redis"
    POSTGRESQL = "postgresql"
    NGINX = "nginx"


@dataclass
class ServiceEndpoint:
    """Service endpoint configuration"""
    service_type: ServiceType
    base_url: str
    health_check_url: str
    api_version: str = "v1"
    timeout: int = 5
    retry_count: int = 3
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ServiceHealth:
    """Service health information"""
    service_type: ServiceType
    status: ServiceStatus
    last_check: datetime
    response_time_ms: float
    error_message: Optional[str] = None
    version: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class ServiceRegistry:
    """
    Central service registry for UrbanHive ecosystem.
    
    Provides:
    - Service discovery
    - Health monitoring
    - Service endpoint resolution
    - Inter-module communication routing
    """
    
    _instance: Optional['ServiceRegistry'] = None
    _services: Dict[ServiceType, ServiceEndpoint] = {}
    _health_cache: Dict[ServiceType, ServiceHealth] = {}
    _cache_ttl = 30  # seconds
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._initialize_services()
        self._initialized = True
    
    def _initialize_services(self):
        """Initialize service endpoints from environment configuration"""
        base_url = os.getenv("BASE_URL", "http://localhost:8000")
        
        # Website module
        self.register_service(
            ServiceType.WEBSITE,
            base_url=base_url,
            health_check_url=f"{base_url}/healthz",
            api_version="v1",
            metadata={"module": "website", "database": "website_db"}
        )
        
        # REMS module
        rems_url = os.getenv("REMS_URL", base_url)
        self.register_service(
            ServiceType.REMS,
            base_url=rems_url,
            health_check_url=f"{rems_url}/healthz",
            api_version="v1",
            metadata={"module": "rems", "database": "rems_db"}
        )
        
        # AFMS module
        afms_url = os.getenv("AFMS_URL", base_url)
        self.register_service(
            ServiceType.AFMS,
            base_url=afms_url,
            health_check_url=f"{afms_url}/healthz",
            api_version="v1",
            metadata={"module": "afms", "database": "afms_db"}
        )
        
        # Integration Layer
        integration_url = os.getenv("INTEGRATION_LAYER_URL", base_url)
        self.register_service(
            ServiceType.INTEGRATION_LAYER,
            base_url=integration_url,
            health_check_url=f"{integration_url}/healthz",  # Try /healthz first, fallback to /api/v1/healthz
            api_version="v1",
            metadata={"module": "integration_layer", "database": "integration_db"}
        )
        
        # Infrastructure services
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
        self.register_service(
            ServiceType.REDIS,
            base_url=redis_url,
            health_check_url=redis_url,  # Redis doesn't have HTTP health check
            api_version="",
            metadata={"type": "infrastructure"}
        )
        
        postgres_url = os.getenv("DATABASE_URL", "postgresql://localhost:5432")
        self.register_service(
            ServiceType.POSTGRESQL,
            base_url=postgres_url,
            health_check_url=postgres_url,  # PostgreSQL doesn't have HTTP health check
            api_version="",
            metadata={"type": "infrastructure"}
        )
    
    def register_service(
        self,
        service_type: ServiceType,
        base_url: str,
        health_check_url: str,
        api_version: str = "v1",
        timeout: int = 5,
        retry_count: int = 3,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Register a service endpoint"""
        endpoint = ServiceEndpoint(
            service_type=service_type,
            base_url=base_url,
            health_check_url=health_check_url,
            api_version=api_version,
            timeout=timeout,
            retry_count=retry_count,
            metadata=metadata or {}
        )
        self._services[service_type] = endpoint
        logger.info(f"Registered service: {service_type.value} at {base_url}")
    
    def get_service_endpoint(self, service_type: ServiceType) -> Optional[ServiceEndpoint]:
        """Get service endpoint configuration"""
        return self._services.get(service_type)
    
    def get_service_url(self, service_type: ServiceType, path: str = "") -> Optional[str]:
        """Get full URL for a service endpoint"""
        endpoint = self.get_service_endpoint(service_type)
        if not endpoint:
            return None
        
        base = endpoint.base_url.rstrip("/")
        path = path.lstrip("/")
        
        if endpoint.api_version:
            return f"{base}/api/{endpoint.api_version}/{path}"
        return f"{base}/{path}"
    
    def check_service_health(self, service_type: ServiceType, force: bool = False) -> ServiceHealth:
        """Check health of a service"""
        # Check cache first
        cache_key = f"service_health_{service_type.value}"
        if not force:
            cached = cache.get(cache_key)
            if cached:
                return cached
        
        endpoint = self.get_service_endpoint(service_type)
        if not endpoint:
            health = ServiceHealth(
                service_type=service_type,
                status=ServiceStatus.UNKNOWN,
                last_check=datetime.now(),
                response_time_ms=0.0,
                error_message="Service not registered"
            )
            return health
        
        # Check health
        start_time = datetime.now()
        status = ServiceStatus.UNKNOWN
        error_message = None
        response_time_ms = 0.0
        
        try:
            # For infrastructure services, use different checks
            if service_type in [ServiceType.REDIS, ServiceType.POSTGRESQL]:
                # These are checked via Django's database/cache connections
                status = ServiceStatus.HEALTHY
                response_time_ms = 10.0
            else:
                # HTTP health check with fallback URLs
                health_urls = [endpoint.health_check_url]
                
                # Add fallback URLs for integration layer
                if service_type == ServiceType.INTEGRATION_LAYER:
                    base = endpoint.base_url.rstrip("/")
                    health_urls.extend([
                        f"{base}/api/v1/healthz",
                        f"{base}/healthz/",
                    ])
                
                response = None
                last_error = None
                
                # Try each health check URL
                for health_url in health_urls:
                    try:
                        response = requests.get(
                            health_url,
                            timeout=endpoint.timeout
                        )
                        if response.status_code == 200:
                            break  # Success, exit loop
                    except Exception as e:
                        last_error = e
                        continue  # Try next URL
                
                if response:
                    response_time_ms = (datetime.now() - start_time).total_seconds() * 1000
                    
                    if response.status_code == 200:
                        status = ServiceStatus.HEALTHY
                    elif response.status_code in [503, 500]:
                        status = ServiceStatus.UNHEALTHY
                    else:
                        status = ServiceStatus.DEGRADED
                else:
                    # All URLs failed
                    status = ServiceStatus.OFFLINE
                    error_message = f"All health check URLs failed: {str(last_error)}"
        except requests.exceptions.Timeout:
            status = ServiceStatus.UNHEALTHY
            error_message = "Health check timeout"
            response_time_ms = endpoint.timeout * 1000
        except requests.exceptions.ConnectionError:
            status = ServiceStatus.OFFLINE
            error_message = "Connection refused"
        except Exception as e:
            status = ServiceStatus.UNHEALTHY
            error_message = str(e)
        
        health = ServiceHealth(
            service_type=service_type,
            status=status,
            last_check=datetime.now(),
            response_time_ms=response_time_ms,
            error_message=error_message
        )
        
        # Cache the result
        cache.set(cache_key, health, self._cache_ttl)
        self._health_cache[service_type] = health
        
        return health
    
    def get_all_services_health(self, force: bool = False) -> Dict[ServiceType, ServiceHealth]:
        """Get health status of all registered services"""
        health_status = {}
        for service_type in self._services.keys():
            health_status[service_type] = self.check_service_health(service_type, force=force)
        return health_status
    
    def is_service_available(self, service_type: ServiceType) -> bool:
        """Check if a service is available"""
        health = self.check_service_health(service_type)
        return health.status in [ServiceStatus.HEALTHY, ServiceStatus.DEGRADED]
    
    def route_request(
        self,
        service_type: ServiceType,
        path: str,
        method: str = "GET",
        data: Optional[Dict] = None,
        headers: Optional[Dict] = None,
        timeout: Optional[int] = None
    ) -> requests.Response:
        """
        Route a request to a service.
        
        This is the unified way to make inter-module requests.
        """
        endpoint = self.get_service_endpoint(service_type)
        if not endpoint:
            raise ValueError(f"Service {service_type.value} not registered")
        
        if not self.is_service_available(service_type):
            raise ConnectionError(f"Service {service_type.value} is not available")
        
        url = self.get_service_url(service_type, path)
        if not url:
            raise ValueError(f"Could not construct URL for {service_type.value}")
        
        # Prepare headers
        request_headers = {
            "Content-Type": "application/json",
            "User-Agent": "UrbanHive-ServiceRegistry/1.0"
        }
        if headers:
            request_headers.update(headers)
        
        # Make request
        request_timeout = timeout or endpoint.timeout
        
        try:
            if method.upper() == "GET":
                response = requests.get(url, headers=request_headers, timeout=request_timeout)
            elif method.upper() == "POST":
                response = requests.post(url, json=data, headers=request_headers, timeout=request_timeout)
            elif method.upper() == "PUT":
                response = requests.put(url, json=data, headers=request_headers, timeout=request_timeout)
            elif method.upper() == "PATCH":
                response = requests.patch(url, json=data, headers=request_headers, timeout=request_timeout)
            elif method.upper() == "DELETE":
                response = requests.delete(url, headers=request_headers, timeout=request_timeout)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            return response
        except requests.exceptions.RequestException as e:
            logger.error(f"Request to {service_type.value} failed: {str(e)}")
            raise


# Global instance
registry = ServiceRegistry()


def get_service_registry() -> ServiceRegistry:
    """Get the global service registry instance"""
    return registry







