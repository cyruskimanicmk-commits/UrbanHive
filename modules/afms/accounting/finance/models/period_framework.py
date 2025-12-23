"""
AFMS Period Framework

Strict period controls with fiscal calendars, accounting periods,
soft close checks, hard close locks, and rules that block backdating after close.
"""

import uuid
from decimal import Decimal
from datetime import date, datetime, timedelta
from django.db import models
from django.db.models import Q
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from django.core.exceptions import ValidationError


class FiscalYearStatus(models.TextChoices):
    """Status of a fiscal year."""
    FUTURE = "future", "Future"
    CURRENT = "current", "Current"
    CLOSED = "closed", "Closed"
    LOCKED = "locked", "Locked"


class FiscalYear(models.Model):
    """
    Fiscal year definition.
    
    Kenya fiscal year runs January to December.
    Supports custom fiscal year start dates for other jurisdictions.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Year identification
    year_code = models.CharField(max_length=10, unique=True, db_index=True)  # e.g., "FY2025"
    year_number = models.PositiveIntegerField(unique=True)  # e.g., 2025
    
    # Period
    start_date = models.DateField()
    end_date = models.DateField()
    
    # Status
    status = models.CharField(
        max_length=20, choices=FiscalYearStatus.choices, default=FiscalYearStatus.FUTURE
    )
    
    # Closing
    closed_at = models.DateTimeField(null=True, blank=True)
    closed_by = models.UUIDField(null=True, blank=True)
    locked_at = models.DateTimeField(null=True, blank=True)
    locked_by = models.UUIDField(null=True, blank=True)
    
    # Opening balances
    opening_balances_posted = models.BooleanField(default=False)
    opening_balances_journal_id = models.UUIDField(null=True, blank=True)
    
    # Retained earnings transfer
    retained_earnings_transferred = models.BooleanField(default=False)
    retained_earnings_journal_id = models.UUIDField(null=True, blank=True)
    
    # Audit
    audit_complete = models.BooleanField(default=False)
    audit_notes = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_fiscal_years"
        ordering = ["-year_number"]
    
    def __str__(self):
        return f"{self.year_code} ({self.start_date} - {self.end_date})"
    
    def clean(self):
        if self.end_date <= self.start_date:
            raise ValidationError("End date must be after start date")
    
    @property
    def is_open(self) -> bool:
        return self.status in (FiscalYearStatus.FUTURE, FiscalYearStatus.CURRENT)
    
    @property
    def is_locked(self) -> bool:
        return self.status == FiscalYearStatus.LOCKED


class AccountingPeriodStatus(models.TextChoices):
    """Status of an accounting period."""
    FUTURE = "future", "Future (Not Yet Open)"
    OPEN = "open", "Open for Posting"
    SOFT_CLOSE = "soft_close", "Soft Close (Pending Review)"
    HARD_CLOSE = "hard_close", "Hard Close (Locked)"


class AccountingPeriod(models.Model):
    """
    Accounting period (typically monthly).
    
    Enforces:
    - No posting to closed periods without override
    - Soft close requires checklist completion
    - Hard close locks period permanently
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Period identification
    period_code = models.CharField(max_length=7, unique=True, db_index=True)  # YYYY-MM
    fiscal_year = models.ForeignKey(
        FiscalYear,
        on_delete=models.PROTECT,
        related_name="periods"
    )
    period_number = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(12)]
    )  # 1-12
    
    # Period dates
    start_date = models.DateField()
    end_date = models.DateField()
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=AccountingPeriodStatus.choices,
        default=AccountingPeriodStatus.FUTURE
    )
    
    # Opening
    opened_at = models.DateTimeField(null=True, blank=True)
    opened_by = models.UUIDField(null=True, blank=True)
    
    # Soft close (pending review, adjustments still allowed)
    soft_closed_at = models.DateTimeField(null=True, blank=True)
    soft_closed_by = models.UUIDField(null=True, blank=True)
    soft_close_checklist_complete = models.BooleanField(default=False)
    
    # Hard close (locked, no changes without override)
    hard_closed_at = models.DateTimeField(null=True, blank=True)
    hard_closed_by = models.UUIDField(null=True, blank=True)
    
    # Period close notes
    close_notes = models.TextField(blank=True)
    
    # Closing journal
    closing_journal_id = models.UUIDField(null=True, blank=True)
    
    # Carry forward
    carry_forward_complete = models.BooleanField(default=False)
    carry_forward_journal_id = models.UUIDField(null=True, blank=True)
    
    # Override tracking
    override_count = models.PositiveIntegerField(default=0)
    last_override_at = models.DateTimeField(null=True, blank=True)
    last_override_by = models.UUIDField(null=True, blank=True)
    last_override_reason = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_accounting_periods"
        ordering = ["-period_code"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["fiscal_year", "period_number"]),
        ]
    
    def __str__(self):
        return f"{self.period_code} ({self.get_status_display()})"
    
    @property
    def is_open_for_posting(self) -> bool:
        """Check if period accepts normal postings."""
        return self.status == AccountingPeriodStatus.OPEN
    
    @property
    def is_soft_closed(self) -> bool:
        return self.status == AccountingPeriodStatus.SOFT_CLOSE
    
    @property
    def is_hard_closed(self) -> bool:
        return self.status == AccountingPeriodStatus.HARD_CLOSE
    
    @property
    def requires_override_for_posting(self) -> bool:
        """Check if posting requires override approval."""
        return self.status in (
            AccountingPeriodStatus.SOFT_CLOSE,
            AccountingPeriodStatus.HARD_CLOSE
        )
    
    def can_post(self, user_id: str = None, has_override: bool = False) -> tuple[bool, str]:
        """
        Check if a posting can be made to this period.
        
        Returns: (can_post: bool, reason: str)
        """
        if self.status == AccountingPeriodStatus.FUTURE:
            return False, "Period is not yet open"
        
        if self.status == AccountingPeriodStatus.OPEN:
            return True, "Period is open for posting"
        
        if self.status == AccountingPeriodStatus.SOFT_CLOSE:
            if has_override:
                return True, "Posting allowed with override (soft close)"
            return False, "Period is soft closed - override required"
        
        if self.status == AccountingPeriodStatus.HARD_CLOSE:
            if has_override:
                return True, "Posting allowed with override (hard close)"
            return False, "Period is hard closed - dual control override required"
        
        return False, "Unknown period status"
    
    def open_period(self, user_id: str):
        """Open the period for posting."""
        if self.status != AccountingPeriodStatus.FUTURE:
            raise ValidationError(f"Cannot open period in status: {self.status}")
        
        self.status = AccountingPeriodStatus.OPEN
        self.opened_at = timezone.now()
        self.opened_by = user_id
        self.save()
    
    def soft_close(self, user_id: str, notes: str = ""):
        """Soft close the period."""
        if self.status != AccountingPeriodStatus.OPEN:
            raise ValidationError(f"Cannot soft close period in status: {self.status}")
        
        if not self.soft_close_checklist_complete:
            raise ValidationError("Soft close checklist must be complete before closing")
        
        self.status = AccountingPeriodStatus.SOFT_CLOSE
        self.soft_closed_at = timezone.now()
        self.soft_closed_by = user_id
        self.close_notes = notes
        self.save()
    
    def hard_close(self, user_id: str, notes: str = ""):
        """Hard close the period (requires dual approval)."""
        if self.status != AccountingPeriodStatus.SOFT_CLOSE:
            raise ValidationError("Period must be soft closed before hard close")
        
        self.status = AccountingPeriodStatus.HARD_CLOSE
        self.hard_closed_at = timezone.now()
        self.hard_closed_by = user_id
        if notes:
            self.close_notes = f"{self.close_notes}\n\nHard close: {notes}"
        self.save()
    
    def record_override(self, user_id: str, reason: str):
        """Record an override posting to this period."""
        self.override_count += 1
        self.last_override_at = timezone.now()
        self.last_override_by = user_id
        self.last_override_reason = reason
        self.save()


class PeriodCloseChecklistItem(models.Model):
    """
    Checklist item for period close.
    
    Must be completed before soft close is allowed.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Period
    period = models.ForeignKey(
        AccountingPeriod,
        on_delete=models.CASCADE,
        related_name="checklist_items"
    )
    
    # Item definition
    item_code = models.CharField(max_length=50)
    item_name = models.CharField(max_length=255)
    item_description = models.TextField(blank=True)
    item_category = models.CharField(max_length=50)  # reconciliation, adjustment, review
    
    # Order
    sequence = models.PositiveSmallIntegerField(default=0)
    
    # Requirements
    is_required = models.BooleanField(default=True)
    requires_attachment = models.BooleanField(default=False)
    requires_dual_approval = models.BooleanField(default=False)
    
    # Status
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    completed_by = models.UUIDField(null=True, blank=True)
    
    # Notes and attachments
    completion_notes = models.TextField(blank=True)
    attachment_file_path = models.CharField(max_length=500, blank=True)
    
    # Approval (if required)
    approved_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.UUIDField(null=True, blank=True)
    
    # Skip (for optional items)
    is_skipped = models.BooleanField(default=False)
    skipped_at = models.DateTimeField(null=True, blank=True)
    skipped_by = models.UUIDField(null=True, blank=True)
    skip_reason = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_period_close_checklist"
        ordering = ["sequence", "item_code"]
        unique_together = ["period", "item_code"]
    
    def __str__(self):
        status = "✓" if self.is_completed else "○"
        return f"[{status}] {self.item_name}"
    
    def complete(self, user_id: str, notes: str = "", attachment_path: str = ""):
        """Mark item as completed."""
        if self.requires_attachment and not attachment_path:
            raise ValidationError("This item requires an attachment")
        
        self.is_completed = True
        self.completed_at = timezone.now()
        self.completed_by = user_id
        self.completion_notes = notes
        self.attachment_file_path = attachment_path
        self.save()
        
        # Check if all required items are complete
        self._update_period_checklist_status()
    
    def _update_period_checklist_status(self):
        """Update period's checklist complete status."""
        required_items = PeriodCloseChecklistItem.objects.filter(
            period=self.period,
            is_required=True,
            is_skipped=False
        )
        all_complete = all(item.is_completed for item in required_items)
        
        if all_complete != self.period.soft_close_checklist_complete:
            self.period.soft_close_checklist_complete = all_complete
            self.period.save(update_fields=['soft_close_checklist_complete'])


class PeriodOverrideRequest(models.Model):
    """
    Request to post to a closed period.
    
    Requires dual control approval for hard-closed periods.
    """
    
    class OverrideStatus(models.TextChoices):
        PENDING = "pending", "Pending Approval"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        USED = "used", "Used"
        EXPIRED = "expired", "Expired"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Period
    period = models.ForeignKey(
        AccountingPeriod,
        on_delete=models.PROTECT,
        related_name="override_requests"
    )
    
    # Request details
    request_number = models.CharField(max_length=50, unique=True, db_index=True)
    reason_code = models.CharField(max_length=50)  # error_correction, late_invoice, audit_adjustment
    reason_description = models.TextField()
    
    # Requested posting
    posting_type = models.CharField(max_length=50)  # journal, receipt, invoice
    posting_amount = models.DecimalField(max_digits=18, decimal_places=2)
    posting_description = models.TextField()
    
    # Supporting documents
    supporting_documents = models.JSONField(default=list)
    
    # Status
    status = models.CharField(
        max_length=20, choices=OverrideStatus.choices, default=OverrideStatus.PENDING
    )
    
    # Request
    requested_at = models.DateTimeField(auto_now_add=True)
    requested_by = models.UUIDField()
    
    # First approval (required)
    first_approver_id = models.UUIDField(null=True, blank=True)
    first_approved_at = models.DateTimeField(null=True, blank=True)
    first_approver_notes = models.TextField(blank=True)
    
    # Second approval (required for hard close)
    requires_second_approval = models.BooleanField(default=False)
    second_approver_id = models.UUIDField(null=True, blank=True)
    second_approved_at = models.DateTimeField(null=True, blank=True)
    second_approver_notes = models.TextField(blank=True)
    
    # Rejection
    rejected_at = models.DateTimeField(null=True, blank=True)
    rejected_by = models.UUIDField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    
    # Usage
    used_at = models.DateTimeField(null=True, blank=True)
    used_for_journal_id = models.UUIDField(null=True, blank=True)
    
    # Expiration
    expires_at = models.DateTimeField()  # Overrides expire after 24 hours
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_period_override_requests"
        ordering = ["-requested_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["period", "status"]),
        ]
    
    def __str__(self):
        return f"{self.request_number} - {self.get_status_display()}"
    
    def save(self, *args, **kwargs):
        if not self.request_number:
            self.request_number = f"POR-{uuid.uuid4().hex[:10].upper()}"
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(hours=24)
        if self.period.is_hard_closed:
            self.requires_second_approval = True
        super().save(*args, **kwargs)
    
    @property
    def is_fully_approved(self) -> bool:
        if self.status != self.OverrideStatus.APPROVED:
            return False
        if self.requires_second_approval:
            return self.first_approver_id and self.second_approver_id
        return bool(self.first_approver_id)
    
    @property
    def is_expired(self) -> bool:
        return timezone.now() > self.expires_at
    
    def first_approve(self, user_id: str, notes: str = ""):
        """First level approval."""
        if self.status != self.OverrideStatus.PENDING:
            raise ValidationError("Request is not pending")
        
        if str(user_id) == str(self.requested_by):
            raise ValidationError("Requester cannot approve their own request")
        
        self.first_approver_id = user_id
        self.first_approved_at = timezone.now()
        self.first_approver_notes = notes
        
        if not self.requires_second_approval:
            self.status = self.OverrideStatus.APPROVED
        
        self.save()
    
    def second_approve(self, user_id: str, notes: str = ""):
        """Second level approval (dual control)."""
        if not self.requires_second_approval:
            raise ValidationError("Second approval not required")
        
        if not self.first_approver_id:
            raise ValidationError("First approval required before second")
        
        if str(user_id) == str(self.requested_by):
            raise ValidationError("Requester cannot approve their own request")
        
        if str(user_id) == str(self.first_approver_id):
            raise ValidationError("Second approver must be different from first")
        
        self.second_approver_id = user_id
        self.second_approved_at = timezone.now()
        self.second_approver_notes = notes
        self.status = self.OverrideStatus.APPROVED
        self.save()
    
    def reject(self, user_id: str, reason: str):
        """Reject the override request."""
        if self.status != self.OverrideStatus.PENDING:
            raise ValidationError("Request is not pending")
        
        self.status = self.OverrideStatus.REJECTED
        self.rejected_at = timezone.now()
        self.rejected_by = user_id
        self.rejection_reason = reason
        self.save()
    
    def mark_used(self, journal_id: str):
        """Mark override as used."""
        if self.status != self.OverrideStatus.APPROVED:
            raise ValidationError("Override must be approved before use")
        
        if self.is_expired:
            self.status = self.OverrideStatus.EXPIRED
            self.save()
            raise ValidationError("Override has expired")
        
        self.status = self.OverrideStatus.USED
        self.used_at = timezone.now()
        self.used_for_journal_id = journal_id
        self.save()
        
        # Record on period
        self.period.record_override(
            str(self.requested_by),
            f"Override {self.request_number}: {self.reason_description}"
        )


# Default checklist items for period close
DEFAULT_CLOSE_CHECKLIST = [
    {
        "item_code": "RECON_BANK",
        "item_name": "Bank Reconciliation Complete",
        "item_description": "All bank accounts reconciled for the period",
        "item_category": "reconciliation",
        "sequence": 1,
        "is_required": True,
        "requires_attachment": True,
    },
    {
        "item_code": "RECON_MPESA",
        "item_name": "M-Pesa Reconciliation Complete",
        "item_description": "All M-Pesa accounts reconciled for the period",
        "item_category": "reconciliation",
        "sequence": 2,
        "is_required": True,
        "requires_attachment": True,
    },
    {
        "item_code": "RECON_GATEWAY",
        "item_name": "Payment Gateway Reconciliation Complete",
        "item_description": "All payment gateway settlements reconciled",
        "item_category": "reconciliation",
        "sequence": 3,
        "is_required": True,
        "requires_attachment": True,
    },
    {
        "item_code": "RECON_AR",
        "item_name": "Accounts Receivable Reconciliation",
        "item_description": "Customer subledger reconciled to GL control account",
        "item_category": "reconciliation",
        "sequence": 4,
        "is_required": True,
        "requires_attachment": False,
    },
    {
        "item_code": "RECON_AP",
        "item_name": "Accounts Payable Reconciliation",
        "item_description": "Vendor subledger reconciled to GL control account",
        "item_category": "reconciliation",
        "sequence": 5,
        "is_required": True,
        "requires_attachment": False,
    },
    {
        "item_code": "ADJ_ACCRUALS",
        "item_name": "Accruals Posted",
        "item_description": "All period-end accruals have been posted",
        "item_category": "adjustment",
        "sequence": 6,
        "is_required": True,
        "requires_attachment": False,
    },
    {
        "item_code": "ADJ_PREPAY",
        "item_name": "Prepayment Reversals",
        "item_description": "Previous period prepayment reversals posted",
        "item_category": "adjustment",
        "sequence": 7,
        "is_required": True,
        "requires_attachment": False,
    },
    {
        "item_code": "ADJ_DEPREC",
        "item_name": "Depreciation Posted",
        "item_description": "Monthly depreciation entries posted",
        "item_category": "adjustment",
        "sequence": 8,
        "is_required": False,
        "requires_attachment": False,
    },
    {
        "item_code": "REV_TB",
        "item_name": "Trial Balance Review",
        "item_description": "Trial balance reviewed and balanced",
        "item_category": "review",
        "sequence": 9,
        "is_required": True,
        "requires_attachment": True,
    },
    {
        "item_code": "REV_MGMT",
        "item_name": "Management Review",
        "item_description": "Financial statements reviewed by management",
        "item_category": "review",
        "sequence": 10,
        "is_required": True,
        "requires_dual_approval": True,
        "requires_attachment": False,
    },
]









