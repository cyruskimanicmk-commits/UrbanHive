# Integration Layer Service

Central integration service for UrbanHive connected ecosystem.

## Structure

```
integration_layer/
├── config/              # Django settings
├── core/                # Core business logic
│   ├── models/          # Master data models
│   ├── services/        # Business services
│   └── permissions/     # RBAC permissions
├── connectors/          # External service connectors
│   ├── zoho/
│   ├── meta/
│   ├── google/
│   └── linkedin/
├── api/                 # REST API endpoints
│   ├── v1/
│   └── webhooks/
├── queue/               # Celery tasks
├── sync/               # Desktop sync logic
├── audit/              # Audit logging
└── utils/              # Utilities
```

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Start development server
python manage.py runserver

# Start Celery worker
celery -A config worker -l info

# Start Celery beat (scheduler)
celery -A config beat -l info
```





