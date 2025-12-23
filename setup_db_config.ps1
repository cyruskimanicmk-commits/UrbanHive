# Quick Database Configuration Setup
# This script adds database configuration to .env file if missing

Write-Host "Setting up database configuration..." -ForegroundColor Cyan

$envFile = ".\.env"

# Check if .env exists
if (-not (Test-Path $envFile)) {
    Write-Host "Creating .env file..." -ForegroundColor Yellow
    @"
# Django Core Settings
SECRET_KEY=dev-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# PostgreSQL Database Configuration
# Option 1: Individual environment variables
DB_NAME=urbanhive_rems
DB_USER=postgres
DB_PASSWORD=
DB_HOST=localhost
DB_PORT=5432

# Option 2: Database URL (uncomment and use this instead)
# REMS_DB_URL=postgresql://postgres:password@localhost:5432/urbanhive_rems

# Timezone
TIME_ZONE=UTC
"@ | Out-File -FilePath $envFile -Encoding UTF8
    Write-Host "[OK] .env file created" -ForegroundColor Green
} else {
    $content = Get-Content $envFile -Raw
    if ($content -notmatch "DB_NAME|REMS_DB_URL") {
        Write-Host "Adding database configuration to existing .env file..." -ForegroundColor Yellow
        $dbConfig = @"

# PostgreSQL Database Configuration
# Option 1: Individual environment variables
DB_NAME=urbanhive_rems
DB_USER=postgres
DB_PASSWORD=
DB_HOST=localhost
DB_PORT=5432

# Option 2: Database URL (uncomment and use this instead)
# REMS_DB_URL=postgresql://postgres:password@localhost:5432/urbanhive_rems
"@
        Add-Content -Path $envFile -Value $dbConfig
        Write-Host "[OK] Database configuration added" -ForegroundColor Green
    } else {
        Write-Host "[OK] Database configuration already exists in .env file" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Edit .env file and set DB_PASSWORD (or configure REMS_DB_URL)" -ForegroundColor White
Write-Host "2. Ensure PostgreSQL is running and database 'urbanhive_rems' exists" -ForegroundColor White
Write-Host "3. Run: .\venv\Scripts\python.exe test_db_connection.py" -ForegroundColor White
Write-Host "4. Run: .\venv\Scripts\python.exe manage_rems.py migrate" -ForegroundColor White

