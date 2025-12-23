"""
AFMS Commission and Payroll Models

Commission calculated from cleared collections only with locked lead attribution.
Payroll integration with statutory deductions and proof attachments.
"""

import uuid
from decimal import Decimal
from datetime import date
from django.db import models
from django.db.models import Sum
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


class CommissionScheme(models.Model):
    """
    Commission scheme defining calculation rules.
    
    Supports tiered rates, splits, and clawback rules.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Identification
    scheme_code = models.CharField(max_length=50, unique=True, db_index=True)
    scheme_name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    # Effective period
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    
    # Base rate
    base_rate = models.DecimalField(
        max_digits=5, decimal_places=4,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("1"))]
    )  # e.g., 0.05 = 5%
    
    # Tiered rates (JSON structure)
    # [{"min_amount": 0, "max_amount": 1000000, "rate": 0.05}, ...]
    tier_rates = models.JSONField(default=list)
    
    # Clawback rules
    clawback_enabled = models.BooleanField(default=True)
    clawback_period_days = models.PositiveIntegerField(default=90)  # Days after sale
    clawback_rate = models.DecimalField(
        max_digits=5, decimal_places=4,
        default=Decimal("1.0")  # 100% clawback by default
    )
    
    # Payment timing
    payment_frequency = models.CharField(max_length=20, default="monthly")  # monthly, quarterly
    minimum_payout = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0")
    )
    
    # Status
    is_active = models.BooleanField(default=True)
    
    # Approval
    approved_by_id = models.UUIDField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_commission_schemes"
        ordering = ["-effective_from"]
    
    def __str__(self):
        return f"{self.scheme_code} - {self.scheme_name}"
    
    def get_rate_for_amount(self, amount: Decimal) -> Decimal:
        """Get applicable commission rate for an amount."""
        if not self.tier_rates:
            return self.base_rate
        
        for tier in sorted(self.tier_rates, key=lambda x: x.get('min_amount', 0)):
            min_amt = Decimal(str(tier.get('min_amount', 0)))
            max_amt = Decimal(str(tier.get('max_amount', float('inf'))))
            if min_amt <= amount <= max_amt:
                return Decimal(str(tier.get('rate', self.base_rate)))
        
        return self.base_rate


class CommissionSplit(models.Model):
    """
    Commission split configuration for deals.
    
    Allows splitting commission between multiple agents.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Deal reference (locked at reservation)
    deal_id = models.UUIDField(db_index=True)
    
    # Employee getting the split
    employee_id = models.UUIDField(db_index=True)
    employee_name = models.CharField(max_length=255)
    
    # Split details
    split_type = models.CharField(max_length=50)  # primary, secondary, referral, manager
    split_percentage = models.DecimalField(
        max_digits=5, decimal_places=4,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("1"))]
    )
    
    # Lock status
    is_locked = models.BooleanField(default=False)
    locked_at = models.DateTimeField(null=True, blank=True)
    locked_reason = models.CharField(max_length=255, blank=True)  # e.g., "Reservation confirmed"
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_commission_splits"
        unique_together = ["deal_id", "employee_id"]
    
    def __str__(self):
        return f"{self.employee_name} - {self.split_percentage * 100}%"


class CommissionCalculation(models.Model):
    """
    Commission calculation for a period.
    
    Calculated from cleared collections only.
    """
    
    class CalculationStatus(models.TextChoices):
        DRAFT = "draft", "Draft"
        CALCULATED = "calculated", "Calculated"
        APPROVED = "approved", "Approved"
        POSTED = "posted", "Posted to Payroll"
        PAID = "paid", "Paid"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Employee
    employee_id = models.UUIDField(db_index=True)
    employee_name = models.CharField(max_length=255)
    
    # Period
    period_start = models.DateField()
    period_end = models.DateField()
    accounting_period = models.CharField(max_length=7, db_index=True)
    
    # Scheme used
    commission_scheme = models.ForeignKey(
        CommissionScheme,
        on_delete=models.PROTECT,
        related_name="calculations"
    )
    
    # Collection basis (from cleared receipts only)
    cleared_collections = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    collection_count = models.PositiveIntegerField(default=0)
    
    # Deductions
    refunds = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    clawbacks = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    
    # Net collections
    net_collections = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    
    # Commission calculation
    commission_rate = models.DecimalField(max_digits=5, decimal_places=4)
    gross_commission = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    
    # Adjustments
    adjustments = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    adjustment_notes = models.TextField(blank=True)
    
    # Final commission
    net_commission = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Status
    status = models.CharField(
        max_length=20, choices=CalculationStatus.choices, default=CalculationStatus.DRAFT
    )
    
    # Calculation
    calculated_at = models.DateTimeField(null=True, blank=True)
    calculated_by = models.UUIDField(null=True, blank=True)
    
    # Approval
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.UUIDField(null=True, blank=True)
    
    # Posting
    accrual_journal_id = models.UUIDField(null=True, blank=True)
    posted_at = models.DateTimeField(null=True, blank=True)
    
    # Payroll
    payroll_batch_id = models.UUIDField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_commission_calculations"
        unique_together = ["employee_id", "period_start", "period_end"]
        ordering = ["-period_end"]
    
    def __str__(self):
        return f"{self.employee_name} - {self.period_start} to {self.period_end}"
    
    def calculate(self):
        """Calculate commission from components."""
        self.net_collections = self.cleared_collections - self.refunds - self.clawbacks
        self.gross_commission = self.net_collections * self.commission_rate
        self.net_commission = self.gross_commission + self.adjustments
        self.calculated_at = timezone.now()
        self.status = self.CalculationStatus.CALCULATED
        self.save()


class CommissionCalculationLine(models.Model):
    """
    Detail line for commission calculation.
    
    Links to individual deals and receipts.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    calculation = models.ForeignKey(
        CommissionCalculation,
        on_delete=models.CASCADE,
        related_name="lines"
    )
    
    # Deal reference
    deal_id = models.UUIDField(db_index=True)
    deal_reference = models.CharField(max_length=100)
    
    # Receipt reference
    receipt_id = models.UUIDField()
    receipt_number = models.CharField(max_length=50)
    receipt_date = models.DateField()
    
    # Amounts
    receipt_amount = models.DecimalField(max_digits=18, decimal_places=2)
    split_percentage = models.DecimalField(max_digits=5, decimal_places=4)
    commissionable_amount = models.DecimalField(max_digits=18, decimal_places=2)
    commission_amount = models.DecimalField(max_digits=18, decimal_places=2)
    
    # Clawback indicator
    is_clawback = models.BooleanField(default=False)
    clawback_reason = models.TextField(blank=True)
    
    class Meta:
        db_table = "afms_commission_calculation_lines"
        ordering = ["receipt_date"]


class PayrollPeriod(models.Model):
    """
    Payroll period for processing.
    """
    
    class PeriodStatus(models.TextChoices):
        OPEN = "open", "Open"
        PROCESSING = "processing", "Processing"
        APPROVED = "approved", "Approved"
        POSTED = "posted", "Posted"
        CLOSED = "closed", "Closed"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Period
    period_code = models.CharField(max_length=10, unique=True, db_index=True)  # e.g., "2025-01"
    period_start = models.DateField()
    period_end = models.DateField()
    payment_date = models.DateField()
    
    # Status
    status = models.CharField(
        max_length=20, choices=PeriodStatus.choices, default=PeriodStatus.OPEN
    )
    
    # Totals
    total_gross = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    total_deductions = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    total_net = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    total_employer_contributions = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    employee_count = models.PositiveIntegerField(default=0)
    
    # Journal
    journal_entry_id = models.UUIDField(null=True, blank=True)
    
    # Approval
    approved_by_id = models.UUIDField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_payroll_periods"
        ordering = ["-period_start"]
    
    def __str__(self):
        return f"{self.period_code}"


class PayrollEntry(models.Model):
    """
    Individual payroll entry for an employee.
    
    Stores gross, deductions, contributions, and net.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Period
    payroll_period = models.ForeignKey(
        PayrollPeriod,
        on_delete=models.PROTECT,
        related_name="entries"
    )
    
    # Employee
    employee_id = models.UUIDField(db_index=True)
    employee_number = models.CharField(max_length=50)
    employee_name = models.CharField(max_length=255)
    department = models.CharField(max_length=100, blank=True)
    
    # Bank details
    bank_name = models.CharField(max_length=100, blank=True)
    bank_account_number = models.CharField(max_length=50, blank=True)
    bank_account_name = models.CharField(max_length=255, blank=True)
    
    # Gross pay components
    basic_salary = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    house_allowance = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    transport_allowance = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    commission = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    bonus = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    other_earnings = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    gross_pay = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    
    # Statutory deductions
    paye = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))  # Pay As You Earn
    nhif = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))  # Health insurance
    nssf = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))  # Social security
    housing_levy = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    
    # Other deductions
    loan_deductions = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    advance_recovery = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    other_deductions = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    total_deductions = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    
    # Employer contributions
    employer_nhif = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    employer_nssf = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    employer_housing_levy = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    total_employer_contributions = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    
    # Net pay
    net_pay = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    currency = models.CharField(max_length=3, default="KES")
    
    # Commission link
    commission_calculation = models.ForeignKey(
        CommissionCalculation,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payroll_entries"
    )
    
    # Status
    is_posted = models.BooleanField(default=False)
    is_paid = models.BooleanField(default=False)
    payment_reference = models.CharField(max_length=100, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    
    # Proof attachments
    attachments = models.JSONField(default=list)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_payroll_entries"
        unique_together = ["payroll_period", "employee_id"]
        ordering = ["employee_name"]
    
    def __str__(self):
        return f"{self.employee_name} - {self.payroll_period.period_code}"
    
    def calculate_totals(self):
        """Calculate total deductions and net pay."""
        self.gross_pay = (
            self.basic_salary + self.house_allowance + self.transport_allowance +
            self.commission + self.bonus + self.other_earnings
        )
        self.total_deductions = (
            self.paye + self.nhif + self.nssf + self.housing_levy +
            self.loan_deductions + self.advance_recovery + self.other_deductions
        )
        self.total_employer_contributions = (
            self.employer_nhif + self.employer_nssf + self.employer_housing_levy
        )
        self.net_pay = self.gross_pay - self.total_deductions
        self.save()


class StatutoryRemittance(models.Model):
    """
    Statutory remittance tracking.
    
    Tracks PAYE, NHIF, NSSF, Housing Levy remittances to authorities.
    """
    
    class RemittanceType(models.TextChoices):
        PAYE = "paye", "PAYE (KRA)"
        NHIF = "nhif", "NHIF"
        NSSF = "nssf", "NSSF"
        HOUSING_LEVY = "housing_levy", "Housing Levy"
    
    class RemittanceStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        SCHEDULED = "scheduled", "Scheduled"
        REMITTED = "remitted", "Remitted"
        CONFIRMED = "confirmed", "Confirmed"
        FAILED = "failed", "Failed"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Period
    payroll_period = models.ForeignKey(
        PayrollPeriod,
        on_delete=models.PROTECT,
        related_name="remittances"
    )
    
    # Remittance details
    remittance_type = models.CharField(max_length=20, choices=RemittanceType.choices)
    due_date = models.DateField()
    
    # Amounts
    employee_amount = models.DecimalField(max_digits=18, decimal_places=2)
    employer_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    total_amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3, default="KES")
    
    # Status
    status = models.CharField(
        max_length=20, choices=RemittanceStatus.choices, default=RemittanceStatus.PENDING
    )
    
    # Remittance
    remitted_at = models.DateTimeField(null=True, blank=True)
    remitted_by = models.UUIDField(null=True, blank=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    
    # Confirmation
    confirmed_at = models.DateTimeField(null=True, blank=True)
    confirmation_reference = models.CharField(max_length=100, blank=True)
    
    # Proof
    receipt_file_path = models.CharField(max_length=500, blank=True)
    
    # Journal
    journal_entry_id = models.UUIDField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_statutory_remittances"
        unique_together = ["payroll_period", "remittance_type"]
        ordering = ["-due_date"]
    
    def __str__(self):
        return f"{self.get_remittance_type_display()} - {self.payroll_period.period_code}"









