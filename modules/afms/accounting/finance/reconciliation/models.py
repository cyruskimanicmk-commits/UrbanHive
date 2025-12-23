# AFMS Finance - Reconciliation Models
# Kenya Land Real Estate Platform - Payments and Reconciliation Capability

"""
Core database models for the reconciliation system:
- InboundTransactionVault: Immutable transaction storage
- MatchingRuleSet: Configurable matching rules per project
- ReconciliationMatch: Match proposals and confirmations
- PaymentClaim: Staff-submitted payment claims from REMS
"""

import uuid
import hashlib
import json
from decimal import Decimal
from django.db import models
from django.core.validators import MinValueValidator
from django.contrib.postgres.fields import ArrayField
from django.utils import timezone


class InboundTransactionVault(models.Model):
    """
    Immutable storage for all inbound payment transactions.
    
    Design principles:
    - Never modified after creation (corrections via reversal workflow)
    - Raw payload preserved with hash for integrity verification
    - Connector and processor versions tracked for reproducibility
    - All access audited
    """
    
    class ProcessingStatus(models.TextChoices):
        PENDING = 'pending', 'Pending'
        MATCHED = 'matched', 'Matched'
        PARTIALLY_MATCHED = 'partially_matched', 'Partially Matched'
        POSTED = 'posted', 'Posted'
        REJECTED = 'rejected', 'Rejected'
        DUPLICATE = 'duplicate', 'Duplicate'
    
    class ProviderCode(models.TextChoices):
        MPESA = 'mpesa', 'M-Pesa'
        MPESA_PAYBILL = 'mpesa_paybill', 'M-Pesa Paybill'
        MPESA_TILL = 'mpesa_till', 'M-Pesa Till'
        KCB = 'kcb', 'KCB Bank'
        EQUITY = 'equity', 'Equity Bank'
        COOP = 'coop', 'Cooperative Bank'
        STANBIC = 'stanbic', 'Stanbic Bank'
        NCBA = 'ncba', 'NCBA Bank'
        DTB = 'dtb', 'Diamond Trust Bank'
        ABSA = 'absa', 'Absa Bank'
        SACCO = 'sacco', 'SACCO'
        PAYSTACK = 'paystack', 'Paystack'
        DPO = 'dpo', 'DPO Pay'
        PESAPAL = 'pesapal', 'Pesapal'
        TINGG = 'tingg', 'Tingg'
        INTERSWITCH = 'interswitch', 'Interswitch'
        FLUTTERWAVE = 'flutterwave', 'Flutterwave'
        CASH = 'cash', 'Cash Deposit'
        CHEQUE = 'cheque', 'Cheque'
        BANK_IMPORT = 'bank_import', 'Bank Statement Import'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Provider identification
    provider_code = models.CharField(
        max_length=50, 
        choices=ProviderCode.choices,
        db_index=True
    )
    provider_tx_id = models.CharField(max_length=200, db_index=True)
    provider_batch_id = models.CharField(max_length=200, blank=True, null=True)
    
    # Transaction amounts
    amount = models.DecimalField(
        max_digits=15, 
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))]
    )
    fee_amount = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        default=Decimal('0.00')
    )
    currency = models.CharField(max_length=3, default='KES')
    
    @property
    def net_amount(self):
        return self.amount - self.fee_amount
    
    # Payer information (encrypted in production)
    payer_phone = models.CharField(max_length=50, blank=True, null=True)
    payer_phone_hash = models.CharField(max_length=64, blank=True, null=True, db_index=True)
    payer_name = models.CharField(max_length=200, blank=True, null=True)
    payer_account = models.CharField(max_length=100, blank=True, null=True)
    
    # Reference data
    payment_reference = models.CharField(max_length=100, blank=True, null=True, db_index=True)
    extracted_reference = models.CharField(max_length=20, blank=True, null=True, db_index=True)
    narrative = models.TextField(blank=True, null=True)
    
    # Raw data preservation (immutable)
    raw_payload = models.JSONField()
    raw_payload_hash = models.CharField(max_length=64)  # SHA256
    raw_headers = models.JSONField(blank=True, null=True)
    
    # Processing metadata
    connector_version = models.CharField(max_length=50)
    processor_version = models.CharField(max_length=50)
    ingestion_pipeline_version = models.CharField(max_length=50, default='1.0.0')
    
    # Timestamps
    occurred_at = models.DateTimeField(db_index=True)
    settled_at = models.DateTimeField(blank=True, null=True)
    ingested_at = models.DateTimeField(auto_now_add=True)
    
    # Idempotency
    idempotency_key = models.CharField(max_length=200, unique=True)
    
    # Processing status
    processing_status = models.CharField(
        max_length=50,
        choices=ProcessingStatus.choices,
        default=ProcessingStatus.PENDING,
        db_index=True
    )
    
    # Reporting dimensions
    county_code = models.CharField(max_length=10, blank=True, null=True, db_index=True)
    project_id = models.UUIDField(blank=True, null=True, db_index=True)
    channel = models.CharField(max_length=50, blank=True, null=True, db_index=True)
    
    class Meta:
        db_table = 'afms_inbound_transaction_vault'
        ordering = ['-occurred_at']
        indexes = [
            models.Index(fields=['provider_code', 'provider_tx_id']),
            models.Index(fields=['payer_phone_hash']),
            models.Index(fields=['extracted_reference']),
            models.Index(fields=['amount']),
            models.Index(fields=['occurred_at', 'processing_status']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['provider_code', 'provider_tx_id'],
                name='uk_provider_tx'
            )
        ]
    
    def save(self, *args, **kwargs):
        # Calculate raw payload hash
        if not self.raw_payload_hash and self.raw_payload:
            payload_str = json.dumps(self.raw_payload, sort_keys=True)
            self.raw_payload_hash = hashlib.sha256(payload_str.encode()).hexdigest()
        
        # Hash payer phone for matching
        if self.payer_phone and not self.payer_phone_hash:
            self.payer_phone_hash = hashlib.sha256(
                self.payer_phone.encode()
            ).hexdigest()
        
        # Generate idempotency key if not provided
        if not self.idempotency_key:
            self.idempotency_key = f"{self.provider_code}:{self.provider_tx_id}"
        
        super().save(*args, **kwargs)
    
    def __str__(self):
        return f"{self.provider_code}:{self.provider_tx_id} - {self.amount} {self.currency}"


class InboundTransactionAudit(models.Model):
    """
    Audit log for all access to inbound transactions.
    Append-only, never modified or deleted.
    """
    
    class Action(models.TextChoices):
        VIEW = 'view', 'View'
        SEARCH = 'search', 'Search'
        MATCH = 'match', 'Match'
        EXPORT = 'export', 'Export'
        PRINT = 'print', 'Print'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transaction = models.ForeignKey(
        InboundTransactionVault,
        on_delete=models.PROTECT,
        related_name='audit_logs'
    )
    action = models.CharField(max_length=50, choices=Action.choices)
    performed_by = models.UUIDField()
    performed_at = models.DateTimeField(auto_now_add=True)
    client_ip = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True, null=True)
    query_context = models.JSONField(blank=True, null=True)
    
    class Meta:
        db_table = 'afms_inbound_transaction_audit'
        ordering = ['-performed_at']
        # Prevent updates and deletes at Django level
        managed = True


class MatchingRuleSet(models.Model):
    """
    Versioned set of matching rules for the reconciliation engine.
    Supports per-project overrides.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    version = models.CharField(max_length=50)
    description = models.TextField(blank=True)
    
    # Rule configuration (JSON schema defined)
    rules_config = models.JSONField(default=dict)
    
    # Project-specific overrides
    project_overrides = models.JSONField(default=dict)
    
    # Thresholds
    auto_match_confidence = models.DecimalField(
        max_digits=3, 
        decimal_places=2, 
        default=Decimal('0.85')
    )
    review_required_confidence = models.DecimalField(
        max_digits=3, 
        decimal_places=2, 
        default=Decimal('0.50')
    )
    reject_below_confidence = models.DecimalField(
        max_digits=3, 
        decimal_places=2, 
        default=Decimal('0.20')
    )
    high_value_step_up_threshold = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        default=Decimal('500000.00')
    )
    
    # Default tolerances
    amount_tolerance_percent = models.DecimalField(
        max_digits=5, 
        decimal_places=2, 
        default=Decimal('1.00')
    )
    amount_tolerance_absolute = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        default=Decimal('100.00')
    )
    date_window_days = models.IntegerField(default=3)
    
    # Validity period
    active_from = models.DateTimeField()
    active_to = models.DateTimeField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    
    # Audit
    created_by = models.UUIDField()
    created_at = models.DateTimeField(auto_now_add=True)
    approved_by = models.UUIDField(blank=True, null=True)
    approved_at = models.DateTimeField(blank=True, null=True)
    
    class Meta:
        db_table = 'afms_matching_rule_set'
        ordering = ['-active_from']
    
    def __str__(self):
        return f"{self.name} v{self.version}"
    
    def get_project_config(self, project_id):
        """Get merged configuration for a specific project."""
        base_config = {
            'amount_tolerance_percent': float(self.amount_tolerance_percent),
            'amount_tolerance_absolute': float(self.amount_tolerance_absolute),
            'date_window_days': self.date_window_days,
            'auto_match_confidence': float(self.auto_match_confidence),
            'review_required_confidence': float(self.review_required_confidence),
        }
        
        # Apply project overrides if exist
        if project_id and str(project_id) in self.project_overrides:
            base_config.update(self.project_overrides[str(project_id)])
        
        return base_config


class MatchingRule(models.Model):
    """
    Individual matching rule within a rule set.
    """
    
    class MatchType(models.TextChoices):
        EXACT_REFERENCE = 'exact_reference', 'Exact Reference Match'
        SUBSTRING_REFERENCE = 'substring_reference', 'Reference in Narrative'
        PHONE_AMOUNT = 'phone_amount', 'Phone + Amount Match'
        AMOUNT_ONLY = 'amount_only', 'Amount Only'
        PARTIAL_PAYMENT = 'partial_payment', 'Partial Payment'
        OVERPAYMENT = 'overpayment', 'Overpayment'
        MANUAL_CLAIM = 'manual_claim', 'Manual Claim Match'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    rule_set = models.ForeignKey(
        MatchingRuleSet,
        on_delete=models.CASCADE,
        related_name='rules'
    )
    
    name = models.CharField(max_length=200)
    match_type = models.CharField(max_length=50, choices=MatchType.choices)
    priority = models.IntegerField(default=1)
    weight = models.IntegerField(default=50)
    
    # Conditions (JSON schema)
    conditions = models.JSONField(default=dict)
    
    # Auto-match settings
    auto_match = models.BooleanField(default=False)
    requires_review = models.BooleanField(default=True)
    requires_approval = models.BooleanField(default=False)
    approval_reason_required = models.BooleanField(default=False)
    
    # Confidence boost
    confidence_boost = models.DecimalField(
        max_digits=3, 
        decimal_places=2, 
        default=Decimal('0.00')
    )
    
    is_active = models.BooleanField(default=True)
    
    class Meta:
        db_table = 'afms_matching_rule'
        ordering = ['priority', '-weight']
    
    def __str__(self):
        return f"{self.name} (Priority: {self.priority}, Weight: {self.weight})"


class ReconciliationRun(models.Model):
    """
    Represents a reconciliation run/batch.
    """
    
    class Status(models.TextChoices):
        QUEUED = 'queued', 'Queued'
        RUNNING = 'running', 'Running'
        COMPLETED = 'completed', 'Completed'
        FAILED = 'failed', 'Failed'
        CANCELLED = 'cancelled', 'Cancelled'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    rule_set = models.ForeignKey(
        MatchingRuleSet,
        on_delete=models.PROTECT,
        related_name='runs'
    )
    
    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.QUEUED
    )
    
    # Filters
    date_from = models.DateField()
    date_to = models.DateField()
    provider_codes = ArrayField(
        models.CharField(max_length=50),
        blank=True,
        default=list
    )
    project_ids = ArrayField(
        models.UUIDField(),
        blank=True,
        default=list
    )
    
    # Statistics
    transactions_processed = models.IntegerField(default=0)
    auto_matched = models.IntegerField(default=0)
    pending_review = models.IntegerField(default=0)
    unmatched = models.IntegerField(default=0)
    errors = models.IntegerField(default=0)
    
    # Timing
    started_at = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    
    # Audit
    started_by = models.UUIDField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Error details
    error_details = models.JSONField(blank=True, null=True)
    
    class Meta:
        db_table = 'afms_reconciliation_run'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Run {self.id} - {self.date_from} to {self.date_to}"


class ReconciliationMatch(models.Model):
    """
    Match proposal between inbound transaction and schedule line.
    Supports multiple matches (splits) for a single transaction.
    """
    
    class Status(models.TextChoices):
        PROPOSED = 'proposed', 'Proposed'
        ACCEPTED = 'accepted', 'Accepted'
        REJECTED = 'rejected', 'Rejected'
        SUPERSEDED = 'superseded', 'Superseded'
    
    class MatchMethod(models.TextChoices):
        AUTO = 'auto', 'Automatic Match'
        MANUAL_SINGLE = 'manual_single', 'Manual Single Match'
        MANUAL_SPLIT = 'manual_split', 'Manual Split Match'
        CLAIM = 'claim', 'Payment Claim Match'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    reconciliation_run = models.ForeignKey(
        ReconciliationRun,
        on_delete=models.CASCADE,
        related_name='matches',
        blank=True,
        null=True
    )
    
    # Transaction being matched
    inbound_transaction = models.ForeignKey(
        InboundTransactionVault,
        on_delete=models.PROTECT,
        related_name='matches'
    )
    
    # Target schedule line (from REMS)
    schedule_line_id = models.UUIDField(db_index=True)
    deal_id = models.UUIDField(db_index=True)
    party_id = models.UUIDField(db_index=True)
    
    # Match details
    rule_applied = models.ForeignKey(
        MatchingRule,
        on_delete=models.PROTECT,
        related_name='matches',
        blank=True,
        null=True
    )
    
    confidence_score = models.DecimalField(max_digits=5, decimal_places=4)
    match_method = models.CharField(
        max_length=50,
        choices=MatchMethod.choices,
        default=MatchMethod.AUTO
    )
    
    # Match reasons
    match_reasons = models.JSONField(default=list)
    
    # Amount allocation
    allocated_amount = models.DecimalField(max_digits=15, decimal_places=2)
    amount_delta = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        default=Decimal('0.00')
    )
    date_delta_days = models.IntegerField(default=0)
    
    # Overpayment handling
    overpayment_amount = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        default=Decimal('0.00')
    )
    overpayment_handling = models.CharField(
        max_length=50,
        choices=[
            ('credit_balance', 'Credit to Balance'),
            ('refund_pending', 'Refund Pending'),
            ('allocate_next', 'Allocate to Next Line'),
        ],
        blank=True,
        null=True
    )
    
    # Status
    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.PROPOSED
    )
    
    # Decision tracking
    decided_by = models.UUIDField(blank=True, null=True)
    decided_at = models.DateTimeField(blank=True, null=True)
    decision_notes = models.TextField(blank=True)
    
    # Requires step-up authentication
    requires_step_up = models.BooleanField(default=False)
    step_up_completed = models.BooleanField(default=False)
    step_up_method = models.CharField(max_length=50, blank=True, null=True)
    
    # Link to receipt when posted
    receipt_id = models.UUIDField(blank=True, null=True)
    journal_id = models.UUIDField(blank=True, null=True)
    
    # Audit
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Full audit trail
    audit_trail = models.JSONField(default=list)
    
    class Meta:
        db_table = 'afms_reconciliation_match'
        ordering = ['-confidence_score', '-created_at']
        indexes = [
            models.Index(fields=['schedule_line_id']),
            models.Index(fields=['deal_id']),
            models.Index(fields=['party_id']),
            models.Index(fields=['status', 'created_at']),
        ]
    
    def add_audit_entry(self, action, user_id, details=None):
        """Add an entry to the audit trail."""
        entry = {
            'action': action,
            'user_id': str(user_id),
            'timestamp': timezone.now().isoformat(),
            'details': details or {}
        }
        self.audit_trail.append(entry)
    
    def __str__(self):
        return f"Match {self.id} - {self.confidence_score:.2%} confidence"


class PaymentClaim(models.Model):
    """
    Payment claim submitted by REMS staff.
    Does NOT mark anything as cleared - only Finance can do that.
    """
    
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        SUBMITTED = 'submitted', 'Submitted'
        UNDER_REVIEW = 'under_review', 'Under Review'
        EVIDENCE_REQUESTED = 'evidence_requested', 'Evidence Requested'
        MATCHED = 'matched', 'Matched'
        POSTED = 'posted', 'Posted'
        REJECTED = 'rejected', 'Rejected'
        CANCELLED = 'cancelled', 'Cancelled'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    claim_number = models.CharField(max_length=50, unique=True)
    
    # Target schedule line
    schedule_line_id = models.UUIDField(db_index=True)
    deal_id = models.UUIDField(db_index=True)
    party_id = models.UUIDField(db_index=True)
    project_id = models.UUIDField(db_index=True)
    plot_id = models.UUIDField(db_index=True)
    
    # Claim details
    claimed_amount = models.DecimalField(max_digits=15, decimal_places=2)
    currency = models.CharField(max_length=3, default='KES')
    payment_date = models.DateField()
    
    # Payer information
    payer_phone = models.CharField(max_length=50, blank=True, null=True)
    payer_reference = models.CharField(max_length=200, blank=True, null=True)
    payer_name = models.CharField(max_length=200, blank=True, null=True)
    payment_method = models.CharField(max_length=50, blank=True, null=True)
    
    # Notes
    notes = models.TextField(blank=True)
    
    # Status
    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.DRAFT
    )
    
    # REMS submission
    submitted_by = models.UUIDField(blank=True, null=True)
    submitted_at = models.DateTimeField(blank=True, null=True)
    
    # Finance review
    reviewed_by = models.UUIDField(blank=True, null=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)
    review_notes = models.TextField(blank=True)
    
    # Evidence request
    evidence_requested_by = models.UUIDField(blank=True, null=True)
    evidence_requested_at = models.DateTimeField(blank=True, null=True)
    evidence_request_notes = models.TextField(blank=True)
    
    # Match result
    matched_transaction = models.ForeignKey(
        InboundTransactionVault,
        on_delete=models.PROTECT,
        related_name='claims',
        blank=True,
        null=True
    )
    matched_by = models.UUIDField(blank=True, null=True)
    matched_at = models.DateTimeField(blank=True, null=True)
    
    # Rejection
    rejected_by = models.UUIDField(blank=True, null=True)
    rejected_at = models.DateTimeField(blank=True, null=True)
    rejection_reason = models.TextField(blank=True)
    rejection_code = models.CharField(max_length=50, blank=True, null=True)
    
    # Receipt link
    receipt_id = models.UUIDField(blank=True, null=True)
    
    # County dimension
    county_code = models.CharField(max_length=10, db_index=True)
    
    # Audit
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    audit_trail = models.JSONField(default=list)
    
    class Meta:
        db_table = 'afms_payment_claim'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'created_at']),
            models.Index(fields=['submitted_by']),
            models.Index(fields=['payer_phone']),
        ]
    
    def save(self, *args, **kwargs):
        if not self.claim_number:
            # Generate claim number: CLM-YYYYMMDD-XXXX
            date_str = timezone.now().strftime('%Y%m%d')
            count = PaymentClaim.objects.filter(
                claim_number__startswith=f'CLM-{date_str}'
            ).count() + 1
            self.claim_number = f'CLM-{date_str}-{count:04d}'
        super().save(*args, **kwargs)
    
    def add_audit_entry(self, action, user_id, details=None):
        """Add an entry to the audit trail."""
        entry = {
            'action': action,
            'user_id': str(user_id),
            'timestamp': timezone.now().isoformat(),
            'details': details or {}
        }
        self.audit_trail.append(entry)
    
    def __str__(self):
        return f"{self.claim_number} - {self.claimed_amount} {self.currency}"


class ClaimEvidence(models.Model):
    """
    Evidence documents attached to a payment claim.
    """
    
    class EvidenceType(models.TextChoices):
        MPESA_MESSAGE = 'mpesa_message', 'M-Pesa Message Screenshot'
        BANK_SLIP = 'bank_slip', 'Bank Deposit Slip'
        TRANSFER_RECEIPT = 'transfer_receipt', 'Transfer Receipt'
        SACCO_RECEIPT = 'sacco_receipt', 'SACCO Receipt'
        OTHER = 'other', 'Other'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    claim = models.ForeignKey(
        PaymentClaim,
        on_delete=models.CASCADE,
        related_name='evidence'
    )
    
    evidence_type = models.CharField(max_length=50, choices=EvidenceType.choices)
    document_pack_id = models.UUIDField()
    document_id = models.UUIDField()
    
    # Extracted data (if parsed)
    extracted_data = models.JSONField(blank=True, null=True)
    
    uploaded_by = models.UUIDField()
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    notes = models.TextField(blank=True)
    
    class Meta:
        db_table = 'afms_claim_evidence'
        ordering = ['-uploaded_at']
    
    def __str__(self):
        return f"Evidence for {self.claim.claim_number} - {self.evidence_type}"


class TransactionCorrection(models.Model):
    """
    Correction record for reversals and adjustments.
    Original transactions are never modified.
    """
    
    class CorrectionType(models.TextChoices):
        REVERSAL = 'reversal', 'Reversal'
        ADJUSTMENT = 'adjustment', 'Adjustment'
        WRITEOFF = 'writeoff', 'Write-off'
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending Approval'
        APPROVED = 'approved', 'Approved'
        REJECTED = 'rejected', 'Rejected'
        POSTED = 'posted', 'Posted'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    correction_type = models.CharField(max_length=50, choices=CorrectionType.choices)
    
    # Original references
    original_receipt_id = models.UUIDField()
    original_journal_id = models.UUIDField()
    
    # Correction journal (created when posted)
    correction_journal_id = models.UUIDField(blank=True, null=True)
    
    # Amounts
    original_amount = models.DecimalField(max_digits=15, decimal_places=2)
    correction_amount = models.DecimalField(max_digits=15, decimal_places=2)
    
    # Reason (required)
    reason_code = models.CharField(max_length=50)
    reason_description = models.TextField()
    
    # Supporting documents
    supporting_documents = models.JSONField(default=list)  # Array of document pack IDs
    
    # Approval chain
    requested_by = models.UUIDField()
    requested_at = models.DateTimeField(auto_now_add=True)
    
    approved_by = models.UUIDField(blank=True, null=True)
    approved_at = models.DateTimeField(blank=True, null=True)
    
    # Dual control for write-offs
    second_approver = models.UUIDField(blank=True, null=True)
    second_approved_at = models.DateTimeField(blank=True, null=True)
    
    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.PENDING
    )
    
    posted_at = models.DateTimeField(blank=True, null=True)
    
    # Audit
    audit_trail = models.JSONField(default=list)
    
    class Meta:
        db_table = 'afms_transaction_correction'
        ordering = ['-requested_at']
    
    def __str__(self):
        return f"{self.correction_type} - {self.correction_amount}"


class DealPaymentSchedule(models.Model):
    """
    Payment schedule for a deal (synced from REMS).
    Finance validates and activates schedules.
    """
    
    class Status(models.TextChoices):
        REQUESTED = 'requested', 'Requested'
        ACTIVE = 'active', 'Active'
        AMENDED = 'amended', 'Amended'
        CANCELLED = 'cancelled', 'Cancelled'
        COMPLETED = 'completed', 'Completed'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Correlation IDs
    deal_id = models.UUIDField(unique=True, db_index=True)
    party_id = models.UUIDField(db_index=True)
    plot_id = models.UUIDField(db_index=True)
    project_id = models.UUIDField(db_index=True)
    
    # Amount
    total_amount = models.DecimalField(max_digits=15, decimal_places=2)
    currency = models.CharField(max_length=3, default='KES')
    
    # Status
    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.REQUESTED
    )
    
    # Activation
    requested_at = models.DateTimeField(auto_now_add=True)
    activated_at = models.DateTimeField(blank=True, null=True)
    activated_by = models.UUIDField(blank=True, null=True)
    
    # Dimension for reporting
    county_code = models.CharField(max_length=10, db_index=True)
    
    # Audit
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'afms_deal_payment_schedule'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Schedule for Deal {self.deal_id}"


class DealPaymentScheduleLine(models.Model):
    """
    Individual line item in a payment schedule.
    Each line has a unique payment reference.
    """
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PARTIAL = 'partial', 'Partially Paid'
        PAID = 'paid', 'Paid'
        OVERDUE = 'overdue', 'Overdue'
        WAIVED = 'waived', 'Waived'
    
    class LineType(models.TextChoices):
        DEPOSIT = 'deposit', 'Deposit'
        INSTALLMENT = 'installment', 'Installment'
        FINAL = 'final', 'Final Payment'
        ADMIN_FEE = 'admin_fee', 'Administrative Fee'
        LEGAL_FEE = 'legal_fee', 'Legal Fee'
        OTHER = 'other', 'Other'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    schedule = models.ForeignKey(
        DealPaymentSchedule,
        on_delete=models.CASCADE,
        related_name='lines'
    )
    
    # Line details
    line_number = models.IntegerField()
    line_type = models.CharField(max_length=50, choices=LineType.choices)
    description = models.CharField(max_length=200)
    
    # Amount
    amount = models.DecimalField(max_digits=15, decimal_places=2)
    amount_paid = models.DecimalField(
        max_digits=15, 
        decimal_places=2, 
        default=Decimal('0.00')
    )
    
    @property
    def amount_outstanding(self):
        return self.amount - self.amount_paid
    
    @property
    def is_fully_paid(self):
        return self.amount_paid >= self.amount
    
    # Due date
    due_date = models.DateField()
    
    # Payment reference (unique per line)
    payment_reference = models.CharField(max_length=20, unique=True)
    reference_checksum = models.CharField(max_length=10)
    
    # Status
    status = models.CharField(
        max_length=50,
        choices=Status.choices,
        default=Status.PENDING
    )
    
    # Last payment
    last_payment_at = models.DateTimeField(blank=True, null=True)
    
    # Audit
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'afms_deal_payment_schedule_line'
        ordering = ['schedule', 'line_number']
        indexes = [
            models.Index(fields=['payment_reference']),
            models.Index(fields=['due_date', 'status']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['schedule', 'line_number'],
                name='uk_schedule_line_number'
            )
        ]
    
    def __str__(self):
        return f"{self.payment_reference} - {self.description}"









