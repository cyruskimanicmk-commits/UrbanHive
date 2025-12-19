# Docker Setup Guide

This guide explains how to set up and run the Django marketing site using Docker and Docker Compose.

## Overview

The Docker setup includes:
- **Django Web Application** - Main Django application
- **PostgreSQL** - Database server
- **Redis** - Cache and Celery message broker
- **Celery Worker** - Background task processing
- **Celery Beat** - Task scheduler

## Prerequisites

- Docker (version 20.10+)
- Docker Compose (version 2.0+)

Install Docker Desktop:
- [Windows](https://docs.docker.com/desktop/install/windows-install/)
- [macOS](https://docs.docker.com/desktop/install/mac-install/)
- [Linux](https://docs.docker.com/desktop/install/linux-install/)

## Quick Start

### 1. Clone and Navigate

```bash
cd "Jirani Lands Limited"
```

### 2. Create Environment File

Create a `.env` file in the project root:

```bash
# Copy from example (if exists) or create new
cp .env.example .env
```

Edit `.env` and configure:

```bash
# Django
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database (will use Docker service)
USE_POSTGRES=True
DB_NAME=marketing_site_db
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=db
DB_PORT=5432

# Redis (will use Docker service)
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

# Other settings...
```

### 3. Build and Start Services

**Development mode:**
```bash
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

**Production mode:**
```bash
docker-compose up --build
```

### 4. Run Migrations

In a new terminal, run migrations:

```bash
docker-compose exec web python manage.py migrate
```

### 5. Create Superuser (Development)

In development mode, superuser is created automatically. For manual creation:

```bash
docker-compose exec web python manage.py createsuperuser
```

### 6. Access the Application

- **Django Admin**: http://localhost:8000/admin/
- **API**: http://localhost:8000/api/

## Docker Compose Files

### Main Configuration

- `docker-compose.yml` - Base configuration for all services
- `docker-compose.dev.yml` - Development overrides (debug mode, auto-reload)
- `docker-compose.staging.yml` - Staging environment overrides

### Service Details

#### Web (Django)
- **Port**: 8000
- **Command**: Gunicorn (production) or Django dev server (development)
- **Volumes**: Code, static files, media files

#### Database (PostgreSQL)
- **Port**: 5432
- **Volume**: `postgres_data`
- **Health Check**: Automatic connection check

#### Redis
- **Port**: 6379
- **Volume**: `redis_data`
- **Health Check**: Automatic ping check

#### Celery Worker
- **Purpose**: Process background tasks
- **Concurrency**: 4 (production), 2 (development)

#### Celery Beat
- **Purpose**: Schedule periodic tasks
- **Volume**: `celery_beat_data` for schedule persistence

## Common Commands

### Start Services

```bash
# Development
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up

# Production
docker-compose up -d

# Staging
docker-compose -f docker-compose.yml -f docker-compose.staging.yml up -d
```

### Stop Services

```bash
docker-compose down
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f web
docker-compose logs -f celery_worker
docker-compose logs -f celery_beat
```

### Execute Commands

```bash
# Django management commands
docker-compose exec web python manage.py migrate
docker-compose exec web python manage.py createsuperuser
docker-compose exec web python manage.py collectstatic

# Shell access
docker-compose exec web bash
docker-compose exec db psql -U postgres -d marketing_site_db

# Run tests
docker-compose exec web python manage.py test
```

### Rebuild After Changes

```bash
# Rebuild specific service
docker-compose build web

# Rebuild and restart
docker-compose up --build -d web
```

## Environment Configuration

### Development Environment

Uses `docker-compose.dev.yml`:
- Django development server (auto-reload)
- Debug mode enabled
- Creates superuser automatically
- Lower concurrency for Celery

### Staging Environment

Uses `docker-compose.staging.yml`:
- Production-like settings
- More workers for Celery
- SSL enforcement
- Optimized for performance

### Production Environment

Uses base `docker-compose.yml`:
- Gunicorn with multiple workers
- No debug mode
- Optimized settings

## Volumes and Data Persistence

### Named Volumes

- `postgres_data` - PostgreSQL database files
- `redis_data` - Redis persistence
- `static_volume` - Collected static files
- `media_volume` - User uploads/media
- `celery_beat_data` - Celery Beat schedule

### Backup Database

```bash
# Backup
docker-compose exec db pg_dump -U postgres marketing_site_db > backup.sql

# Restore
docker-compose exec -T db psql -U postgres marketing_site_db < backup.sql
```

### Clear Volumes

**⚠️ Warning: This deletes all data!**

```bash
docker-compose down -v
```

## Troubleshooting

### Port Already in Use

If port 8000, 5432, or 6379 is already in use:

1. Change ports in `docker-compose.yml`:
```yaml
ports:
  - "8001:8000"  # Change host port
```

2. Or stop conflicting services:
```bash
# Find process using port
netstat -ano | findstr :8000  # Windows
lsof -i :8000  # macOS/Linux
```

### Database Connection Errors

1. **Check if database is ready:**
```bash
docker-compose exec db pg_isready -U postgres
```

2. **Check logs:**
```bash
docker-compose logs db
```

3. **Wait for health check:**
The `web` service waits for database health check before starting.

### Redis Connection Errors

1. **Check if Redis is ready:**
```bash
docker-compose exec redis redis-cli ping
```

2. **Check logs:**
```bash
docker-compose logs redis
```

### Static Files Not Loading

1. **Collect static files:**
```bash
docker-compose exec web python manage.py collectstatic --noinput
```

2. **Check volume mounting:**
```bash
docker-compose exec web ls -la /app/staticfiles
```

### Celery Not Processing Tasks

1. **Check Celery worker logs:**
```bash
docker-compose logs -f celery_worker
```

2. **Check Redis connection:**
```bash
docker-compose exec celery_worker celery -A marketing_site inspect active
```

3. **Restart Celery:**
```bash
docker-compose restart celery_worker celery_beat
```

### Container Won't Start

1. **Check logs:**
```bash
docker-compose logs web
```

2. **Check Docker resources:**
```bash
docker stats
```

3. **Rebuild from scratch:**
```bash
docker-compose down -v
docker-compose build --no-cache
docker-compose up
```

## Development Workflow

### Making Code Changes

In development mode with volume mounting:
1. Edit files locally
2. Changes reflect immediately (no rebuild needed)
3. Django dev server auto-reloads

### Running Migrations

```bash
# Create migrations
docker-compose exec web python manage.py makemigrations

# Apply migrations
docker-compose exec web python manage.py migrate
```

### Running Tests

```bash
# All tests
docker-compose exec web python manage.py test

# Specific app
docker-compose exec web python manage.py test accounts

# With coverage
docker-compose exec web coverage run --source='.' manage.py test
docker-compose exec web coverage report
```

### Accessing Django Shell

```bash
docker-compose exec web python manage.py shell
```

### Accessing Database

```bash
# PostgreSQL shell
docker-compose exec db psql -U postgres -d marketing_site_db

# Django dbshell
docker-compose exec web python manage.py dbshell
```

## Production Deployment

### Before Deploying

1. **Update environment variables** in `.env`
2. **Set `DEBUG=False`**
3. **Configure `ALLOWED_HOSTS`**
4. **Set strong `SECRET_KEY`**
5. **Enable SSL/HTTPS**
6. **Configure database credentials**
7. **Set up proper logging**

### Build for Production

```bash
docker-compose -f docker-compose.yml build
```

### Deploy

```bash
docker-compose -f docker-compose.yml up -d
```

### Monitor

```bash
# View logs
docker-compose logs -f

# Check service status
docker-compose ps

# Resource usage
docker stats
```

## Dockerfile Details

The `Dockerfile`:
- Uses Python 3.11 slim image
- Installs system dependencies (PostgreSQL client, build tools)
- Installs Python packages from `requirements.txt`
- Sets up working directory
- Exposes port 8000
- Uses entrypoint script for initialization

## Entrypoint Script

The `docker-entrypoint.sh` script:
1. Waits for PostgreSQL to be ready
2. Waits for Redis to be ready
3. Collects static files
4. Runs database migrations
5. Creates superuser (development only)
6. Executes the main command

## Networking

All services are on the `marketing_site_network` bridge network:
- Services can communicate using service names (e.g., `db`, `redis`)
- Ports are exposed to host for external access

## Resource Requirements

### Minimum
- **CPU**: 2 cores
- **RAM**: 4 GB
- **Disk**: 10 GB

### Recommended
- **CPU**: 4 cores
- **RAM**: 8 GB
- **Disk**: 20 GB

### Production
- **CPU**: 8+ cores
- **RAM**: 16+ GB
- **Disk**: 50+ GB (with backups)

## Security Considerations

1. **Environment Variables**: Never commit `.env` file
2. **Secrets**: Use Docker secrets or secret management
3. **Network**: Restrict exposed ports in production
4. **Updates**: Keep base images updated
5. **Scans**: Regularly scan images for vulnerabilities

## Additional Resources

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Documentation](https://docs.docker.com/compose/)
- [Django Deployment Checklist](https://docs.djangoproject.com/en/4.2/howto/deployment/checklist/)

