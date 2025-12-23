# Phase 1 HR Compliance Setup Script
# This script initializes the HR Compliance system as per Business Logic Report Phase 1

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Phase 1: HR Compliance Initialization" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if virtual environment exists
if (Test-Path "venv\Scripts\Activate.ps1") {
    Write-Host "Activating virtual environment..." -ForegroundColor Yellow
    .\venv\Scripts\Activate.ps1
} else {
    Write-Host "Warning: Virtual environment not found. Make sure Django is installed." -ForegroundColor Yellow
    Write-Host "Create one with: python -m venv venv" -ForegroundColor Yellow
    Write-Host ""
}

# Step 1: Create migrations for HR compliance models
Write-Host "Step 1: Creating migrations for HR compliance models..." -ForegroundColor Green
Write-Host "Running: python manage_rems.py makemigrations core" -ForegroundColor Gray
python manage_rems.py makemigrations core

if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to create migrations. Please check Django installation." -ForegroundColor Red
    exit 1
}

Write-Host "✓ Migrations created successfully" -ForegroundColor Green
Write-Host ""

# Step 2: Run migrations
Write-Host "Step 2: Running database migrations..." -ForegroundColor Green
Write-Host "Running: python manage_rems.py migrate" -ForegroundColor Gray
python manage_rems.py migrate

if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to run migrations. Please check database connection." -ForegroundColor Red
    exit 1
}

Write-Host "✓ Migrations applied successfully" -ForegroundColor Green
Write-Host ""

# Step 3: Initialize departments (if not already done)
Write-Host "Step 3: Initializing departmental structure..." -ForegroundColor Green
Write-Host "Running: python manage_rems.py initialize_departments" -ForegroundColor Gray
python manage_rems.py initialize_departments

if ($LASTEXITCODE -ne 0) {
    Write-Host "Warning: Department initialization failed or already completed." -ForegroundColor Yellow
} else {
    Write-Host "✓ Departments initialized successfully" -ForegroundColor Green
}
Write-Host ""

# Step 4: Initialize HR compliance system
Write-Host "Step 4: Initializing HR compliance system..." -ForegroundColor Green
Write-Host "This will create:" -ForegroundColor Gray
Write-Host "  - Statutory rates (PAYE, SHIF, NSSF, AHL, NITA)" -ForegroundColor Gray
Write-Host "  - Compliance calendar (8 mandatory items)" -ForegroundColor Gray
Write-Host "  - Wage orders (2024)" -ForegroundColor Gray
Write-Host ""
Write-Host "Running: python manage_rems.py initialize_hr_compliance" -ForegroundColor Gray
python manage_rems.py initialize_hr_compliance

if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: Failed to initialize HR compliance system." -ForegroundColor Red
    exit 1
}

Write-Host "✓ HR compliance system initialized successfully" -ForegroundColor Green
Write-Host ""

# Step 5: Verify initialization
Write-Host "Step 5: Verifying initialization..." -ForegroundColor Green
Write-Host "Running verification checks..." -ForegroundColor Gray

python manage_rems.py shell -c "
from core.models import StatutoryDeductionRate, ComplianceCalendar, WageOrder
print('Statutory Rates:', StatutoryDeductionRate.objects.count())
print('Compliance Calendar Items:', ComplianceCalendar.objects.count())
print('Wage Orders:', WageOrder.objects.count())
"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Phase 1 Setup Complete!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "1. Start Celery Worker: celery -A rems worker --loglevel=info" -ForegroundColor White
Write-Host "2. Start Celery Beat: celery -A rems beat --loglevel=info" -ForegroundColor White
Write-Host "3. Review PHASE1_IMPLEMENTATION_COMPLETE.md for details" -ForegroundColor White
Write-Host ""



