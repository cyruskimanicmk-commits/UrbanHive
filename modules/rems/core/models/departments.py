"""
Comprehensive Departmental Structure for Kenya-Based Real Estate & Land Selling Company.

This module defines the complete organizational structure with 16+ departments,
their responsibilities, workflow ownership, SLAs, and integration points across
the UrbanHive ecosystem.

Departments are aligned to:
- Listings (Land Inventory & Listings Management)
- Sales (Sales Department, Marketing & Customer Acquisition, Customer Service)
- Finance (Finance & Accounting)
- Compliance (Legal & Compliance, Risk & Internal Controls)
- Operations (Survey, Planning & Project Delivery, Procurement, HR, IT)
"""

import uuid
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal


# ==================== DEPARTMENT DEFINITIONS ====================

class DepartmentCode:
    """
    Canonical department codes used throughout the system.
    These codes are referenced in RBAC, workflow assignments, and reporting.
    """
    EXECUTIVE = "EXEC"
    SALES = "SALES"
    MARKETING = "MKTG"
    CUSTOMER_SERVICE = "CS"
    LAND_SOURCING = "LAND"
    LEGAL = "LEGAL"
    SURVEY_PLANNING = "SURVEY"
    INVENTORY = "INV"
    FINANCE = "FIN"
    PROCUREMENT = "PROC"
    HR = "HR"
    IT = "IT_SEC"
    RISK_AUDIT = "RISK"
    BUSINESS_DEV = "BIZDEV"
    DATA_ANALYTICS = "DATA"
    CORPORATE_COMMS = "COMMS"
    HSE = "HSE"
    
    @classmethod
    def all_codes(cls):
        return [
            cls.EXECUTIVE, cls.SALES, cls.MARKETING, cls.CUSTOMER_SERVICE,
            cls.LAND_SOURCING, cls.LEGAL, cls.SURVEY_PLANNING, cls.INVENTORY,
            cls.FINANCE, cls.PROCUREMENT, cls.HR, cls.IT, cls.RISK_AUDIT,
            cls.BUSINESS_DEV, cls.DATA_ANALYTICS, cls.CORPORATE_COMMS, cls.HSE
        ]


class Department(models.Model):
    """
    Master department model representing organizational units.
    Each department has defined responsibilities, SLAs, and workflow ownership.
    """
    
    DEPARTMENT_CHOICES = [
        (DepartmentCode.EXECUTIVE, "Executive & Strategy Office"),
        (DepartmentCode.SALES, "Sales Department"),
        (DepartmentCode.MARKETING, "Marketing & Customer Acquisition"),
        (DepartmentCode.CUSTOMER_SERVICE, "Customer Service & After-Sales"),
        (DepartmentCode.LAND_SOURCING, "Land Sourcing & Acquisition"),
        (DepartmentCode.LEGAL, "Legal & Compliance"),
        (DepartmentCode.SURVEY_PLANNING, "Survey, Planning & Project Delivery"),
        (DepartmentCode.INVENTORY, "Land Inventory & Listings Management"),
        (DepartmentCode.FINANCE, "Finance & Accounting"),
        (DepartmentCode.PROCUREMENT, "Procurement & Administration"),
        (DepartmentCode.HR, "Human Resources"),
        (DepartmentCode.IT, "Information Technology & Security"),
        (DepartmentCode.RISK_AUDIT, "Risk, Internal Controls & Audit"),
        (DepartmentCode.BUSINESS_DEV, "Business Development & Partnerships"),
        (DepartmentCode.DATA_ANALYTICS, "Data & Analytics"),
        (DepartmentCode.CORPORATE_COMMS, "Corporate Communications"),
        (DepartmentCode.HSE, "Health, Safety & Environment"),
    ]
    
    CATEGORY_CHOICES = [
        ("governance", "Governance & Strategy"),
        ("revenue", "Revenue Generation"),
        ("operations", "Operations"),
        ("support", "Support Functions"),
        ("compliance", "Compliance & Risk"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=20, choices=DEPARTMENT_CHOICES, unique=True)
    name = models.CharField(max_length=255)
    short_name = models.CharField(max_length=50)
    description = models.TextField()
    
    # Organizational structure
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES)
    parent_department = models.ForeignKey(
        'self', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='sub_departments'
    )
    
    # Leadership
    department_head = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='headed_departments'
    )
    deputy_head = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deputy_headed_departments'
    )
    
    # Core functions stored as JSON for flexibility
    core_functions = models.JSONField(
        default=list,
        help_text="List of core departmental functions and responsibilities"
    )
    
    # System module ownership
    owned_modules = models.JSONField(
        default=list,
        help_text="List of system modules this department owns/maintains"
    )
    
    # Default SLA configurations
    default_sla_hours = models.IntegerField(
        default=24,
        help_text="Default SLA in hours for departmental tasks"
    )
    escalation_hours = models.IntegerField(
        default=48,
        help_text="Hours before automatic escalation"
    )
    
    # Budget center
    cost_center_code = models.CharField(max_length=20, blank=True)
    budget_allocation = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        default=Decimal('0.00')
    )
    
    # Contact information
    department_email = models.EmailField(blank=True)
    department_phone = models.CharField(max_length=20, blank=True)
    office_location = models.CharField(max_length=255, blank=True)
    
    # Status
    is_active = models.BooleanField(default=True)
    established_date = models.DateField(null=True, blank=True)
    
    # Audit
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_departments'
    )
    
    class Meta:
        db_table = "departments"
        verbose_name = "Department"
        verbose_name_plural = "Departments"
        ordering = ['category', 'name']
        indexes = [
            models.Index(fields=['code']),
            models.Index(fields=['category']),
            models.Index(fields=['is_active']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.code} - {self.name}"
    
    def get_all_members(self):
        """Get all staff members in this department."""
        from .hr_compliance import EmployeeRecord
        return EmployeeRecord.objects.filter(
            department=self.code,
            is_deleted=False
        )
    
    def get_active_workflows(self):
        """Get all active workflow instances owned by this department."""
        return DepartmentWorkflow.objects.filter(
            department=self,
            is_active=True
        )


class DepartmentRole(models.Model):
    """
    Roles within a department with specific permissions and responsibilities.
    Links to the RBAC system for fine-grained access control.
    """
    
    ROLE_LEVEL_CHOICES = [
        ("head", "Department Head"),
        ("deputy", "Deputy Head"),
        ("manager", "Manager"),
        ("senior", "Senior Staff"),
        ("officer", "Officer"),
        ("assistant", "Assistant"),
        ("intern", "Intern"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='roles'
    )
    
    role_name = models.CharField(max_length=255)
    role_code = models.CharField(max_length=50)
    level = models.CharField(max_length=20, choices=ROLE_LEVEL_CHOICES)
    
    description = models.TextField(blank=True)
    
    # Responsibilities
    key_responsibilities = models.JSONField(default=list)
    
    # RBAC linkage
    permission_scope = models.JSONField(
        default=dict,
        help_text="Permission scopes for this role"
    )
    
    # Approval authority
    can_approve = models.BooleanField(default=False)
    approval_limit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Maximum amount this role can approve"
    )
    
    # Reporting
    reports_to = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='direct_reports'
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "department_roles"
        verbose_name = "Department Role"
        verbose_name_plural = "Department Roles"
        unique_together = ['department', 'role_code']
        ordering = ['department', 'level', 'role_name']
        indexes = [
            models.Index(fields=['department', 'role_code']),
            models.Index(fields=['level']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.department.code} - {self.role_name}"


class DepartmentWorkflow(models.Model):
    """
    Workflow definitions owned and executed by departments.
    Defines the stages, gates, and handoffs for business processes.
    """
    
    WORKFLOW_TYPE_CHOICES = [
        ("lead_to_close", "Lead to Close"),
        ("sourcing_to_launch", "Land Sourcing to Launch"),
        ("booking_to_transfer", "Booking to Title Transfer"),
        ("invoice_to_cash", "Invoice to Cash"),
        ("recruitment_to_onboard", "Recruitment to Onboarding"),
        ("incident_to_resolution", "Incident to Resolution"),
        ("procurement_to_payment", "Procurement to Payment"),
        ("compliance_review", "Compliance Review"),
        ("project_delivery", "Project Delivery"),
        ("customer_service", "Customer Service Request"),
        ("marketing_campaign", "Marketing Campaign"),
        ("contract_lifecycle", "Contract Lifecycle"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    workflow_code = models.CharField(max_length=50, unique=True)
    workflow_type = models.CharField(max_length=50, choices=WORKFLOW_TYPE_CHOICES)
    name = models.CharField(max_length=255)
    description = models.TextField()
    
    # Department ownership
    owner_department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='owned_workflows'
    )
    
    # Participating departments
    participating_departments = models.ManyToManyField(
        Department,
        through='WorkflowDepartmentParticipation',
        related_name='participating_workflows'
    )
    
    # Stages defined as JSON
    stages = models.JSONField(
        default=list,
        help_text="Ordered list of workflow stages"
    )
    
    # SLA configuration
    default_sla_hours = models.IntegerField(default=24)
    total_sla_hours = models.IntegerField(default=168)  # 7 days
    
    # Triggers
    trigger_events = models.JSONField(
        default=list,
        help_text="Events that trigger this workflow"
    )
    
    # Status
    is_active = models.BooleanField(default=True)
    version = models.CharField(max_length=20, default="1.0")
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_workflows'
    )
    
    class Meta:
        db_table = "department_workflows"
        verbose_name = "Department Workflow"
        verbose_name_plural = "Department Workflows"
        ordering = ['workflow_type', 'name']
        indexes = [
            models.Index(fields=['workflow_code']),
            models.Index(fields=['owner_department']),
            models.Index(fields=['workflow_type']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.workflow_code} - {self.name}"


class WorkflowDepartmentParticipation(models.Model):
    """
    Defines how departments participate in workflows.
    """
    
    PARTICIPATION_TYPE_CHOICES = [
        ("owner", "Workflow Owner"),
        ("executor", "Stage Executor"),
        ("approver", "Approver"),
        ("reviewer", "Reviewer"),
        ("notified", "Notified Only"),
        ("escalation", "Escalation Target"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    workflow = models.ForeignKey(
        DepartmentWorkflow,
        on_delete=models.CASCADE,
        related_name='participations'
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='workflow_participations'
    )
    
    participation_type = models.CharField(
        max_length=20, 
        choices=PARTICIPATION_TYPE_CHOICES
    )
    
    # Stage-specific participation
    applicable_stages = models.JSONField(
        default=list,
        help_text="Stages where this department participates"
    )
    
    # SLA for this participation
    sla_hours = models.IntegerField(default=24)
    
    # Escalation
    escalation_department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='escalation_targets'
    )
    
    is_mandatory = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "workflow_department_participations"
        verbose_name = "Workflow Department Participation"
        verbose_name_plural = "Workflow Department Participations"
        unique_together = ['workflow', 'department', 'participation_type']
        ordering = ['workflow', 'department']
        app_label = "core"
    
    def __str__(self):
        return f"{self.workflow.workflow_code} - {self.department.code} ({self.participation_type})"


class DepartmentKPI(models.Model):
    """
    Key Performance Indicators tracked per department.
    Used for performance dashboards and reporting.
    """
    
    METRIC_TYPE_CHOICES = [
        ("count", "Count"),
        ("percentage", "Percentage"),
        ("currency", "Currency"),
        ("duration", "Duration"),
        ("ratio", "Ratio"),
    ]
    
    FREQUENCY_CHOICES = [
        ("daily", "Daily"),
        ("weekly", "Weekly"),
        ("monthly", "Monthly"),
        ("quarterly", "Quarterly"),
        ("yearly", "Yearly"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='kpis'
    )
    
    kpi_code = models.CharField(max_length=50)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    # Metric configuration
    metric_type = models.CharField(max_length=20, choices=METRIC_TYPE_CHOICES)
    unit_of_measure = models.CharField(max_length=50, blank=True)
    
    # Targets
    target_value = models.DecimalField(max_digits=15, decimal_places=2)
    minimum_threshold = models.DecimalField(max_digits=15, decimal_places=2)
    maximum_threshold = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    
    # Tracking frequency
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES)
    
    # Data source
    data_source_query = models.TextField(
        blank=True,
        help_text="SQL or ORM query to calculate KPI value"
    )
    
    # Weight for overall department score
    weight = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal('1.00'),
        validators=[MinValueValidator(0), MaxValueValidator(10)]
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "department_kpis"
        verbose_name = "Department KPI"
        verbose_name_plural = "Department KPIs"
        unique_together = ['department', 'kpi_code']
        ordering = ['department', 'name']
        indexes = [
            models.Index(fields=['department', 'kpi_code']),
            models.Index(fields=['frequency']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.department.code} - {self.name}"


class DepartmentKPIValue(models.Model):
    """
    Historical KPI values for trend analysis and reporting.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    kpi = models.ForeignKey(
        DepartmentKPI,
        on_delete=models.CASCADE,
        related_name='values'
    )
    
    period_start = models.DateField()
    period_end = models.DateField()
    
    actual_value = models.DecimalField(max_digits=15, decimal_places=2)
    target_value = models.DecimalField(max_digits=15, decimal_places=2)
    
    # Performance calculation
    achievement_percentage = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        default=Decimal('0.00')
    )
    
    # Status
    STATUS_CHOICES = [
        ("on_track", "On Track"),
        ("at_risk", "At Risk"),
        ("behind", "Behind"),
        ("exceeded", "Exceeded"),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    
    notes = models.TextField(blank=True)
    
    recorded_at = models.DateTimeField(auto_now_add=True)
    recorded_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='recorded_kpi_values'
    )
    
    class Meta:
        db_table = "department_kpi_values"
        verbose_name = "Department KPI Value"
        verbose_name_plural = "Department KPI Values"
        ordering = ['-period_start', 'kpi']
        indexes = [
            models.Index(fields=['kpi', 'period_start']),
            models.Index(fields=['status']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.kpi.name} - {self.period_start}"
    
    def calculate_achievement(self):
        """Calculate achievement percentage."""
        if self.target_value > 0:
            self.achievement_percentage = (self.actual_value / self.target_value) * 100
        self.save()


class DepartmentSLA(models.Model):
    """
    Service Level Agreements between departments.
    Defines response times and performance expectations for inter-departmental handoffs.
    """
    
    PRIORITY_CHOICES = [
        ("critical", "Critical"),
        ("high", "High"),
        ("medium", "Medium"),
        ("low", "Low"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    sla_code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    description = models.TextField()
    
    # Departments involved
    provider_department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='provided_slas'
    )
    consumer_department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='consumed_slas'
    )
    
    # Service being measured
    service_type = models.CharField(max_length=100)
    
    # SLA metrics
    response_time_hours = models.IntegerField(help_text="Initial response time")
    resolution_time_hours = models.IntegerField(help_text="Full resolution time")
    
    # Priority-based SLAs
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES)
    
    # Escalation chain
    escalation_level_1_hours = models.IntegerField(default=4)
    escalation_level_2_hours = models.IntegerField(default=8)
    escalation_level_3_hours = models.IntegerField(default=24)
    
    escalation_level_1_role = models.ForeignKey(
        DepartmentRole,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='level_1_escalations'
    )
    escalation_level_2_role = models.ForeignKey(
        DepartmentRole,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='level_2_escalations'
    )
    escalation_level_3_role = models.ForeignKey(
        DepartmentRole,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='level_3_escalations'
    )
    
    # Penalty/incentive configuration
    penalty_per_breach = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal('0.00')
    )
    
    is_active = models.BooleanField(default=True)
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "department_slas"
        verbose_name = "Department SLA"
        verbose_name_plural = "Department SLAs"
        ordering = ['provider_department', 'consumer_department', 'priority']
        indexes = [
            models.Index(fields=['provider_department', 'consumer_department']),
            models.Index(fields=['priority']),
            models.Index(fields=['is_active']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.sla_code} - {self.name}"


class DepartmentHandoff(models.Model):
    """
    Tracks handoffs between departments for workflow items.
    Provides audit trail and SLA monitoring for inter-departmental collaboration.
    """
    
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("rejected", "Rejected"),
        ("escalated", "Escalated"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    handoff_reference = models.CharField(max_length=50, unique=True)
    
    # Workflow context
    workflow = models.ForeignKey(
        DepartmentWorkflow,
        on_delete=models.CASCADE,
        related_name='handoffs'
    )
    workflow_stage = models.CharField(max_length=50)
    
    # Departments
    from_department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='outgoing_handoffs'
    )
    to_department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='incoming_handoffs'
    )
    
    # Users
    from_user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sent_handoffs'
    )
    to_user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='received_handoffs'
    )
    
    # Subject of handoff (generic foreign key would be used here)
    subject_type = models.CharField(max_length=100)
    subject_id = models.UUIDField()
    subject_description = models.TextField()
    
    # Instructions and notes
    instructions = models.TextField()
    attachments = models.JSONField(default=list)
    
    # SLA tracking
    sla = models.ForeignKey(
        DepartmentSLA,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tracked_handoffs'
    )
    due_at = models.DateTimeField()
    
    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    
    # Timestamps
    initiated_at = models.DateTimeField(auto_now_add=True)
    accepted_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Metrics
    response_time_hours = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )
    resolution_time_hours = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True
    )
    sla_breached = models.BooleanField(default=False)
    
    # Escalation tracking
    escalation_level = models.IntegerField(default=0)
    escalated_at = models.DateTimeField(null=True, blank=True)
    escalated_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='escalated_handoffs'
    )
    
    # Completion
    completion_notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "department_handoffs"
        verbose_name = "Department Handoff"
        verbose_name_plural = "Department Handoffs"
        ordering = ['-initiated_at']
        indexes = [
            models.Index(fields=['handoff_reference']),
            models.Index(fields=['from_department', 'to_department']),
            models.Index(fields=['status']),
            models.Index(fields=['due_at']),
            models.Index(fields=['sla_breached']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.handoff_reference}: {self.from_department.code} → {self.to_department.code}"
    
    def accept(self, user):
        """Accept the handoff."""
        self.to_user = user
        self.status = "accepted"
        self.accepted_at = timezone.now()
        self.response_time_hours = Decimal(
            (self.accepted_at - self.initiated_at).total_seconds() / 3600
        )
        self.save()
    
    def complete(self, notes=""):
        """Complete the handoff."""
        self.status = "completed"
        self.completed_at = timezone.now()
        self.completion_notes = notes
        self.resolution_time_hours = Decimal(
            (self.completed_at - self.initiated_at).total_seconds() / 3600
        )
        
        # Check SLA breach
        if self.sla:
            if self.resolution_time_hours > self.sla.resolution_time_hours:
                self.sla_breached = True
        
        self.save()
    
    def escalate(self, to_user, level):
        """Escalate the handoff."""
        self.status = "escalated"
        self.escalation_level = level
        self.escalated_at = timezone.now()
        self.escalated_to = to_user
        self.save()


class DepartmentCollaboration(models.Model):
    """
    Tracks ongoing collaboration between departments on projects or initiatives.
    """
    
    COLLABORATION_TYPE_CHOICES = [
        ("project", "Joint Project"),
        ("task_force", "Task Force"),
        ("committee", "Committee"),
        ("working_group", "Working Group"),
        ("review_board", "Review Board"),
    ]
    
    STATUS_CHOICES = [
        ("planning", "Planning"),
        ("active", "Active"),
        ("on_hold", "On Hold"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    collaboration_code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=255)
    description = models.TextField()
    
    collaboration_type = models.CharField(
        max_length=20, 
        choices=COLLABORATION_TYPE_CHOICES
    )
    
    # Lead department
    lead_department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='led_collaborations'
    )
    
    # Participating departments
    departments = models.ManyToManyField(
        Department,
        through='CollaborationMembership',
        related_name='collaborations'
    )
    
    # Objectives
    objectives = models.JSONField(default=list)
    deliverables = models.JSONField(default=list)
    
    # Timeline
    start_date = models.DateField()
    target_end_date = models.DateField()
    actual_end_date = models.DateField(null=True, blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="planning")
    
    # Budget
    allocated_budget = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00')
    )
    spent_budget = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=Decimal('0.00')
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_collaborations'
    )
    
    class Meta:
        db_table = "department_collaborations"
        verbose_name = "Department Collaboration"
        verbose_name_plural = "Department Collaborations"
        ordering = ['-start_date']
        indexes = [
            models.Index(fields=['collaboration_code']),
            models.Index(fields=['status']),
            models.Index(fields=['lead_department']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.collaboration_code} - {self.name}"


class CollaborationMembership(models.Model):
    """
    Membership details for department collaborations.
    """
    
    ROLE_CHOICES = [
        ("lead", "Lead"),
        ("co_lead", "Co-Lead"),
        ("member", "Member"),
        ("advisor", "Advisor"),
        ("observer", "Observer"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    collaboration = models.ForeignKey(
        DepartmentCollaboration,
        on_delete=models.CASCADE,
        related_name='memberships'
    )
    department = models.ForeignKey(
        Department,
        on_delete=models.CASCADE,
        related_name='collaboration_memberships'
    )
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    
    # Representative
    primary_representative = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='collaboration_representations'
    )
    
    # Responsibilities
    responsibilities = models.JSONField(default=list)
    
    # Resource commitment
    fte_commitment = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        default=Decimal('0.00'),
        help_text="Full-time equivalent commitment"
    )
    
    joined_at = models.DateTimeField(auto_now_add=True)
    left_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = "collaboration_memberships"
        verbose_name = "Collaboration Membership"
        verbose_name_plural = "Collaboration Memberships"
        unique_together = ['collaboration', 'department']
        ordering = ['collaboration', 'role']
        app_label = "core"
    
    def __str__(self):
        return f"{self.collaboration.name} - {self.department.code} ({self.role})"

