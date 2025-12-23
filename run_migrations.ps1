# Run Django Migrations Script
# This script runs migrations for the REMS module

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Django Migrations" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if virtual environment is activated
if (-not $env:VIRTUAL_ENV) {
    Write-Host "⚠ Warning: Virtual environment not detected." -ForegroundColor Yellow
    Write-Host "Please activate your virtual environment first:" -ForegroundColor Yellow
    Write-Host "  .\venv\Scripts\Activate.ps1" -ForegroundColor Cyan
    Write-Host ""
    $continue = Read-Host "Continue anyway? (y/N)"
    if ($continue -ne "y" -and $continue -ne "Y") {
        exit 1
    }
}

# Load environment variables from .env file
$envFile = ".\.env"
if (Test-Path $envFile) {
    Write-Host "Loading environment variables from .env file..." -ForegroundColor Yellow
    $envContent = Get-Content $envFile
    foreach ($line in $envContent) {
        if ($line -match '^\s*#') { continue }
        if ($line -match '^([^=]+)=(.*)$') {
            $key = $matches[1].Trim()
            $value = $matches[2].Trim()
            [Environment]::SetEnvironmentVariable($key, $value, "Process")
        }
    }
    Write-Host "✓ Environment variables loaded" -ForegroundColor Green
    Write-Host ""
} else {
    Write-Host "⚠ Warning: .env file not found" -ForegroundColor Yellow
    Write-Host "Environment variables may not be set correctly." -ForegroundColor Yellow
    Write-Host ""
}

# Ask which module to migrate
Write-Host "Which module would you like to migrate?" -ForegroundColor Cyan
Write-Host "  1. REMS (Real Estate Management System)" -ForegroundColor White
Write-Host "  2. AFMS (Accounting & Finance Management System)" -ForegroundColor White
Write-Host "  3. Website/Marketing Site" -ForegroundColor White
Write-Host "  4. Integration Layer" -ForegroundColor White
Write-Host "  5. All modules" -ForegroundColor White
Write-Host ""

$choice = Read-Host "Enter choice [1]"
if ([string]::IsNullOrWhiteSpace($choice)) { $choice = "1" }

$modules = @()
switch ($choice) {
    "1" {
        $modules = @("rems")
        $manageFile = "manage_rems.py"
    }
    "2" {
        $modules = @("afms")
        $manageFile = "manage_afms.py"
    }
    "3" {
        $modules = @("website")
        $manageFile = "manage.py"
    }
    "4" {
        $modules = @("integration")
        $manageFile = "integration-layer\service\manage.py"
    }
    "5" {
        $modules = @("rems", "afms", "website", "integration")
    }
    default {
        Write-Host "Invalid choice. Running REMS migrations..." -ForegroundColor Yellow
        $modules = @("rems")
        $manageFile = "manage_rems.py"
    }
}

# Run migrations for each module
foreach ($module in $modules) {
    Write-Host ""
    Write-Host "=" * 50 -ForegroundColor Cyan
    Write-Host "Running migrations for: $module" -ForegroundColor Cyan
    Write-Host "=" * 50 -ForegroundColor Cyan
    Write-Host ""
    
    switch ($module) {
        "rems" {
            $manageFile = "manage_rems.py"
            $settingsModule = "rems.settings"
        }
        "afms" {
            $manageFile = "manage_afms.py"
            $settingsModule = "afms.settings"
        }
        "website" {
            $manageFile = "manage.py"
            $settingsModule = "marketing_site.settings"
        }
        "integration" {
            $manageFile = "integration-layer\service\manage.py"
            $settingsModule = "config.settings"
        }
    }
    
    if (-not (Test-Path $manageFile)) {
        Write-Host "✗ manage.py not found: $manageFile" -ForegroundColor Red
        continue
    }
    
    # Set Django settings module
    [Environment]::SetEnvironmentVariable("DJANGO_SETTINGS_MODULE", $settingsModule, "Process")
    
    # Use venv Python if available
    $pythonCmd = "python"
    if (Test-Path ".\venv\Scripts\python.exe") {
        $pythonCmd = ".\venv\Scripts\python.exe"
    }
    
    Write-Host "Running: $pythonCmd $manageFile migrate" -ForegroundColor Yellow
    Write-Host ""
    
    try {
        & $pythonCmd $manageFile migrate
        if ($LASTEXITCODE -eq 0) {
            Write-Host ""
            Write-Host "✓ Migrations completed successfully for $module" -ForegroundColor Green
        } else {
            Write-Host ""
            Write-Host "✗ Migrations failed for $module" -ForegroundColor Red
        }
    } catch {
        Write-Host "✗ Error running migrations: $_" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Migration Process Complete" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

