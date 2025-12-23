# PostgreSQL Database Setup Script
# This script sets up PostgreSQL environment variables and tests the connection

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "PostgreSQL Database Setup" -ForegroundColor Cyan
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

# Check if .env file exists
$envFile = ".\.env"
$createEnv = $false

if (-not (Test-Path $envFile)) {
    Write-Host "No .env file found. Creating one..." -ForegroundColor Yellow
    $createEnv = $true
} else {
    Write-Host "Found existing .env file" -ForegroundColor Green
    $overwrite = Read-Host "Do you want to update database settings? (y/N)"
    if ($overwrite -eq "y" -or $overwrite -eq "Y") {
        $createEnv = $true
    }
}

if ($createEnv) {
    Write-Host ""
    Write-Host "PostgreSQL Configuration" -ForegroundColor Cyan
    Write-Host "------------------------" -ForegroundColor Cyan
    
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
    
    # Ask if they want to use REMS_DB_URL instead
    Write-Host ""
    $useUrl = Read-Host "Use REMS_DB_URL format? (y/N)"
    
    # Read existing .env content if it exists
    $existingContent = ""
    if (Test-Path $envFile) {
        $existingContent = Get-Content $envFile -Raw
    }
    
    # Create .env file content
    $envContent = ""
    
    if ($useUrl -eq "y" -or $useUrl -eq "Y") {
        # Use database URL format
        $dbUrl = "postgresql://${dbUser}:${dbPasswordPlain}@${dbHost}:${dbPort}/${dbName}"
        
        if ($existingContent -and $existingContent -notmatch "REMS_DB_URL") {
            $envContent = $existingContent + "`n# PostgreSQL Database URL for REMS module`nREMS_DB_URL=$dbUrl`n"
        } else {
            # Replace or add REMS_DB_URL
            if ($existingContent -match "REMS_DB_URL=") {
                $envContent = $existingContent -replace "REMS_DB_URL=.*", "REMS_DB_URL=$dbUrl"
            } else {
                $envContent = $existingContent + "`n# PostgreSQL Database URL for REMS module`nREMS_DB_URL=$dbUrl`n"
            }
        }
    } else {
        # Use individual environment variables
        $dbVars = @"
# PostgreSQL Database Configuration
DB_NAME=$dbName
DB_USER=$dbUser
DB_PASSWORD=$dbPasswordPlain
DB_HOST=$dbHost
DB_PORT=$dbPort
"@
        
        if ($existingContent) {
            # Remove old DB variables if they exist
            $envContent = $existingContent -replace "(?m)^DB_NAME=.*$", "" -replace "(?m)^DB_USER=.*$", "" -replace "(?m)^DB_PASSWORD=.*$", "" -replace "(?m)^DB_HOST=.*$", "" -replace "(?m)^DB_PORT=.*$", ""
            $envContent = $envContent.Trim() + "`n`n$dbVars"
        } else {
            # Create new .env file with basic settings
            $envContent = @"
# Django Core Settings
SECRET_KEY=dev-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

$dbVars

# Timezone
TIME_ZONE=UTC
"@
        }
    }
    
    $envContent | Out-File -FilePath $envFile -Encoding UTF8 -NoNewline
    Write-Host "✓ .env file created/updated" -ForegroundColor Green
}

# Load environment variables from .env file
Write-Host ""
Write-Host "Loading environment variables from .env file..." -ForegroundColor Yellow

if (Test-Path $envFile) {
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
} else {
    Write-Host "✗ .env file not found" -ForegroundColor Red
    exit 1
}

# Test database connection
Write-Host ""
Write-Host "Testing database connection..." -ForegroundColor Yellow
Write-Host ""

# Run Python script to test connection
$testScript = @"
import os
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent
sys.path.insert(0, str(project_root))

# Load environment variables
from dotenv import load_dotenv
load_dotenv(project_root / '.env')

# Get database configuration
db_name = os.getenv('DB_NAME', 'urbanhive_rems')
db_user = os.getenv('DB_USER', 'postgres')
db_password = os.getenv('DB_PASSWORD', '')
db_host = os.getenv('DB_HOST', 'localhost')
db_port = os.getenv('DB_PORT', '5432')
rems_db_url = os.getenv('REMS_DB_URL')

print(f'Database Configuration:')
if rems_db_url:
    print(f'  Using REMS_DB_URL')
    # Mask password in URL
    import re
    masked_url = re.sub(r':([^:@]+)@', r':****@', rems_db_url)
    print(f'  URL: {masked_url}')
else:
    print(f'  Name: {db_name}')
    print(f'  User: {db_user}')
    print(f'  Host: {db_host}')
    print(f'  Port: {db_port}')

# Test connection
try:
    import psycopg2
    from psycopg2 import sql
    
    if rems_db_url:
        # Parse URL
        from urllib.parse import urlparse
        parsed = urlparse(rems_db_url)
        conn_params = {
            'host': parsed.hostname or db_host,
            'port': parsed.port or db_port,
            'database': parsed.path.lstrip('/') or db_name,
            'user': parsed.username or db_user,
            'password': parsed.password or db_password
        }
    else:
        conn_params = {
            'host': db_host,
            'port': db_port,
            'database': db_name,
            'user': db_user,
            'password': db_password
        }
    
    print(f'\nAttempting to connect...')
    conn = psycopg2.connect(**conn_params)
    cursor = conn.cursor()
    
    # Test query
    cursor.execute('SELECT version();')
    version = cursor.fetchone()[0]
    print(f'✓ Connection successful!')
    print(f'  PostgreSQL version: {version.split(",")[0]}')
    
    # Check if database exists and get info
    cursor.execute('SELECT current_database(), current_user;')
    db_info = cursor.fetchone()
    print(f'  Connected to database: {db_info[0]}')
    print(f'  Connected as user: {db_info[1]}')
    
    cursor.close()
    conn.close()
    
    print(f'\n✓ Database connection test passed!')
    sys.exit(0)
    
except ImportError:
    print('✗ psycopg2 not installed. Installing...')
    import subprocess
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'psycopg2-binary'])
    print('✓ psycopg2 installed. Please run this script again.')
    sys.exit(1)
    
except psycopg2.OperationalError as e:
    print(f'✗ Connection failed: {e}')
    print(f'\nTroubleshooting:')
    print(f'  1. Ensure PostgreSQL is running')
    print(f'  2. Check that the database "{db_name}" exists')
    print(f'  3. Verify username and password are correct')
    print(f'  4. Check firewall settings if connecting to remote host')
    sys.exit(1)
    
except Exception as e:
    print(f'✗ Error: {e}')
    sys.exit(1)
"@

$testScriptPath = ".\.test_db_connection.py"
$testScript | Out-File -FilePath $testScriptPath -Encoding UTF8

# Use venv Python if available
$pythonCmd = "python"
if (Test-Path ".\venv\Scripts\python.exe") {
    $pythonCmd = ".\venv\Scripts\python.exe"
}

try {
    & $pythonCmd $testScriptPath
    $connectionSuccess = $LASTEXITCODE -eq 0
    
    if ($connectionSuccess) {
        Write-Host ""
        Write-Host "========================================" -ForegroundColor Green
        Write-Host "Database Setup Complete!" -ForegroundColor Green
        Write-Host "========================================" -ForegroundColor Green
        Write-Host ""
        Write-Host "Next steps:" -ForegroundColor Cyan
        Write-Host "  1. Run migrations: python manage_rems.py migrate" -ForegroundColor White
        Write-Host "  2. Create superuser: python manage_rems.py createsuperuser" -ForegroundColor White
        Write-Host ""
    } else {
        Write-Host ""
        Write-Host "✗ Database connection test failed" -ForegroundColor Red
        Write-Host "Please fix the connection issues and run this script again." -ForegroundColor Yellow
        exit 1
    }
} catch {
    Write-Host "✗ Error running connection test: $_" -ForegroundColor Red
    exit 1
} finally {
    # Clean up test script
    if (Test-Path $testScriptPath) {
        Remove-Item $testScriptPath -Force
    }
}

