"""
AFMS Cashbook Models

First-class books for each bank account, M-Pesa ledger, and payment gateway settlement.
Stores statement lines with matching engine for reconciliation.
"""

import uuid
import hashlib
from decimal import Decimal
from django.db import models
from django.db.models import Sum
from django.core.validators import MinValueValidator
from django.utils import timezone


class CashbookType(models.TextChoices):
    """Types of cashbooks."""
    BANK = "bank", "Bank Account"
    MPESA = "mpesa", "M-Pesa"
    MOBILE_MONEY = "mobile_money", "Other Mobile Money"
    GATEWAY = "gateway", "Payment Gateway"
    PETTY_CASH = "petty_cash", "Petty Cash"


class CashbookStatus(models.TextChoices):
    """Status of a cashbook."""
    ACTIVE = "active", "Active"
    SUSPENDED = "suspended", "Suspended"
    CLOSED = "closed", "Closed"


class Cashbook(models.Model):
    """
    First-class book for a cash/bank/payment account.
    
    Each cashbook corresponds to one:
    - Bank account (KCB, Equity, etc.)
    - M-Pesa till or paybill
    - Payment gateway settlement account (Flutterwave, etc.)
    - Petty cash box
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Identification
    book_code = models.CharField(max_length=20, unique=True, db_index=True)
    book_name = models.CharField(max_length=255)
    book_type = models.CharField(max_length=20, choices=CashbookType.choices)
    
    # Bank details (for bank type)
    bank_name = models.CharField(max_length=100, blank=True)
    bank_code = models.CharField(max_length=20, blank=True)
    branch_name = models.CharField(max_length=100, blank=True)
    branch_code = models.CharField(max_length=20, blank=True)
    account_number = models.CharField(max_length=50, blank=True, db_index=True)
    swift_code = models.CharField(max_length=20, blank=True)
    
    # M-Pesa details (for mpesa type)
    mpesa_shortcode = models.CharField(max_length=20, blank=True, db_index=True)
    mpesa_type = models.CharField(max_length=20, blank=True)  # paybill, till
    
    # Gateway details (for gateway type)
    gateway_provider = models.CharField(max_length=50, blank=True)  # flutterwave, paystack
    gateway_account_id = models.CharField(max_length=100, blank=True)
    
    # Currency
    currency = models.CharField(max_length=3, default="KES")
    
    # GL account link
    gl_account_id = models.UUIDField(null=True, blank=True)
    
    # Running balance
    book_balance = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    last_statement_balance = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    last_statement_date = models.DateField(null=True, blank=True)
    
    # Status
    status = models.CharField(
        max_length=20, choices=CashbookStatus.choices, default=CashbookStatus.ACTIVE
    )
    
    # Connector info
    connector_version = models.CharField(max_length=20, default="v1")
    last_sync_at = models.DateTimeField(null=True, blank=True)
    sync_enabled = models.BooleanField(default=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_cashbooks"
        indexes = [
            models.Index(fields=["book_type"]),
            models.Index(fields=["status"]),
            models.Index(fields=["account_number"]),
            models.Index(fields=["mpesa_shortcode"]),
        ]
    
    def __str__(self):
        return f"{self.book_code} - {self.book_name}"
    
    def recalculate_balance(self):
        """Recalculate book balance from all entries."""
        entries = CashbookEntry.objects.filter(cashbook=self, is_posted=True)
        total = entries.aggregate(
            receipts=Sum('receipt_amount'),
            payments=Sum('payment_amount')
        )
        receipts = total['receipts'] or Decimal("0")
        payments = total['payments'] or Decimal("0")
        self.book_balance = receipts - payments
        self.save(update_fields=['book_balance', 'updated_at'])
        return self.book_balance


class CashbookEntry(models.Model):
    """
    Entry in a cashbook.
    
    Every cash movement is recorded here.
    Entries link to journal entries for GL posting.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Cashbook
    cashbook = models.ForeignKey(
        Cashbook,
        on_delete=models.PROTECT,
        related_name="entries"
    )
    
    # Entry details
    entry_number = models.CharField(max_length=50, unique=True, db_index=True)
    entry_date = models.DateTimeField()
    value_date = models.DateField()  # When funds are available
    
    # Amounts (one will be zero)
    receipt_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    payment_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Description
    description = models.TextField()
    narration = models.CharField(max_length=255, blank=True)
    
    # Counterparty
    counterparty_name = models.CharField(max_length=255, blank=True)
    counterparty_account = models.CharField(max_length=50, blank=True)
    counterparty_reference = models.CharField(max_length=100, blank=True, db_index=True)
    
    # References
    source_document_type = models.CharField(max_length=50, blank=True)
    source_document_id = models.UUIDField(null=True, blank=True, db_index=True)
    source_document_number = models.CharField(max_length=50, blank=True)
    
    # Journal link
    journal_entry_id = models.UUIDField(null=True, blank=True, db_index=True)
    journal_line_id = models.UUIDField(null=True, blank=True)
    
    # Deal/customer link
    deal_id = models.UUIDField(null=True, blank=True, db_index=True)
    party_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Period
    accounting_period = models.CharField(max_length=7, db_index=True)
    
    # Status
    is_posted = models.BooleanField(default=False)
    posted_at = models.DateTimeField(null=True, blank=True)
    posted_by = models.UUIDField(null=True, blank=True)
    
    # Reconciliation
    is_reconciled = models.BooleanField(default=False)
    reconciled_at = models.DateTimeField(null=True, blank=True)
    reconciled_by = models.UUIDField(null=True, blank=True)
    statement_line_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_cashbook_entries"
        ordering = ["-entry_date", "-created_at"]
        indexes = [
            models.Index(fields=["cashbook", "entry_date"]),
            models.Index(fields=["accounting_period"]),
            models.Index(fields=["is_posted"]),
            models.Index(fields=["is_reconciled"]),
            models.Index(fields=["deal_id"]),
        ]
    
    def __str__(self):
        amount = self.receipt_amount if self.receipt_amount > 0 else -self.payment_amount
        return f"{self.entry_number} - {amount} {self.currency}"
    
    def save(self, *args, **kwargs):
        if not self.entry_number:
            self.entry_number = f"CB-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)


class StatementLineStatus(models.TextChoices):
    """Status of a statement line."""
    PENDING = "pending", "Pending"
    MATCHED = "matched", "Matched"
    PARTIALLY_MATCHED = "partially_matched", "Partially Matched"
    EXCEPTION = "exception", "Exception"
    WRITTEN_OFF = "written_off", "Written Off"


class StatementLine(models.Model):
    """
    Normalized statement line from bank, M-Pesa, or gateway settlement.
    
    Stores external transaction data for matching and reconciliation.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Cashbook
    cashbook = models.ForeignKey(
        Cashbook,
        on_delete=models.PROTECT,
        related_name="statement_lines"
    )
    
    # External reference
    external_reference = models.CharField(max_length=100, db_index=True)
    external_transaction_id = models.CharField(max_length=100, db_index=True)
    
    # Transaction details
    transaction_date = models.DateTimeField()
    value_date = models.DateField()
    
    # Amounts
    amount = models.DecimalField(max_digits=15, decimal_places=2)  # Positive = credit, Negative = debit
    fee_amount = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0")
    )
    net_amount = models.DecimalField(max_digits=15, decimal_places=2)
    currency = models.CharField(max_length=3, default="KES")
    
    # Description from source
    description = models.TextField()
    transaction_type = models.CharField(max_length=50, blank=True)  # transfer, payment, withdrawal
    
    # Payer/payee info
    counterparty_name = models.CharField(max_length=255, blank=True)
    counterparty_phone = models.CharField(max_length=20, blank=True, db_index=True)
    counterparty_account = models.CharField(max_length=50, blank=True)
    counterparty_reference = models.CharField(max_length=100, blank=True, db_index=True)
    
    # Raw data
    raw_payload = models.JSONField(default=dict)
    raw_payload_hash = models.CharField(max_length=64, db_index=True)
    
    # Source metadata
    connector_version = models.CharField(max_length=20, default="v1")
    processor_version = models.CharField(max_length=20, default="v1")
    imported_at = models.DateTimeField(auto_now_add=True)
    
    # Settlement info (for gateway transactions)
    settlement_batch_id = models.UUIDField(null=True, blank=True, db_index=True)
    settled_at = models.DateTimeField(null=True, blank=True)
    
    # Matching status
    status = models.CharField(
        max_length=20, choices=StatementLineStatus.choices, default=StatementLineStatus.PENDING
    )
    
    # Matched to
    matched_schedule_line_id = models.UUIDField(null=True, blank=True, db_index=True)
    matched_invoice_id = models.UUIDField(null=True, blank=True, db_index=True)
    matched_receipt_id = models.UUIDField(null=True, blank=True, db_index=True)
    matched_cashbook_entry_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Match quality
    match_confidence = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    match_method = models.CharField(max_length=50, blank=True)  # auto, manual, reference
    match_reasons = models.JSONField(default=list)
    
    # Approval (for exceptions and high-value matches)
    requires_approval = models.BooleanField(default=False)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.UUIDField(null=True, blank=True)
    approval_step_up = models.BooleanField(default=False)  # Required step-up auth
    
    # Exception handling
    exception_reason = models.CharField(max_length=255, blank=True)
    exception_notes = models.TextField(blank=True)
    exception_escalated_at = models.DateTimeField(null=True, blank=True)
    exception_resolved_at = models.DateTimeField(null=True, blank=True)
    exception_resolved_by = models.UUIDField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_statement_lines"
        ordering = ["-transaction_date"]
        indexes = [
            models.Index(fields=["cashbook", "transaction_date"]),
            models.Index(fields=["external_reference"]),
            models.Index(fields=["external_transaction_id"]),
            models.Index(fields=["status"]),
            models.Index(fields=["counterparty_phone"]),
            models.Index(fields=["counterparty_reference"]),
            models.Index(fields=["settlement_batch_id"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["cashbook", "external_transaction_id"],
                name="unique_statement_line_per_cashbook"
            ),
        ]
    
    def __str__(self):
        return f"{self.external_reference} - {self.amount} {self.currency}"
    
    def compute_payload_hash(self):
        """Compute hash of raw payload for integrity checking."""
        import json
        payload_str = json.dumps(self.raw_payload, sort_keys=True)
        return hashlib.sha256(payload_str.encode()).hexdigest()
    
    def save(self, *args, **kwargs):
        if not self.raw_payload_hash:
            self.raw_payload_hash = self.compute_payload_hash()
        if self.net_amount is None:
            self.net_amount = self.amount - abs(self.fee_amount)
        super().save(*args, **kwargs)


class SettlementBatch(models.Model):
    """
    Settlement batch from payment gateway.
    
    Contains multiple statement lines for a settlement period.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Cashbook
    cashbook = models.ForeignKey(
        Cashbook,
        on_delete=models.PROTECT,
        related_name="settlement_batches"
    )
    
    # Settlement details
    batch_reference = models.CharField(max_length=100, unique=True, db_index=True)
    provider_code = models.CharField(max_length=50)
    
    # Period
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    
    # Amounts
    total_gross = models.DecimalField(max_digits=18, decimal_places=2)
    total_fees = models.DecimalField(max_digits=18, decimal_places=2)
    total_net = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3, default="KES")
    
    # Transaction counts
    transaction_count = models.PositiveIntegerField(default=0)
    matched_count = models.PositiveIntegerField(default=0)
    exception_count = models.PositiveIntegerField(default=0)
    
    # Raw data
    raw_payload = models.JSONField(default=dict)
    raw_payload_hash = models.CharField(max_length=64)
    
    # Status
    is_reconciled = models.BooleanField(default=False)
    reconciled_at = models.DateTimeField(null=True, blank=True)
    reconciled_by = models.UUIDField(null=True, blank=True)
    
    # Variance
    expected_net = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True
    )
    actual_net = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True
    )
    variance = models.DecimalField(
        max_digits=18, decimal_places=2, null=True, blank=True
    )
    
    # Metadata
    received_at = models.DateTimeField(auto_now_add=True)
    connector_version = models.CharField(max_length=20, default="v1")
    
    class Meta:
        db_table = "afms_settlement_batches"
        ordering = ["-period_end"]
        indexes = [
            models.Index(fields=["cashbook", "period_end"]),
            models.Index(fields=["batch_reference"]),
            models.Index(fields=["is_reconciled"]),
        ]
    
    def __str__(self):
        return f"{self.batch_reference} - {self.total_net} {self.currency}"


class GatewayFeeTracking(models.Model):
    """
    Tracks gateway fees for revenue recognition and cost analysis.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Link to statement line
    statement_line = models.OneToOneField(
        StatementLine,
        on_delete=models.CASCADE,
        related_name="fee_tracking"
    )
    
    # Fee breakdown
    gross_amount = models.DecimalField(max_digits=15, decimal_places=2)
    gateway_fee = models.DecimalField(max_digits=15, decimal_places=2)
    gateway_fee_percentage = models.DecimalField(max_digits=5, decimal_places=4)
    
    # Additional fees
    chargeback_fee = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0")
    )
    refund_fee = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0")
    )
    other_fees = models.DecimalField(
        max_digits=15, decimal_places=2, default=Decimal("0")
    )
    
    total_fees = models.DecimalField(max_digits=15, decimal_places=2)
    net_amount = models.DecimalField(max_digits=15, decimal_places=2)
    currency = models.CharField(max_length=3, default="KES")
    
    # Journal posted
    fee_journal_entry_id = models.UUIDField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "afms_gateway_fee_tracking"
    
    def __str__(self):
        return f"Fees for {self.statement_line.external_reference}"


class CashbookReconciliation(models.Model):
    """
    Cashbook reconciliation session.
    
    Tracks reconciliation of book balance to statement balance.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Cashbook
    cashbook = models.ForeignKey(
        Cashbook,
        on_delete=models.PROTECT,
        related_name="reconciliations"
    )
    
    # Period
    reconciliation_date = models.DateField()
    period_start = models.DateField()
    period_end = models.DateField()
    
    # Balances
    statement_opening_balance = models.DecimalField(
        max_digits=18, decimal_places=2
    )
    statement_closing_balance = models.DecimalField(
        max_digits=18, decimal_places=2
    )
    
    book_opening_balance = models.DecimalField(
        max_digits=18, decimal_places=2
    )
    book_closing_balance = models.DecimalField(
        max_digits=18, decimal_places=2
    )
    
    # Reconciling items
    deposits_in_transit = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    outstanding_cheques = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    bank_charges_not_recorded = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    interest_not_recorded = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    other_adjustments = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    
    # Adjusted balances
    adjusted_statement_balance = models.DecimalField(
        max_digits=18, decimal_places=2
    )
    adjusted_book_balance = models.DecimalField(
        max_digits=18, decimal_places=2
    )
    
    # Variance
    variance = models.DecimalField(
        max_digits=18, decimal_places=2, default=Decimal("0")
    )
    variance_explanation = models.TextField(blank=True)
    
    # Status
    is_balanced = models.BooleanField(default=False)
    is_approved = models.BooleanField(default=False)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.UUIDField(null=True, blank=True)
    
    # Reconciling items detail
    reconciling_items = models.JSONField(default=list)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_cashbook_reconciliations"
        unique_together = ["cashbook", "reconciliation_date"]
        ordering = ["-reconciliation_date"]
    
    def __str__(self):
        return f"{self.cashbook.book_code} - {self.reconciliation_date}"
    
    def calculate_adjusted_balances(self):
        """Calculate adjusted balances."""
        self.adjusted_statement_balance = (
            self.statement_closing_balance
            + self.deposits_in_transit
            - self.outstanding_cheques
        )
        
        self.adjusted_book_balance = (
            self.book_closing_balance
            + self.bank_charges_not_recorded
            + self.interest_not_recorded
            + self.other_adjustments
        )
        
        self.variance = self.adjusted_statement_balance - self.adjusted_book_balance
        self.is_balanced = abs(self.variance) < Decimal("0.01")
        
        return self.is_balanced









