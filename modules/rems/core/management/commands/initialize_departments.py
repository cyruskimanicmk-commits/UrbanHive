"""
Management command to initialize all departments and their configurations.

Usage:
    python manage.py initialize_departments
    python manage.py initialize_departments --full
    python manage.py initialize_departments --departments-only
    python manage.py initialize_departments --workflows-only
    python manage.py initialize_departments --kpis-only
    python manage.py initialize_departments --slas-only
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.db import transaction

from modules.rems.core.services.department_integration import (
    DepartmentIntegrationService,
    DepartmentConfiguration
)
from modules.rems.core.models.departments import Department, DepartmentCode


User = get_user_model()


class Command(BaseCommand):
    help = 'Initialize all departments and their configurations'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--full',
            action='store_true',
            help='Initialize all components (departments, workflows, KPIs, SLAs)',
        )
        parser.add_argument(
            '--departments-only',
            action='store_true',
            help='Initialize only departments',
        )
        parser.add_argument(
            '--workflows-only',
            action='store_true',
            help='Initialize only workflows',
        )
        parser.add_argument(
            '--kpis-only',
            action='store_true',
            help='Initialize only KPIs',
        )
        parser.add_argument(
            '--slas-only',
            action='store_true',
            help='Initialize only SLAs',
        )
        parser.add_argument(
            '--show-summary',
            action='store_true',
            help='Show summary of all departments',
        )
    
    def handle(self, *args, **options):
        service = DepartmentIntegrationService()
        
        # Determine what to initialize
        full = options['full']
        deps_only = options['departments_only']
        workflows_only = options['workflows_only']
        kpis_only = options['kpis_only']
        slas_only = options['slas_only']
        show_summary = options['show_summary']
        
        # Default to full if no specific option given
        if not any([deps_only, workflows_only, kpis_only, slas_only, show_summary]):
            full = True
        
        try:
            with transaction.atomic():
                if full or deps_only:
                    self.stdout.write("\n" + "="*60)
                    self.stdout.write("INITIALIZING DEPARTMENTS")
                    self.stdout.write("="*60)
                    departments = service.initialize_all_departments()
                    self.stdout.write(self.style.SUCCESS(
                        f"✓ Initialized {len(departments)} departments"
                    ))
                    for dept in departments:
                        self.stdout.write(f"  - {dept.code}: {dept.name}")
                
                if full or workflows_only:
                    self.stdout.write("\n" + "="*60)
                    self.stdout.write("INITIALIZING WORKFLOWS")
                    self.stdout.write("="*60)
                    workflows = service.initialize_workflows()
                    self.stdout.write(self.style.SUCCESS(
                        f"✓ Initialized {len(workflows)} workflows"
                    ))
                    for wf in workflows:
                        self.stdout.write(f"  - {wf.workflow_code}: {wf.name}")
                
                if full or kpis_only:
                    self.stdout.write("\n" + "="*60)
                    self.stdout.write("INITIALIZING KPIs")
                    self.stdout.write("="*60)
                    kpis = service.initialize_kpis()
                    self.stdout.write(self.style.SUCCESS(
                        f"✓ Initialized {len(kpis)} KPIs"
                    ))
                    for kpi in kpis:
                        self.stdout.write(f"  - {kpi.kpi_code}: {kpi.name}")
                
                if full or slas_only:
                    self.stdout.write("\n" + "="*60)
                    self.stdout.write("INITIALIZING SLAs")
                    self.stdout.write("="*60)
                    slas = service.create_inter_department_slas()
                    self.stdout.write(self.style.SUCCESS(
                        f"✓ Initialized {len(slas)} SLAs"
                    ))
                    for sla in slas:
                        self.stdout.write(f"  - {sla.sla_code}: {sla.name}")
                
                if show_summary:
                    self._show_department_summary(service)
            
            self.stdout.write("\n" + "="*60)
            self.stdout.write(self.style.SUCCESS(
                "✓ DEPARTMENT INITIALIZATION COMPLETE"
            ))
            self.stdout.write("="*60 + "\n")
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"✗ Error: {str(e)}"))
            raise
    
    def _show_department_summary(self, service):
        """Display a summary of all departments."""
        self.stdout.write("\n" + "="*60)
        self.stdout.write("DEPARTMENT SUMMARY")
        self.stdout.write("="*60)
        
        departments = Department.objects.filter(is_active=True).order_by('category', 'name')
        
        current_category = None
        for dept in departments:
            if dept.category != current_category:
                current_category = dept.category
                self.stdout.write(f"\n{current_category.upper()}:")
            
            self.stdout.write(f"  [{dept.code}] {dept.name}")
            self.stdout.write(f"      Core Functions: {len(dept.core_functions)}")
            self.stdout.write(f"      Owned Modules: {', '.join(dept.owned_modules)}")
            self.stdout.write(f"      Default SLA: {dept.default_sla_hours}h")

