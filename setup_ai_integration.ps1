# Setup script for AI Integration module (PowerShell)
# Run this after activating your virtual environment

Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "Setting up AI Integration for UrbanHive" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan

# 1. Run migrations
Write-Host ""
Write-Host "1. Running migrations..." -ForegroundColor Yellow
python manage.py makemigrations ai_integration
if ($LASTEXITCODE -ne 0) {
    Write-Host "✗ Migration creation failed" -ForegroundColor Red
    exit 1
}

python manage.py migrate ai_integration
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Migrations completed successfully" -ForegroundColor Green
} else {
    Write-Host "✗ Migration failed" -ForegroundColor Red
    exit 1
}

# 2. Create permissions
Write-Host ""
Write-Host "2. Creating permissions..." -ForegroundColor Yellow
python manage.py create_ai_permissions
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Permissions created successfully" -ForegroundColor Green
} else {
    Write-Host "✗ Permission creation failed" -ForegroundColor Red
    exit 1
}

# 3. Run Python setup script
Write-Host ""
Write-Host "3. Running additional setup..." -ForegroundColor Yellow
python setup_ai_integration.py
if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host "Setup completed successfully!" -ForegroundColor Green
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Next steps:" -ForegroundColor Yellow
    Write-Host "1. Add API keys in Django admin: /admin/ai_integration/aiconfiguration/"
    Write-Host "2. Assign users to groups: /admin/auth/group/"
    Write-Host "3. Grant user consent for AI operations"
    Write-Host "4. Test the integration using the API endpoints"
    Write-Host ""
    Write-Host "Documentation:" -ForegroundColor Yellow
    Write-Host "- Setup Guide: AI_INTEGRATION_SETUP.md"
    Write-Host "- Architecture: AI_ECOSYSTEM_ARCHITECTURE.md"
    Write-Host "- API Docs: /api/v1/ai/ (when server is running)"
} else {
    Write-Host "✗ Setup failed" -ForegroundColor Red
    exit 1
}















