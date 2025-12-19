# Multi-Environment Configuration Setup Guide

This guide explains the multi-environment Django settings structure and how to use it.

## Overview

The Django settings are now organized into separate modules for different environments:
- **base.py**: Common settings shared across all environments
- **development.py**: Settings for local development
- **staging.py**: Settings for staging/pre-production environment
- **production.py**: Settings for production environment

## Directory Structure

```
marketing_site/
├── settings/
│   ├── __init__.py       # Settings module selector
│   ├── base.py          # Common settings
│   ├── development.py   # Development environment
│   ├── staging.py      # Staging environment
│   └── production.py    # Production environment
```

## Environment Selection

The settings module is automatically selected based on the `DJANGO_ENV` environment variable.

### Available Environments

- **development** (default)
- **staging**
- **production**

### Setting the Environment

#### Option 1: Environment Variable

```bash
# Development (default)
export DJANGO_ENV=development
python manage.py runserver

# Staging
export DJANGO_ENV=staging
python manage.py runserver

# Production
export DJANGO_ENV=production
python manage.py runserver
```

#### Option 2: .env File

Add to your `.env` file:

```bash
DJANGO_ENV=development  # or staging, production
```

#### Option 3: Direct Settings Module (Advanced)

You can also directly set the Django settings module:

```bash
export DJANGO_SETTINGS_MODULE=marketing_site.settings.production
python manage.py runserver
```

## Environment-Specific Settings

### Development Environment

**File**: `marketing_site/settings/development.py`

**Characteristics**:
- `DEBUG = True`
- Uses SQLite by default (PostgreSQL optional)
- Local static/media files (S3 optional)
- Relaxed security settings
- Console email backend
- Detailed logging with SQL query logging
- CORS allows all origins
- Sentry sample rate: 100% (if configured)

**Required Environment Variables**:
- None (uses sensible defaults)

**Optional Environment Variables**:
- `SECRET_KEY` (defaults to insecure dev key)
- `USE_POSTGRES=True` (to use PostgreSQL)
- `USE_S3=True` (to use S3 for static files)
- `ALLOWED_HOSTS` (defaults to localhost)
- `CSRF_TRUSTED_ORIGINS`

### Staging Environment

**File**: `marketing_site/settings/staging.py`

**Characteristics**:
- `DEBUG = False` (configurable)
- PostgreSQL required
- AWS S3 required for static files
- Production-like security settings
- SMTP email backend
- Standard logging (INFO level)
- CORS restricted to specific origins
- Sentry sample rate: 50%

**Required Environment Variables**:
```bash
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=staging.example.com
CSRF_TRUSTED_ORIGINS=https://staging.example.com
DB_NAME=marketing_site_staging
DB_USER=postgres
DB_PASSWORD=your-db-password
AWS_ACCESS_KEY_ID=your-aws-key
AWS_SECRET_ACCESS_KEY=your-aws-secret
AWS_STORAGE_BUCKET_NAME=your-bucket-name
```

**Optional Environment Variables**:
- `DEBUG=True` (if you need debug mode)
- `SECURE_SSL_REDIRECT=False` (if SSL is handled by proxy)

### Production Environment

**File**: `marketing_site/settings/production.py`

**Characteristics**:
- `DEBUG = False` (always)
- PostgreSQL required
- AWS S3 required for static files
- Strict security settings
- SMTP email backend required
- Optimized logging
- CORS restricted to specific origins
- Database connection pooling
- Sentry sample rate: 10%
- Production optimizations

**Required Environment Variables**:
```bash
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=example.com,www.example.com
CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
CORS_ALLOWED_ORIGINS=https://example.com,https://www.example.com
DB_NAME=marketing_site_prod
DB_USER=postgres
DB_PASSWORD=your-db-password
AWS_ACCESS_KEY_ID=your-aws-key
AWS_SECRET_ACCESS_KEY=your-aws-secret
AWS_STORAGE_BUCKET_NAME=your-bucket-name
EMAIL_HOST_PASSWORD=your-email-password
SENTRY_DSN=your-sentry-dsn  # Recommended but not required
```

## Base Settings

**File**: `marketing_site/settings/base.py`

Contains all common settings that are shared across environments:
- Installed apps
- Middleware
- Templates
- Password validators
- REST Framework configuration
- JWT settings
- CORS configuration
- Audit logging
- Segment configuration
- GraphQL configuration
- Channels configuration
- Celery configuration
- SendGrid configuration
- HubSpot configuration
- Prometheus configuration
- Redis cache configuration
- Base logging configuration

## Using Environment Variables

### Development `.env` File

```bash
# Environment
DJANGO_ENV=development

# Optional: Use PostgreSQL
USE_POSTGRES=False
# OR
USE_POSTGRES=True
DB_NAME=marketing_site_dev
DB_USER=postgres
DB_PASSWORD=

# Optional: Use S3
USE_S3=False

# Optional: Sentry
SENTRY_DSN=
```

### Staging `.env` File

```bash
# Environment
DJANGO_ENV=staging

# Required
SECRET_KEY=your-staging-secret-key
ALLOWED_HOSTS=staging.example.com
CSRF_TRUSTED_ORIGINS=https://staging.example.com
CORS_ALLOWED_ORIGINS=https://staging.example.com

# Database
DB_NAME=marketing_site_staging
DB_USER=postgres
DB_PASSWORD=your-staging-db-password
DB_HOST=staging-db-host
DB_PORT=5432

# AWS S3
AWS_ACCESS_KEY_ID=your-aws-key
AWS_SECRET_ACCESS_KEY=your-aws-secret
AWS_STORAGE_BUCKET_NAME=staging-bucket
AWS_S3_REGION_NAME=us-east-1

# Email
EMAIL_HOST_USER=apikey
EMAIL_HOST_PASSWORD=your-sendgrid-api-key

# Sentry
SENTRY_DSN=your-staging-sentry-dsn
SENTRY_ENVIRONMENT=staging
```

### Production `.env` File

```bash
# Environment
DJANGO_ENV=production

# Required
SECRET_KEY=your-production-secret-key
ALLOWED_HOSTS=example.com,www.example.com
CSRF_TRUSTED_ORIGINS=https://example.com,https://www.example.com
CORS_ALLOWED_ORIGINS=https://example.com,https://www.example.com

# Database
DB_NAME=marketing_site_prod
DB_USER=postgres
DB_PASSWORD=your-production-db-password
DB_HOST=production-db-host
DB_PORT=5432

# AWS S3
AWS_ACCESS_KEY_ID=your-aws-key
AWS_SECRET_ACCESS_KEY=your-aws-secret
AWS_STORAGE_BUCKET_NAME=production-bucket
AWS_S3_REGION_NAME=us-east-1

# Email
EMAIL_HOST_USER=apikey
EMAIL_HOST_PASSWORD=your-sendgrid-api-key

# Sentry (recommended)
SENTRY_DSN=your-production-sentry-dsn
SENTRY_ENVIRONMENT=production
SENTRY_RELEASE=marketing-site@1.0.0
SENTRY_TRACES_SAMPLE_RATE=0.1
```

## Deployment Examples

### Local Development

```bash
# Default (development)
python manage.py runserver

# Or explicitly
export DJANGO_ENV=development
python manage.py runserver
```

### Docker

```dockerfile
ENV DJANGO_ENV=production
ENV DJANGO_SETTINGS_MODULE=marketing_site.settings.production
```

### AWS Elastic Beanstalk

Set environment variables in `.ebextensions/django.config`:

```yaml
option_settings:
  aws:elasticbeanstalk:application:environment:
    DJANGO_ENV: production
    SECRET_KEY: "{{resolve:ssm:/marketing-site/secret-key}}"
    # ... other variables
```

### Environment-Specific .env Files

You can maintain separate `.env` files:

- `.env.development`
- `.env.staging`
- `.env.production`

Then copy the appropriate one:

```bash
# For development
cp .env.development .env

# For staging
cp .env.staging .env

# For production
cp .env.production .env
```

## Validation

Each environment validates required settings:

- **Development**: No validation (uses defaults)
- **Staging**: Validates SECRET_KEY, ALLOWED_HOSTS, CSRF_TRUSTED_ORIGINS, database, S3
- **Production**: Validates all required settings and raises errors if missing

## Security Considerations

### Secrets Management

**Never commit secrets to version control!**

1. Use environment variables for all secrets
2. Use `.env` files (gitignored) for local development
3. Use secret management services (AWS Secrets Manager, HashiCorp Vault) for production
4. Use different secrets for each environment

### Secret Key Generation

Generate a secure secret key:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

### Environment Isolation

- Each environment should have its own:
  - Database
  - S3 bucket
  - Redis instance
  - Secret keys
  - API keys

## Migration Guide

If you're upgrading from a single `settings.py`:

1. **Backup your current settings.py**:
   ```bash
   cp marketing_site/settings.py marketing_site/settings.py.backup
   ```

2. **Set DJANGO_ENV**:
   ```bash
   export DJANGO_ENV=development  # or staging, production
   ```

3. **Test the application**:
   ```bash
   python manage.py check
   python manage.py runserver
   ```

4. **Update your deployment scripts** to set `DJANGO_ENV`

## Troubleshooting

### Settings Module Not Found

If you see `ModuleNotFoundError: No module named 'marketing_site.settings.development'`:

1. Check that `marketing_site/settings/` directory exists
2. Check that `__init__.py`, `base.py`, and environment files exist
3. Verify `DJANGO_ENV` is set correctly

### Secret Key Error in Production

If you see `ValueError: SECRET_KEY environment variable must be set`:

1. Set `SECRET_KEY` environment variable
2. Ensure it's set before Django imports settings
3. Check your deployment platform's environment variable configuration

### Database Connection Error

If database connection fails:

1. Verify `DB_NAME`, `DB_USER`, `DB_PASSWORD` are set
2. Check database host and port
3. Ensure database exists and user has permissions
4. Check firewall/security group settings

### CORS Errors

If you see CORS errors:

1. Set `CORS_ALLOWED_ORIGINS` with your frontend URL
2. Ensure `CSRF_TRUSTED_ORIGINS` includes your frontend URL
3. Check that `CORS_ALLOW_ALL_ORIGINS=False` in production

## Best Practices

1. **Always use environment variables** for secrets
2. **Never commit `.env` files** to version control
3. **Use different secrets** for each environment
4. **Validate required settings** in production
5. **Use secret management services** in production
6. **Test settings** with `python manage.py check`
7. **Document environment-specific requirements**

## Additional Resources

- [Django Settings Documentation](https://docs.djangoproject.com/en/4.2/topics/settings/)
- [Environment Variables Best Practices](https://12factor.net/config)
- [Django Deployment Checklist](https://docs.djangoproject.com/en/4.2/howto/deployment/checklist/)

