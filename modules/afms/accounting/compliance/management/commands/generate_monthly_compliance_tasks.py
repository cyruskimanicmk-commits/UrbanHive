"""
Management command to auto-generate monthly compliance tasks
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from dateutil.relativedelta import relativedelta
from compliance.models import ComplianceObligation, ComplianceTaskExecution


class Command(BaseCommand):
    help = 'Generate compliance tasks for the next month based on obligations'

    def add_arguments(self, parser):
        parser.add_argument(
            '--month',
            type=str,
            help='Month to generate tasks for (YYYY-MM), defaults to next month',
        )

    def handle(self, *args, **options):
        if options['month']:
            # Parse the provided month
            year, month = map(int, options['month'].split('-'))
            target_date = date(year, month, 1)
        else:
            # Default to next month
            target_date = (timezone.now().date() + relativedelta(months=1)).replace(day=1)
        
        month_end = target_date + relativedelta(months=1) - timedelta(days=1)
        
        self.stdout.write(self.style.SUCCESS(f'Generating compliance tasks for {target_date.strftime("%B %Y")}'))
        
        # Get all active monthly obligations
        monthly_obligations = ComplianceObligation.objects.filter(
            frequency='MONTHLY',
            is_active=True
        )
        
        created_count = 0
        skipped_count = 0
        
        for obligation in monthly_obligations:
            # Calculate due date for this obligation in the target month
            # For monthly tasks, use the next_due_date pattern or default to month end
            if obligation.next_due_date:
                # Use the day from next_due_date but in the target month
                try:
                    due_date = target_date.replace(day=obligation.next_due_date.day)
                except ValueError:
                    # Day doesn't exist in target month (e.g., Feb 31)
                    due_date = month_end
            else:
                # Default to 9th of month for tax/payroll or last day for others
                if obligation.regulator == 'KRA':
                    due_date = target_date.replace(day=9)
                else:
                    due_date = month_end
            
            # Check if task already exists
            existing_task = ComplianceTaskExecution.objects.filter(
                obligation=obligation,
                due_date=due_date
            ).first()
            
            if existing_task:
                self.stdout.write(f'  Task already exists for {obligation.obligation_name}')
                skipped_count += 1
                continue
            
            # Create task
            task = ComplianceTaskExecution.objects.create(
                obligation=obligation,
                due_date=due_date,
                assigned_to=obligation.responsible_person,
                status='PENDING'
            )
            
            self.stdout.write(self.style.SUCCESS(f'  Created task: {obligation.obligation_name} (Due: {due_date})'))
            created_count += 1
        
        # Handle quarterly obligations if target month is a quarter end
        if target_date.month in [3, 6, 9, 12]:
            quarterly_obligations = ComplianceObligation.objects.filter(
                frequency='QUARTERLY',
                is_active=True
            )
            
            for obligation in quarterly_obligations:
                due_date = month_end
                
                existing_task = ComplianceTaskExecution.objects.filter(
                    obligation=obligation,
                    due_date=due_date
                ).first()
                
                if existing_task:
                    skipped_count += 1
                    continue
                
                task = ComplianceTaskExecution.objects.create(
                    obligation=obligation,
                    due_date=due_date,
                    assigned_to=obligation.responsible_person,
                    status='PENDING'
                )
                
                self.stdout.write(self.style.SUCCESS(f'  Created quarterly task: {obligation.obligation_name}'))
                created_count += 1
        
        self.stdout.write(self.style.SUCCESS(f'\nSummary:'))
        self.stdout.write(self.style.SUCCESS(f'  Tasks created: {created_count}'))
        self.stdout.write(self.style.SUCCESS(f'  Tasks skipped (already exist): {skipped_count}'))


from datetime import date





