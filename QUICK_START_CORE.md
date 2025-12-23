# Quick Start Guide - Core Business Logic

## Manual Setup Steps

Since automated setup may have issues, follow these manual steps:

### Step 1: Activate Virtual Environment

**PowerShell:**
```powershell
.\venv\Scripts\Activate.ps1
```

**Command Prompt:**
```cmd
venv\Scripts\activate.bat
```

If you get an execution policy error in PowerShell, run:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Step 2: Install Django (if not already installed)

```bash
pip install Django==4.2.7 djangorestframework==3.14.0
```

Or install all requirements:
```bash
pip install -r requirements.txt
```

### Step 3: Create Migrations

```bash
python manage.py makemigrations core
```

Expected output: Creates migration files in `core/migrations/`

### Step 4: Run Migrations

```bash
python manage.py migrate
```

Expected output: Applies all migrations to database

### Step 5: Create Superuser (Optional)

```bash
python manage.py createsuperuser
```

Follow prompts to create admin user.

### Step 6: Start Development Server

**Terminal 1:**
```bash
python manage.py runserver
```

Server will start at: `http://127.0.0.1:8000/`

### Step 7: Start Celery Worker

**Terminal 2 (new terminal, activate venv first):**
```bash
celery -A marketing_site worker --loglevel=info
```

### Step 8: Start Celery Beat

**Terminal 3 (new terminal, activate venv first):**
```bash
celery -A marketing_site beat --loglevel=info
```

## Verification

### 1. Check Admin Interface
- Navigate to: `http://127.0.0.1:8000/admin/`
- Login with superuser credentials
- You should see all core models:
  - Parties (Party, LeadProfile, CustomerProfile, etc.)
  - Land Assets (Project, Parcel, Block, Plot)
  - RBAC (DataScope, ApprovalWorkflow, etc.)
  - Pipeline (PipelineStage, PipelineInstance, etc.)
  - And many more...

### 2. Check API Endpoints
- Navigate to: `http://127.0.0.1:8000/api/v1/`
- Or test specific endpoint: `http://127.0.0.1:8000/api/v1/parties/`

### 3. Check Celery Tasks
- Check Celery worker terminal for task execution logs
- Check Celery beat terminal for scheduled task logs

## Troubleshooting

### Issue: "ModuleNotFoundError: No module named 'django'"
**Solution**: Make sure virtual environment is activated and Django is installed:
```bash
pip install Django==4.2.7
```

### Issue: "No such table" errors
**Solution**: Run migrations:
```bash
python manage.py migrate
```

### Issue: "App 'core' not found"
**Solution**: Verify `core` is in INSTALLED_APPS in `marketing_site/settings.py`

### Issue: Celery tasks not running
**Solution**: 
1. Make sure Redis is running (if using Redis as broker)
2. Check that both Celery worker and beat are running
3. Verify task names in `marketing_site/celery.py` match task names in `core/tasks.py`

## What Was Implemented

✅ **60+ Models** - All business logic models created  
✅ **Django Admin** - All models registered with proper configuration  
✅ **REST API** - Complete API with viewsets and serializers  
✅ **Service Layer** - Business logic services for workflows  
✅ **Celery Tasks** - 6 automated background tasks  
✅ **Signals** - Auto-workflows for common operations  

## API Endpoints Available

- `/api/v1/parties/` - Party management
- `/api/v1/projects/` - Project management
- `/api/v1/parcels/` - Parcel management
- `/api/v1/plots/` - Plot management
- `/api/v1/reservations/` - Reservation management
- `/api/v1/receipts/` - Receipt management
- `/api/v1/approval-requests/` - Approval workflows
- `/api/v1/pipeline-instances/` - Pipeline management
- And more...

## Next Steps

1. **Test Admin Interface**: Create test data through Django admin
2. **Test API**: Use browsable API or Postman/curl
3. **Test Celery**: Verify tasks are running and check logs
4. **Create Test Data**: Set up sample projects, parcels, plots
5. **Test Workflows**: Test reservation creation, approval workflows, etc.

---

**Note**: If you encounter any issues, check the error messages and refer to the troubleshooting section above.















