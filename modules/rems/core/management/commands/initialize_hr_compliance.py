"""
Management command to initialize HR Compliance system
Usage: python manage.py initialize_hr_compliance
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import date
from decimal import Decimal

from core.models import (
    StatutoryDeductionRate,
    ComplianceCalendar,
    WageOrder,
)


class Command(BaseCommand):
    help = 'Initialize HR Compliance system with statutory rates and compliance calendar'

    def add_arguments(self, parser):
        parser.add_argument(
            '--skip-rates',
            action='store_true',
            help='Skip statutory rates initialization',
        )
        parser.add_argument(
            '--skip-calendar',
            action='store_true',
            help='Skip compliance calendar initialization',
        )
        parser.add_argument(
            '--skip-wage-orders',
            action='store_true',
            help='Skip wage orders initialization',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting HR Compliance initialization...'))
        
        if not options['skip_rates']:
            self.initialize_statutory_rates()
        
        if not options['skip_calendar']:
            self.initialize_compliance_calendar()
        
        if not options['skip_wage_orders']:
            self.initialize_wage_orders()
        
        self.stdout.write(self.style.SUCCESS('\n✅ HR Compliance system initialized successfully!'))
        self.stdout.write(self.style.WARNING('\nNext steps:'))
        self.stdout.write('1. Configure Celery Beat tasks in settings.py')
        self.stdout.write('2. Create your first employee: python manage.py shell')
        self.stdout.write('3. Review compliance calendar: Admin > Compliance Calendar')

    def initialize_statutory_rates(self):
        """Initialize statutory deduction rates for Kenya"""
        self.stdout.write('\n📊 Initializing statutory deduction rates...')
        
        # PAYE Rates (2024)
        if not StatutoryDeductionRate.objects.filter(deduction_type='PAYE', version='2024-v1').exists():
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
                legal_reference='Income Tax Act (Cap 470)',
                is_active=True
            )
            self.stdout.write(self.style.SUCCESS('  ✓ PAYE rates initialized'))
        else:
            self.stdout.write(self.style.WARNING('  ⊘ PAYE rates already exist'))

        # SHIF Rates (2024)
        if not StatutoryDeductionRate.objects.filter(deduction_type='SHIF', version='2024-v1').exists():
            StatutoryDeductionRate.objects.create(
                deduction_type='SHIF',
                version='2024-v1',
                rate_configuration={
                    "rate": 0.0275,
                    "minimum": 300
                },
                effective_from=date(2024, 1, 1),
                authority='Ministry of Health',
                legal_reference='Social Health Insurance Act 2023',
                is_active=True
            )
            self.stdout.write(self.style.SUCCESS('  ✓ SHIF rates initialized'))
        else:
            self.stdout.write(self.style.WARNING('  ⊘ SHIF rates already exist'))

        # NSSF Rates (2024)
        if not StatutoryDeductionRate.objects.filter(deduction_type='NSSF', version='2024-v1').exists():
            StatutoryDeductionRate.objects.create(
                deduction_type='NSSF',
                version='2024-v1',
                rate_configuration={
                    "employee_rate": 0.06,
                    "employer_rate": 0.06,
                    "cap": 36000,
                    "tiers": [
                        {"min": 0, "max": 7000},
                        {"min": 7001, "max": 36000}
                    ]
                },
                effective_from=date(2024, 1, 1),
                authority='National Social Security Fund',
                legal_reference='NSSF Act 2013',
                is_active=True
            )
            self.stdout.write(self.style.SUCCESS('  ✓ NSSF rates initialized'))
        else:
            self.stdout.write(self.style.WARNING('  ⊘ NSSF rates already exist'))

        # AHL Rates (2024)
        if not StatutoryDeductionRate.objects.filter(deduction_type='AHL', version='2024-v1').exists():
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
            self.stdout.write(self.style.SUCCESS('  ✓ AHL rates initialized'))
        else:
            self.stdout.write(self.style.WARNING('  ⊘ AHL rates already exist'))

        # NITA Levy (2024)
        if not StatutoryDeductionRate.objects.filter(deduction_type='NITA', version='2024-v1').exists():
            StatutoryDeductionRate.objects.create(
                deduction_type='NITA',
                version='2024-v1',
                rate_configuration={
                    "amount_per_employee": 50
                },
                effective_from=date(2024, 1, 1),
                authority='National Industrial Training Authority',
                legal_reference='Industrial Training (Levy) Order',
                is_active=True
            )
            self.stdout.write(self.style.SUCCESS('  ✓ NITA levy initialized'))
        else:
            self.stdout.write(self.style.WARNING('  ⊘ NITA levy already exists'))

    def initialize_compliance_calendar(self):
        """Initialize compliance calendar with mandatory items"""
        self.stdout.write('\n📅 Initializing compliance calendar...')
        
        calendar_items = [
            {
                'risk_area': 'PAYROLL_TAXES',
                'compliance_item': 'PAYE Filing and Remittance',
                'description': 'File P9A/P10 forms and remit PAYE to KRA via iTax portal',
                'frequency': 'MONTHLY',
                'due_day_of_month': 9,
                'owner_role': 'FINANCE',
                'regulator': 'Kenya Revenue Authority (KRA)',
                'evidence_required': ['P9A form', 'P10 form', 'iTax payment receipt', 'Filing confirmation'],
            },
            {
                'risk_area': 'PAYROLL_TAXES',
                'compliance_item': 'SHIF Remittance',
                'description': 'Remit Social Health Insurance Fund contributions via SHIF portal',
                'frequency': 'MONTHLY',
                'due_day_of_month': 31,
                'owner_role': 'FINANCE',
                'regulator': 'Ministry of Health (SHIF)',
                'evidence_required': ['SHIF return', 'Payment receipt'],
            },
            {
                'risk_area': 'PAYROLL_TAXES',
                'compliance_item': 'NSSF Remittance',
                'description': 'Remit National Social Security Fund contributions via NSSF portal',
                'frequency': 'MONTHLY',
                'due_day_of_month': 15,
                'owner_role': 'FINANCE',
                'regulator': 'National Social Security Fund (NSSF)',
                'evidence_required': ['NSSF schedule', 'Payment receipt'],
            },
            {
                'risk_area': 'PAYROLL_TAXES',
                'compliance_item': 'Affordable Housing Levy Remittance',
                'description': 'Remit AHL via iTax within 9 working days of month end',
                'frequency': 'MONTHLY',
                'due_day_of_month': 9,
                'owner_role': 'FINANCE',
                'regulator': 'Kenya Revenue Authority (KRA)',
                'evidence_required': ['AHL return', 'iTax payment receipt'],
            },
            {
                'risk_area': 'PAYROLL_TAXES',
                'compliance_item': 'NITA Training Levy',
                'description': 'Remit NITA levy (KES 50 per employee per month)',
                'frequency': 'MONTHLY',
                'due_day_of_month': 15,
                'owner_role': 'FINANCE',
                'regulator': 'National Industrial Training Authority (NITA)',
                'evidence_required': ['NITA levy schedule', 'Payment receipt'],
            },
            {
                'risk_area': 'SAFETY_HEALTH',
                'compliance_item': 'Annual Safety and Health Audit',
                'description': 'Conduct comprehensive safety audit (minimum once per 12 months as per OSHA 2007)',
                'frequency': 'ANNUALLY',
                'due_month': 12,
                'owner_role': 'HSE',
                'regulator': 'Directorate of Occupational Safety and Health Services (DOSHS)',
                'evidence_required': ['Audit report', 'Corrective action plan', 'Management review minutes'],
            },
            {
                'risk_area': 'RECORDS_PRIVACY',
                'compliance_item': 'Data Protection Compliance Review',
                'description': 'Review data protection policies and employee consent records',
                'frequency': 'QUARTERLY',
                'owner_role': 'HR',
                'regulator': 'Office of the Data Protection Commissioner',
                'evidence_required': ['Privacy policy', 'Consent records', 'Access logs'],
            },
            {
                'risk_area': 'WORKING_TIME',
                'compliance_item': 'Overtime Records Review',
                'description': 'Review overtime records and pre-approvals for compliance',
                'frequency': 'MONTHLY',
                'due_day_of_month': 25,
                'owner_role': 'OPERATIONS',
                'regulator': 'Ministry of Labour',
                'evidence_required': ['Overtime approval records', 'Time sheets'],
            },
        ]
        
        created_count = 0
        for item in calendar_items:
            if not ComplianceCalendar.objects.filter(
                compliance_item=item['compliance_item']
            ).exists():
                ComplianceCalendar.objects.create(**item, is_active=True)
                created_count += 1
                self.stdout.write(self.style.SUCCESS(f"  ✓ {item['compliance_item']}"))
            else:
                self.stdout.write(self.style.WARNING(f"  ⊘ {item['compliance_item']} already exists"))
        
        self.stdout.write(self.style.SUCCESS(f'\n  Created {created_count} compliance calendar items'))

    def initialize_wage_orders(self):
        """Initialize Kenya wage orders"""
        self.stdout.write('\n💰 Initializing wage orders...')
        
        if not WageOrder.objects.filter(order_name='Regulation of Wages General Amendment Order 2024').exists():
            WageOrder.objects.create(
                order_name='Regulation of Wages General Amendment Order 2024',
                legal_notice_reference='Legal Notice No. XXX of 2024',
                effective_date=date(2024, 11, 1),
                wage_categories={
                    'general': 15201.50,
                    'agriculture': 13572.00,
                    'house_workers_urban': 8000.00,
                    'house_workers_rural': 6000.00,
                    'security_guards': 14396.00,
                },
                source_url='https://labour.go.ke',
                is_active=True
            )
            self.stdout.write(self.style.SUCCESS('  ✓ Wage Order 2024 initialized'))
        else:
            self.stdout.write(self.style.WARNING('  ⊘ Wage Order 2024 already exists'))





