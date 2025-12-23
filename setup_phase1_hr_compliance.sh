#!/bin/bash
# Phase 1 HR Compliance Setup Script
# This script initializes the HR Compliance system as per Business Logic Report Phase 1
# NOTE: This is a Unix/Linux script. Windows users should use setup_phase1_hr_compliance.ps1 instead.

echo "========================================"
echo "Phase 1: HR Compliance Initialization"
echo "========================================"
echo ""

# Check if virtual environment exists
if [ -f "venv/bin/activate" ]; then
    echo "Activating virtual environment..."
    source venv/bin/activate
else
    echo "Warning: Virtual environment not found. Make sure Django is installed."
    echo "Create one with: python3 -m venv venv"
    echo ""
fi

# Step 1: Create migrations for HR compliance models
echo "Step 1: Creating migrations for HR compliance models..."
echo "Running: python manage_rems.py makemigrations core"
python manage_rems.py makemigrations core

if [ $? -ne 0 ]; then
    echo "Error: Failed to create migrations. Please check Django installation."
    exit 1
fi

echo "✓ Migrations created successfully"
echo ""

# Step 2: Run migrations
echo "Step 2: Running database migrations..."
echo "Running: python manage_rems.py migrate"
python manage_rems.py migrate

if [ $? -ne 0 ]; then
    echo "Error: Failed to run migrations. Please check database connection."
    exit 1
fi

echo "✓ Migrations applied successfully"
echo ""

# Step 3: Initialize departments (if not already done)
echo "Step 3: Initializing departmental structure..."
echo "Running: python manage_rems.py initialize_departments"
python manage_rems.py initialize_departments

if [ $? -ne 0 ]; then
    echo "Warning: Department initialization failed or already completed."
else
    echo "✓ Departments initialized successfully"
fi
echo ""

# Step 4: Initialize HR compliance system
echo "Step 4: Initializing HR compliance system..."
echo "This will create:"
echo "  - Statutory rates (PAYE, SHIF, NSSF, AHL, NITA)"
echo "  - Compliance calendar (8 mandatory items)"
echo "  - Wage orders (2024)"
echo ""
echo "Running: python manage_rems.py initialize_hr_compliance"
python manage_rems.py initialize_hr_compliance

if [ $? -ne 0 ]; then
    echo "Error: Failed to initialize HR compliance system."
    exit 1
fi

echo "✓ HR compliance system initialized successfully"
echo ""

# Step 5: Verify initialization
echo "Step 5: Verifying initialization..."
echo "Running verification checks..."

python manage_rems.py shell << EOF
from core.models import StatutoryDeductionRate, ComplianceCalendar, WageOrder
print('Statutory Rates:', StatutoryDeductionRate.objects.count())
print('Compliance Calendar Items:', ComplianceCalendar.objects.count())
print('Wage Orders:', WageOrder.objects.count())
EOF

echo ""
echo "========================================"
echo "Phase 1 Setup Complete!"
echo "========================================"
echo ""
echo "Next Steps:"
echo "1. Start Celery Worker: celery -A rems worker --loglevel=info"
echo "2. Start Celery Beat: celery -A rems beat --loglevel=info"
echo "3. Review PHASE1_IMPLEMENTATION_COMPLETE.md for details"
echo ""


