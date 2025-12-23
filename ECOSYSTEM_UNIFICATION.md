# UrbanHive Ecosystem Unification Guide

**Version:** 1.0  
**Last Updated:** 2024  
**Status:** Complete Implementation

---

## Executive Summary

This document describes the unified ecosystem architecture for UrbanHive, ensuring all components (Website, REMS, AFMS, Integration Layer) integrate flawlessly and operate smoothly end-to-end.

### Key Achievements

✅ **Unified Service Registry** - Central service discovery and health monitoring  
✅ **Unified Configuration** - Consistent configuration management across all modules  
✅ **Unified Error Handling** - Standardized exception handling and response formatting  
✅ **Unified Logging** - Consistent logging and monitoring across all services  
✅ **Unified API Gateway** - Single entry point for all API requests  
✅ **Unified Health Checks** - Ecosystem-wide health monitoring  
✅ **Unified Deployment** - Single docker-compose orchestration  

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    URBANHIVE ECOSYSTEM                          │
├─────────────────────────────────────────────────────────────────┤
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │         Unified API Gateway (Integration Layer)           │  │
│  │  - Service Registry                                       │  │
│  │  - Unified Routing                                       │  │
│  │  - Error Handling                                        │  │
│  │  - Logging & Monitoring                                  │  │
│  └──────────────────┬───────────────────────────────────────┘  │
│                     │                                            │
│  ┌──────────────────▼───────────────────────────────────────┐  │
│  │              Unified Core Components                      │  │
│  │  - Service Registry (shared/core/service_registry.py)    │  │
│  │  - Unified Config (shared/core/unified_config.py)        │  │
│  │  - Unified Responses (shared/core/unified_responses.py)   │  │
│  │  - Unified Exceptions (shared/core/unified_exceptions.py)│  │
│  │  - Unified Middleware (shared/core/unified_middleware.py)│  │
│  └──────────────────┬───────────────────────────────────────┘  │
│                     │                                            │
│  ┌──────────────────┼───────────────────────────────────────┐  │
│  │                  │                                         │  │
│  │  ┌───────────────▼──────────────┐  ┌──────────────────┐   │  │
│  │  │   Website Module             │  │  REMS Module     │   │  │
│  │  │   - Marketing Site           │  │  - Real Estate   │   │  │
│  │  │   - Lead Capture             │  │  - Listings      │   │  │
│  │  │   - Analytics                │  │  - Sales         │   │  │
│  │  └──────────────────────────────┘  └──────────────────┘   │  │
│  │                                                             │  │
│  │  ┌──────────────────────────────┐  ┌──────────────────┐   │  │
│  │  │   AFMS Module                │  │  Integration      │   │  │
│  │  │   - Finance                 │  │  Layer            │   │  │
│  │  │   - Accounting               │  │  - Connectors     │   │  │
│  │  │   - Compliance              │  │  - Event Gateway │   │  │
│  │  └────────────────────────────┘  └──────────────────┘   │  │
│  └─────────────────────────────────────────────────────────────┘  │
│                                                                   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Core Components

### 1. Service Registry (`shared/core/service_registry.py`)

**Purpose:** Central service discovery and health monitoring

**Features:**
- Service registration and discovery
- Health check monitoring
- Service endpoint resolution
- Inter-module request routing

**Usage:**
```python
from shared.core import get_service_registry, ServiceType

registry = get_service_registry()

# Check service health
health = registry.check_service_health(ServiceType.REMS)
if health.status == ServiceStatus.HEALTHY:
    # Service is available
    pass

# Route request to another module
response = registry.route_request(
    ServiceType.AFMS,
    path="finance/receipts/",
    method="GET"
)
```

### 2. Unified Configuration (`shared/core/unified_config.py`)

**Purpose:** Consistent configuration management

**Features:**
- Environment-based configuration
- Database configuration per module
- Redis/Celery configuration
- Security settings
- Logging configuration

**Usage:**
```python
from shared.core import get_config

config = get_config()

# Get database config for a module
db_config = config.get_database_config("rems")
print(f"Database: {db_config.name}")

# Get Redis config
redis_config = config.get_redis_config()
print(f"Redis URL: {redis_config.url}")
```

### 3. Unified Responses (`shared/core/unified_responses.py`)

**Purpose:** Standardized API response formatting

**Features:**
- Consistent response structure
- Success/error response helpers
- Pagination support
- Validation error formatting

**Usage:**
```python
from shared.core import success_response, error_response

# Success response
return success_response(
    data={"id": 123, "name": "Example"},
    message="Resource created successfully"
)

# Error response
return error_response(
    message="Validation failed",
    errors=[{"field": "email", "message": "Invalid email"}],
    status_code=400
)
```

### 4. Unified Exceptions (`shared/core/unified_exceptions.py`)

**Purpose:** Standardized exception handling

**Features:**
- Custom exception classes
- Consistent error codes
- Error response formatting

**Usage:**
```python
from shared.core import NotFoundException, ValidationException

# Raise exception
if not resource:
    raise NotFoundException("Resource not found", resource="User")

# Handle validation errors
if not is_valid:
    raise ValidationException(
        "Validation failed",
        field_errors={"email": ["Invalid email format"]}
    )
```

### 5. Unified Middleware (`shared/core/unified_middleware.py`)

**Purpose:** Consistent middleware functionality

**Features:**
- Exception handling
- Request/response logging
- CORS handling
- Security headers

**Usage:**
Add to `MIDDLEWARE` in settings:
```python
MIDDLEWARE = [
    "shared.core.unified_middleware.UnifiedExceptionMiddleware",
    "shared.core.unified_middleware.UnifiedLoggingMiddleware",
    "shared.core.unified_middleware.UnifiedCorsMiddleware",
    "shared.core.unified_middleware.UnifiedSecurityHeadersMiddleware",
    # ... other middleware
]
```

---

## Integration Points

### Service-to-Service Communication

All inter-module communication should go through the Service Registry:

```python
from shared.core import get_service_registry, ServiceType

registry = get_service_registry()

# Make request to REMS module
response = registry.route_request(
    ServiceType.REMS,
    path="listings/",
    method="GET",
    headers={"Authorization": f"Bearer {token}"}
)

if response.status_code == 200:
    data = response.json()
```

### Health Monitoring

Ecosystem-wide health checks:

```bash
# Check ecosystem health
curl http://localhost:8000/ecosystem/health/

# Response:
{
  "success": true,
  "data": {
    "ecosystem_status": "healthy",
    "services": {
      "website": {"status": "healthy", "response_time_ms": 12.5},
      "rems": {"status": "healthy", "response_time_ms": 15.2},
      "afms": {"status": "healthy", "response_time_ms": 10.8},
      "integration_layer": {"status": "healthy", "response_time_ms": 8.3}
    }
  }
}
```

### Error Handling

All exceptions are automatically caught and formatted:

```python
# In your view
from shared.core import NotFoundException

def get_resource(request, resource_id):
    resource = Resource.objects.get(id=resource_id)
    if not resource:
        raise NotFoundException("Resource not found")
    return success_response(data=resource)
```

---

## Configuration

### Environment Variables

Unified configuration uses environment variables:

```bash
# Base configuration
BASE_URL=http://localhost:8000
DJANGO_ENV=development
SECRET_KEY=your-secret-key

# Service URLs
WEBSITE_URL=http://localhost:8000
REMS_URL=http://localhost:8000
AFMS_URL=http://localhost:8000
INTEGRATION_LAYER_URL=http://localhost:8000

# Database configuration
WEBSITE_DB_NAME=website_db
WEBSITE_DB_USER=postgres
WEBSITE_DB_PASSWORD=password
WEBSITE_DB_HOST=localhost
WEBSITE_DB_PORT=5432

REMS_DB_NAME=rems_db
REMS_DB_USER=postgres
REMS_DB_PASSWORD=password
REMS_DB_HOST=localhost
REMS_DB_PORT=5432

AFMS_DB_NAME=afms_db
AFMS_DB_USER=postgres
AFMS_DB_PASSWORD=password
AFMS_DB_HOST=localhost
AFMS_DB_PORT=5432

# Redis
REDIS_URL=redis://localhost:6379/0

# Celery
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

---

## Deployment

### Docker Compose

The unified ecosystem is deployed using a single docker-compose file:

```bash
# Start all services
docker-compose up -d

# Check ecosystem health
curl http://localhost:8000/ecosystem/health/

# View logs
docker-compose logs -f
```

### Service Discovery

Services automatically register themselves on startup:

1. Each module registers with the Service Registry
2. Health checks run every 30 seconds
3. Service status is cached for performance
4. Failed services are marked as unavailable

---

## API Endpoints

### Ecosystem Endpoints

- `GET /ecosystem/health/` - Ecosystem health check
- `GET /ecosystem/info/` - Ecosystem information

### Module Endpoints

All module endpoints are accessible through the unified gateway:

- `GET /api/v1/leads/` - Website module (leads)
- `GET /api/v1/listings/` - REMS module (listings)
- `GET /api/v1/finance/receipts/` - AFMS module (finance)
- `GET /api/v1/integration/events/` - Integration Layer

---

## Monitoring

### Health Checks

All services expose health check endpoints:

- Website: `/healthz`
- REMS: `/healthz`
- AFMS: `/healthz`
- Integration Layer: `/api/v1/healthz`

### Logging

Unified logging format:

```json
{
  "timestamp": "2024-01-15T10:30:00Z",
  "level": "INFO",
  "request_id": "1234567890-12345",
  "method": "GET",
  "path": "/api/v1/leads/",
  "status_code": 200,
  "duration_ms": 12.5,
  "user": "user-id",
  "ip": "127.0.0.1"
}
```

### Metrics

All services expose Prometheus metrics:

- Request rate
- Error rate
- Response time
- Service availability

---

## Best Practices

### 1. Use Service Registry for Inter-Module Communication

✅ **Good:**
```python
registry = get_service_registry()
response = registry.route_request(ServiceType.REMS, path="listings/")
```

❌ **Bad:**
```python
response = requests.get("http://rems:8000/api/v1/listings/")
```

### 2. Use Unified Responses

✅ **Good:**
```python
return success_response(data=resource, message="Success")
```

❌ **Bad:**
```python
return Response({"data": resource})
```

### 3. Use Unified Exceptions

✅ **Good:**
```python
raise NotFoundException("Resource not found")
```

❌ **Bad:**
```python
raise Http404("Resource not found")
```

### 4. Check Service Health Before Requests

✅ **Good:**
```python
if registry.is_service_available(ServiceType.AFMS):
    response = registry.route_request(ServiceType.AFMS, path="...")
```

❌ **Bad:**
```python
response = registry.route_request(ServiceType.AFMS, path="...")
# May fail if service is down
```

---

## Troubleshooting

### Service Not Available

If a service is showing as unavailable:

1. Check service logs: `docker-compose logs <service>`
2. Check health endpoint: `curl http://localhost:8000/healthz`
3. Verify service is running: `docker-compose ps`
4. Check network connectivity

### Configuration Issues

If configuration is not loading:

1. Verify environment variables are set
2. Check `.env` file exists and is loaded
3. Verify `DJANGO_ENV` is set correctly
4. Check configuration file paths

### Inter-Module Communication Failures

If inter-module requests are failing:

1. Verify Service Registry is initialized
2. Check service URLs are correct
3. Verify network connectivity between services
4. Check authentication/authorization

---

## Migration Guide

### Existing Code

To migrate existing code to use unified components:

1. **Replace direct HTTP requests:**
   ```python
   # Before
   response = requests.get("http://rems:8000/api/v1/listings/")
   
   # After
   registry = get_service_registry()
   response = registry.route_request(ServiceType.REMS, path="listings/")
   ```

2. **Replace Response objects:**
   ```python
   # Before
   return Response({"data": data})
   
   # After
   return success_response(data=data)
   ```

3. **Replace exceptions:**
   ```python
   # Before
   raise Http404("Not found")
   
   # After
   raise NotFoundException("Not found")
   ```

---

## Conclusion

The unified ecosystem provides:

- ✅ **Seamless Integration** - All modules communicate through unified interfaces
- ✅ **Consistent Behavior** - Standardized responses, errors, and logging
- ✅ **Easy Monitoring** - Centralized health checks and metrics
- ✅ **Simplified Deployment** - Single orchestration point
- ✅ **Better Reliability** - Service discovery and health monitoring

All components now integrate flawlessly and operate smoothly end-to-end.

---

**Document Version:** 1.0  
**Implementation Status:** Complete  
**Last Updated:** 2024







