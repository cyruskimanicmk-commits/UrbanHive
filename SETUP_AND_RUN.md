# Setup and Run Instructions

## Prerequisites

1. Python 3.10+ installed
2. Virtual environment (recommended)

## Step 1: Create and Activate Virtual Environment

### Windows (PowerShell)
```powershell
# Create virtual environment
python -m venv venv

# Activate virtual environment
.\venv\Scripts\Activate.ps1
```

### Windows (Command Prompt)
```cmd
# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate.bat
```

### Linux/Mac
```bash
# Create virtual environment
python3 -m venv venv

# Activate virtual environment
source venv/bin/activate  # Linux/Mac
```

## Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

## Step 3: Create Database Migrations

```bash
python manage.py makemigrations core
```

This will create migration files for all the new core models.

## Step 4: Run Migrations

```bash
python manage.py migrate
```

This will apply all migrations to your database.

## Step 5: Create Superuser (Optional)

If you need admin access:

```bash
python manage.py createsuperuser
```

Follow the prompts to create an admin user.

## Step 6: Start Development Server

```bash
python manage.py runserver
```

The server will start at `http://127.0.0.1:8000/`

### Test Admin Interface
- Navigate to: `http://127.0.0.1:8000/admin/`
- Login with superuser credentials
- You should see all core models registered

### Test API Endpoints
- Navigate to: `http://127.0.0.1:8000/api/v1/`
- Or use the browsable API at: `http://127.0.0.1:8000/api/v1/parties/`

## Step 7: Start Celery Worker (Separate Terminal)

Open a new terminal, activate virtual environment, then:

```bash
celery -A marketing_site worker --loglevel=info
```

## Step 8: Start Celery Beat (Separate Terminal)

Open another terminal, activate virtual environment, then:

```bash
celery -A marketing_site beat --loglevel=info
```

## Quick Test Commands

### Check if migrations are needed
```bash
python manage.py makemigrations --dry-run core
```

### Show migration status
```bash
python manage.py showmigrations core
```

### Test specific API endpoint
```bash
# Using curl (if available)
curl http://127.0.0.1:8000/api/v1/parties/

# Or use PowerShell
Invoke-WebRequest -Uri http://127.0.0.1:8000/api/v1/parties/ -Method GET
```

## Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'django'"
**Solution**: Activate virtual environment and install requirements:
```bash
pip install -r requirements.txt
```

### Issue: "No such table" errors
**Solution**: Run migrations:
```bash
python manage.py migrate
```

### Issue: Celery tasks not running
**Solution**: 
1. Make sure Redis is running (if using Redis as broker)
2. Check Celery worker logs for errors
3. Verify Celery Beat is running

### Issue: Admin models not showing
**Solution**: 
1. Verify `core` is in INSTALLED_APPS in settings.py
2. Run migrations: `python manage.py migrate`
3. Restart development server

## Environment Variables

Make sure you have a `.env` file with necessary configuration. See `ENV_VARIABLES.md` for details.

## Next Steps After Setup

1. **Test Admin Interface**: Create test data through admin
2. **Test API Endpoints**: Use Django REST Framework browsable API
3. **Test Celery Tasks**: Check logs to verify tasks are running
4. **Test Signals**: Create test data and verify auto-workflows

## Production Deployment

For production deployment, see:
- `DOCKER_SETUP.md` for Docker deployment
- `INFRASTRUCTURE_DEPLOYMENT.md` for infrastructure setup
- `CICD_SETUP.md` for CI/CD pipeline

---

**Note**: All commands assume you're in the project root directory (`UrbanHive`)














