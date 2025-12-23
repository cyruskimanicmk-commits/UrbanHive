# PostgreSQL Environment Setup Script
# This script helps set up environment variables for PostgreSQL connection

Write-Host "PostgreSQL Environment Setup" -ForegroundColor Green
Write-Host "============================" -ForegroundColor Green
Write-Host ""

# Check if .env file exists
$envFile = ".\.env"
if (-not (Test-Path $envFile)) {
    Write-Host "Creating .env file..." -ForegroundColor Yellow
    
    # Prompt for database configuration
    $dbName = Read-Host "Enter database name [urbanhive_rems]"
    if ([string]::IsNullOrWhiteSpace($dbName)) { $dbName = "urbanhive_rems" }
    
    $dbUser = Read-Host "Enter database user [postgres]"
    if ([string]::IsNullOrWhiteSpace($dbUser)) { $dbUser = "postgres" }
    
    $dbPassword = Read-Host "Enter database password" -AsSecureString
    $dbPasswordPlain = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
        [Runtime.InteropServices.Marshal]::SecureStringToBSTR($dbPassword)
    )
    
    $dbHost = Read-Host "Enter database host [localhost]"
    if ([string]::IsNullOrWhiteSpace($dbHost)) { $dbHost = "localhost" }
    
    $dbPort = Read-Host "Enter database port [5432]"
    if ([string]::IsNullOrWhiteSpace($dbPort)) { $dbPort = "5432" }
    
    # Create .env file content
    $envContent = @"
# Django Core Settings
SECRET_KEY=dev-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# PostgreSQL Database Configuration
DB_NAME=$dbName
DB_USER=$dbUser
DB_PASSWORD=$dbPasswordPlain
DB_HOST=$dbHost
DB_PORT=$dbPort

# Alternative: Use database URL for REMS module
# REMS_DB_URL=postgresql://$dbUser`:$dbPasswordPlain@$dbHost`:$dbPort/$dbName

# Timezone
TIME_ZONE=UTC
"@
    
    $envContent | Out-File -FilePath $envFile -Encoding UTF8
    Write-Host "✓ .env file created" -ForegroundColor Green
} else {
    Write-Host ".env file already exists. Skipping creation." -ForegroundColor Yellow
}

# Set environment variables for current session
Write-Host ""
Write-Host "Setting environment variables for current session..." -ForegroundColor Yellow

$envContent = Get-Content $envFile
foreach ($line in $envContent) {
    if ($line -match '^\s*#') { continue }
    if ($line -match '^([^=]+)=(.*)$') {
        $key = $matches[1].Trim()
        $value = $matches[2].Trim()
        [Environment]::SetEnvironmentVariable($key, $value, "Process")
        Write-Host "  Set $key" -ForegroundColor Gray
    }
}

Write-Host ""
Write-Host "✓ Environment variables set for current session" -ForegroundColor Green
Write-Host ""
Write-Host "To make these permanent, add them to your system environment variables" -ForegroundColor Cyan
Write-Host "or source this script before running Django commands." -ForegroundColor Cyan

