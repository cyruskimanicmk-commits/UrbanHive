"""
Celery configuration for REMS module.
Includes HR compliance automation tasks.
"""
import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rems.settings")

app = Celery("rems")

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object("django.conf:settings", namespace="CELERY")

# Load task modules from all registered Django apps.
app.autodiscover_tasks()

# Configure Celery Beat schedule for HR Compliance tasks
# Department ownership reference (used for alerting & dashboards):
# - Finance & Accounting: remittance checks, reminders
# - Legal & Compliance: compliance calendar, audits
# - Human Resources: leave accruals, probation, contracts, HR reports
# - Safety / Project Delivery: corrective actions, safety audits
# - Risk/Internal Controls & Audit: monitoring outputs

app.conf.beat_schedule = {
    # Daily tasks
    'check-overdue-remittances': {
        'task': 'core.tasks_hr_compliance.check_overdue_statutory_remittances',
        'schedule': crontab(hour=6, minute=0),  # 6 AM daily
        'options': {'department_owner': 'finance'},
    },
    'send-remittance-reminders': {
        'task': 'core.tasks_hr_compliance.send_statutory_remittance_reminders',
        'schedule': crontab(hour=9, minute=0),  # 9 AM daily
        'options': {'department_owner': 'finance'},
    },
    'check-overdue-corrective-actions': {
        'task': 'core.tasks_hr_compliance.check_overdue_corrective_actions',
        'schedule': crontab(hour=8, minute=0),  # 8 AM daily
        'options': {'department_owner': 'project_delivery', 'supporting_departments': ['risk_audit']},
    },
    'send-compliance-reminders': {
        'task': 'core.tasks_hr_compliance.send_compliance_calendar_reminders',
        'schedule': crontab(hour=9, minute=30),  # 9:30 AM daily
        'options': {'department_owner': 'legal'},
    },
    'check-contract-renewals': {
        'task': 'core.tasks_hr_compliance.check_contract_renewals',
        'schedule': crontab(hour=9, minute=0, day_of_week='monday'),  # Monday 9 AM
        'options': {'department_owner': 'hr', 'supporting_departments': ['legal']},
    },
    'check-probation-end-dates': {
        'task': 'core.tasks_hr_compliance.check_probation_end_dates',
        'schedule': crontab(hour=9, minute=0, day_of_week='monday'),  # Monday 9 AM
        'options': {'department_owner': 'hr'},
    },
    
    # Nightly tasks
    'update-leave-balances': {
        'task': 'core.tasks_hr_compliance.auto_update_leave_balances',
        'schedule': crontab(hour=2, minute=0),  # 2 AM daily
        'options': {'department_owner': 'hr'},
    },
    
    # Monthly tasks
    'accrue-monthly-leave': {
        'task': 'core.tasks_hr_compliance.auto_accrue_monthly_leave',
        'schedule': crontab(hour=3, minute=0, day_of_month=1),  # 1st of month, 3 AM
        'options': {'department_owner': 'hr'},
    },
    'generate-monthly-hr-report': {
        'task': 'core.tasks_hr_compliance.generate_monthly_hr_compliance_report',
        'schedule': crontab(hour=8, minute=0, day_of_month=1),  # 1st of month, 8 AM
        'options': {'department_owner': 'hr', 'supporting_departments': ['executive']},
    },
    
    # Weekly tasks
    'check-annual-safety-audit': {
        'task': 'core.tasks_hr_compliance.generate_annual_safety_audit_reminder',
        'schedule': crontab(hour=9, minute=0, day_of_week='monday'),  # Monday 9 AM
        'options': {'department_owner': 'project_delivery', 'supporting_departments': ['risk_audit', 'legal']},
    },
}

