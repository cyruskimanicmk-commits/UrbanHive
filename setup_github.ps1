# UrbanHive GitHub Setup Script
# This script will help you connect your project to GitHub

Write-Host "=== UrbanHive GitHub Setup ===" -ForegroundColor Cyan
Write-Host ""

# Check if gh CLI is installed
if (-not (Get-Command gh -ErrorAction SilentlyContinue)) {
    Write-Host "Error: GitHub CLI (gh) is not installed." -ForegroundColor Red
    Write-Host "Please install it from: https://cli.github.com/" -ForegroundColor Yellow
    exit 1
}

# Check authentication
Write-Host "Checking GitHub authentication..." -ForegroundColor Yellow
$authStatus = gh auth status 2>&1

if ($LASTEXITCODE -ne 0) {
    Write-Host ""
    Write-Host "You need to authenticate with GitHub." -ForegroundColor Yellow
    Write-Host "Choose authentication method:" -ForegroundColor Cyan
    Write-Host "1. Web browser (recommended)"
    Write-Host "2. Token"
    Write-Host ""
    $choice = Read-Host "Enter choice (1 or 2)"
    
    if ($choice -eq "1") {
        Write-Host "Opening browser for authentication..." -ForegroundColor Yellow
        gh auth login --web
    } elseif ($choice -eq "2") {
        Write-Host "Please enter your GitHub Personal Access Token:" -ForegroundColor Yellow
        Write-Host "You can create one at: https://github.com/settings/tokens" -ForegroundColor Cyan
        gh auth login --with-token
    } else {
        Write-Host "Invalid choice. Exiting." -ForegroundColor Red
        exit 1
    }
    
    # Verify authentication
    gh auth status
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Authentication failed. Please try again." -ForegroundColor Red
        exit 1
    }
}

Write-Host ""
Write-Host "Authentication successful!" -ForegroundColor Green
Write-Host ""

# Get repository name
$repoName = Read-Host "Enter repository name (default: UrbanHive)"
if ([string]::IsNullOrWhiteSpace($repoName)) {
    $repoName = "UrbanHive"
}

# Get repository visibility
Write-Host ""
Write-Host "Repository visibility:" -ForegroundColor Cyan
Write-Host "1. Public"
Write-Host "2. Private"
$visibility = Read-Host "Enter choice (1 or 2, default: 2)"
$isPrivate = $visibility -ne "1"

# Create repository
Write-Host ""
Write-Host "Creating GitHub repository '$repoName'..." -ForegroundColor Yellow

if ($isPrivate) {
    gh repo create $repoName --private --source=. --remote=origin --push
} else {
    gh repo create $repoName --public --source=. --remote=origin --push
}

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✅ Success! Your repository has been created and code has been pushed!" -ForegroundColor Green
    Write-Host ""
    
    # Get the repository URL
    $repoUrl = gh repo view $repoName --json url -q .url
    Write-Host "Repository URL: $repoUrl" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "You can now view your repository at: $repoUrl" -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "❌ Failed to create repository. Please check the error above." -ForegroundColor Red
    Write-Host ""
    Write-Host "Alternative: Create the repository manually on GitHub.com, then run:" -ForegroundColor Yellow
    Write-Host "  git remote add origin https://github.com/YOUR_USERNAME/$repoName.git" -ForegroundColor White
    Write-Host "  git push -u origin main" -ForegroundColor White
}














