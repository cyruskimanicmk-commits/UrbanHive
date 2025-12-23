# PowerShell script to set up and run core migrations
# Run this script from the project root directory

Write-Host "=== Core Business Logic Setup Script ===" -ForegroundColor Green
Write-Host ""

# Check if virtual environment exists
$venvPath = "venv"
$venvActivate = "$venvPath\Scripts\Activate.ps1"

if (-not (Test-Path $venvActivate)) {
    Write-Host "Virtual environment not found. Creating one..." -ForegroundColor Yellow
    python -m venv venv
    Write-Host "Virtual environment created!" -ForegroundColor Green
}

# Activate virtual environment
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& $venvActivate

# Check if Django is installed
Write-Host "Checking Django installation..." -ForegroundColor Yellow
$djangoInstalled = python -c "import django; print(django.get_version())" 2>$null

if (-not $djangoInstalled) {
    Write-Host "Django not found. Installing dependencies..." -ForegroundColor Yellow
    pip install -r requirements.txt
    Write-Host "Dependencies installed!" -ForegroundColor Green
} else {
    Write-Host "Django is installed: $djangoInstalled" -ForegroundColor Green
}

Write-Host ""
Write-Host "=== Creating Migrations ===" -ForegroundColor Green
python manage.py makemigrations core

Write-Host ""
Write-Host "=== Running Migrations ===" -ForegroundColor Green
python manage.py migrate

Write-Host ""
Write-Host "=== Setup Complete! ===" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Start development server: python manage.py runserver" -ForegroundColor White
Write-Host "2. Start Celery worker (new terminal): celery -A marketing_site worker --loglevel=info" -ForegroundColor White
Write-Host "3. Start Celery beat (new terminal): celery -A marketing_site beat --loglevel=info" -ForegroundColor White
Write-Host ""
Write-Host "Admin interface: http://127.0.0.1:8000/admin/" -ForegroundColor Cyan
Write-Host "API endpoints: http://127.0.0.1:8000/api/v1/" -ForegroundColor Cyan















