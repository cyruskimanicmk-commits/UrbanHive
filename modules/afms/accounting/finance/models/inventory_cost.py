"""
AFMS Inventory Register and Cost Ledger

Maintains inventory register and cost ledger by County, Locality, Parcel, Project, and Plot.
Tracks cost capitalization, allocation, and derecognition for profitability analysis.
"""

import uuid
from decimal import Decimal
from datetime import date
from django.db import models
from django.db.models import Sum, Q
from django.core.validators import MinValueValidator
from django.utils import timezone


class CostCodeCategory(models.TextChoices):
    """Categories of cost codes."""
    LAND_ACQUISITION = "land_acquisition", "Land Acquisition"
    SURVEY = "survey", "Survey & Planning"
    LEGAL = "legal", "Legal & Compliance"
    INFRASTRUCTURE = "infrastructure", "Infrastructure Development"
    MARKETING = "marketing", "Marketing & Sales"
    ADMINISTRATION = "administration", "Administration"
    FINANCE = "finance", "Finance Costs"
    OTHER = "other", "Other Costs"


class CostCode(models.Model):
    """
    Cost code for categorizing and tracking project costs.
    
    Used for cost capitalization and profitability analysis.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Identification
    code = models.CharField(max_length=20, unique=True, db_index=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=50, choices=CostCodeCategory.choices)
    
    # Hierarchy
    parent_code = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="children"
    )
    level = models.PositiveSmallIntegerField(default=1)
    
    # Capitalization rules
    is_capitalizable = models.BooleanField(default=True)
    capitalize_percentage = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("100.00")
    )
    
    # GL account mapping
    expense_account_id = models.UUIDField(null=True, blank=True)
    inventory_account_id = models.UUIDField(null=True, blank=True)
    cogs_account_id = models.UUIDField(null=True, blank=True)  # Cost of Goods Sold
    
    # Status
    is_active = models.BooleanField(default=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_cost_codes"
        ordering = ["code"]
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class InventoryRegisterStatus(models.TextChoices):
    """Status of inventory items."""
    ACTIVE = "active", "Active (In Inventory)"
    RESERVED = "reserved", "Reserved"
    SOLD = "sold", "Sold"
    WRITTEN_OFF = "written_off", "Written Off"


class InventoryRegister(models.Model):
    """
    Inventory register for plots.
    
    Tracks cost basis and status of each plot in inventory.
    Links to REMS entities via canonical IDs.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Location hierarchy (links to REMS)
    county_id = models.UUIDField(db_index=True)
    county_name = models.CharField(max_length=100)  # Denormalized for reporting
    
    locality_id = models.UUIDField(db_index=True)
    locality_name = models.CharField(max_length=100)
    
    parcel_id = models.UUIDField(db_index=True)
    parcel_name = models.CharField(max_length=100)
    
    project_id = models.UUIDField(db_index=True)
    project_name = models.CharField(max_length=100)
    
    plot_id = models.UUIDField(unique=True, db_index=True)
    plot_number = models.CharField(max_length=50)
    
    # Plot details
    size_sqm = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    plot_type = models.CharField(max_length=50, blank=True)
    
    # Cost basis
    acquisition_cost = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    development_cost = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    other_capitalized_cost = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    total_cost = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Valuation
    list_price = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True
    )
    selling_price = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True
    )
    
    # Status
    status = models.CharField(
        max_length=20, 
        choices=InventoryRegisterStatus.choices,
        default=InventoryRegisterStatus.ACTIVE
    )
    
    # Reservation/sale links
    deal_id = models.UUIDField(null=True, blank=True, db_index=True)
    customer_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Derecognition (when sold)
    derecognized_at = models.DateTimeField(null=True, blank=True)
    derecognition_journal_id = models.UUIDField(null=True, blank=True)
    transfer_document_pack_id = models.UUIDField(null=True, blank=True)
    
    # Cost of sales posted
    cost_of_sales_amount = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True
    )
    cost_of_sales_journal_id = models.UUIDField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_inventory_register"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["county_id", "locality_id"]),
            models.Index(fields=["project_id"]),
            models.Index(fields=["deal_id"]),
        ]
    
    def __str__(self):
        return f"{self.project_name} - {self.plot_number}"
    
    def recalculate_total_cost(self):
        """Recalculate total cost from all cost entries."""
        entries = CostLedgerEntry.objects.filter(
            inventory_item=self,
            is_posted=True,
            is_reversed=False
        )
        total = entries.aggregate(total=Sum('capitalized_amount'))['total'] or Decimal("0")
        self.total_cost = total
        self.save(update_fields=['total_cost', 'updated_at'])
        return self.total_cost
    
    @property
    def gross_margin(self) -> Decimal:
        """Calculate gross margin if sold."""
        if self.selling_price and self.total_cost:
            return self.selling_price - self.total_cost
        return Decimal("0")
    
    @property
    def gross_margin_percentage(self) -> Decimal:
        """Calculate gross margin percentage."""
        if self.selling_price and self.selling_price > 0:
            return (self.gross_margin / self.selling_price) * 100
        return Decimal("0")


class CostLedgerEntry(models.Model):
    """
    Individual cost entry in the cost ledger.
    
    Tracks costs capitalized to inventory items.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Inventory item
    inventory_item = models.ForeignKey(
        InventoryRegister,
        on_delete=models.PROTECT,
        related_name="cost_entries"
    )
    
    # Cost code
    cost_code = models.ForeignKey(
        CostCode,
        on_delete=models.PROTECT,
        related_name="ledger_entries"
    )
    
    # Entry details
    entry_number = models.CharField(max_length=50, unique=True, db_index=True)
    entry_date = models.DateField()
    description = models.TextField()
    
    # Amounts
    gross_amount = models.DecimalField(max_digits=18, decimal_places=2)
    capitalized_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    capitalized_amount = models.DecimalField(max_digits=18, decimal_places=2)
    expensed_amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3, default="KES")
    
    # Source document
    source_type = models.CharField(max_length=50)  # supplier_invoice, journal, allocation
    source_id = models.UUIDField(null=True, blank=True, db_index=True)
    source_reference = models.CharField(max_length=100, blank=True)
    
    # Allocation (if cost was allocated from project level)
    is_allocation = models.BooleanField(default=False)
    allocation_batch_id = models.UUIDField(null=True, blank=True)
    allocation_rule_id = models.UUIDField(null=True, blank=True)
    
    # Journal link
    journal_entry_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Period
    accounting_period = models.CharField(max_length=7, db_index=True)
    
    # Status
    is_posted = models.BooleanField(default=False)
    posted_at = models.DateTimeField(null=True, blank=True)
    posted_by = models.UUIDField(null=True, blank=True)
    
    # Reversal
    is_reversed = models.BooleanField(default=False)
    reversed_at = models.DateTimeField(null=True, blank=True)
    reversed_by = models.UUIDField(null=True, blank=True)
    reversal_entry_id = models.UUIDField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_cost_ledger_entries"
        ordering = ["-entry_date", "-created_at"]
        indexes = [
            models.Index(fields=["inventory_item", "entry_date"]),
            models.Index(fields=["cost_code"]),
            models.Index(fields=["accounting_period"]),
            models.Index(fields=["is_posted"]),
        ]
    
    def __str__(self):
        return f"{self.entry_number} - {self.capitalized_amount}"
    
    def save(self, *args, **kwargs):
        if not self.entry_number:
            self.entry_number = f"CLE-{uuid.uuid4().hex[:10].upper()}"
        
        # Calculate capitalized vs expensed
        if self.capitalized_percentage and self.gross_amount:
            self.capitalized_amount = (
                self.gross_amount * self.capitalized_percentage / Decimal("100")
            )
            self.expensed_amount = self.gross_amount - self.capitalized_amount
        
        super().save(*args, **kwargs)


class CostAllocationRule(models.Model):
    """
    Rule for allocating project-level costs to plots.
    
    Supports various allocation bases: area, value, count, custom.
    """
    
    class AllocationBasis(models.TextChoices):
        AREA = "area", "Plot Area (sqm)"
        VALUE = "value", "Plot List Price"
        EQUAL = "equal", "Equal Split"
        CUSTOM = "custom", "Custom Percentages"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Rule identification
    rule_code = models.CharField(max_length=20, unique=True)
    rule_name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    # Scope
    project_id = models.UUIDField(null=True, blank=True, db_index=True)  # If null, applies to all
    cost_code = models.ForeignKey(
        CostCode,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )  # If null, applies to all cost codes
    
    # Allocation basis
    allocation_basis = models.CharField(
        max_length=20, choices=AllocationBasis.choices, default=AllocationBasis.AREA
    )
    
    # Custom percentages (for custom basis)
    custom_allocations = models.JSONField(default=dict)  # {plot_id: percentage}
    
    # Status
    is_active = models.BooleanField(default=True)
    effective_from = models.DateField()
    effective_to = models.DateField(null=True, blank=True)
    
    # Approval
    requires_approval = models.BooleanField(default=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.UUIDField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_cost_allocation_rules"
    
    def __str__(self):
        return f"{self.rule_code} - {self.rule_name}"


class CostAllocationBatch(models.Model):
    """
    Batch execution of cost allocation.
    
    Tracks allocation runs for audit.
    """
    
    class BatchStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        RUNNING = "running", "Running"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"
        REVERSED = "reversed", "Reversed"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Batch identification
    batch_number = models.CharField(max_length=50, unique=True, db_index=True)
    description = models.TextField(blank=True)
    
    # Allocation rule
    allocation_rule = models.ForeignKey(
        CostAllocationRule,
        on_delete=models.PROTECT,
        related_name="batches"
    )
    
    # Scope
    project_id = models.UUIDField(db_index=True)
    accounting_period = models.CharField(max_length=7)
    
    # Amounts
    total_amount = models.DecimalField(max_digits=18, decimal_places=2)
    allocated_amount = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Counts
    plot_count = models.PositiveIntegerField(default=0)
    entries_created = models.PositiveIntegerField(default=0)
    
    # Source
    source_cost_entry_id = models.UUIDField(null=True, blank=True)
    source_journal_id = models.UUIDField(null=True, blank=True)
    
    # Status
    status = models.CharField(
        max_length=20, choices=BatchStatus.choices, default=BatchStatus.PENDING
    )
    
    # Execution
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    
    # Approval
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.UUIDField(null=True, blank=True)
    
    # Reversal
    reversed_at = models.DateTimeField(null=True, blank=True)
    reversed_by = models.UUIDField(null=True, blank=True)
    reversal_reason = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_cost_allocation_batches"
        ordering = ["-created_at"]
    
    def __str__(self):
        return f"{self.batch_number} - {self.total_amount}"


class ProjectProfitability(models.Model):
    """
    Project profitability summary.
    
    Aggregated for reporting, reconciles to GL.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Project
    project_id = models.UUIDField(db_index=True)
    project_name = models.CharField(max_length=255)
    
    # Location
    county_id = models.UUIDField()
    county_name = models.CharField(max_length=100)
    locality_id = models.UUIDField()
    locality_name = models.CharField(max_length=100)
    parcel_id = models.UUIDField()
    parcel_name = models.CharField(max_length=100)
    
    # Period
    as_of_date = models.DateField()
    accounting_period = models.CharField(max_length=7)
    
    # Inventory
    total_plots = models.PositiveIntegerField(default=0)
    plots_available = models.PositiveIntegerField(default=0)
    plots_reserved = models.PositiveIntegerField(default=0)
    plots_sold = models.PositiveIntegerField(default=0)
    
    # Revenue
    total_revenue = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    receipts_collected = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    outstanding_receivables = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    
    # Costs
    total_cost = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    land_acquisition_cost = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    development_cost = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    marketing_cost = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    other_cost = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    
    # Cost of sales
    cost_of_sales = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    remaining_inventory_cost = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    
    # Profit metrics
    gross_profit = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    gross_margin_percentage = models.DecimalField(
        max_digits=8, decimal_places=4, default=Decimal("0")
    )
    
    # Currency
    currency = models.CharField(max_length=3, default="KES")
    
    # GL reconciliation
    gl_reconciled = models.BooleanField(default=False)
    gl_variance = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    reconciled_at = models.DateTimeField(null=True, blank=True)
    reconciled_by = models.UUIDField(null=True, blank=True)
    
    # Metadata
    generated_at = models.DateTimeField(auto_now_add=True)
    generated_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_project_profitability"
        unique_together = ["project_id", "accounting_period"]
        ordering = ["-as_of_date"]
    
    def __str__(self):
        return f"{self.project_name} - {self.accounting_period}"
    
    def calculate_margins(self):
        """Calculate profit margins."""
        self.gross_profit = self.total_revenue - self.cost_of_sales
        if self.total_revenue > 0:
            self.gross_margin_percentage = (
                self.gross_profit / self.total_revenue * 100
            )
        self.save()









