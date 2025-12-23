"""
Management command to check compliance deadlines and send reminders
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from compliance.models import ComplianceTaskExecution, ComplianceCalendar, CountyBusinessPermit, EstateAgentRegistration
from django.core.mail import send_mail
from django.conf import settings


class Command(BaseCommand):
    help = 'Check compliance deadlines and send reminders'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Number of days ahead to check for deadlines',
        )

    def handle(self, *args, **options):
        days_ahead = options['days']
        today = timezone.now().date()
        deadline_date = today + timedelta(days=days_ahead)
        
        self.stdout.write(self.style.SUCCESS(f'Checking compliance deadlines up to {deadline_date}'))
        
        # Check overdue tasks
        overdue_tasks = ComplianceTaskExecution.objects.filter(
            due_date__lt=today,
            status__in=['PENDING', 'IN_PROGRESS']
        )
        
        if overdue_tasks.exists():
            self.stdout.write(self.style.ERROR(f'Found {overdue_tasks.count()} overdue tasks:'))
            for task in overdue_tasks:
                self.stdout.write(self.style.ERROR(f'  - {task.obligation.obligation_name} (Due: {task.due_date})'))
                # Update status to OVERDUE
                task.status = 'OVERDUE'
                task.save()
                
                # Send reminder email
                if task.assigned_to and task.assigned_to.email:
                    self.send_overdue_reminder(task)
        
        # Check upcoming tasks
        upcoming_tasks = ComplianceTaskExecution.objects.filter(
            due_date__gte=today,
            due_date__lte=deadline_date,
            status__in=['PENDING', 'IN_PROGRESS']
        )
        
        if upcoming_tasks.exists():
            self.stdout.write(self.style.WARNING(f'Found {upcoming_tasks.count()} upcoming tasks:'))
            for task in upcoming_tasks:
                days_until = (task.due_date - today).days
                self.stdout.write(self.style.WARNING(f'  - {task.obligation.obligation_name} (Due in {days_until} days)'))
                
                # Send reminder if within reminder window
                if days_until <= task.obligation.reminder_days_before:
                    if task.assigned_to and task.assigned_to.email:
                        self.send_upcoming_reminder(task, days_until)
        
        # Check expiring permits
        expiring_permits = CountyBusinessPermit.objects.filter(
            is_active=True,
            expiry_date__lte=deadline_date,
            renewed=False
        )
        
        if expiring_permits.exists():
            self.stdout.write(self.style.WARNING(f'Found {expiring_permits.count()} expiring county permits'))
            for permit in expiring_permits:
                days_until = (permit.expiry_date - today).days
                self.stdout.write(self.style.WARNING(f'  - {permit.county_name} permit expires in {days_until} days'))
        
        # Check expiring EARB registrations
        expiring_earb = EstateAgentRegistration.objects.filter(
            is_current=True,
            expiry_date__lte=deadline_date
        )
        
        if expiring_earb.exists():
            self.stdout.write(self.style.WARNING(f'Found {expiring_earb.count()} expiring EARB registrations'))
            for earb in expiring_earb:
                days_until = (earb.expiry_date - today).days
                self.stdout.write(self.style.WARNING(f'  - {earb.practitioner_name} expires in {days_until} days'))
        
        # Check compliance calendar
        calendar_items = ComplianceCalendar.objects.filter(
            due_date__lte=deadline_date,
            completed=False,
            reminder_sent=False
        )
        
        if calendar_items.exists():
            self.stdout.write(self.style.WARNING(f'Found {calendar_items.count()} calendar deadlines'))
            for item in calendar_items:
                days_until = (item.due_date - today).days
                self.stdout.write(self.style.WARNING(f'  - {item.get_filing_type_display()} due in {days_until} days'))
                
                # Mark reminder as sent
                item.reminder_sent = True
                item.reminder_date = today
                item.save()
        
        self.stdout.write(self.style.SUCCESS('Compliance deadline check complete'))
    
    def send_overdue_reminder(self, task):
        """Send email reminder for overdue task"""
        subject = f'OVERDUE: {task.obligation.obligation_name}'
        message = f"""
Dear {task.assigned_to.get_full_name() or task.assigned_to.username},

The following compliance task is OVERDUE:

Task: {task.obligation.obligation_name}
Due Date: {task.due_date}
Days Overdue: {(timezone.now().date() - task.due_date).days}
Risk Level: {task.obligation.get_risk_level_display()}
Regulator: {task.obligation.get_regulator_display()}

Evidence Required: {task.obligation.evidence_required}

Please complete this task immediately and upload the required evidence.

This is an automated reminder from the Compliance Management System.
        """
        
        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [task.assigned_to.email],
                fail_silently=False,
            )
            self.stdout.write(self.style.SUCCESS(f'    Sent overdue reminder to {task.assigned_to.email}'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'    Failed to send email: {str(e)}'))
    
    def send_upcoming_reminder(self, task, days_until):
        """Send email reminder for upcoming task"""
        subject = f'REMINDER: {task.obligation.obligation_name} - Due in {days_until} days'
        message = f"""
Dear {task.assigned_to.get_full_name() or task.assigned_to.username},

This is a reminder that the following compliance task is due soon:

Task: {task.obligation.obligation_name}
Due Date: {task.due_date}
Days Until Due: {days_until}
Risk Level: {task.obligation.get_risk_level_display()}
Regulator: {task.obligation.get_regulator_display()}

Evidence Required: {task.obligation.evidence_required}

Please ensure this task is completed before the due date.

This is an automated reminder from the Compliance Management System.
        """
        
        try:
            send_mail(
                subject,
                message,
                settings.DEFAULT_FROM_EMAIL,
                [task.assigned_to.email],
                fail_silently=False,
            )
            self.stdout.write(self.style.SUCCESS(f'    Sent reminder to {task.assigned_to.email}'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'    Failed to send email: {str(e)}'))





