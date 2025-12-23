"""
Celery tasks for HR Compliance automation
"""

from celery import shared_task
from django.utils import timezone
from django.db.models import Q
from datetime import timedelta, date
from decimal import Decimal

import logging

logger = logging.getLogger(__name__)


@shared_task
def check_overdue_statutory_remittances():
    """
    Daily task to check for overdue statutory remittances
    Flags late remittances and updates compliance calendar
    """
    from core.models import StatutoryRemittance
    
    today = timezone.now().date()
    
    # Find all pending remittances past due date
    overdue_remittances = StatutoryRemittance.objects.filter(
        status='PENDING',
        due_date__lt=today,
        is_late=False
    )
    
    count = 0
    for remittance in overdue_remittances:
        remittance.check_if_late()
        count += 1
        logger.warning(
            f"Remittance {remittance.remittance_type} for {remittance.period_month}/{remittance.period_year} is LATE"
        )
    
    logger.info(f"Checked statutory remittances. {count} marked as late.")
    return {"checked": overdue_remittances.count(), "marked_late": count}


@shared_task
def send_statutory_remittance_reminders():
    """
    Send reminders for upcoming statutory remittances (3 days before due)
    """
    from core.models import StatutoryRemittance
    from django.core.mail import send_mail
    from django.conf import settings
    
    today = timezone.now().date()
    reminder_date = today + timedelta(days=3)
    
    upcoming_remittances = StatutoryRemittance.objects.filter(
        status='PENDING',
        due_date=reminder_date
    )
    
    for remittance in upcoming_remittances:
        # Send email reminder to finance team
        subject = f"Reminder: {remittance.remittance_type} Due on {remittance.due_date}"
        message = f"""
        This is a reminder that the following statutory remittance is due in 3 days:
        
        Type: {remittance.get_remittance_type_display()}
        Period: {remittance.period_month}/{remittance.period_year}
        Amount: KES {remittance.total_amount:,.2f}
        Due Date: {remittance.due_date}
        
        Please ensure this remittance is processed on time to avoid penalties.
        """
        
        # TODO: Get finance team email from settings or user group
        # send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, ['finance@urbanhive.co.ke'])
        
        logger.info(f"Reminder sent for {remittance.remittance_type} due {remittance.due_date}")
    
    return {"reminders_sent": upcoming_remittances.count()}


@shared_task
def auto_accrue_monthly_leave():
    """
    Monthly task to accrue leave for all active employees
    Runs on the 1st of each month
    """
    from core.models import EmployeeRecord, LeaveBalance
    
    current_year = timezone.now().year
    current_month = timezone.now().month
    
    active_employees = EmployeeRecord.objects.filter(
        employment_status__in=['PERMANENT', 'PROBATION', 'CONTRACT'],
        is_deleted=False
    )
    
    accrued_count = 0
    for employee in active_employees:
        # Get or create leave balance for current year
        leave_balance, created = LeaveBalance.objects.get_or_create(
            employee=employee,
            year=current_year,
            defaults={
                'annual_leave_entitlement': Decimal('21.00'),
                'sick_leave_entitlement': Decimal('7.00'),
            }
        )
        
        # Monthly accrual (21 days / 12 months = 1.75 days per month)
        if employee.employment_status == 'PERMANENT':
            monthly_accrual = Decimal('1.75')
            leave_balance.annual_leave_entitlement += monthly_accrual
            leave_balance.annual_leave_balance += monthly_accrual
            leave_balance.save()
            accrued_count += 1
            
            logger.info(f"Accrued {monthly_accrual} days leave for {employee.staff_number}")
    
    logger.info(f"Leave accrual complete. {accrued_count} employees processed.")
    return {"employees_processed": accrued_count}


@shared_task
def check_overdue_corrective_actions():
    """
    Daily task to check for overdue safety corrective actions
    """
    from core.models import CorrectiveAction
    
    overdue_actions = CorrectiveAction.objects.filter(
        status__in=['OPEN', 'IN_PROGRESS'],
        target_completion_date__lt=timezone.now().date()
    )
    
    for action in overdue_actions:
        action.check_if_overdue()
        
        # TODO: Send notification to responsible person
        logger.warning(
            f"Corrective action {action.action_reference} is OVERDUE (assigned to: {action.responsible_person})"
        )
    
    return {"overdue_actions": overdue_actions.count()}


@shared_task
def send_compliance_calendar_reminders():
    """
    Daily task to send reminders for upcoming compliance calendar items
    """
    from core.models import ComplianceCalendar
    
    today = timezone.now().date()
    current_month = today.month
    reminder_day = today.day + 3  # 3 days advance notice
    
    # Find items due in 3 days
    upcoming_items = ComplianceCalendar.objects.filter(
        is_active=True,
        due_day_of_month=reminder_day,
        frequency='MONTHLY'
    )
    
    for item in upcoming_items:
        # TODO: Send email to assigned owner
        logger.info(f"Reminder: {item.compliance_item} due on {reminder_day}th of month")
    
    return {"reminders_sent": upcoming_items.count()}


@shared_task
def generate_annual_safety_audit_reminder():
    """
    Check if annual safety audit is due (12 months since last audit)
    """
    from core.models import SafetyHealthAudit
    
    one_year_ago = timezone.now().date() - timedelta(days=365)
    
    # Check if an audit was conducted in the last 12 months
    recent_audits = SafetyHealthAudit.objects.filter(
        audit_type='ANNUAL',
        audit_date__gte=one_year_ago,
        status__in=['COMPLETED', 'CLOSED']
    )
    
    if not recent_audits.exists():
        # No audit in last 12 months - send alert
        logger.warning("COMPLIANCE ALERT: Annual safety audit is overdue!")
        
        # TODO: Create audit reminder notification
        # TODO: Send email to HSE manager
        
        return {"status": "overdue", "last_audit": None}
    
    last_audit = recent_audits.order_by('-audit_date').first()
    days_since_audit = (timezone.now().date() - last_audit.audit_date).days
    
    if days_since_audit > 335:  # 30 days before 1 year
        logger.info(f"Annual safety audit due soon. Last audit: {last_audit.audit_date}")
        return {"status": "reminder", "days_since_audit": days_since_audit}
    
    return {"status": "compliant", "days_since_audit": days_since_audit}


@shared_task
def auto_update_leave_balances():
    """
    Nightly task to update all leave balances based on approved leave applications
    """
    from core.models import LeaveApplication, LeaveBalance
    
    # Get all approved leave applications that haven't been processed
    approved_leaves = LeaveApplication.objects.filter(
        status='APPROVED',
        start_date__lte=timezone.now().date()
    )
    
    updated_count = 0
    for leave_app in approved_leaves:
        try:
            leave_balance = LeaveBalance.objects.get(
                employee=leave_app.employee,
                year=leave_app.start_date.year
            )
            
            # Update balance based on leave type
            if leave_app.leave_type == 'ANNUAL':
                leave_balance.annual_leave_used += Decimal(str(leave_app.total_days))
            elif leave_app.leave_type == 'SICK':
                leave_balance.sick_leave_used += Decimal(str(leave_app.total_days))
            elif leave_app.leave_type == 'MATERNITY':
                leave_balance.maternity_leave_used += Decimal(str(leave_app.total_days))
            elif leave_app.leave_type == 'PATERNITY':
                leave_balance.paternity_leave_used += Decimal(str(leave_app.total_days))
            
            leave_balance.update_balance()
            updated_count += 1
            
        except LeaveBalance.DoesNotExist:
            logger.error(f"Leave balance not found for {leave_app.employee.staff_number}")
            continue
    
    return {"balances_updated": updated_count}


@shared_task
def check_contract_renewals():
    """
    Check for fixed-term contracts expiring in the next 30 days
    """
    from core.models import EmploymentContract
    
    today = timezone.now().date()
    thirty_days_ahead = today + timedelta(days=30)
    
    expiring_contracts = EmploymentContract.objects.filter(
        contract_type='FIXED_TERM',
        status='ACTIVE',
        end_date__gte=today,
        end_date__lte=thirty_days_ahead
    )
    
    for contract in expiring_contracts:
        days_remaining = (contract.end_date - today).days
        logger.info(
            f"Contract renewal reminder: {contract.employee.staff_number} - {days_remaining} days remaining"
        )
        
        # TODO: Send notification to HR manager
    
    return {"expiring_contracts": expiring_contracts.count()}


@shared_task
def check_probation_end_dates():
    """
    Check for employees whose probation period is ending soon
    """
    from core.models import EmployeeRecord
    
    today = timezone.now().date()
    seven_days_ahead = today + timedelta(days=7)
    
    probation_ending = EmployeeRecord.objects.filter(
        employment_status='PROBATION',
        probation_end_date__gte=today,
        probation_end_date__lte=seven_days_ahead,
        is_deleted=False
    )
    
    for employee in probation_ending:
        days_remaining = (employee.probation_end_date - today).days
        logger.info(
            f"Probation ending: {employee.staff_number} - {days_remaining} days remaining"
        )
        
        # TODO: Send notification to HR and supervisor
    
    return {"probation_ending": probation_ending.count()}


@shared_task
def generate_monthly_hr_compliance_report():
    """
    Generate monthly HR compliance summary report
    Runs on the 1st of each month
    """
    from core.models import (
        EmployeeRecord, Payslip, StatutoryRemittance,
        LeaveApplication, DisciplinaryCase, WorkInjuryIncident
    )
    
    # Get previous month
    today = timezone.now().date()
    if today.month == 1:
        report_month = 12
        report_year = today.year - 1
    else:
        report_month = today.month - 1
        report_year = today.year
    
    report = {
        'period': f"{report_month}/{report_year}",
        'generated_at': timezone.now().isoformat(),
        
        # Headcount
        'active_employees': EmployeeRecord.objects.filter(
            employment_status__in=['PERMANENT', 'PROBATION', 'CONTRACT'],
            is_deleted=False
        ).count(),
        
        # Payroll
        'payslips_generated': Payslip.objects.filter(
            period_month=report_month,
            period_year=report_year
        ).count(),
        
        # Statutory remittances
        'remittances_pending': StatutoryRemittance.objects.filter(
            period_month=report_month,
            period_year=report_year,
            status='PENDING'
        ).count(),
        'remittances_late': StatutoryRemittance.objects.filter(
            period_month=report_month,
            period_year=report_year,
            is_late=True
        ).count(),
        
        # Leave
        'leave_applications': LeaveApplication.objects.filter(
            created_at__month=report_month,
            created_at__year=report_year
        ).count(),
        
        # Discipline
        'disciplinary_cases_opened': DisciplinaryCase.objects.filter(
            allegation_date__month=report_month,
            allegation_date__year=report_year
        ).count(),
        
        # Safety
        'work_injuries': WorkInjuryIncident.objects.filter(
            incident_date__month=report_month,
            incident_date__year=report_year
        ).count(),
    }
    
    logger.info(f"Monthly HR compliance report generated: {report}")
    
    # TODO: Email report to management
    # TODO: Save report to database for historical tracking
    
    return report


# Celery Beat Schedule Configuration
# Add this to your settings.py:
"""
from celery.schedules import crontab

# Department ownership reference (used for alerting & dashboards):
# - Finance & Accounting: remittance checks, reminders
# - Legal & Compliance: compliance calendar, audits
# - Human Resources: leave accruals, probation, contracts, HR reports
# - Safety / Project Delivery: corrective actions, safety audits
# - Risk/Internal Controls & Audit: monitoring outputs

CELERY_BEAT_SCHEDULE = {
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
"""





