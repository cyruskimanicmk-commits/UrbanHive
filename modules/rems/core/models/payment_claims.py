# REMS - Payment Claims Models
# Kenya Land Real Estate Platform - Payments and Reconciliation Capability

"""
Payment claim models for REMS staff to submit payment evidence to Finance.

Key principle: REMS CANNOT mark payments as cleared.
Claims are submitted to Finance for review, matching, and posting.
"""

import uuid
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.contrib.postgres.fields import ArrayField


class PaymentClaimSubmission(models.Model):
    """
    Payment claim submitted by REMS staff.
    
    This is the REMS-side view of claims. The actual claim processing
    happens in Finance (AFMS) after submission.
    """
    
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        SUBMITTED = 'submitted', 'Submitted to Finance'
        EVIDENCE_REQUESTED = 'evidence_requested', 'Evidence Requested'
        PROCESSING = 'processing', 'Processing by Finance'
        CLEARED = 'cleared', 'Cleared by Finance'
        REJECTED = 'rejected', 'Rejected by Finance'
        CANCELLED = 'cancelled', 'Cancelled'
    
    class PaymentMethod(models.TextChoices):
        MPESA = 'mpesa', 'M-Pesa'
        BANK_TRANSFER = 'bank_transfer', 'Bank Transfer'
        SACCO = 'sacco', 'SACCO'
        CHEQUE = 'cheque', 'Cheque'
        CASH = 'cash', 'Cash'
        OTHER = 'other', 'Other'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    claim_reference = models.CharField(max_length=50, unique=True)
    
    # Deal and party references
    deal_id = models.UUIDField(db_index=True)
    party_id = models.UUIDField(db_index=True)
    plot_id = models.UUIDField(db_index=True)
    project_id = models.UUIDField(db_index=True)
    
    # Target schedule line
    schedule_line_id = models.UUIDField(db_index=True)
    payment_reference = models.CharField(
        max_length=20, 
        help_text="Payment reference from schedule (e.g., MKS-D0042-L01-A7)"
    )
    
    # Claimed payment details
    claimed_amount = models.DecimalField(max_digits=15, decimal_places=2)
    currency = models.CharField(max_length=3, default='KES')
    payment_date = models.DateField()
    payment_method = models.CharField(max_length=50, choices=PaymentMethod.choices)
    
    # Payer information
    payer_phone = models.CharField(
        max_length=50, 
        blank=True, 
        null=True,
        help_text="Phone number used for payment"
    )
    payer_name = models.CharField(
        max_length=200, 
        blank=True, 
        null=True,
        help_text="Name as it appears on payment"
    )
    transaction_reference = models.CharField(
        max_length=200, 
        blank=True, 
        null=True,
        help_text="M-Pesa receipt, bank reference, etc."
    )
    
    # Notes
    staff_notes = models.TextField(blank=True, help_text="Notes from submitting staff")
    
    # Status tracking
    status = models.CharField(
        max_length=50, 
        choices=Status.choices, 
        default=Status.DRAFT
    )
    
    # Submission tracking
    created_by = models.UUIDField()
    created_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(blank=True, null=True)
    
    # Finance response
    finance_claim_id = models.UUIDField(
        blank=True, 
        null=True,
        help_text="Claim ID in Finance system after submission"
    )
    finance_notes = models.TextField(blank=True)
    evidence_request_notes = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)
    cleared_at = models.DateTimeField(blank=True, null=True)
    
    # Location dimension
    county_code = models.CharField(max_length=10, db_index=True)
    
    class Meta:
        db_table = 'rems_payment_claim_submission'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['deal_id', 'status']),
        ]
        app_label = "core"
    
    def save(self, *args, **kwargs):
        if not self.claim_reference:
            # Generate reference: REMS-CLM-YYYYMMDD-XXXX
            date_str = timezone.now().strftime('%Y%m%d')
            count = PaymentClaimSubmission.objects.filter(
                claim_reference__startswith=f'REMS-CLM-{date_str}'
            ).count() + 1
            self.claim_reference = f'REMS-CLM-{date_str}-{count:04d}'
        super().save(*args, **kwargs)
    
    def submit_to_finance(self, user_id: str):
        """Mark claim as submitted to finance."""
        if self.status != self.Status.DRAFT:
            raise ValueError("Only draft claims can be submitted")
        
        self.status = self.Status.SUBMITTED
        self.submitted_at = timezone.now()
        self.save()
    
    def __str__(self):
        return f"{self.claim_reference} - {self.claimed_amount} {self.currency}"


class ClaimEvidence(models.Model):
    """
    Evidence document attached to a payment claim.
    """
    
    class EvidenceType(models.TextChoices):
        MPESA_SCREENSHOT = 'mpesa_screenshot', 'M-Pesa Message Screenshot'
        MPESA_STATEMENT = 'mpesa_statement', 'M-Pesa Statement'
        BANK_SLIP = 'bank_slip', 'Bank Deposit Slip'
        BANK_STATEMENT = 'bank_statement', 'Bank Statement'
        TRANSFER_RECEIPT = 'transfer_receipt', 'Transfer Receipt'
        SACCO_RECEIPT = 'sacco_receipt', 'SACCO Receipt'
        CHEQUE_COPY = 'cheque_copy', 'Cheque Copy'
        OTHER = 'other', 'Other'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    claim = models.ForeignKey(
        PaymentClaimSubmission,
        on_delete=models.CASCADE,
        related_name='evidence_documents'
    )
    
    evidence_type = models.CharField(max_length=50, choices=EvidenceType.choices)
    
    # Document reference (links to document pack)
    document_pack_id = models.UUIDField()
    document_id = models.UUIDField()
    file_name = models.CharField(max_length=255)
    
    # Extracted information (if OCR/parsing performed)
    extracted_amount = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        blank=True, 
        null=True
    )
    extracted_reference = models.CharField(max_length=200, blank=True, null=True)
    extracted_date = models.DateField(blank=True, null=True)
    extracted_phone = models.CharField(max_length=50, blank=True, null=True)
    
    # Upload tracking
    uploaded_by = models.UUIDField()
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    notes = models.TextField(blank=True)
    
    class Meta:
        db_table = 'rems_claim_evidence'
        ordering = ['-uploaded_at']
        app_label = "core"
    
    def __str__(self):
        return f"Evidence for {self.claim.claim_reference} - {self.evidence_type}"


class PaymentScheduleView(models.Model):
    """
    Read-only view of payment schedule from Finance.
    Synced from AFMS, not editable in REMS.
    """
    
    class LineStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PARTIAL = 'partial', 'Partially Paid'
        PAID = 'paid', 'Paid'
        OVERDUE = 'overdue', 'Overdue'
    
    id = models.UUIDField(primary_key=True, editable=False)
    
    # Schedule identifiers
    deal_id = models.UUIDField(db_index=True)
    party_id = models.UUIDField()
    plot_id = models.UUIDField()
    project_id = models.UUIDField()
    
    # Line details
    line_number = models.IntegerField()
    line_type = models.CharField(max_length=50)
    description = models.CharField(max_length=200)
    payment_reference = models.CharField(max_length=20, db_index=True)
    
    # Amounts (read-only, synced from Finance)
    amount_due = models.DecimalField(max_digits=15, decimal_places=2)
    amount_paid = models.DecimalField(max_digits=15, decimal_places=2)
    amount_outstanding = models.DecimalField(max_digits=15, decimal_places=2)
    currency = models.CharField(max_length=3, default='KES')
    
    # Dates
    due_date = models.DateField()
    last_payment_date = models.DateField(blank=True, null=True)
    
    # Status
    status = models.CharField(max_length=50, choices=LineStatus.choices)
    is_overdue = models.BooleanField(default=False)
    days_overdue = models.IntegerField(default=0)
    
    # Sync tracking
    synced_at = models.DateTimeField(auto_now=True)
    source_system = models.CharField(max_length=50, default='afms')
    
    class Meta:
        db_table = 'rems_payment_schedule_view'
        ordering = ['deal_id', 'line_number']
        indexes = [
            models.Index(fields=['payment_reference']),
            models.Index(fields=['deal_id', 'status']),
        ]
        # This is a read-only view
        managed = True
        app_label = "core"
    
    def save(self, *args, **kwargs):
        # Calculate computed fields
        self.amount_outstanding = self.amount_due - self.amount_paid
        if self.due_date < timezone.now().date() and self.amount_outstanding > 0:
            self.is_overdue = True
            self.days_overdue = (timezone.now().date() - self.due_date).days
            if self.status == self.LineStatus.PENDING:
                self.status = self.LineStatus.OVERDUE
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.payment_reference} - {self.description}"


class InventoryMilestoneEvent(models.Model):
    """
    Record of inventory milestone events received from Finance.
    These drive plot status changes.
    """
    
    class MilestoneType(models.TextChoices):
        DEPOSIT_CLEARED = 'deposit_cleared', 'Deposit Cleared'
        INSTALLMENT_CLEARED = 'installment_cleared', 'Installment Cleared'
        FINAL_PAYMENT_CLEARED = 'final_payment_cleared', 'Final Payment Cleared'
    
    class InventoryAction(models.TextChoices):
        RESERVE = 'reserve', 'Reserve Plot'
        COMPLETE_SALE = 'complete_sale', 'Complete Sale'
        NONE = 'none', 'No Action'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Event identification
    event_id = models.UUIDField(unique=True)
    event_type = models.CharField(max_length=100)
    
    # Correlation IDs
    party_id = models.UUIDField(db_index=True)
    deal_id = models.UUIDField(db_index=True)
    plot_id = models.UUIDField(db_index=True)
    project_id = models.UUIDField()
    receipt_id = models.UUIDField()
    journal_id = models.UUIDField()
    
    # Milestone details
    milestone_type = models.CharField(max_length=50, choices=MilestoneType.choices)
    cleared_amount = models.DecimalField(max_digits=15, decimal_places=2)
    total_cleared = models.DecimalField(max_digits=15, decimal_places=2)
    total_outstanding = models.DecimalField(max_digits=15, decimal_places=2)
    
    # Inventory action
    inventory_action = models.CharField(
        max_length=50, 
        choices=InventoryAction.choices,
        default=InventoryAction.NONE
    )
    action_applied = models.BooleanField(default=False)
    action_applied_at = models.DateTimeField(blank=True, null=True)
    
    # Transfer eligibility
    transfer_eligible = models.BooleanField(default=False)
    document_pack_complete = models.BooleanField(default=False)
    
    # Event metadata
    received_at = models.DateTimeField(auto_now_add=True)
    source_timestamp = models.DateTimeField()
    
    class Meta:
        db_table = 'rems_inventory_milestone_event'
        ordering = ['-received_at']
        indexes = [
            models.Index(fields=['plot_id', 'milestone_type']),
            models.Index(fields=['deal_id']),
        ]
        app_label = "core"
    
    def apply_inventory_action(self):
        """Apply the inventory action to the plot."""
        if self.action_applied:
            return False
        
        from .land_assets import Plot
        
        try:
            plot = Plot.objects.get(id=self.plot_id)
            
            if self.inventory_action == self.InventoryAction.RESERVE:
                plot.availability_status = 'reserved'
                plot.save()
                
            elif self.inventory_action == self.InventoryAction.COMPLETE_SALE:
                plot.availability_status = 'sold'
                plot.sale_completed_at = timezone.now()
                plot.save()
            
            self.action_applied = True
            self.action_applied_at = timezone.now()
            self.save()
            
            return True
            
        except Plot.DoesNotExist:
            return False
    
    def __str__(self):
        return f"{self.milestone_type} - Plot {self.plot_id}"









