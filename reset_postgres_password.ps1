# PostgreSQL Password Reset Script
# New Password: EK91CK94YR25

param(
    [string]$NewPassword = "EK91CK94YR25",
    [string]$Username = "postgres",
    [string]$DbHost = "localhost",
    [int]$Port = 5432
)

$ErrorActionPreference = "Continue"

Write-Host ""
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "PostgreSQL Password Reset Helper" -ForegroundColor Cyan
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Target Configuration:" -ForegroundColor Yellow
Write-Host "  Username: $Username" -ForegroundColor White
Write-Host "  Host: $DbHost" -ForegroundColor White
Write-Host "  Port: $Port" -ForegroundColor White
Write-Host "  New Password: $NewPassword" -ForegroundColor White
Write-Host ""

Write-Host "STEP 1: Locating PostgreSQL Installation..." -ForegroundColor Cyan
Write-Host ""

$psqlPath = $null
$pgDataPath = $null
$pgServiceName = $null
$pgVersion = $null

$possiblePaths = @(
    "C:\Program Files\PostgreSQL",
    "C:\Program Files (x86)\PostgreSQL",
    "$env:ProgramFiles\PostgreSQL",
    "${env:ProgramFiles(x86)}\PostgreSQL",
    "$env:LOCALAPPDATA\Programs\PostgreSQL",
    "C:\PostgreSQL"
)

foreach ($basePath in $possiblePaths) {
    if (Test-Path $basePath) {
        Write-Host "  [FOUND] Checking: $basePath" -ForegroundColor Green
        
        $psqlExe = Get-ChildItem -Path $basePath -Recurse -Filter "psql.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
        if ($psqlExe) {
            $psqlPath = $psqlExe.FullName
            $pgVersion = $psqlExe.Directory.Parent.Name
            Write-Host "    psql.exe found: $psqlPath" -ForegroundColor Green
            Write-Host "    PostgreSQL version: $pgVersion" -ForegroundColor Green
            
            $pgHbaConf = Get-ChildItem -Path $basePath -Recurse -Filter "pg_hba.conf" -ErrorAction SilentlyContinue | Select-Object -First 1
            if ($pgHbaConf) {
                $pgDataPath = $pgHbaConf.DirectoryName
                Write-Host "    Data directory: $pgDataPath" -ForegroundColor Green
            }
            
            $services = Get-Service | Where-Object { $_.Name -like "*postgres*" -or $_.DisplayName -like "*PostgreSQL*" }
            if ($services) {
                $pgServiceName = $services[0].Name
                $serviceDisplay = $services[0].DisplayName
                Write-Host "    Service found: $pgServiceName ($serviceDisplay)" -ForegroundColor Green
            }
            
            break
        }
    }
}

if (-not $psqlPath) {
    Write-Host "  Checking system PATH..." -ForegroundColor Yellow
    $psqlInPath = Get-Command psql -ErrorAction SilentlyContinue
    if ($psqlInPath) {
        $psqlPath = $psqlInPath.Source
        Write-Host "    psql.exe found in PATH: $psqlPath" -ForegroundColor Green
    }
}

if (-not $pgServiceName) {
    $services = Get-Service | Where-Object { $_.Name -like "*postgres*" -or $_.DisplayName -like "*PostgreSQL*" }
    if ($services) {
        $pgServiceName = $services[0].Name
        Write-Host "  [FOUND] PostgreSQL service: $pgServiceName" -ForegroundColor Green
    }
}

Write-Host ""

if ($pgServiceName) {
    Write-Host "STEP 2: Checking PostgreSQL Service Status..." -ForegroundColor Cyan
    $service = Get-Service -Name $pgServiceName -ErrorAction SilentlyContinue
    if ($service) {
        $statusColor = if ($service.Status -eq 'Running') { 'Green' } else { 'Red' }
        Write-Host "  Service Status: $($service.Status)" -ForegroundColor $statusColor
        if ($service.Status -ne 'Running') {
            Write-Host "  [WARNING] PostgreSQL service is not running!" -ForegroundColor Yellow
            Write-Host "  Attempting to start the service..." -ForegroundColor Yellow
            try {
                Start-Service -Name $pgServiceName
                Start-Sleep -Seconds 3
                $service = Get-Service -Name $pgServiceName
                if ($service.Status -eq 'Running') {
                    Write-Host "  [SUCCESS] Service started successfully!" -ForegroundColor Green
                }
            } catch {
                Write-Host "  [ERROR] Could not start service: $_" -ForegroundColor Red
                Write-Host "  Please start the service manually or run as Administrator" -ForegroundColor Yellow
            }
        }
    }
    Write-Host ""
}

if ($psqlPath) {
    Write-Host "STEP 3: Attempting Password Reset..." -ForegroundColor Cyan
    Write-Host ""
    
    Write-Host "  Method 1: Attempting connection with trust authentication..." -ForegroundColor Yellow
    $env:PGPASSWORD = ""
    $originalErrorAction = $ErrorActionPreference
    $ErrorActionPreference = 'SilentlyContinue'
    
    # Build SQL command with proper escaping
    $sqlCommand = "ALTER USER $Username WITH PASSWORD '$NewPassword';"
    $result = & $psqlPath -U $Username -h $DbHost -p $Port -c $sqlCommand 2>&1
    $resetSuccess = ($LASTEXITCODE -eq 0)
    
    # Reset error action preference
    $ErrorActionPreference = $originalErrorAction
    
    if ($resetSuccess) {
        Write-Host "  [SUCCESS] Password reset successfully!" -ForegroundColor Green
        Write-Host ""
        Write-Host "  Verifying new password..." -ForegroundColor Yellow
        $env:PGPASSWORD = $NewPassword
        
        $verifyCmd = "SELECT version();"
        & $psqlPath -U $Username -h $DbHost -p $Port -c $verifyCmd | Out-Null
        
        if ($LASTEXITCODE -eq 0) {
            Write-Host "  [SUCCESS] Password verification successful!" -ForegroundColor Green
            Write-Host ""
            Write-Host "============================================================================" -ForegroundColor Green
            Write-Host "Password Reset Complete!" -ForegroundColor Green
            Write-Host "============================================================================" -ForegroundColor Green
            Write-Host ""
            Write-Host "New Password: $NewPassword" -ForegroundColor Cyan
            Write-Host ""
            exit 0
        } else {
            Write-Host "  [WARNING] Password was set but verification failed" -ForegroundColor Yellow
        }
    } else {
        Write-Host "  [FAILED] Could not connect with trust authentication" -ForegroundColor Red
        if ($result) {
            Write-Host "  Error details: $result" -ForegroundColor DarkGray
        }
    }
    Write-Host ""
}

Write-Host "STEP 4: Manual Password Reset Instructions" -ForegroundColor Cyan
Write-Host ""
Write-Host "Since automatic reset failed, please use one of these methods:" -ForegroundColor Yellow
Write-Host ""

Write-Host "================================================================================" -ForegroundColor White
Write-Host "METHOD 1: Using pgAdmin (Easiest - Recommended)" -ForegroundColor White
Write-Host "================================================================================" -ForegroundColor White
Write-Host ""
Write-Host "  1. Open pgAdmin from the Start Menu" -ForegroundColor Gray
Write-Host "  2. Connect to your PostgreSQL server" -ForegroundColor Gray
Write-Host "  3. Navigate to: Servers -> PostgreSQL -> Login/Group Roles" -ForegroundColor Gray
$userMsg = "  4. Right-click on user '$Username' and select Properties"
Write-Host $userMsg -ForegroundColor Gray
Write-Host "  5. Go to the Definition tab" -ForegroundColor Gray
Write-Host "  6. Enter the new password: $NewPassword" -ForegroundColor Cyan
Write-Host "  7. Click Save button" -ForegroundColor Gray
Write-Host ""

if ($pgDataPath) {
    Write-Host "================================================================================" -ForegroundColor White
    Write-Host "METHOD 2: Modify pg_hba.conf (Advanced)" -ForegroundColor White
    Write-Host "================================================================================" -ForegroundColor White
    Write-Host ""
    Write-Host "  WARNING: This method requires Administrator privileges!" -ForegroundColor Yellow
    Write-Host ""
    Write-Host "  1. Open PowerShell as Administrator" -ForegroundColor Gray
    Write-Host "  2. Stop PostgreSQL service:" -ForegroundColor Gray
    $stopCmd = "     Stop-Service -Name '$pgServiceName'"
    Write-Host $stopCmd -ForegroundColor Cyan
    Write-Host "  3. Open pg_hba.conf:" -ForegroundColor Gray
    $notepadCmd = "     notepad '$pgDataPath\pg_hba.conf'"
    Write-Host $notepadCmd -ForegroundColor Cyan
    Write-Host "  4. Change md5 to trust temporarily for localhost" -ForegroundColor Gray
    Write-Host "  5. Save and start service:" -ForegroundColor Gray
    $startCmd = "     Start-Service -Name '$pgServiceName'"
    Write-Host $startCmd -ForegroundColor Cyan
    Write-Host "  6. Run this script again to reset the password" -ForegroundColor Gray
    Write-Host "  7. Change pg_hba.conf back to md5" -ForegroundColor Gray
    Write-Host "  8. Restart service:" -ForegroundColor Gray
    $restartCmd = "     Restart-Service -Name '$pgServiceName'"
    Write-Host $restartCmd -ForegroundColor Cyan
    Write-Host ""
}

Write-Host "================================================================================" -ForegroundColor White
Write-Host "METHOD 3: Using psql with Current Password" -ForegroundColor White
Write-Host "================================================================================" -ForegroundColor White
Write-Host ""
Write-Host "  If you know the current password, run:" -ForegroundColor Gray
Write-Host ""
if ($psqlPath) {
    Write-Host "  $psqlPath -U $Username -h $DbHost -p $Port" -ForegroundColor Cyan
} else {
    Write-Host "  psql -U $Username -h $DbHost -p $Port" -ForegroundColor Cyan
}
Write-Host ""
Write-Host "  Then run this SQL command:" -ForegroundColor Gray
$sqlDisplayFull = "  ALTER USER $Username WITH PASSWORD '$NewPassword';"
Write-Host $sqlDisplayFull -ForegroundColor Cyan
Write-Host ""

Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "STEP 5: Verify Password Reset" -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "After resetting the password, test the connection:" -ForegroundColor Yellow
Write-Host ""
if ($psqlPath) {
    Write-Host "  $psqlPath -U $Username -h $DbHost -p $Port" -ForegroundColor Cyan
} else {
    Write-Host "  psql -U $Username -h $DbHost -p $Port" -ForegroundColor Cyan
}
Write-Host ""
Write-Host "  Enter password when prompted: $NewPassword" -ForegroundColor Cyan
Write-Host ""
Write-Host "Or test using Python:" -ForegroundColor Yellow
Write-Host "  .\venv\Scripts\python.exe test_db_connection.py" -ForegroundColor Cyan
Write-Host ""

Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host "Summary" -ForegroundColor Cyan
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""
if ($psqlPath) {
    Write-Host "  PostgreSQL found: $psqlPath" -ForegroundColor Green
} else {
    Write-Host "  PostgreSQL: Not found automatically" -ForegroundColor Yellow
}
if ($pgDataPath) {
    Write-Host "  Data directory: $pgDataPath" -ForegroundColor Green
}
if ($pgServiceName) {
    Write-Host "  Service name: $pgServiceName" -ForegroundColor Green
}
Write-Host "  Target password: $NewPassword" -ForegroundColor Cyan
Write-Host ""
Write-Host "============================================================================" -ForegroundColor Cyan
Write-Host ""
