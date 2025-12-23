# UrbanHive GitHub Setup Script (Token-based)
# Usage: .\setup_github_token.ps1 -Token YOUR_GITHUB_TOKEN [-Username YOUR_USERNAME] [-Public]

param(
    [Parameter(Mandatory=$true)]
    [string]$Token,
    
    [string]$Username = "",
    [switch]$Public = $false
)

$ErrorActionPreference = "Stop"

Write-Host "=== UrbanHive GitHub Setup ===" -ForegroundColor Cyan
Write-Host ""

# Set GitHub token
$env:GH_TOKEN = $Token

# Verify token works
Write-Host "Verifying GitHub token..." -ForegroundColor Yellow
try {
    if ([string]::IsNullOrWhiteSpace($Username)) {
        $userInfo = gh api user --jq .login 2>&1
        if ($LASTEXITCODE -eq 0) {
            $Username = $userInfo.Trim()
            Write-Host "Detected GitHub username: $Username" -ForegroundColor Green
        } else {
            Write-Host "Error: Could not verify token. Please check your token." -ForegroundColor Red
            exit 1
        }
    }
} catch {
    Write-Host "Error verifying token: $_" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Creating repository 'UrbanHive'..." -ForegroundColor Yellow

# Create repository
if ($Public) {
    gh repo create UrbanHive --public --source=. --remote=origin --push 2>&1
} else {
    gh repo create UrbanHive --private --source=. --remote=origin --push 2>&1
}

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✅ Success! Repository created and code pushed!" -ForegroundColor Green
    Write-Host ""
    $repoUrl = "https://github.com/$Username/UrbanHive"
    Write-Host "Repository URL: $repoUrl" -ForegroundColor Cyan
} else {
    Write-Host ""
    Write-Host "❌ Failed to create repository." -ForegroundColor Red
    Write-Host "Error details above." -ForegroundColor Yellow
}














