"""
Finance, controls, and receipting rules.
"""
import uuid
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from django.conf import settings


class Receipt(models.Model):
    """
    Immutable receipt - once posted, corrections must use reversals.
    """
    
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("posted", "Posted"),
        ("reversed", "Reversed"),
    ]
    
    PAYMENT_METHODS = [
        ("mpesa", "M-Pesa"),
        ("bank", "Bank Transfer"),
        ("cash", "Cash"),
        ("mobile_money", "Mobile Money"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    receipt_number = models.CharField(max_length=50, unique=True, db_index=True)
    
    # Customer
    customer = models.ForeignKey(
        "core.Party",
        on_delete=models.PROTECT,
        related_name="receipts"
    )
    
    # Payment details
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    
    # Reference numbers
    mpesa_receipt = models.CharField(max_length=50, blank=True)
    bank_reference = models.CharField(max_length=100, blank=True)
    transaction_id = models.CharField(max_length=100, blank=True, db_index=True)
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")
    posted_at = models.DateTimeField(null=True, blank=True)
    posted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="posted_receipts"
    )
    
    # Reversal
    is_reversal = models.BooleanField(default=False)
    reversed_receipt = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversals"
    )
    reversal_reason = models.CharField(max_length=255, blank=True)
    reversal_reason_code = models.CharField(max_length=50, blank=True)
    
    # Payment clearance
    is_cleared = models.BooleanField(default=False)
    cleared_at = models.DateTimeField(null=True, blank=True)
    cleared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cleared_receipts"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_receipts"
    )
    
    class Meta:
        db_table = "receipts"
        indexes = [
            models.Index(fields=["receipt_number"]),
            models.Index(fields=["status"]),
            models.Index(fields=["transaction_id"]),
            models.Index(fields=["is_cleared"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Receipt {self.receipt_number} - {self.amount} {self.currency}"
    
    def save(self, *args, **kwargs):
        """Auto-generate receipt number."""
        if not self.receipt_number:
            self.receipt_number = f"RCP-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)
    
    def post(self, user):
        """Post receipt (immutable once posted)."""
        if self.status != "draft":
            raise ValueError("Only draft receipts can be posted")
        
        self.status = "posted"
        self.posted_at = timezone.now()
        self.posted_by = user
        self.save()
    
    def reverse(self, reason, reason_code, user):
        """Reverse receipt with reason code."""
        if self.status != "posted":
            raise ValueError("Only posted receipts can be reversed")
        
        # Create reversal receipt
        reversal = Receipt.objects.create(
            customer=self.customer,
            amount=self.amount,
            currency=self.currency,
            payment_method=self.payment_method,
            is_reversal=True,
            reversed_receipt=self,
            reversal_reason=reason,
            reversal_reason_code=reason_code,
            status="posted",
            posted_at=timezone.now(),
            posted_by=user
        )
        
        self.status = "reversed"
        self.save()
        
        return reversal
    
    def mark_cleared(self, user):
        """Mark payment as cleared (Finance only)."""
        self.is_cleared = True
        self.cleared_at = timezone.now()
        self.cleared_by = user
        self.save()


class PaymentSchedule(models.Model):
    """
    Payment schedule for reservations.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reservation = models.OneToOneField(
        "core.Reservation",
        on_delete=models.CASCADE,
        related_name="payment_schedule"
    )
    
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "payment_schedules"
        app_label = "core"
    
    def __str__(self):
        return f"Payment Schedule for {self.reservation}"


class PaymentScheduleItem(models.Model):
    """
    Individual payment schedule item.
    """
    
    ITEM_TYPES = [
        ("deposit", "Deposit"),
        ("installment", "Installment"),
        ("final", "Final Payment"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    schedule = models.ForeignKey(
        PaymentSchedule,
        on_delete=models.CASCADE,
        related_name="items"
    )
    
    due_date = models.DateTimeField()
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    item_type = models.CharField(max_length=20, choices=ITEM_TYPES, default="installment")
    
    # Payment tracking
    paid = models.BooleanField(default=False)
    paid_at = models.DateTimeField(null=True, blank=True)
    receipt = models.ForeignKey(
        Receipt,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="schedule_items"
    )
    
    # Delinquency
    is_delinquent = models.BooleanField(default=False)
    delinquency_flagged_at = models.DateTimeField(null=True, blank=True)
    
    # Reminders
    reminder_sent = models.BooleanField(default=False)
    reminder_sent_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "payment_schedule_items"
        ordering = ["due_date"]
        indexes = [
            models.Index(fields=["due_date"]),
            models.Index(fields=["paid"]),
            models.Index(fields=["is_delinquent"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.schedule} - {self.amount} due {self.due_date}"
    
    def check_delinquency(self):
        """Check if payment is delinquent."""
        if not self.paid and timezone.now() > self.due_date:
            if not self.is_delinquent:
                self.is_delinquent = True
                self.delinquency_flagged_at = timezone.now()
                self.save()
            return True
        return False


class Refund(models.Model):
    """
    Refund requiring verified entitlement, approval chain, and traceable payout.
    """
    
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("processed", "Processed"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    refund_number = models.CharField(max_length=50, unique=True, db_index=True)
    
    # Customer
    customer = models.ForeignKey(
        "core.Party",
        on_delete=models.PROTECT,
        related_name="refunds"
    )
    
    # Refund details
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    reason = models.TextField()
    
    # Entitlement verification
    entitlement_verified = models.BooleanField(default=False)
    entitlement_verified_at = models.DateTimeField(null=True, blank=True)
    entitlement_verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="verified_refund_entitlements"
    )
    
    # Approval
    approval_request = models.ForeignKey(
        "core.ApprovalRequest",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="refunds"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_refunds"
    )
    
    # Payout
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    payout_reference = models.CharField(max_length=100, blank=True, db_index=True)
    payout_method = models.CharField(max_length=50, blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    processed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="processed_refunds"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_refunds"
    )
    
    class Meta:
        db_table = "refunds"
        indexes = [
            models.Index(fields=["refund_number"]),
            models.Index(fields=["status"]),
            models.Index(fields=["payout_reference"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Refund {self.refund_number} - {self.amount} {self.currency}"
    
    def save(self, *args, **kwargs):
        """Auto-generate refund number."""
        if not self.refund_number:
            self.refund_number = f"REF-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)


class DailyReconciliation(models.Model):
    """
    Daily reconciliation matching bank, mobile money, and cash collections.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reconciliation_date = models.DateField(unique=True, db_index=True)
    
    # Bank reconciliation
    bank_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    bank_receipts_count = models.PositiveIntegerField(default=0)
    bank_matched = models.BooleanField(default=False)
    
    # Mobile money reconciliation
    mobile_money_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    mobile_money_receipts_count = models.PositiveIntegerField(default=0)
    mobile_money_matched = models.BooleanField(default=False)
    
    # Cash reconciliation
    cash_total = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    cash_receipts_count = models.PositiveIntegerField(default=0)
    cash_matched = models.BooleanField(default=False)
    
    # Overall status
    is_reconciled = models.BooleanField(default=False)
    reconciled_at = models.DateTimeField(null=True, blank=True)
    reconciled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reconciled_days"
    )
    
    # Discrepancies
    discrepancies = models.JSONField(default=list, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "daily_reconciliations"
        indexes = [
            models.Index(fields=["reconciliation_date"]),
            models.Index(fields=["is_reconciled"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Reconciliation for {self.reconciliation_date}"
    
    def total_collections(self):
        """Calculate total collections."""
        return self.bank_total + self.mobile_money_total + self.cash_total


class Commission(models.Model):
    """
    Commission calculated from cleared collections, net of refunds.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    staff = models.ForeignKey(
        "core.StaffProfile",
        on_delete=models.CASCADE,
        related_name="commissions"
    )
    
    # Commission period
    period_start = models.DateField()
    period_end = models.DateField()
    
    # Commission calculation
    cleared_collections = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    refunds = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    net_collections = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    
    # Commission amount
    commission_rate = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    commission_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0"))]
    )
    
    # Commission scheme reference
    commission_scheme = models.CharField(max_length=100, blank=True)
    
    # Status
    calculated_at = models.DateTimeField(null=True, blank=True)
    calculated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="calculated_commissions"
    )
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "commissions"
        indexes = [
            models.Index(fields=["staff", "period_start", "period_end"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Commission for {self.staff} - {self.period_start} to {self.period_end}"





