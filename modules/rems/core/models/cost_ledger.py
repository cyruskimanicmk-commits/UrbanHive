"""
Cost ledger, profitability, and project controls.
Every parcel and project maintains structured cost ledger.
"""
import uuid
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.conf import settings
from .land_assets import Project, Parcel, Plot


class CostCode(models.Model):
    """
    Cost codes covering all acquisition and development costs.
    """
    
    COST_CATEGORIES = [
        ("acquisition", "Acquisition"),
        ("legal", "Legal"),
        ("searches", "Searches"),
        ("survey", "Survey"),
        ("mutation", "Mutation"),
        ("approvals", "Approvals"),
        ("compliance", "Compliance"),
        ("rates", "Rates"),
        ("consents", "Consents"),
        ("stamp_duty", "Stamp Duty"),
        ("registration", "Registration"),
        ("infrastructure", "Infrastructure"),
        ("marketing", "Marketing"),
        ("overhead", "Overhead"),
        ("other", "Other"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=20, unique=True, db_index=True)
    name = models.CharField(max_length=255)
    category = models.CharField(max_length=50, choices=COST_CATEGORIES)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "cost_codes"
        indexes = [
            models.Index(fields=["code"]),
            models.Index(fields=["category"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class CostLedgerEntry(models.Model):
    """
    Cost ledger entry at project, parcel, or plot level.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Level (project, parcel, or plot)
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="cost_ledger_entries",
        null=True,
        blank=True
    )
    parcel = models.ForeignKey(
        Parcel,
        on_delete=models.CASCADE,
        related_name="cost_ledger_entries",
        null=True,
        blank=True
    )
    plot = models.ForeignKey(
        Plot,
        on_delete=models.CASCADE,
        related_name="cost_ledger_entries",
        null=True,
        blank=True
    )
    
    # Cost details
    cost_code = models.ForeignKey(
        CostCode,
        on_delete=models.PROTECT,
        related_name="ledger_entries"
    )
    description = models.TextField(blank=True)
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Allocation
    is_allocated = models.BooleanField(default=False)
    allocation_method = models.CharField(
        max_length=50,
        choices=[
            ("direct", "Direct"),
            ("proportional", "Proportional"),
            ("equal", "Equal"),
        ],
        default="direct"
    )
    
    # Budget
    budget_line = models.CharField(max_length=100, blank=True)
    is_budgeted = models.BooleanField(default=False)
    budget_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))]
    )
    
    # Vendor reference
    vendor = models.ForeignKey(
        "core.VendorProfile",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cost_ledger_entries"
    )
    
    # Metadata
    posted_at = models.DateTimeField(auto_now_add=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="posted_cost_entries"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "cost_ledger_entries"
        indexes = [
            models.Index(fields=["project"]),
            models.Index(fields=["parcel"]),
            models.Index(fields=["plot"]),
            models.Index(fields=["cost_code"]),
            models.Index(fields=["posted_at"]),
        ]
        app_label = "core"
    
    def __str__(self):
        level = self.plot or self.parcel or self.project
        return f"{self.cost_code.code} - {level} - {self.amount} {self.currency}"
    
    def save(self, *args, **kwargs):
        """Ensure only one level is set."""
        levels = [self.project, self.parcel, self.plot]
        if sum(1 for level in levels if level) != 1:
            raise ValueError("Exactly one level (project, parcel, or plot) must be set")
        super().save(*args, **kwargs)


class ProjectBudget(models.Model):
    """
    Project budget with overrun alerts.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = models.OneToOneField(
        Project,
        on_delete=models.CASCADE,
        related_name="budget"
    )
    
    # Budget amounts by category
    budget_data = models.JSONField(default=dict, blank=True)  # {cost_code: amount}
    total_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Overrun thresholds
    overrun_threshold_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("10.00")  # 10% overrun triggers alert
    )
    overrun_alert_sent = models.BooleanField(default=False)
    overrun_alert_sent_at = models.DateTimeField(null=True, blank=True)
    
    # Approval for further commitments
    overrun_approval_required = models.BooleanField(default=False)
    overrun_approved = models.BooleanField(default=False)
    overrun_approved_at = models.DateTimeField(null=True, blank=True)
    overrun_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_budget_overruns"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_budgets"
    )
    
    class Meta:
        db_table = "project_budgets"
        app_label = "core"
    
    def __str__(self):
        return f"Budget for {self.project.name}"
    
    def get_total_spent(self):
        """Calculate total spent from cost ledger."""
        return self.project.cost_ledger_entries.aggregate(
            total=models.Sum("amount")
        )["total"] or Decimal("0")
    
    def get_overrun_percent(self):
        """Calculate overrun percentage."""
        spent = self.get_total_spent()
        if self.total_budget > 0:
            return ((spent - self.total_budget) / self.total_budget) * 100
        return Decimal("0")
    
    def check_overrun(self):
        """Check if budget overrun threshold is exceeded."""
        overrun_percent = self.get_overrun_percent()
        if overrun_percent >= self.overrun_threshold_percent:
            if not self.overrun_alert_sent:
                self.overrun_alert_sent = True
                from django.utils import timezone
                self.overrun_alert_sent_at = timezone.now()
                self.overrun_approval_required = True
                self.save()
                return True
        return False


class ProfitabilityReport(models.Model):
    """
    Profitability report per project, parcel, and plot.
    """
    
    REPORT_TYPES = [
        ("project", "Project"),
        ("parcel", "Parcel"),
        ("plot", "Plot"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    report_type = models.CharField(max_length=20, choices=REPORT_TYPES)
    
    # Level
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="profitability_reports",
        null=True,
        blank=True
    )
    parcel = models.ForeignKey(
        Parcel,
        on_delete=models.CASCADE,
        related_name="profitability_reports",
        null=True,
        blank=True
    )
    plot = models.ForeignKey(
        Plot,
        on_delete=models.CASCADE,
        related_name="profitability_reports",
        null=True,
        blank=True
    )
    
    # Financials
    total_revenue = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    total_costs = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    allocated_shared_costs = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    net_profit = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0")
    )
    profit_margin_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=Decimal("0")
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Report period
    period_start = models.DateField()
    period_end = models.DateField()
    
    # Metadata
    generated_at = models.DateTimeField(auto_now_add=True)
    generated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="generated_profitability_reports"
    )
    
    class Meta:
        db_table = "profitability_reports"
        indexes = [
            models.Index(fields=["report_type", "period_start", "period_end"]),
        ]
        app_label = "core"
    
    def __str__(self):
        level = self.plot or self.parcel or self.project
        return f"Profitability Report - {level} - {self.period_start} to {self.period_end}"
    
    def calculate_profitability(self):
        """Calculate profitability metrics."""
        # Calculate total costs (direct + allocated shared)
        self.total_costs = self._calculate_total_costs()
        
        # Calculate net profit
        self.net_profit = self.total_revenue - self.total_costs
        
        # Calculate profit margin
        if self.total_revenue > 0:
            self.profit_margin_percent = (self.net_profit / self.total_revenue) * 100
        else:
            self.profit_margin_percent = Decimal("0")
        
        self.save()
    
    def _calculate_total_costs(self):
        """Calculate total costs including allocated shared costs."""
        # Direct costs from cost ledger
        if self.plot:
            direct_costs = self.plot.cost_ledger_entries.aggregate(
                total=models.Sum("amount")
            )["total"] or Decimal("0")
        elif self.parcel:
            direct_costs = self.parcel.cost_ledger_entries.aggregate(
                total=models.Sum("amount")
            )["total"] or Decimal("0")
        else:
            direct_costs = self.project.cost_ledger_entries.aggregate(
                total=models.Sum("amount")
            )["total"] or Decimal("0")
        
        return direct_costs + self.allocated_shared_costs

