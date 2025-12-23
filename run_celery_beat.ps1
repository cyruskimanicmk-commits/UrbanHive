# PowerShell script to start Celery Beat
# Make sure virtual environment is activated first

Write-Host "=== Starting Celery Beat ===" -ForegroundColor Green
Write-Host ""

# Check if virtual environment is activated
$venvActivate = "venv\Scripts\Activate.ps1"
if (Test-Path $venvActivate) {
    & $venvActivate
}

# Start Celery Beat
Write-Host "Celery Beat starting..." -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop Beat" -ForegroundColor Yellow
Write-Host ""

celery -A marketing_site beat --loglevel=info















