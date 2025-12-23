"""
AFMS Subledger Models

Customer and Vendor subledgers that reconcile to the General Ledger.
These provide detailed transaction history per party while the GL maintains control totals.
"""

import uuid
from decimal import Decimal
from django.db import models
from django.db.models import Sum, Q
from django.core.validators import MinValueValidator
from django.utils import timezone
from datetime import date, timedelta


class SubledgerType(models.TextChoices):
    """Types of subledgers."""
    CUSTOMER = "customer", "Customer (Accounts Receivable)"
    VENDOR = "vendor", "Vendor (Accounts Payable)"


class SubledgerAccount(models.Model):
    """
    Subledger account for a customer or vendor.
    
    Links to the Party model in REMS via canonical party_id.
    Maintains running balance that must reconcile to GL control account.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Link to canonical party
    party_id = models.UUIDField(unique=True, db_index=True)
    party_type = models.CharField(max_length=20, choices=SubledgerType.choices)
    
    # Account details
    account_number = models.CharField(max_length=50, unique=True, db_index=True)
    account_name = models.CharField(max_length=255)
    
    # Contact info (denormalized for statements)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    address_line1 = models.CharField(max_length=255, blank=True)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    
    # Tax info
    kra_pin = models.CharField(max_length=20, blank=True, db_index=True)
    
    # GL control account link
    gl_control_account_id = models.UUIDField(null=True, blank=True)
    
    # Status
    is_active = models.BooleanField(default=True)
    credit_limit = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    
    # Running balances (updated by triggers/signals)
    balance = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0")
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_subledger_accounts"
        indexes = [
            models.Index(fields=["party_id"]),
            models.Index(fields=["party_type"]),
            models.Index(fields=["account_number"]),
            models.Index(fields=["is_active"]),
        ]
    
    def __str__(self):
        return f"{self.account_number} - {self.account_name}"
    
    def recalculate_balance(self):
        """Recalculate balance from all entries."""
        entries = SubledgerEntry.objects.filter(
            subledger_account=self,
            is_posted=True
        )
        debit_sum = entries.aggregate(total=Sum('debit_amount'))['total'] or Decimal("0")
        credit_sum = entries.aggregate(total=Sum('credit_amount'))['total'] or Decimal("0")
        
        if self.party_type == SubledgerType.CUSTOMER:
            # AR: Debit increases, Credit decreases
            self.balance = debit_sum - credit_sum
        else:
            # AP: Credit increases, Debit decreases
            self.balance = credit_sum - debit_sum
        
        self.save(update_fields=['balance', 'updated_at'])
        return self.balance
    
    def get_aging(self, as_of_date: date = None) -> dict:
        """Get aging buckets for this account."""
        if as_of_date is None:
            as_of_date = date.today()
        
        open_entries = SubledgerEntry.objects.filter(
            subledger_account=self,
            is_posted=True,
            is_cleared=False
        )
        
        aging = {
            'current': Decimal("0"),  # 0-30 days
            '30_days': Decimal("0"),  # 31-60 days
            '60_days': Decimal("0"),  # 61-90 days
            '90_days': Decimal("0"),  # 91-120 days
            '120_plus': Decimal("0"),  # 120+ days
        }
        
        for entry in open_entries:
            days = (as_of_date - entry.transaction_date.date()).days
            amount = entry.debit_amount - entry.credit_amount if self.party_type == SubledgerType.CUSTOMER else entry.credit_amount - entry.debit_amount
            
            if days <= 30:
                aging['current'] += amount
            elif days <= 60:
                aging['30_days'] += amount
            elif days <= 90:
                aging['60_days'] += amount
            elif days <= 120:
                aging['90_days'] += amount
            else:
                aging['120_plus'] += amount
        
        aging['total'] = sum(aging.values())
        return aging


class SubledgerEntryType(models.TextChoices):
    """Types of subledger entries."""
    INVOICE = "invoice", "Invoice"
    CREDIT_NOTE = "credit_note", "Credit Note"
    RECEIPT = "receipt", "Receipt"
    PAYMENT = "payment", "Payment"
    REFUND = "refund", "Refund"
    ADJUSTMENT = "adjustment", "Adjustment"
    ALLOCATION = "allocation", "Allocation"
    WRITE_OFF = "write_off", "Write Off"
    OPENING = "opening", "Opening Balance"


class SubledgerEntry(models.Model):
    """
    Individual entry in a subledger account.
    
    Every entry must link to a posted journal entry for GL reconciliation.
    Entries are immutable once posted - corrections via reversals.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Subledger account
    subledger_account = models.ForeignKey(
        SubledgerAccount,
        on_delete=models.PROTECT,
        related_name="entries"
    )
    
    # Entry details
    entry_number = models.CharField(max_length=50, unique=True, db_index=True)
    entry_type = models.CharField(max_length=20, choices=SubledgerEntryType.choices)
    transaction_date = models.DateTimeField()
    
    # Amounts
    debit_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    credit_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Description
    description = models.TextField()
    
    # References
    source_document_type = models.CharField(max_length=50, blank=True)  # invoice, receipt, etc.
    source_document_id = models.UUIDField(null=True, blank=True, db_index=True)
    source_document_number = models.CharField(max_length=50, blank=True, db_index=True)
    
    # Journal link (required for GL reconciliation)
    journal_entry_id = models.UUIDField(null=True, blank=True, db_index=True)
    journal_line_id = models.UUIDField(null=True, blank=True)
    
    # Deal link (for customer subledger)
    deal_id = models.UUIDField(null=True, blank=True, db_index=True)
    schedule_line_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Period
    accounting_period = models.CharField(max_length=7, db_index=True)  # YYYY-MM
    
    # Status
    is_posted = models.BooleanField(default=False)
    posted_at = models.DateTimeField(null=True, blank=True)
    posted_by = models.UUIDField(null=True, blank=True)
    
    # Clearing (for matching receivables to receipts)
    is_cleared = models.BooleanField(default=False)
    cleared_at = models.DateTimeField(null=True, blank=True)
    cleared_by_entry_id = models.UUIDField(null=True, blank=True)
    
    # Reversal
    is_reversal = models.BooleanField(default=False)
    reversed_entry_id = models.UUIDField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_subledger_entries"
        ordering = ["-transaction_date", "-created_at"]
        indexes = [
            models.Index(fields=["subledger_account", "transaction_date"]),
            models.Index(fields=["entry_type"]),
            models.Index(fields=["accounting_period"]),
            models.Index(fields=["is_posted"]),
            models.Index(fields=["is_cleared"]),
            models.Index(fields=["deal_id"]),
            models.Index(fields=["journal_entry_id"]),
        ]
        constraints = [
            models.CheckConstraint(
                check=~(Q(debit_amount__gt=0) & Q(credit_amount__gt=0)),
                name="subledger_entry_single_sided"
            ),
        ]
    
    def __str__(self):
        return f"{self.entry_number} - {self.description[:50]}"
    
    def save(self, *args, **kwargs):
        if not self.entry_number:
            prefix = "SLE" if self.subledger_account.party_type == SubledgerType.CUSTOMER else "SLV"
            self.entry_number = f"{prefix}-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)
    
    @property
    def net_amount(self) -> Decimal:
        """Net amount (debit - credit)."""
        return self.debit_amount - self.credit_amount


class SubledgerReconciliation(models.Model):
    """
    Daily reconciliation of subledger to GL control account.
    
    Required: Daily reconciliation with variance checks.
    Blocks period close if unreconciled.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Reconciliation date
    reconciliation_date = models.DateField(db_index=True)
    subledger_type = models.CharField(max_length=20, choices=SubledgerType.choices)
    
    # Subledger totals
    subledger_debit_total = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    subledger_credit_total = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    subledger_balance = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    
    # GL control account totals
    gl_debit_total = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    gl_credit_total = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    gl_balance = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    
    # Variance
    variance = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    variance_explanation = models.TextField(blank=True)
    
    # Status
    is_reconciled = models.BooleanField(default=False)
    reconciled_at = models.DateTimeField(null=True, blank=True)
    reconciled_by = models.UUIDField(null=True, blank=True)
    
    # Approval (required if variance exists)
    is_approved = models.BooleanField(default=False)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.UUIDField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_subledger_reconciliations"
        unique_together = ["reconciliation_date", "subledger_type"]
        indexes = [
            models.Index(fields=["reconciliation_date"]),
            models.Index(fields=["is_reconciled"]),
        ]
    
    def __str__(self):
        return f"Reconciliation {self.subledger_type} - {self.reconciliation_date}"
    
    def calculate_variance(self):
        """Calculate variance between subledger and GL."""
        self.subledger_balance = self.subledger_debit_total - self.subledger_credit_total
        self.gl_balance = self.gl_debit_total - self.gl_credit_total
        self.variance = self.subledger_balance - self.gl_balance
        return self.variance


class CustomerStatement(models.Model):
    """
    Generated customer statement for a period.
    
    Stored for audit and reprint purposes.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Customer
    subledger_account = models.ForeignKey(
        SubledgerAccount,
        on_delete=models.PROTECT,
        related_name="statements"
    )
    
    # Period
    statement_date = models.DateField()
    period_start = models.DateField()
    period_end = models.DateField()
    
    # Balances
    opening_balance = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0")
    )
    total_debits = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0")
    )
    total_credits = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0")
    )
    closing_balance = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0")
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Aging at statement date
    aging_current = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    aging_30_days = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    aging_60_days = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    aging_90_days = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    aging_120_plus = models.DecimalField(max_digits=15, decimal_places=2, default=Decimal("0"))
    
    # Content
    statement_lines = models.JSONField(default=list)  # List of entry details
    
    # Generated document
    pdf_file_path = models.CharField(max_length=500, blank=True)
    excel_file_path = models.CharField(max_length=500, blank=True)
    
    # Delivery
    sent_at = models.DateTimeField(null=True, blank=True)
    sent_to_email = models.EmailField(blank=True)
    sent_by = models.UUIDField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_customer_statements"
        ordering = ["-statement_date"]
        indexes = [
            models.Index(fields=["subledger_account", "statement_date"]),
        ]
    
    def __str__(self):
        return f"Statement {self.subledger_account.account_number} - {self.statement_date}"









