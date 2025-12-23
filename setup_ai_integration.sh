#!/bin/bash
# Setup script for AI Integration module
# Run this after activating your virtual environment

echo "============================================================"
echo "Setting up AI Integration for UrbanHive"
echo "============================================================"

# 1. Run migrations
echo ""
echo "1. Running migrations..."
python manage.py makemigrations ai_integration
python manage.py migrate ai_integration

if [ $? -eq 0 ]; then
    echo "✓ Migrations completed successfully"
else
    echo "✗ Migration failed"
    exit 1
fi

# 2. Create permissions
echo ""
echo "2. Creating permissions..."
python manage.py create_ai_permissions

if [ $? -eq 0 ]; then
    echo "✓ Permissions created successfully"
else
    echo "✗ Permission creation failed"
    exit 1
fi

# 3. Run Python setup script
echo ""
echo "3. Running additional setup..."
python setup_ai_integration.py

if [ $? -eq 0 ]; then
    echo ""
    echo "============================================================"
    echo "Setup completed successfully!"
    echo "============================================================"
    echo ""
    echo "Next steps:"
    echo "1. Add API keys in Django admin: /admin/ai_integration/aiconfiguration/"
    echo "2. Assign users to groups: /admin/auth/group/"
    echo "3. Grant user consent for AI operations"
    echo "4. Test the integration using the API endpoints"
    echo ""
    echo "Documentation:"
    echo "- Setup Guide: AI_INTEGRATION_SETUP.md"
    echo "- Architecture: AI_ECOSYSTEM_ARCHITECTURE.md"
    echo "- API Docs: /api/v1/ai/ (when server is running)"
else
    echo "✗ Setup failed"
    exit 1
fi















