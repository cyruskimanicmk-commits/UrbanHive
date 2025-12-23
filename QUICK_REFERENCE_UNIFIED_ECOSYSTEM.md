# Quick Reference - Unified Ecosystem

Quick reference guide for using the unified UrbanHive ecosystem components.

## Service Registry

```python
from shared.core import get_service_registry, ServiceType, ServiceStatus

registry = get_service_registry()

# Check service health
health = registry.check_service_health(ServiceType.REMS)
if health.status == ServiceStatus.HEALTHY:
    print("Service is healthy")

# Check if service is available
if registry.is_service_available(ServiceType.AFMS):
    # Make request
    pass

# Route request to another module
response = registry.route_request(
    ServiceType.REMS,
    path="listings/",
    method="GET",
    headers={"Authorization": f"Bearer {token}"}
)
```

## Configuration

```python
from shared.core import get_config

config = get_config()

# Get database config
db_config = config.get_database_config("rems")
print(f"Database: {db_config.name}")

# Get Redis config
redis_config = config.get_redis_config()
print(f"Redis URL: {redis_config.url}")

# Get service URL
url = config.get_service_url("website")
```

## Responses

```python
from shared.core import success_response, error_response

# Success response
return success_response(
    data={"id": 1, "name": "Example"},
    message="Resource created"
)

# Error response
return error_response(
    message="Validation failed",
    errors=[{"field": "email", "message": "Invalid"}],
    status_code=400
)

# Paginated response
from shared.core import UnifiedResponseFormatter
return UnifiedResponseFormatter.paginated(
    data=items,
    page=1,
    page_size=20,
    total=100
)
```

## Exceptions

```python
from shared.core import (
    NotFoundException,
    ValidationException,
    UnauthorizedException,
    ForbiddenException
)

# Not found
raise NotFoundException("Resource not found")

# Validation
raise ValidationException(
    "Validation failed",
    field_errors={"email": ["Invalid email"]}
)

# Unauthorized
raise UnauthorizedException("Authentication required")

# Forbidden
raise ForbiddenException("Permission denied")
```

## Service Types

```python
from shared.core import ServiceType

ServiceType.WEBSITE          # Website module
ServiceType.REMS             # Real Estate Management System
ServiceType.AFMS             # Accounting & Financial Management
ServiceType.INTEGRATION_LAYER # Integration Layer
ServiceType.CELERY_WORKER    # Celery worker
ServiceType.REDIS            # Redis
ServiceType.POSTGRESQL       # PostgreSQL
```

## Health Checks

```bash
# Ecosystem health
curl http://localhost:8000/ecosystem/health/

# Ecosystem info
curl http://localhost:8000/ecosystem/info/
```

## Middleware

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

## URLs

Add to `urlpatterns`:

```python
from shared.core.unified_urls import urlpatterns as ecosystem_urls

urlpatterns = [
    path("ecosystem/", include(ecosystem_urls)),
    # ... your URLs
]
```

## Common Patterns

### Inter-Module Request

```python
from shared.core import get_service_registry, ServiceType

registry = get_service_registry()

try:
    response = registry.route_request(
        ServiceType.AFMS,
        path="finance/receipts/",
        method="GET"
    )
    if response.status_code == 200:
        data = response.json()
        return success_response(data=data)
    else:
        return error_response(
            message="Request failed",
            status_code=response.status_code
        )
except ConnectionError as e:
    return error_response(
        message="Service unavailable",
        status_code=503
    )
```

### Service Health Check

```python
from shared.core import get_service_registry, ServiceType, ServiceStatus

registry = get_service_registry()
health = registry.check_service_health(ServiceType.REMS)

if health.status == ServiceStatus.HEALTHY:
    # Service is available
    pass
elif health.status == ServiceStatus.DEGRADED:
    # Service is degraded but usable
    pass
else:
    # Service is unavailable
    raise ServiceUnavailableException("Service is down")
```

### Error Handling in Views

```python
from shared.core import (
    success_response,
    NotFoundException,
    ValidationException
)

def get_resource(request, resource_id):
    try:
        resource = Resource.objects.get(id=resource_id)
        return success_response(data=resource)
    except Resource.DoesNotExist:
        raise NotFoundException("Resource not found")
    except ValidationError as e:
        raise ValidationException("Validation failed", field_errors=e.errors)
```

## Environment Variables

```bash
# Base
BASE_URL=http://localhost:8000
DJANGO_ENV=development
SECRET_KEY=your-secret-key

# Services
WEBSITE_URL=http://localhost:8000
REMS_URL=http://localhost:8000
AFMS_URL=http://localhost:8000
INTEGRATION_LAYER_URL=http://localhost:8000

# Databases
WEBSITE_DB_NAME=website_db
REMS_DB_NAME=rems_db
AFMS_DB_NAME=afms_db
INTEGRATION_DB_NAME=integration_db

# Redis
REDIS_URL=redis://localhost:6379/0
```

## Response Format

### Success Response

```json
{
  "success": true,
  "data": {...},
  "message": "Success message",
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Error Response

```json
{
  "success": false,
  "message": "Error message",
  "code": "error_code",
  "errors": [
    {"field": "email", "message": "Invalid email"}
  ],
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Paginated Response

```json
{
  "success": true,
  "data": [...],
  "meta": {
    "pagination": {
      "page": 1,
      "page_size": 20,
      "total": 100,
      "pages": 5
    }
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

---

For detailed documentation, see:
- [ECOSYSTEM_UNIFICATION.md](./ECOSYSTEM_UNIFICATION.md)
- [UNIFIED_ECOSYSTEM_SETUP.md](./UNIFIED_ECOSYSTEM_SETUP.md)







