# Unified Ecosystem Setup Guide

This guide helps you set up and verify the unified UrbanHive ecosystem.

## Prerequisites

- Docker and Docker Compose installed
- Python 3.10+ (for local development)
- PostgreSQL 15+ (or use Docker)
- Redis 7+ (or use Docker)

## Quick Start

### 1. Environment Configuration

Create a `.env` file in the project root:

```bash
# Base Configuration
BASE_URL=http://localhost:8000
DJANGO_ENV=development
SECRET_KEY=your-secret-key-here

# Service URLs (all pointing to same base in development)
WEBSITE_URL=http://localhost:8000
REMS_URL=http://localhost:8000
AFMS_URL=http://localhost:8000
INTEGRATION_LAYER_URL=http://localhost:8000

# Database Configuration
WEBSITE_DB_NAME=website_db
WEBSITE_DB_USER=postgres
WEBSITE_DB_PASSWORD=postgres
WEBSITE_DB_HOST=db
WEBSITE_DB_PORT=5432

REMS_DB_NAME=rems_db
REMS_DB_USER=postgres
REMS_DB_PASSWORD=postgres
REMS_DB_HOST=db
REMS_DB_PORT=5432

AFMS_DB_NAME=afms_db
AFMS_DB_USER=postgres
AFMS_DB_PASSWORD=postgres
AFMS_DB_HOST=db
AFMS_DB_PORT=5432

INTEGRATION_DB_NAME=integration_db
INTEGRATION_DB_USER=postgres
INTEGRATION_DB_PASSWORD=postgres
INTEGRATION_DB_HOST=db
INTEGRATION_DB_PORT=5432

# Redis
REDIS_URL=redis://redis:6379/0

# Celery
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
```

### 2. Start Services

```bash
# Start all services
docker-compose up -d

# Check service status
docker-compose ps

# View logs
docker-compose logs -f
```

### 3. Initialize Databases

```bash
# Run migrations for each module
docker-compose exec web python manage.py migrate --settings=marketing_site.settings
docker-compose exec web python manage.py migrate --settings=modules.rems.settings
docker-compose exec web python manage.py migrate --settings=modules.afms.settings
docker-compose exec integration_layer python manage.py migrate
```

### 4. Verify Ecosystem Health

```bash
# Check ecosystem health
curl http://localhost:8000/ecosystem/health/

# Expected response:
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

## Module Integration

### Using Unified Components

All modules should use the unified components from `shared/core`:

```python
# In any module
from shared.core import (
    get_service_registry,
    get_config,
    success_response,
    error_response,
    NotFoundException
)

# Service registry
registry = get_service_registry()
health = registry.check_service_health(ServiceType.REMS)

# Configuration
config = get_config()
db_config = config.get_database_config("rems")

# Responses
return success_response(data={"id": 1}, message="Success")

# Exceptions
raise NotFoundException("Resource not found")
```

### Adding Unified Middleware

Add to your module's `settings.py`:

```python
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "shared.core.unified_middleware.UnifiedExceptionMiddleware",
    "shared.core.unified_middleware.UnifiedLoggingMiddleware",
    # ... other middleware
    "shared.core.unified_middleware.UnifiedCorsMiddleware",
    "shared.core.unified_middleware.UnifiedSecurityHeadersMiddleware",
]
```

### Adding Ecosystem URLs

Add to your module's `urls.py`:

```python
from django.urls import path, include

try:
    from shared.core.unified_urls import urlpatterns as ecosystem_urls
except ImportError:
    ecosystem_urls = []

urlpatterns = [
    path("ecosystem/", include(ecosystem_urls)),
    # ... your other URLs
]
```

## Testing

### Test Service Registry

```python
from shared.core import get_service_registry, ServiceType

registry = get_service_registry()

# Check if service is available
if registry.is_service_available(ServiceType.REMS):
    print("REMS service is available")

# Get service health
health = registry.check_service_health(ServiceType.REMS)
print(f"Status: {health.status.value}")
print(f"Response time: {health.response_time_ms}ms")
```

### Test Inter-Module Communication

```python
from shared.core import get_service_registry, ServiceType

registry = get_service_registry()

# Make request to another module
response = registry.route_request(
    ServiceType.AFMS,
    path="finance/receipts/",
    method="GET",
    headers={"Authorization": f"Bearer {token}"}
)

if response.status_code == 200:
    data = response.json()
    print(f"Received data: {data}")
```

## Troubleshooting

### Import Errors

If you see `ModuleNotFoundError: No module named 'shared.core'`:

1. Ensure `shared/` directory is in your Python path
2. Check that `shared/core/__init__.py` exists
3. Verify PYTHONPATH includes project root

### Service Not Found

If services show as "unknown":

1. Check environment variables are set correctly
2. Verify service URLs are accessible
3. Check service registry initialization

### Health Check Failures

If health checks fail:

1. Verify services are running: `docker-compose ps`
2. Check service logs: `docker-compose logs <service>`
3. Test health endpoint directly: `curl http://localhost:8000/healthz`
4. Verify network connectivity between services

## Production Deployment

For production:

1. Set `DJANGO_ENV=production`
2. Use strong `SECRET_KEY`
3. Configure proper `ALLOWED_HOSTS`
4. Use separate databases per module
5. Enable SSL/TLS
6. Configure proper CORS origins
7. Set up monitoring and alerting

## Next Steps

- Review [ECOSYSTEM_UNIFICATION.md](./ECOSYSTEM_UNIFICATION.md) for detailed architecture
- Check [INTEGRATION_ARCHITECTURE.md](./INTEGRATION_ARCHITECTURE.md) for integration patterns
- See [DEPARTMENTAL_ECOSYSTEM_ALIGNMENT.md](./DEPARTMENTAL_ECOSYSTEM_ALIGNMENT.md) for department structure







