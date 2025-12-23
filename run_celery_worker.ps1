# PowerShell script to start Celery worker
# Make sure virtual environment is activated first

Write-Host "=== Starting Celery Worker ===" -ForegroundColor Green
Write-Host ""

# Check if virtual environment is activated
$venvActivate = "venv\Scripts\Activate.ps1"
if (Test-Path $venvActivate) {
    & $venvActivate
}

# Start Celery worker
Write-Host "Celery worker starting..." -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop the worker" -ForegroundColor Yellow
Write-Host ""

celery -A marketing_site worker --loglevel=info















