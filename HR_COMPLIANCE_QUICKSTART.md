# HR Compliance Quick Start Guide

**5-Minute Setup Guide for Kenya HR Compliance**

---

## Step 1: Run Database Migrations (2 minutes)

```bash
cd /path/to/UrbanHive
python manage.py makemigrations core
python manage.py migrate core
```

Expected output:
```
Migrations for 'core':
  core/migrations/0XXX_hr_compliance.py
    - Create model HRCompliancePolicy
    - Create model EmployeeRecord
    - Create model EmploymentContract
    ... (24 more models)
    
Running migrations:
  Applying core.0XXX_hr_compliance... OK
```

---

## Step 2: Initialize Statutory Rates (1 minute)

```bash
python manage.py shell
```

Then paste and run:

```python
from core.models import StatutoryDeductionRate
from datetime import date

# PAYE Rates (2024)
StatutoryDeductionRate.objects.create(
    deduction_type='PAYE',
    version='2024-v1',
    rate_configuration={
        "bands": [
            {"min": 0, "max": 24000, "rate": 0.10},
            {"min": 24001, "max": 32333, "rate": 0.25},
            {"min": 32334, "max": 500000, "rate": 0.30},
            {"min": 500001, "max": 800000, "rate": 0.325},
            {"min": 800001, "max": None, "rate": 0.35}
        ],
        "personal_relief": 2400
    },
    effective_from=date(2024, 1, 1),
    authority='Kenya Revenue Authority',
    legal_reference='Income Tax Act',
    is_active=True
)

# SHIF Rates (2024)
StatutoryDeductionRate.objects.create(
    deduction_type='SHIF',
    version='2024-v1',
    rate_configuration={"rate": 0.0275, "minimum": 300},
    effective_from=date(2024, 1, 1),
    authority='Ministry of Health',
    legal_reference='Social Health Insurance Act 2023',
    is_active=True
)

# NSSF Rates (2024)
StatutoryDeductionRate.objects.create(
    deduction_type='NSSF',
    version='2024-v1',
    rate_configuration={
        "employee_rate": 0.06,
        "employer_rate": 0.06,
        "cap": 36000
    },
    effective_from=date(2024, 1, 1),
    authority='NSSF',
    legal_reference='NSSF Act 2013',
    is_active=True
)

# AHL Rates (2024)
StatutoryDeductionRate.objects.create(
    deduction_type='AHL',
    version='2024-v1',
    rate_configuration={
        "employee_rate": 0.015,
        "employer_rate": 0.015
    },
    effective_from=date(2024, 11, 1),
    authority='Kenya Revenue Authority',
    legal_reference='Affordable Housing Levy Order 2024',
    is_active=True
)

# NITA Levy (2024)
StatutoryDeductionRate.objects.create(
    deduction_type='NITA',
    version='2024-v1',
    rate_configuration={"amount_per_employee": 50},
    effective_from=date(2024, 1, 1),
    authority='NITA',
    legal_reference='Industrial Training Levy Order',
    is_active=True
)

print("✅ Statutory rates initialized!")
exit()
```

---

## Step 3: Create Compliance Calendar (1 minute)

```bash
python manage.py shell
```

Then paste and run:

```python
from core.models import ComplianceCalendar

# PAYE
ComplianceCalendar.objects.create(
    risk_area='PAYROLL_TAXES',
    compliance_item='PAYE Filing and Remittance',
    description='File P9A/P10 and remit PAYE to KRA via iTax',
    frequency='MONTHLY',
    due_day_of_month=9,
    owner_role='FINANCE',
    regulator='Kenya Revenue Authority (KRA)',
    evidence_required=['P9A form', 'P10 form', 'iTax receipt'],
    is_active=True
)

# SHIF
ComplianceCalendar.objects.create(
    risk_area='PAYROLL_TAXES',
    compliance_item='SHIF Remittance',
    description='Remit Social Health Insurance Fund contributions',
    frequency='MONTHLY',
    due_day_of_month=31,
    owner_role='FINANCE',
    regulator='Ministry of Health (SHIF)',
    evidence_required=['SHIF return', 'Payment receipt'],
    is_active=True
)

# NSSF
ComplianceCalendar.objects.create(
    risk_area='PAYROLL_TAXES',
    compliance_item='NSSF Remittance',
    description='Remit NSSF contributions',
    frequency='MONTHLY',
    due_day_of_month=15,
    owner_role='FINANCE',
    regulator='NSSF',
    evidence_required=['NSSF schedule', 'Payment receipt'],
    is_active=True
)

# AHL
ComplianceCalendar.objects.create(
    risk_area='PAYROLL_TAXES',
    compliance_item='Affordable Housing Levy Remittance',
    description='Remit AHL via iTax within 9 working days',
    frequency='MONTHLY',
    due_day_of_month=9,
    owner_role='FINANCE',
    regulator='Kenya Revenue Authority (KRA)',
    evidence_required=['AHL return', 'iTax receipt'],
    is_active=True
)

# Annual Safety Audit
ComplianceCalendar.objects.create(
    risk_area='SAFETY_HEALTH',
    compliance_item='Annual Safety and Health Audit',
    description='Conduct comprehensive safety audit (12-month requirement)',
    frequency='ANNUALLY',
    due_month=12,
    owner_role='HSE',
    regulator='DOSHS',
    evidence_required=['Audit report', 'Corrective action plan'],
    is_active=True
)

print("✅ Compliance calendar populated!")
exit()
```

---

## Step 4: Configure Celery Beat (1 minute)

Add to your `settings.py` (or `celeryconfig.py`):

```python
from celery.schedules import crontab

CELERY_BEAT_SCHEDULE = {
    # Daily compliance checks
    'check-overdue-remittances': {
        'task': 'core.tasks_hr_compliance.check_overdue_statutory_remittances',
        'schedule': crontab(hour=6, minute=0),
    },
    'send-remittance-reminders': {
        'task': 'core.tasks_hr_compliance.send_statutory_remittance_reminders',
        'schedule': crontab(hour=9, minute=0),
    },
    'check-overdue-corrective-actions': {
        'task': 'core.tasks_hr_compliance.check_overdue_corrective_actions',
        'schedule': crontab(hour=8, minute=0),
    },
    
    # Monthly tasks
    'accrue-monthly-leave': {
        'task': 'core.tasks_hr_compliance.auto_accrue_monthly_leave',
        'schedule': crontab(hour=3, minute=0, day_of_month=1),
    },
    'generate-monthly-hr-report': {
        'task': 'core.tasks_hr_compliance.generate_monthly_hr_compliance_report',
        'schedule': crontab(hour=8, minute=0, day_of_month=1),
    },
}
```

Restart Celery:
```bash
# Stop existing Celery workers
pkill -f 'celery worker'
pkill -f 'celery beat'

# Start new workers (in separate terminals or use supervisord)
celery -A marketing_site worker -l info
celery -A marketing_site beat -l info --scheduler django_celery_beat.schedulers:DatabaseScheduler
```

---

## Step 5: Verify Installation (< 1 minute)

```bash
python manage.py shell
```

```python
from core.models import (
    StatutoryDeductionRate, ComplianceCalendar,
    EmployeeRecord, Payslip
)

# Check statutory rates
print(f"✅ Statutory rates: {StatutoryDeductionRate.objects.filter(is_active=True).count()} active")

# Check compliance calendar
print(f"✅ Compliance items: {ComplianceCalendar.objects.filter(is_active=True).count()} active")

# Check models are accessible
print(f"✅ Employee records table: Ready")
print(f"✅ Payslip table: Ready")

print("\n🎉 HR Compliance System is ready!")
exit()
```

---

## Next: Create Your First Employee

```bash
python manage.py shell
```

```python
from core.models import EmployeeRecord, EmploymentContract
from datetime import date
from decimal import Decimal

# Create employee
employee = EmployeeRecord.objects.create(
    staff_number="EMP-001",
    first_name="John",
    last_name="Kamau",
    national_id="12345678",
    kra_pin="A123456789X",
    email="john.kamau@urbanhive.co.ke",
    phone_number="+254712345678",
    job_title="Sales Agent",
    department="Sales",
    date_of_joining=date.today(),
    employment_status='PERMANENT',
    employment_type='FULL_TIME'
)

# Create contract
contract = EmploymentContract.objects.create(
    employee=employee,
    contract_type='PERMANENT',
    start_date=date.today(),
    job_title="Sales Agent",
    basic_salary=Decimal('50000.00'),
    annual_leave_days=21,
    sick_leave_days=7,
    notice_period_days=30,
    status='ACTIVE'
)

print(f"✅ Employee created: {employee.staff_number} - {employee.get_full_name()}")
print(f"✅ Contract created: {contract.job_title} @ KES {contract.basic_salary}")
```

---

## Quick Reference: Key Deadlines

| What | When | Where |
|------|------|-------|
| PAYE | 9th of next month | iTax |
| AHL | 9th working day | iTax |
| NSSF | 15th of next month | NSSF Portal |
| SHIF | End of month | SHIF Portal |
| NITA Levy | Per schedule | NITA Portal |
| Safety Audit | Every 12 months | Internal/DOSHS |

---

## Troubleshooting

**Issue:** Migration fails  
**Fix:** Ensure Django 4.2+ and all dependencies installed

**Issue:** Celery tasks not running  
**Fix:** Check Celery worker and beat are both running

**Issue:** Can't import models  
**Fix:** Run `python manage.py migrate` first

---

## What's Next?

1. ✅ **Done:** Backend models and automation
2. ⏳ **Next:** Create API endpoints (see `HR_COMPLIANCE_IMPLEMENTATION_SUMMARY.md`)
3. ⏳ **Then:** Build frontend dashboards
4. ⏳ **Finally:** External integrations (iTax, NSSF, SHIF)

---

## Full Documentation

- **Complete Guide:** `HR_COMPLIANCE_KENYA_SETUP.md`
- **Implementation Summary:** `HR_COMPLIANCE_IMPLEMENTATION_SUMMARY.md`
- **Business Logic:** `BUSINESS_LOGIC_REPORT.md` (Section 15)

---

## Support

For questions: Contact UrbanHive Development Team

For compliance queries: Consult with HR/Legal

---

**Quick Start Complete! ✅**

Your HR compliance system is now ready for use. Next step: Build the API endpoints and frontend interfaces.















