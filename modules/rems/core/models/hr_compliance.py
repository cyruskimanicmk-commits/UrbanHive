"""
HR Compliance Models - Kenya Employment Act & Labour Law Compliance

This module implements comprehensive HR compliance functionality for Kenyan limited companies,
covering all 9 areas of the compliance framework:
1. Governance and accountability
2. Employment contracts and onboarding
3. Working hours, rest, and leave management
4. Wages, payslips, and statutory deductions
5. Workplace safety and health
6. Non-discrimination and fair discipline
7. Termination and redundancy
8. Employee records and privacy
9. Mandatory reporting and authority touchpoints
"""

from django.db import models
from django.contrib.auth import get_user_model
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal
import uuid

User = get_user_model()


# ==================== 1. GOVERNANCE & ACCOUNTABILITY ====================

class HRCompliancePolicy(models.Model):
    """
    Master HR Compliance Policy - Sets the tone at the top
    Approved by board/management and reviewed quarterly
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    policy_name = models.CharField(max_length=255)
    version = models.CharField(max_length=20)
    
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    
    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('UNDER_REVIEW', 'Under Review'),
        ('APPROVED', 'Approved'),
        ('ACTIVE', 'Active'),
        ('SUPERSEDED', 'Superseded'),
        ('ARCHIVED', 'Archived'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT')
    
    policy_document = models.FileField(upload_to='hr_policies/', null=True, blank=True)
    policy_summary = models.TextField()
    
    # Accountability
    owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name='owned_hr_policies')
    approved_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='approved_hr_policies', null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Review tracking
    last_review_date = models.DateField(null=True, blank=True)
    next_review_date = models.DateField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "HR Compliance Policy"
        verbose_name_plural = "HR Compliance Policies"
        ordering = ['-effective_from', '-version']
        indexes = [
            models.Index(fields=['status', 'effective_from']),
            models.Index(fields=['next_review_date']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.policy_name} v{self.version}"


class EmployeeHandbook(models.Model):
    """
    Employee Handbook with version control and acknowledgement tracking
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    version = models.CharField(max_length=20)
    
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    
    handbook_document = models.FileField(upload_to='employee_handbooks/')
    
    # Key sections (stored as JSON for flexibility)
    sections = models.JSONField(default=dict, help_text="Handbook sections and content")
    
    requires_acknowledgement = models.BooleanField(default=True)
    
    created_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='created_handbooks')
    approved_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='approved_handbooks')
    approved_at = models.DateTimeField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Employee Handbook"
        verbose_name_plural = "Employee Handbooks"
        ordering = ['-effective_from', '-version']
        app_label = "core"
    
    def __str__(self):
        return f"{self.title} v{self.version}"


class HandbookAcknowledgement(models.Model):
    """
    Tracks employee acknowledgements of handbook receipt and understanding
    Auditable trail for labour officer inspections
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    handbook = models.ForeignKey(EmployeeHandbook, on_delete=models.CASCADE, related_name='acknowledgements')
    employee = models.ForeignKey('EmployeeRecord', on_delete=models.CASCADE, related_name='handbook_acknowledgements')
    
    acknowledged_at = models.DateTimeField(auto_now_add=True)
    acknowledgement_method = models.CharField(
        max_length=50,
        choices=[
            ('DIGITAL_SIGNATURE', 'Digital Signature'),
            ('EMAIL_CONFIRMATION', 'Email Confirmation'),
            ('PHYSICAL_SIGNATURE', 'Physical Signature'),
        ]
    )
    
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(null=True, blank=True)
    
    # Digital signature data
    signature_data = models.TextField(null=True, blank=True)
    
    class Meta:
        verbose_name = "Handbook Acknowledgement"
        verbose_name_plural = "Handbook Acknowledgements"
        unique_together = ['handbook', 'employee']
        indexes = [
            models.Index(fields=['employee', 'acknowledged_at']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.employee} - {self.handbook}"


class ComplianceCalendar(models.Model):
    """
    Compliance calendar tracking mandatory filings and remittances
    Reviewed quarterly as per governance requirements
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    RISK_AREA_CHOICES = [
        ('PAYROLL_TAXES', 'Payroll Taxes & Remittances'),
        ('WORKING_TIME', 'Working Time Controls'),
        ('SAFETY_HEALTH', 'Safety & Health'),
        ('LEAVE_MANAGEMENT', 'Leave Management'),
        ('CONTRACT_MANAGEMENT', 'Contract Management'),
        ('RECORDS_PRIVACY', 'Records & Privacy'),
        ('REPORTING', 'Mandatory Reporting'),
    ]
    risk_area = models.CharField(max_length=50, choices=RISK_AREA_CHOICES)
    
    compliance_item = models.CharField(max_length=255)
    description = models.TextField()
    
    FREQUENCY_CHOICES = [
        ('DAILY', 'Daily'),
        ('WEEKLY', 'Weekly'),
        ('MONTHLY', 'Monthly'),
        ('QUARTERLY', 'Quarterly'),
        ('ANNUALLY', 'Annually'),
        ('AD_HOC', 'Ad Hoc'),
    ]
    frequency = models.CharField(max_length=20, choices=FREQUENCY_CHOICES)
    
    # Deadline configuration
    due_day_of_month = models.IntegerField(null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(31)])
    due_month = models.IntegerField(null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(12)])
    
    # Accountability
    owner_role = models.CharField(
        max_length=50,
        choices=[
            ('HR', 'HR Department'),
            ('FINANCE', 'Finance Department'),
            ('OPERATIONS', 'Operations'),
            ('HSE', 'Health, Safety & Environment'),
            ('LEGAL', 'Legal/Compliance'),
        ]
    )
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_compliance_items')
    
    # Authority/regulator
    regulator = models.CharField(
        max_length=100,
        help_text="e.g., KRA, NSSF, SHIF, Ministry of Labour"
    )
    
    # Evidence requirements
    evidence_required = models.JSONField(
        default=list,
        help_text="List of required evidence/documents"
    )
    
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Compliance Calendar Item"
        verbose_name_plural = "Compliance Calendar Items"
        ordering = ['risk_area', 'due_day_of_month']
        indexes = [
            models.Index(fields=['risk_area', 'is_active']),
            models.Index(fields=['owner_role']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.risk_area}: {self.compliance_item}"


# ==================== 2. EMPLOYMENT CONTRACTS & ONBOARDING ====================

class EmployeeRecord(models.Model):
    """
    Master employee record - single source of truth for all staff
    Links to Party model for deduplication
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Link to Party for deduplication
    party = models.ForeignKey('Party', on_delete=models.PROTECT, related_name='employee_records', null=True, blank=True)
    
    # Basic Information
    staff_number = models.CharField(max_length=50, unique=True)
    first_name = models.CharField(max_length=100)
    middle_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100)
    
    # Official identifiers (encrypted in production)
    national_id = models.CharField(max_length=50, unique=True)
    kra_pin = models.CharField(max_length=20, unique=True)
    nssf_number = models.CharField(max_length=50, blank=True)
    shif_number = models.CharField(max_length=50, blank=True)
    
    # Contact Information
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=20)
    alternative_phone = models.CharField(max_length=20, blank=True)
    
    # Employment Details
    job_title = models.CharField(max_length=255)
    department = models.CharField(max_length=100)
    branch = models.CharField(max_length=100, blank=True)
    
    # Employment dates
    date_of_joining = models.DateField()
    probation_end_date = models.DateField(null=True, blank=True)
    confirmation_date = models.DateField(null=True, blank=True)
    termination_date = models.DateField(null=True, blank=True)
    
    # Employment status
    EMPLOYMENT_STATUS_CHOICES = [
        ('PROBATION', 'On Probation'),
        ('PERMANENT', 'Permanent'),
        ('CONTRACT', 'Contract'),
        ('TEMPORARY', 'Temporary'),
        ('SUSPENDED', 'Suspended'),
        ('TERMINATED', 'Terminated'),
    ]
    employment_status = models.CharField(max_length=20, choices=EMPLOYMENT_STATUS_CHOICES, default='PROBATION')
    
    # Employment type
    EMPLOYMENT_TYPE_CHOICES = [
        ('FULL_TIME', 'Full Time'),
        ('PART_TIME', 'Part Time'),
        ('CASUAL', 'Casual'),
        ('INTERN', 'Intern'),
    ]
    employment_type = models.CharField(max_length=20, choices=EMPLOYMENT_TYPE_CHOICES, default='FULL_TIME')
    
    # Reporting structure
    reports_to = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='direct_reports')
    
    # User account linkage
    user = models.OneToOneField(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='employee_record')
    
    # Data protection
    consent_to_data_processing = models.BooleanField(default=False)
    consent_date = models.DateTimeField(null=True, blank=True)
    
    # Soft delete
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Employee Record"
        verbose_name_plural = "Employee Records"
        ordering = ['staff_number']
        indexes = [
            models.Index(fields=['staff_number']),
            models.Index(fields=['national_id']),
            models.Index(fields=['employment_status']),
            models.Index(fields=['department']),
            models.Index(fields=['is_deleted']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.staff_number} - {self.first_name} {self.last_name}"
    
    def get_full_name(self):
        return f"{self.first_name} {self.middle_name} {self.last_name}".replace('  ', ' ')


class EmploymentContract(models.Model):
    """
    Written employment contracts as required by Employment Act
    Stores key written particulars and maintains version history
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(EmployeeRecord, on_delete=models.CASCADE, related_name='contracts')
    
    contract_type = models.CharField(
        max_length=50,
        choices=[
            ('PERMANENT', 'Permanent Contract'),
            ('FIXED_TERM', 'Fixed Term Contract'),
            ('CASUAL', 'Casual Contract'),
            ('PROBATION', 'Probation Contract'),
        ]
    )
    
    # Contract dates
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    
    # Job particulars (Employment Act requirements)
    job_title = models.CharField(max_length=255)
    job_description = models.TextField()
    workplace_location = models.CharField(max_length=255)
    
    # Working hours
    normal_working_hours_per_day = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('8.00'))
    working_days_per_week = models.IntegerField(default=5)
    
    # Compensation
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, default='KES')
    
    PAYMENT_FREQUENCY_CHOICES = [
        ('MONTHLY', 'Monthly'),
        ('WEEKLY', 'Weekly'),
        ('DAILY', 'Daily'),
    ]
    payment_frequency = models.CharField(max_length=20, choices=PAYMENT_FREQUENCY_CHOICES, default='MONTHLY')
    
    # Leave entitlements
    annual_leave_days = models.IntegerField(default=21)
    sick_leave_days = models.IntegerField(default=7)
    
    # Probation
    probation_period_months = models.IntegerField(null=True, blank=True)
    
    # Notice periods
    notice_period_days = models.IntegerField(default=30)
    
    # Contract document
    contract_document = models.FileField(upload_to='employment_contracts/')
    
    # Status
    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('PENDING_SIGNATURE', 'Pending Signature'),
        ('SIGNED', 'Signed'),
        ('ACTIVE', 'Active'),
        ('EXPIRED', 'Expired'),
        ('TERMINATED', 'Terminated'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT')
    
    # Signatures
    employee_signed_at = models.DateTimeField(null=True, blank=True)
    employer_signed_at = models.DateTimeField(null=True, blank=True)
    employer_signatory = models.ForeignKey(User, on_delete=models.PROTECT, related_name='signed_contracts')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Employment Contract"
        verbose_name_plural = "Employment Contracts"
        ordering = ['-start_date']
        indexes = [
            models.Index(fields=['employee', 'status']),
            models.Index(fields=['start_date', 'end_date']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.employee.staff_number} - {self.contract_type} ({self.start_date})"


class OnboardingChecklist(models.Model):
    """
    Onboarding checklist ensuring all controls are enforced
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(EmployeeRecord, on_delete=models.CASCADE, related_name='onboarding_checklists')
    
    # Identity verification
    identity_verified = models.BooleanField(default=False)
    identity_verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_identities')
    identity_verified_at = models.DateTimeField(null=True, blank=True)
    
    # Right to work verification
    right_to_work_verified = models.BooleanField(default=False)
    right_to_work_documents = models.JSONField(default=list)
    right_to_work_verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_right_to_work')
    right_to_work_verified_at = models.DateTimeField(null=True, blank=True)
    
    # Tax and statutory registration
    kra_pin_collected = models.BooleanField(default=False)
    nssf_number_collected = models.BooleanField(default=False)
    shif_number_collected = models.BooleanField(default=False)
    payroll_registered = models.BooleanField(default=False)
    payroll_registered_at = models.DateTimeField(null=True, blank=True)
    
    # Staff number assignment
    staff_number_assigned = models.BooleanField(default=False)
    staff_number_assigned_at = models.DateTimeField(null=True, blank=True)
    
    # Access rights
    system_access_created = models.BooleanField(default=False)
    access_roles_assigned = models.JSONField(default=list)
    access_created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_access_rights')
    access_created_at = models.DateTimeField(null=True, blank=True)
    
    # Policy acknowledgements
    employee_handbook_acknowledged = models.BooleanField(default=False)
    code_of_conduct_acknowledged = models.BooleanField(default=False)
    data_protection_policy_acknowledged = models.BooleanField(default=False)
    
    # Contract
    contract_signed = models.BooleanField(default=False)
    contract_signed_at = models.DateTimeField(null=True, blank=True)
    
    # Completion
    onboarding_complete = models.BooleanField(default=False)
    onboarding_completed_at = models.DateTimeField(null=True, blank=True)
    onboarding_completed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='completed_onboardings')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Onboarding Checklist"
        verbose_name_plural = "Onboarding Checklists"
        ordering = ['-created_at']
        app_label = "core"
    
    def __str__(self):
        return f"Onboarding - {self.employee.staff_number}"
    
    def check_completion(self):
        """Check if all required items are complete"""
        return all([
            self.identity_verified,
            self.right_to_work_verified,
            self.kra_pin_collected,
            self.payroll_registered,
            self.staff_number_assigned,
            self.system_access_created,
            self.employee_handbook_acknowledged,
            self.contract_signed,
        ])


# ==================== 3. WORKING HOURS, REST & LEAVE MANAGEMENT ====================

class TimeAndAttendanceRecord(models.Model):
    """
    Daily time and attendance records as required by Kenya Employment Act
    Keeps daily records of hours worked, rest days, and overtime approvals
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(EmployeeRecord, on_delete=models.CASCADE, related_name='attendance_records')
    
    date = models.DateField()
    
    # Attendance status
    STATUS_CHOICES = [
        ('PRESENT', 'Present'),
        ('ABSENT', 'Absent'),
        ('LEAVE', 'On Leave'),
        ('SICK', 'Sick Leave'),
        ('REST_DAY', 'Rest Day'),
        ('PUBLIC_HOLIDAY', 'Public Holiday'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    
    # Time tracking
    clock_in_time = models.TimeField(null=True, blank=True)
    clock_out_time = models.TimeField(null=True, blank=True)
    
    # Hours calculation
    normal_hours_worked = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.00'))
    overtime_hours = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.00'))
    night_shift_hours = models.DecimalField(max_digits=4, decimal_places=2, default=Decimal('0.00'))
    
    # Overtime approval (pre-approved as per controls)
    overtime_pre_approved = models.BooleanField(default=False)
    overtime_approved_by = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='approved_overtime_records'
    )
    overtime_approval_date = models.DateTimeField(null=True, blank=True)
    
    # Break time
    break_time_minutes = models.IntegerField(default=60)
    
    # Location tracking (for field staff)
    work_location = models.CharField(max_length=255, blank=True)
    
    # Notes
    notes = models.TextField(blank=True)
    
    # Audit
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_attendance_records'
    )
    
    class Meta:
        verbose_name = "Time and Attendance Record"
        verbose_name_plural = "Time and Attendance Records"
        unique_together = ['employee', 'date']
        ordering = ['-date', 'employee']
        indexes = [
            models.Index(fields=['employee', 'date']),
            models.Index(fields=['date', 'status']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.employee.staff_number} - {self.date} - {self.status}"


class ShiftRoster(models.Model):
    """
    Shift work rosters published in advance and stored as records
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(EmployeeRecord, on_delete=models.CASCADE, related_name='shift_rosters')
    
    date = models.DateField()
    
    SHIFT_TYPE_CHOICES = [
        ('DAY', 'Day Shift'),
        ('NIGHT', 'Night Shift'),
        ('MORNING', 'Morning Shift'),
        ('EVENING', 'Evening Shift'),
        ('OFF', 'Off Duty'),
    ]
    shift_type = models.CharField(max_length=20, choices=SHIFT_TYPE_CHOICES)
    
    start_time = models.TimeField()
    end_time = models.TimeField()
    
    # Break periods
    break_duration_minutes = models.IntegerField(default=60)
    
    # Location
    work_location = models.CharField(max_length=255)
    
    # Publishing
    published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    published_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='published_rosters')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Shift Roster"
        verbose_name_plural = "Shift Rosters"
        unique_together = ['employee', 'date']
        ordering = ['-date', 'employee']
        indexes = [
            models.Index(fields=['employee', 'date']),
            models.Index(fields=['date', 'published']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.employee.staff_number} - {self.date} - {self.shift_type}"


class LeaveApplication(models.Model):
    """
    Leave application and approval tracking
    Supports annual leave, sick leave, maternity leave, paternity leave
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(EmployeeRecord, on_delete=models.CASCADE, related_name='leave_applications')
    
    LEAVE_TYPE_CHOICES = [
        ('ANNUAL', 'Annual Leave'),
        ('SICK', 'Sick Leave'),
        ('MATERNITY', 'Maternity Leave'),
        ('PATERNITY', 'Paternity Leave'),
        ('COMPASSIONATE', 'Compassionate Leave'),
        ('UNPAID', 'Unpaid Leave'),
        ('STUDY', 'Study Leave'),
    ]
    leave_type = models.CharField(max_length=20, choices=LEAVE_TYPE_CHOICES)
    
    start_date = models.DateField()
    end_date = models.DateField()
    total_days = models.IntegerField()
    
    reason = models.TextField()
    
    # Supporting documents (e.g., sick note, maternity certificate)
    supporting_documents = models.JSONField(default=list)
    
    # Approval workflow
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('CANCELLED', 'Cancelled'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_leave_applications'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    approval_notes = models.TextField(blank=True)
    
    rejection_reason = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Leave Application"
        verbose_name_plural = "Leave Applications"
        ordering = ['-start_date']
        indexes = [
            models.Index(fields=['employee', 'status']),
            models.Index(fields=['start_date', 'end_date']),
            models.Index(fields=['leave_type', 'status']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.employee.staff_number} - {self.leave_type} ({self.start_date} to {self.end_date})"


class LeaveBalance(models.Model):
    """
    Tracks leave balances with automated accruals
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    employee = models.ForeignKey(EmployeeRecord, on_delete=models.CASCADE, related_name='leave_balances')
    
    year = models.IntegerField()
    
    # Annual leave
    annual_leave_entitlement = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('21.00'))
    annual_leave_used = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    annual_leave_balance = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('21.00'))
    
    # Sick leave
    sick_leave_entitlement = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('7.00'))
    sick_leave_used = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    sick_leave_balance = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('7.00'))
    
    # Maternity/Paternity
    maternity_leave_used = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    paternity_leave_used = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    
    # Carried forward
    annual_leave_carried_forward = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Leave Balance"
        verbose_name_plural = "Leave Balances"
        unique_together = ['employee', 'year']
        ordering = ['-year', 'employee']
        indexes = [
            models.Index(fields=['employee', 'year']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.employee.staff_number} - {self.year}"
    
    def update_balance(self):
        """Update balance after leave usage"""
        self.annual_leave_balance = self.annual_leave_entitlement + self.annual_leave_carried_forward - self.annual_leave_used
        self.sick_leave_balance = self.sick_leave_entitlement - self.sick_leave_used
        self.save()


# ==================== 4. WAGES, PAYSLIPS & STATUTORY DEDUCTIONS ====================

class WageOrder(models.Model):
    """
    Kenya minimum wage tracking per legal notices
    Updated as government publishes new wage orders
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    order_name = models.CharField(max_length=255)
    legal_notice_reference = models.CharField(max_length=100)
    
    effective_date = models.DateField()
    superseded_date = models.DateField(null=True, blank=True)
    
    # Wage categories
    wage_categories = models.JSONField(
        default=dict,
        help_text="Wage categories and minimum rates e.g., {'general': 15201.50, 'agriculture': 13572.00}"
    )
    
    source_url = models.URLField(blank=True)
    
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Wage Order"
        verbose_name_plural = "Wage Orders"
        ordering = ['-effective_date']
        indexes = [
            models.Index(fields=['effective_date', 'is_active']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.order_name} (Effective: {self.effective_date})"


class StatutoryDeductionRate(models.Model):
    """
    Tracks statutory deduction rates with version history
    Supports PAYE, SHIF, NSSF, AHL with historical reproducibility
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    DEDUCTION_TYPE_CHOICES = [
        ('PAYE', 'PAYE (Income Tax)'),
        ('SHIF', 'Social Health Insurance Fund'),
        ('NSSF', 'National Social Security Fund'),
        ('AHL', 'Affordable Housing Levy'),
        ('NITA', 'NITA Training Levy'),
    ]
    deduction_type = models.CharField(max_length=20, choices=DEDUCTION_TYPE_CHOICES)
    
    version = models.CharField(max_length=20)
    
    # Rate configuration (JSON to support complex structures like PAYE bands)
    rate_configuration = models.JSONField(
        help_text="Rate configuration: bands for PAYE, percentage for others"
    )
    
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    
    # Authority
    authority = models.CharField(max_length=100)
    legal_reference = models.CharField(max_length=255)
    
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Statutory Deduction Rate"
        verbose_name_plural = "Statutory Deduction Rates"
        ordering = ['-effective_from', 'deduction_type']
        indexes = [
            models.Index(fields=['deduction_type', 'effective_from']),
            models.Index(fields=['is_active']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.deduction_type} v{self.version} (From: {self.effective_from})"


class Payslip(models.Model):
    """
    Immutable payslip records with itemized earnings and deductions
    Implements Kenya Employment Act wage payment transparency requirements
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    payslip_number = models.CharField(max_length=50, unique=True)
    
    employee = models.ForeignKey(EmployeeRecord, on_delete=models.PROTECT, related_name='payslips')
    
    period_month = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    period_year = models.IntegerField()
    
    payment_date = models.DateField()
    
    # Earnings
    basic_salary = models.DecimalField(max_digits=12, decimal_places=2)
    house_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    transport_allowance = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    other_allowances = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    commission = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    overtime_pay = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    gross_pay = models.DecimalField(max_digits=12, decimal_places=2)
    taxable_pay = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Statutory deductions
    paye = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    shif = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    nssf_employee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    ahl_employee = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    nita_levy = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('50.00'))
    
    # Employer contributions (for reference)
    nssf_employer = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    ahl_employer = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    # Other deductions
    loan_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    advance_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    other_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    total_deductions = models.DecimalField(max_digits=12, decimal_places=2)
    net_pay = models.DecimalField(max_digits=12, decimal_places=2)
    
    # Rate version snapshot (for historical reproducibility)
    deduction_rates_snapshot = models.JSONField(
        help_text="Snapshot of deduction rates used for this payslip"
    )
    
    # Status
    STATUS_CHOICES = [
        ('DRAFT', 'Draft'),
        ('APPROVED', 'Approved'),
        ('PAID', 'Paid'),
        ('CANCELLED', 'Cancelled'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT')
    
    # Approval
    approved_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='approved_payslips',
        null=True,
        blank=True
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Payment
    paid_at = models.DateTimeField(null=True, blank=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    
    # Immutability flag
    is_locked = models.BooleanField(default=False)
    locked_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_payslips'
    )
    
    class Meta:
        verbose_name = "Payslip"
        verbose_name_plural = "Payslips"
        unique_together = ['employee', 'period_month', 'period_year']
        ordering = ['-period_year', '-period_month', 'employee']
        indexes = [
            models.Index(fields=['employee', 'period_year', 'period_month']),
            models.Index(fields=['status']),
            models.Index(fields=['payment_date']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.payslip_number} - {self.employee.staff_number} ({self.period_month}/{self.period_year})"
    
    def lock(self):
        """Lock payslip to make it immutable"""
        self.is_locked = True
        self.locked_at = timezone.now()
        self.save()


class StatutoryRemittance(models.Model):
    """
    Tracks statutory remittances to KRA, NSSF, SHIF, etc.
    Ensures compliance with filing deadlines
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    REMITTANCE_TYPE_CHOICES = [
        ('PAYE', 'PAYE'),
        ('SHIF', 'SHIF'),
        ('NSSF', 'NSSF'),
        ('AHL', 'Affordable Housing Levy'),
        ('NITA', 'NITA Levy'),
    ]
    remittance_type = models.CharField(max_length=20, choices=REMITTANCE_TYPE_CHOICES)
    
    period_month = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(12)])
    period_year = models.IntegerField()
    
    # Due date per regulations
    due_date = models.DateField()
    
    # Amounts
    total_amount = models.DecimalField(max_digits=15, decimal_places=2)
    
    # Payment details
    payment_date = models.DateField(null=True, blank=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    payment_receipt = models.FileField(upload_to='remittance_receipts/', null=True, blank=True)
    
    # Filing details
    filed_date = models.DateField(null=True, blank=True)
    filing_reference = models.CharField(max_length=100, blank=True)
    
    # Status
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('FILED', 'Filed'),
        ('LATE', 'Late'),
        ('FAILED', 'Failed'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    # Compliance tracking
    is_late = models.BooleanField(default=False)
    penalty_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    notes = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_remittances')
    
    class Meta:
        verbose_name = "Statutory Remittance"
        verbose_name_plural = "Statutory Remittances"
        unique_together = ['remittance_type', 'period_month', 'period_year']
        ordering = ['-period_year', '-period_month', 'remittance_type']
        indexes = [
            models.Index(fields=['remittance_type', 'status']),
            models.Index(fields=['due_date', 'status']),
            models.Index(fields=['is_late']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.remittance_type} - {self.period_month}/{self.period_year}"
    
    def check_if_late(self):
        """Check if remittance is late"""
        if self.status == 'PENDING' and timezone.now().date() > self.due_date:
            self.is_late = True
            self.status = 'LATE'
            self.save()


# ==================== 5. WORKPLACE SAFETY, HEALTH & WORK INJURY COMPLIANCE ====================

class SafetyHealthPolicy(models.Model):
    """
    Written safety and health policy statement as required by OSHA 2007
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    policy_name = models.CharField(max_length=255)
    version = models.CharField(max_length=20)
    
    effective_date = models.DateField()
    
    policy_statement = models.TextField()
    policy_document = models.FileField(upload_to='safety_policies/')
    
    # Key commitments
    management_commitment = models.TextField()
    employee_responsibilities = models.TextField()
    
    # Approval
    approved_by = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='approved_safety_policies'
    )
    approved_at = models.DateTimeField()
    
    # Review
    last_review_date = models.DateField(null=True, blank=True)
    next_review_date = models.DateField()
    
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Safety & Health Policy"
        verbose_name_plural = "Safety & Health Policies"
        ordering = ['-effective_date']
        app_label = "core"
    
    def __str__(self):
        return f"{self.policy_name} v{self.version}"


class SafetyHealthAudit(models.Model):
    """
    Annual safety and health audit as required by Kenyan regulations
    Must be conducted at least once every twelve months
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    audit_reference = models.CharField(max_length=50, unique=True)
    
    audit_date = models.DateField()
    audit_type = models.CharField(
        max_length=50,
        choices=[
            ('ANNUAL', 'Annual Audit'),
            ('INCIDENT', 'Incident-Triggered Audit'),
            ('COMPLIANCE', 'Compliance Audit'),
            ('RISK_ASSESSMENT', 'Risk Assessment'),
        ],
        default='ANNUAL'
    )
    
    # Scope
    audit_scope = models.TextField()
    locations_covered = models.JSONField(default=list)
    
    # Findings
    findings = models.JSONField(default=list, help_text="List of audit findings")
    critical_findings_count = models.IntegerField(default=0)
    major_findings_count = models.IntegerField(default=0)
    minor_findings_count = models.IntegerField(default=0)
    
    # Corrective actions
    corrective_actions_required = models.IntegerField(default=0)
    corrective_actions_closed = models.IntegerField(default=0)
    
    # Auditor
    auditor_name = models.CharField(max_length=255)
    auditor_qualification = models.CharField(max_length=255)
    external_auditor = models.BooleanField(default=False)
    
    # Status
    STATUS_CHOICES = [
        ('SCHEDULED', 'Scheduled'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('CLOSED', 'Closed'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='SCHEDULED')
    
    # Reports
    audit_report = models.FileField(upload_to='safety_audits/', null=True, blank=True)
    
    completed_date = models.DateField(null=True, blank=True)
    closure_date = models.DateField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_safety_audits')
    
    class Meta:
        verbose_name = "Safety & Health Audit"
        verbose_name_plural = "Safety & Health Audits"
        ordering = ['-audit_date']
        indexes = [
            models.Index(fields=['audit_date', 'status']),
            models.Index(fields=['status']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.audit_reference} - {self.audit_date}"


class CorrectiveAction(models.Model):
    """
    Tracks corrective actions from safety audits with deadlines and accountability
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    audit = models.ForeignKey(SafetyHealthAudit, on_delete=models.CASCADE, related_name='actions')
    
    action_reference = models.CharField(max_length=50, unique=True)
    
    finding_description = models.TextField()
    corrective_action_required = models.TextField()
    
    # Priority
    PRIORITY_CHOICES = [
        ('CRITICAL', 'Critical'),
        ('HIGH', 'High'),
        ('MEDIUM', 'Medium'),
        ('LOW', 'Low'),
    ]
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES)
    
    # Accountability
    responsible_person = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='assigned_corrective_actions')
    
    # Timeline
    target_completion_date = models.DateField()
    actual_completion_date = models.DateField(null=True, blank=True)
    
    # Status
    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('VERIFIED', 'Verified'),
        ('CLOSED', 'Closed'),
        ('OVERDUE', 'Overdue'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')
    
    # Evidence of completion
    completion_evidence = models.FileField(upload_to='corrective_actions/', null=True, blank=True)
    completion_notes = models.TextField(blank=True)
    
    # Verification
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_corrective_actions')
    verified_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Corrective Action"
        verbose_name_plural = "Corrective Actions"
        ordering = ['priority', 'target_completion_date']
        indexes = [
            models.Index(fields=['status', 'target_completion_date']),
            models.Index(fields=['responsible_person', 'status']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.action_reference} - {self.priority}"
    
    def check_if_overdue(self):
        """Check if action is overdue"""
        if self.status not in ['COMPLETED', 'VERIFIED', 'CLOSED']:
            if timezone.now().date() > self.target_completion_date:
                self.status = 'OVERDUE'
                self.save()


class WorkInjuryIncident(models.Model):
    """
    Work injury and incident reporting as required by WIBA (Work Injury Benefits Act)
    Supports rapid reporting for fatal incidents and timely reporting for non-fatal
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    incident_reference = models.CharField(max_length=50, unique=True)
    
    incident_date = models.DateField()
    incident_time = models.TimeField()
    
    # Location
    incident_location = models.CharField(max_length=255)
    
    # Affected person(s)
    employee = models.ForeignKey(EmployeeRecord, on_delete=models.PROTECT, related_name='work_injuries', null=True, blank=True)
    affected_person_name = models.CharField(max_length=255, help_text="For contractors/visitors")
    
    # Incident details
    INCIDENT_TYPE_CHOICES = [
        ('INJURY', 'Injury'),
        ('NEAR_MISS', 'Near Miss'),
        ('PROPERTY_DAMAGE', 'Property Damage'),
        ('FATALITY', 'Fatality'),
        ('OCCUPATIONAL_ILLNESS', 'Occupational Illness'),
    ]
    incident_type = models.CharField(max_length=50, choices=INCIDENT_TYPE_CHOICES)
    
    SEVERITY_CHOICES = [
        ('FATAL', 'Fatal'),
        ('MAJOR', 'Major Injury'),
        ('MINOR', 'Minor Injury'),
        ('FIRST_AID', 'First Aid Only'),
        ('NEAR_MISS', 'Near Miss'),
    ]
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES)
    
    description = models.TextField()
    immediate_cause = models.TextField()
    root_cause = models.TextField(blank=True)
    
    # First aid/medical treatment
    first_aid_given = models.BooleanField(default=False)
    hospital_treatment = models.BooleanField(default=False)
    hospital_name = models.CharField(max_length=255, blank=True)
    
    # Lost time
    lost_time_injury = models.BooleanField(default=False)
    days_lost = models.IntegerField(default=0)
    
    # WIBA reporting
    wiba_report_required = models.BooleanField(default=False)
    wiba_reported_at = models.DateTimeField(null=True, blank=True)
    wiba_reference = models.CharField(max_length=100, blank=True)
    
    # Ministry of Labour reporting (for fatal/serious incidents)
    mol_report_required = models.BooleanField(default=False)
    mol_reported_at = models.DateTimeField(null=True, blank=True)
    mol_reference = models.CharField(max_length=100, blank=True)
    
    # Investigation
    investigation_completed = models.BooleanField(default=False)
    investigation_report = models.FileField(upload_to='incident_investigations/', null=True, blank=True)
    investigation_completion_date = models.DateField(null=True, blank=True)
    
    # Status
    STATUS_CHOICES = [
        ('REPORTED', 'Reported'),
        ('UNDER_INVESTIGATION', 'Under Investigation'),
        ('CLOSED', 'Closed'),
    ]
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='REPORTED')
    
    reported_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='reported_incidents')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Work Injury/Incident"
        verbose_name_plural = "Work Injuries/Incidents"
        ordering = ['-incident_date', '-incident_time']
        indexes = [
            models.Index(fields=['incident_date', 'severity']),
            models.Index(fields=['status']),
            models.Index(fields=['employee']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.incident_reference} - {self.incident_type} ({self.incident_date})"


# ==================== 6. NON-DISCRIMINATION & FAIR DISCIPLINE ====================

class EqualOpportunityPolicy(models.Model):
    """
    Equal opportunity and anti-discrimination policy
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    policy_name = models.CharField(max_length=255)
    version = models.CharField(max_length=20)
    
    effective_date = models.DateField()
    
    policy_document = models.FileField(upload_to='eo_policies/')
    policy_content = models.TextField()
    
    # Training requirement
    training_required = models.BooleanField(default=True)
    
    approved_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='approved_eo_policies')
    approved_at = models.DateTimeField()
    
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Equal Opportunity Policy"
        verbose_name_plural = "Equal Opportunity Policies"
        ordering = ['-effective_date']
        app_label = "core"
    
    def __str__(self):
        return f"{self.policy_name} v{self.version}"


class SexualHarassmentPolicy(models.Model):
    """
    Sexual harassment policy - required for employers with 20+ employees
    Must be issued after consulting employees or their representatives
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    policy_name = models.CharField(max_length=255)
    version = models.CharField(max_length=20)
    
    effective_date = models.DateField()
    
    policy_document = models.FileField(upload_to='harassment_policies/')
    policy_content = models.TextField()
    
    # Consultation requirement
    employees_consulted = models.BooleanField(default=False)
    consultation_date = models.DateField(null=True, blank=True)
    consultation_method = models.TextField(blank=True)
    
    # Approval
    approved_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='approved_harassment_policies')
    approved_at = models.DateTimeField()
    
    is_active = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Sexual Harassment Policy"
        verbose_name_plural = "Sexual Harassment Policies"
        ordering = ['-effective_date']
        app_label = "core"
    
    def __str__(self):
        return f"{self.policy_name} v{self.version}"


class DisciplinaryCase(models.Model):
    """
    Disciplinary case management with due process tracking
    Ensures fair hearing as required by Employment Act
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    case_reference = models.CharField(max_length=50, unique=True)
    
    employee = models.ForeignKey(EmployeeRecord, on_delete=models.CASCADE, related_name='disciplinary_cases')
    
    # Allegations
    allegation_date = models.DateField()
    allegations = models.TextField(help_text="Clear statement of allegations")
    
    ALLEGATION_TYPE_CHOICES = [
        ('MISCONDUCT', 'Misconduct'),
        ('POOR_PERFORMANCE', 'Poor Performance'),
        ('INSUBORDINATION', 'Insubordination'),
        ('THEFT', 'Theft'),
        ('HARASSMENT', 'Harassment'),
        ('ABSENTEEISM', 'Absenteeism'),
        ('OTHER', 'Other'),
    ]
    allegation_type = models.CharField(max_length=50, choices=ALLEGATION_TYPE_CHOICES)
    
    # Due process steps
    notification_sent_date = models.DateField(null=True, blank=True)
    response_due_date = models.DateField(null=True, blank=True)
    employee_response = models.TextField(blank=True)
    employee_response_date = models.DateField(null=True, blank=True)
    
    # Hearing
    hearing_scheduled_date = models.DateField(null=True, blank=True)
    hearing_conducted_date = models.DateField(null=True, blank=True)
    representation_allowed = models.BooleanField(default=True)
    representative_present = models.BooleanField(default=False)
    representative_name = models.CharField(max_length=255, blank=True)
    
    hearing_notes = models.TextField(blank=True)
    hearing_minutes = models.FileField(upload_to='disciplinary_hearings/', null=True, blank=True)
    
    # Investigation
    investigation_conducted = models.BooleanField(default=False)
    investigation_notes = models.TextField(blank=True)
    investigation_report = models.FileField(upload_to='disciplinary_investigations/', null=True, blank=True)
    
    # Decision
    DECISION_CHOICES = [
        ('PENDING', 'Pending'),
        ('WARNING_VERBAL', 'Verbal Warning'),
        ('WARNING_WRITTEN', 'Written Warning'),
        ('FINAL_WARNING', 'Final Written Warning'),
        ('SUSPENSION', 'Suspension'),
        ('DEMOTION', 'Demotion'),
        ('DISMISSAL', 'Dismissal'),
        ('NO_ACTION', 'No Action'),
    ]
    decision = models.CharField(max_length=30, choices=DECISION_CHOICES, default='PENDING')
    decision_date = models.DateField(null=True, blank=True)
    decision_rationale = models.TextField(blank=True)
    decision_letter = models.FileField(upload_to='disciplinary_decisions/', null=True, blank=True)
    
    # Accountability
    case_handler = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='handled_disciplinary_cases')
    decided_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='decided_disciplinary_cases')
    
    # Status
    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('INVESTIGATION', 'Under Investigation'),
        ('HEARING', 'Hearing Scheduled'),
        ('DECISION', 'Decision Pending'),
        ('CLOSED', 'Closed'),
        ('APPEALED', 'Under Appeal'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Disciplinary Case"
        verbose_name_plural = "Disciplinary Cases"
        ordering = ['-allegation_date']
        indexes = [
            models.Index(fields=['employee', 'status']),
            models.Index(fields=['allegation_date']),
            models.Index(fields=['status']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.case_reference} - {self.employee.staff_number}"


# ==================== 7. TERMINATION & REDUNDANCY ====================

class TerminationRecord(models.Model):
    """
    Employment termination record with lawful reason and procedural fairness tracking
    Implements Employment Act notice, payment, and redundancy requirements
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    termination_reference = models.CharField(max_length=50, unique=True)
    
    employee = models.ForeignKey(EmployeeRecord, on_delete=models.PROTECT, related_name='terminations')
    
    # Termination type
    TERMINATION_TYPE_CHOICES = [
        ('RESIGNATION', 'Resignation'),
        ('DISMISSAL', 'Dismissal'),
        ('REDUNDANCY', 'Redundancy'),
        ('RETIREMENT', 'Retirement'),
        ('CONTRACT_END', 'End of Contract'),
        ('MUTUAL_AGREEMENT', 'Mutual Agreement'),
        ('DEATH', 'Death'),
    ]
    termination_type = models.CharField(max_length=50, choices=TERMINATION_TYPE_CHOICES)
    
    # Dates
    notice_date = models.DateField(null=True, blank=True)
    last_working_day = models.DateField()
    termination_effective_date = models.DateField()
    
    # Notice period
    notice_period_days = models.IntegerField()
    notice_period_worked = models.BooleanField(default=True)
    payment_in_lieu_of_notice = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    # Reason
    termination_reason = models.TextField()
    
    # Redundancy specifics
    is_redundancy = models.BooleanField(default=False)
    redundancy_consultation_held = models.BooleanField(default=False)
    redundancy_consultation_date = models.DateField(null=True, blank=True)
    redundancy_selection_criteria = models.TextField(blank=True)
    
    # Severance calculation (for redundancy)
    years_of_service = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    severance_days = models.IntegerField(default=0, help_text="15 days per year of service")
    severance_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    # Final dues computation
    accrued_leave_days = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    accrued_leave_payment = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    other_terminal_benefits = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    outstanding_loans = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    total_final_payment = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0.00'))
    
    # Certificate of service
    certificate_of_service_issued = models.BooleanField(default=False)
    certificate_issued_date = models.DateField(null=True, blank=True)
    certificate_document = models.FileField(upload_to='certificates_of_service/', null=True, blank=True)
    
    # Exit checklist
    exit_checklist_completed = models.BooleanField(default=False)
    company_property_returned = models.BooleanField(default=False)
    access_revoked = models.BooleanField(default=False)
    access_revoked_date = models.DateTimeField(null=True, blank=True)
    
    # Exit interview
    exit_interview_conducted = models.BooleanField(default=False)
    exit_interview_date = models.DateField(null=True, blank=True)
    exit_interview_notes = models.TextField(blank=True)
    
    # Documents
    termination_letter = models.FileField(upload_to='termination_letters/', null=True, blank=True)
    
    # Approval
    approved_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='approved_terminations')
    approved_at = models.DateTimeField()
    
    # Final payment
    final_payment_processed = models.BooleanField(default=False)
    final_payment_date = models.DateField(null=True, blank=True)
    final_payment_reference = models.CharField(max_length=100, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_terminations')
    
    class Meta:
        verbose_name = "Termination Record"
        verbose_name_plural = "Termination Records"
        ordering = ['-termination_effective_date']
        indexes = [
            models.Index(fields=['employee']),
            models.Index(fields=['termination_type']),
            models.Index(fields=['termination_effective_date']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.termination_reference} - {self.employee.staff_number} ({self.termination_type})"
    
    def calculate_severance(self):
        """Calculate severance pay for redundancy (15 days per year)"""
        if self.is_redundancy:
            self.severance_days = int(self.years_of_service * 15)
            self.save()


# ==================== 8. EMPLOYEE RECORDS & PRIVACY ====================

class EmployeeDocument(models.Model):
    """
    Employee document storage with access controls and retention policies
    Implements Data Protection Act privacy requirements
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    employee = models.ForeignKey(EmployeeRecord, on_delete=models.CASCADE, related_name='documents')
    
    DOCUMENT_TYPE_CHOICES = [
        ('CONTRACT', 'Employment Contract'),
        ('ID_COPY', 'ID Copy'),
        ('CERTIFICATE', 'Certificate/Qualification'),
        ('PAYSLIP', 'Payslip'),
        ('LEAVE_RECORD', 'Leave Record'),
        ('DISCIPLINARY', 'Disciplinary Record'),
        ('PERFORMANCE', 'Performance Appraisal'),
        ('POLICY_ACK', 'Policy Acknowledgement'),
        ('OTHER', 'Other'),
    ]
    document_type = models.CharField(max_length=50, choices=DOCUMENT_TYPE_CHOICES)
    
    document_name = models.CharField(max_length=255)
    document_file = models.FileField(upload_to='employee_documents/')
    
    # Access control
    is_sensitive = models.BooleanField(default=False)
    encryption_required = models.BooleanField(default=False)
    
    # Retention
    retention_period_years = models.IntegerField(default=7)
    disposal_due_date = models.DateField(null=True, blank=True)
    
    # Upload tracking
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='uploaded_documents')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    # Access log
    last_accessed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='last_accessed_documents')
    last_accessed_at = models.DateTimeField(null=True, blank=True)
    
    is_deleted = models.BooleanField(default=False)
    deleted_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = "Employee Document"
        verbose_name_plural = "Employee Documents"
        ordering = ['-uploaded_at']
        indexes = [
            models.Index(fields=['employee', 'document_type']),
            models.Index(fields=['disposal_due_date']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.employee.staff_number} - {self.document_name}"


class HRDataAccessLog(models.Model):
    """
    Audit log for HR data access as required by Data Protection Act
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    accessed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    ACCESS_TYPE_CHOICES = [
        ('VIEW', 'View'),
        ('EDIT', 'Edit'),
        ('DELETE', 'Delete'),
        ('EXPORT', 'Export'),
        ('PRINT', 'Print'),
    ]
    access_type = models.CharField(max_length=20, choices=ACCESS_TYPE_CHOICES)
    
    resource_type = models.CharField(max_length=100)
    resource_id = models.CharField(max_length=100)
    
    employee = models.ForeignKey(EmployeeRecord, on_delete=models.SET_NULL, null=True, blank=True, related_name='data_access_logs')
    
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField()
    
    access_timestamp = models.DateTimeField(auto_now_add=True)
    
    # Purpose of access
    purpose = models.TextField(blank=True)
    
    class Meta:
        verbose_name = "HR Data Access Log"
        verbose_name_plural = "HR Data Access Logs"
        ordering = ['-access_timestamp']
        indexes = [
            models.Index(fields=['accessed_by', 'access_timestamp']),
            models.Index(fields=['employee']),
            models.Index(fields=['resource_type', 'resource_id']),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.accessed_by} - {self.access_type} - {self.access_timestamp}"


class DataProtectionConsent(models.Model):
    """
    Employee consent for data processing as required by Data Protection Act
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    employee = models.ForeignKey(EmployeeRecord, on_delete=models.CASCADE, related_name='data_protection_consents')
    
    CONSENT_TYPE_CHOICES = [
        ('DATA_PROCESSING', 'Data Processing'),
        ('BIOMETRIC_DATA', 'Biometric Data Collection'),
        ('PHOTO_VIDEO', 'Photo/Video Use'),
        ('REFERENCE_CHECK', 'Reference Checks'),
        ('BACKGROUND_CHECK', 'Background Checks'),
    ]
    consent_type = models.CharField(max_length=50, choices=CONSENT_TYPE_CHOICES)
    
    consent_given = models.BooleanField(default=False)
    consent_date = models.DateTimeField(null=True, blank=True)
    
    consent_withdrawn = models.BooleanField(default=False)
    withdrawal_date = models.DateTimeField(null=True, blank=True)
    
    # Legal basis
    lawful_basis = models.TextField(help_text="e.g., Employment contract, Statutory compliance")
    
    # Privacy notice
    privacy_notice_provided = models.BooleanField(default=False)
    privacy_notice_date = models.DateField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Data Protection Consent"
        verbose_name_plural = "Data Protection Consents"
        unique_together = ['employee', 'consent_type']
        ordering = ['-created_at']
        app_label = "core"
    
    def __str__(self):
        return f"{self.employee.staff_number} - {self.consent_type}"

