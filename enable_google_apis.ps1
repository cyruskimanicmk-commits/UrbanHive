# PowerShell script to enable Google Workspace APIs using gcloud CLI
# Prerequisites: gcloud CLI installed and authenticated

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Enabling Google Workspace APIs" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# Check if gcloud is installed
$gcloudPath = Get-Command gcloud -ErrorAction SilentlyContinue
if (-not $gcloudPath) {
    Write-Host "❌ gcloud CLI is not installed" -ForegroundColor Red
    Write-Host "Install from: https://cloud.google.com/sdk/docs/install" -ForegroundColor Yellow
    exit 1
}

# Check if authenticated
$activeAccount = gcloud auth list --filter=status:ACTIVE --format="value(account)" 2>$null
if (-not $activeAccount) {
    Write-Host "⚠ Not authenticated with gcloud" -ForegroundColor Yellow
    Write-Host "Run: gcloud auth login" -ForegroundColor Yellow
    $continue = Read-Host "Continue anyway? (y/n)"
    if ($continue -ne "y" -and $continue -ne "Y") {
        exit 1
    }
}

# Get project ID
$projectId = gcloud config get-value project 2>$null
if (-not $projectId) {
    Write-Host "⚠ No project set" -ForegroundColor Yellow
    $projectId = Read-Host "Enter project ID"
    gcloud config set project $projectId
}

Write-Host "Using project: $projectId" -ForegroundColor Green
Write-Host ""

# List of APIs to enable
$apis = @(
    "gmail.googleapis.com",
    "calendar-json.googleapis.com",
    "drive.googleapis.com",
    "docs.googleapis.com",
    "sheets.googleapis.com",
    "slides.googleapis.com",
    "people.googleapis.com",
    "tasks.googleapis.com",
    "chat.googleapis.com",
    "cloudsearch.googleapis.com",
    "admin.googleapis.com",
    "forms.googleapis.com",
    "sites.googleapis.com",
    "vault.googleapis.com"
)

Write-Host "Enabling $($apis.Count) APIs..." -ForegroundColor Cyan
Write-Host ""

# Enable each API
$enabled = 0
$failed = 0

foreach ($api in $apis) {
    Write-Host -NoNewline "Enabling $api... "
    $result = gcloud services enable $api --project=$projectId 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host "✓" -ForegroundColor Green
        $enabled++
    } else {
        Write-Host "❌" -ForegroundColor Red
        $failed++
    }
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Summary" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Enabled: $enabled" -ForegroundColor Green
Write-Host "Failed: $failed" -ForegroundColor $(if ($failed -eq 0) { "Green" } else { "Red" })
Write-Host ""

if ($failed -eq 0) {
    Write-Host "✓ All APIs enabled successfully!" -ForegroundColor Green
    exit 0
} else {
    Write-Host "⚠ Some APIs failed to enable. Check permissions." -ForegroundColor Yellow
    exit 1
}















