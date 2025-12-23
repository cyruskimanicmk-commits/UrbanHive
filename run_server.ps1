# PowerShell script to start development server
# Make sure virtual environment is activated first

Write-Host "=== Starting Django Development Server ===" -ForegroundColor Green
Write-Host ""

# Check if virtual environment is activated
$venvActivate = "venv\Scripts\Activate.ps1"
if (Test-Path $venvActivate) {
    & $venvActivate
}

# Start server
Write-Host "Server starting at http://127.0.0.1:8000/" -ForegroundColor Cyan
Write-Host "Press Ctrl+C to stop the server" -ForegroundColor Yellow
Write-Host ""

python manage.py runserver















