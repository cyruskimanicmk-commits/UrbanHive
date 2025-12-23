"""Extended payments & reconciliation models for Kenya land selling."""

from decimal import Decimal
from django.db import models
from finance.models.base import BaseModel, ImmutableModel, ApprovalRequiredMixin
from finance.models.cash_management import BankAccount, MPesaAccount
from finance.models.customer_lifecycle import Receipt
from finance.models.payment_plans import DealPaymentScheduleLine, Deal
from finance.models.chart_of_accounts import LocationSegment, ProjectSegment, Dimension


class InboundTransaction(ImmutableModel):
    """Raw inbound transaction storage (bank, M-Pesa, card, SACCO)."""

    SOURCE_CHOICES = [
        ("BANK_STATEMENT", "Bank Statement"),
        ("MPESA_WEBHOOK", "M-Pesa Webhook"),
        ("MPESA_STATEMENT", "M-Pesa Statement"),
        ("CARD_GATEWAY", "Card Gateway"),
        ("MOBILE_MONEY", "Mobile Money"),
    ]

    source_type = models.CharField(max_length=50, choices=SOURCE_CHOICES, db_index=True)
    source_id = models.CharField(
        max_length=128, db_index=True, help_text="Provider transaction id / receipt"
    )
    account = models.ForeignKey(
        BankAccount, on_delete=models.PROTECT, null=True, blank=True, related_name="inbound_transactions"
    )
    mpesa_account = models.ForeignKey(
        MPesaAccount, on_delete=models.PROTECT, null=True, blank=True, related_name="inbound_transactions"
    )
    transaction_date = models.DateTimeField(db_index=True)
    amount = models.DecimalField(max_digits=19, decimal_places=4)
    currency = models.CharField(max_length=3, default="KES")
    payer_phone = models.CharField(max_length=30, blank=True)
    payer_name = models.CharField(max_length=255, blank=True)
    narrative = models.CharField(max_length=255, blank=True)
    reference = models.CharField(max_length=140, blank=True)
    raw_payload = models.JSONField(help_text="Exact provider payload as received")
    payload_hash = models.CharField(max_length=128, db_index=True)
    connector_version = models.CharField(max_length=50)
    processor_version = models.CharField(max_length=50)
    status = models.CharField(
        max_length=20,
        choices=[("UNMATCHED", "Unmatched"), ("MATCHED", "Matched"), ("POSTED", "Posted"), ("REJECTED", "Rejected")],
        default="UNMATCHED",
        db_index=True,
    )
    matched_receipt = models.ForeignKey(
        Receipt, null=True, blank=True, on_delete=models.PROTECT, related_name="matched_inbound_transactions"
    )
    match_confidence = models.DecimalField(max_digits=6, decimal_places=4, default=Decimal("0.0000"))
    matched_line = models.ForeignKey(
        DealPaymentScheduleLine, null=True, blank=True, on_delete=models.PROTECT, related_name="matched_inbound_transactions"
    )
    county = models.ForeignKey(LocationSegment, on_delete=models.PROTECT, null=True, blank=True)
    project = models.ForeignKey(ProjectSegment, on_delete=models.PROTECT, null=True, blank=True)
    parcel_dimension = models.ForeignKey(
        Dimension, on_delete=models.PROTECT, null=True, blank=True, related_name="inbound_parcel_dimensions"
    )
    plot_dimension = models.ForeignKey(
        Dimension, on_delete=models.PROTECT, null=True, blank=True, related_name="inbound_plot_dimensions"
    )
    channel_dimension = models.ForeignKey(
        Dimension, on_delete=models.PROTECT, null=True, blank=True, related_name="inbound_channel_dimensions"
    )
    ingestion_method = models.CharField(
        max_length=30,
        choices=[("WEBHOOK", "Webhook"), ("STATEMENT_IMPORT", "Statement Import"), ("MANUAL_UPLOAD", "Manual Upload")],
        default="WEBHOOK",
    )
    idempotency_key = models.CharField(max_length=255, unique=True, db_index=True)
    dead_lettered_at = models.DateTimeField(null=True, blank=True)
    dead_letter_reason = models.CharField(max_length=255, blank=True)
    retry_count = models.IntegerField(default=0)

    class Meta:
        db_table = "finance_inbound_transaction"
        indexes = [
            models.Index(fields=["transaction_date", "status"]),
            models.Index(fields=["reference", "status"]),
            models.Index(fields=["payer_phone", "amount"]),
        ]
        unique_together = [["source_type", "source_id"]]

    def __str__(self):
        return f"{self.source_type}:{self.source_id}:{self.amount}"


class PaymentClaim(ApprovalRequiredMixin, BaseModel):
    """Staff submitted claim with proof to Finance. Does not post money."""

    CLAIM_STATUS = [
        ("SUBMITTED", "Submitted"),
        ("UNDER_REVIEW", "Under Review"),
        ("MORE_INFO", "More Info Requested"),
        ("REJECTED", "Rejected"),
        ("MATCHED", "Matched"),
    ]

    deal = models.ForeignKey(Deal, on_delete=models.PROTECT, related_name="payment_claims")
    schedule_line = models.ForeignKey(
        DealPaymentScheduleLine, on_delete=models.PROTECT, related_name="payment_claims", null=True, blank=True
    )
    claimed_amount = models.DecimalField(max_digits=19, decimal_places=4)
    payer_phone = models.CharField(max_length=30, blank=True)
    claimed_reference = models.CharField(max_length=140, blank=True)
    evidence_links = models.JSONField(default=list, blank=True)
    notes = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=CLAIM_STATUS, default="SUBMITTED", db_index=True)
    matched_inbound = models.ForeignKey(
        InboundTransaction, null=True, blank=True, on_delete=models.PROTECT, related_name="payment_claims"
    )
    matched_receipt = models.ForeignKey(
        Receipt, null=True, blank=True, on_delete=models.PROTECT, related_name="payment_claims"
    )
    reason_code = models.CharField(max_length=50, blank=True)
    review_required = models.BooleanField(default=True)
    reviewed_by = models.ForeignKey(
        "auth.User", null=True, blank=True, on_delete=models.PROTECT, related_name="payment_claims_reviewed"
    )

    class Meta:
        db_table = "finance_payment_claim"
        indexes = [models.Index(fields=["status", "payer_phone"]), models.Index(fields=["deal", "status"])]

    def __str__(self):
        return f"Claim {self.id} - {self.deal_id}"


class MatchingRuleSet(BaseModel):
    """Project-specific matching tolerance and weights."""

    project = models.ForeignKey(ProjectSegment, on_delete=models.PROTECT, related_name="matching_rule_sets")
    amount_tolerance = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("1.00"))
    timing_window_days = models.IntegerField(default=3)
    phone_weight = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.35"))
    amount_weight = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.45"))
    reference_weight = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.20"))
    auto_match_threshold = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0.92"))
    allow_cross_customer = models.BooleanField(default=False)

    class Meta:
        db_table = "finance_matching_rule_set"
        unique_together = [["project", "created_at"]]

    def __str__(self):
        return f"Matching rules for {self.project_id}"


class ReconciliationRun(BaseModel):
    """A reconciliation run with segregation of duties and approvals."""

    RUN_TYPES = [("AUTO", "Auto"), ("MANUAL_REVIEW", "Manual Review")]
    run_type = models.CharField(max_length=20, choices=RUN_TYPES, default="AUTO")
    project = models.ForeignKey(ProjectSegment, on_delete=models.PROTECT, related_name="reconciliation_runs")
    mpesa_account = models.ForeignKey(MPesaAccount, on_delete=models.PROTECT, null=True, blank=True)
    bank_account = models.ForeignKey(BankAccount, on_delete=models.PROTECT, null=True, blank=True)
    started_by = models.ForeignKey(
        "auth.User", on_delete=models.PROTECT, related_name="reconciliation_runs_started", null=True
    )
    reviewed_by = models.ForeignKey(
        "auth.User", on_delete=models.PROTECT, related_name="reconciliation_runs_reviewed", null=True, blank=True
    )
    approved_by = models.ForeignKey(
        "auth.User", on_delete=models.PROTECT, related_name="reconciliation_runs_approved", null=True, blank=True
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ("IN_PROGRESS", "In Progress"),
            ("REVIEW_PENDING", "Review Pending"),
            ("APPROVAL_PENDING", "Approval Pending"),
            ("POSTED", "Posted"),
            ("REJECTED", "Rejected"),
        ],
        default="IN_PROGRESS",
        db_index=True,
    )
    auto_match_count = models.IntegerField(default=0)
    manual_match_count = models.IntegerField(default=0)
    rejected_count = models.IntegerField(default=0)
    variance_amount = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    notes = models.TextField(blank=True)

    class Meta:
        db_table = "finance_reconciliation_run"
        indexes = [models.Index(fields=["project", "status"])]

    def __str__(self):
        return f"ReconRun {self.id} ({self.status})"


class ReconciliationMatch(BaseModel):
    """Matches between inbound transactions and receipts/lines with allocations."""

    MATCH_METHODS = [
        ("AUTO", "Auto"),
        ("MANUAL", "Manual"),
        ("CLAIM", "Claim Assisted"),
    ]
    inbound = models.ForeignKey(InboundTransaction, on_delete=models.PROTECT, related_name="matches")
    receipt = models.ForeignKey(Receipt, on_delete=models.PROTECT, related_name="reconciliation_matches", null=True)
    schedule_line = models.ForeignKey(
        DealPaymentScheduleLine, on_delete=models.PROTECT, related_name="reconciliation_matches", null=True, blank=True
    )
    run = models.ForeignKey(ReconciliationRun, on_delete=models.PROTECT, related_name="matches")
    method = models.CharField(max_length=20, choices=MATCH_METHODS, default="AUTO")
    confidence = models.DecimalField(max_digits=6, decimal_places=4, default=Decimal("0.0000"))
    allocated_amount = models.DecimalField(max_digits=19, decimal_places=4)
    allocation_detail = models.JSONField(default=dict, blank=True)
    requires_dual_control = models.BooleanField(default=False)
    approved_by = models.ForeignKey(
        "auth.User", null=True, blank=True, on_delete=models.PROTECT, related_name="reconciliation_matches_approved"
    )
    posted_journal = models.ForeignKey(
        "finance.Journal", null=True, blank=True, on_delete=models.PROTECT, related_name="reconciliation_matches"
    )
    external_transaction = models.ForeignKey(
        "finance.ExternalTransaction",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="reconciliation_matches",
    )
    statement_line = models.ForeignKey(
        "finance.StatementLine",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="reconciliation_matches",
    )
    decision = models.CharField(
        max_length=20,
        choices=[("APPROVED", "Approved"), ("REJECTED", "Rejected")],
        null=True,
        blank=True,
        db_index=True,
    )
    decision_reason = models.CharField(max_length=255, blank=True)
    decided_by = models.ForeignKey(
        "auth.User", null=True, blank=True, on_delete=models.PROTECT, related_name="reconciliation_matches_decided"
    )
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "finance_reconciliation_match"
        indexes = [
            models.Index(fields=["method", "confidence"]),
            models.Index(fields=["run", "schedule_line"]),
            models.Index(fields=["decision", "created_at"]),
        ]

    def __str__(self):
        return f"Match {self.id} ({self.method})"
