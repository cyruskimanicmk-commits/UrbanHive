# Migration and Setup Instructions

## Step 1: Run Migrations

Since the virtual environment may not be activated in the current shell, run migrations manually:

```bash
# Activate virtual environment first
# Windows PowerShell:
.\venv\Scripts\Activate.ps1

# Or if using Command Prompt:
venv\Scripts\activate.bat

# Then run migrations
python manage.py makemigrations core
python manage.py migrate
```

If you encounter issues with the virtual environment, you can also run migrations directly if Django is installed globally:

```bash
python manage.py makemigrations core
python manage.py migrate
```

## Step 2: URL Routes Configuration

The URL routes have been added to `core/urls.py`. The new endpoints are:

- `/api/v1/title-search/` - Title Search Request endpoints
- `/api/v1/title-search-cases/` - Title Search Case endpoints
- `/api/v1/title-search-audit/` - Title Search Audit endpoints
- `/api/v1/demand-analytics/` - Demand Analytics endpoints

These are automatically included via the main `marketing_site/urls.py` which includes `core.urls` at `api/v1/`.

## Step 3: Celery Periodic Task

The periodic task for recalculating demand scores has been added to:

1. **`marketing_site/celery.py`** - Added to beat schedule:
   ```python
   "recalculate-demand-scores": {
       "task": "core.recalculate_demand_scores",
       "schedule": crontab(minute=0),  # Run every hour at minute 0
   },
   ```

2. **`core/tasks.py`** - Added the task function:
   ```python
   @shared_task(name="core.recalculate_demand_scores")
   def recalculate_demand_scores_task():
       # Recalculates all demand scores and updates rankings
   ```

To start Celery Beat (if not already running):

```bash
# Activate virtual environment
.\venv\Scripts\Activate.ps1

# Start Celery Beat
celery -A marketing_site beat --loglevel=info
```

Or use the provided script:
```bash
.\run_celery_beat.ps1
```

## Step 4: Testing

Test files have been created in `core/tests/`:

1. **`test_title_search.py`** - Tests for Title Search Request workflow
2. **`test_demand_ranking.py`** - Tests for Demand Ranking service
3. **`test_listing_readiness_gate.py`** - Tests for Listing Readiness Gate

Run tests:

```bash
# Run all core tests
python manage.py test core.tests

# Run specific test file
python manage.py test core.tests.test_title_search
python manage.py test core.tests.test_demand_ranking
python manage.py test core.tests.test_listing_readiness_gate

# Run with pytest (if installed)
pytest core/tests/
```

## Step 5: Verify Setup

### Verify Migrations

```bash
python manage.py showmigrations core
```

All migrations should show `[X]` (applied).

### Verify URL Routes

Start the development server:

```bash
python manage.py runserver
```

Test endpoints:

1. **Title Search Request** (Public):
   ```bash
   curl -X POST http://localhost:8000/api/v1/title-search/ \
     -H "Content-Type: application/json" \
     -d '{
       "title_number": "LR12345/678",
       "requestor_name": "Test Client",
       "requestor_email": "client@example.com",
       "requestor_phone": "+254712345678",
       "consent_granted": true
     }'
   ```

2. **Demand Analytics** (Authenticated):
   ```bash
   curl http://localhost:8000/api/v1/demand-analytics/ \
     -H "Authorization: Bearer YOUR_TOKEN"
   ```

### Verify Celery Task

Check Celery Beat logs for the task execution:

```bash
# Should see in logs:
# [INFO] Starting demand score recalculation...
# [INFO] Demand score recalculation completed successfully
```

Or trigger manually:

```python
from core.tasks import recalculate_demand_scores_task
recalculate_demand_scores_task.delay()
```

## Troubleshooting

### Migration Issues

If you get import errors during migrations:

1. Ensure all new models are properly imported in `core/models/__init__.py`
2. Check that `core/apps.py` has the correct app configuration
3. Verify `INSTALLED_APPS` includes `core` in settings

### URL Route Issues

If endpoints return 404:

1. Verify `core/urls.py` is included in main `urls.py`
2. Check that viewsets are properly imported
3. Ensure router is registered correctly

### Celery Task Issues

If task doesn't run:

1. Verify Celery Beat is running: `celery -A marketing_site inspect scheduled`
2. Check task is registered: `celery -A marketing_site inspect registered`
3. Verify Redis/broker is running and accessible
4. Check Celery Beat logs for errors

### Test Issues

If tests fail:

1. Ensure test database is created: `python manage.py test --keepdb`
2. Check that all dependencies are installed
3. Verify test data setup in `setUp()` methods

## Next Steps

After setup is complete:

1. **Create Initial Data**: Create test projects, parcels, and plots
2. **Test Workflows**: Test title search request workflow end-to-end
3. **Monitor Demand Scores**: Check that demand scores are being calculated
4. **Review Analytics**: Access demand analytics dashboard
5. **Production Deployment**: Follow deployment checklist in `INFRASTRUCTURE_DEPLOYMENT.md`

## Support

For issues or questions:
- Check `BUSINESS_LOGIC_REPORT.md` Section 18 for implementation details
- Review `CLIENT_SELF_SERVICE_IMPLEMENTATION.md` for feature overview
- Check test files for usage examples















