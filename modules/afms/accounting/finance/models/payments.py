"""Payments and banking integration models."""

from decimal import Decimal
from django.db import models
from django.utils import timezone

from finance.models.base import BaseModel, ImmutableModel, ApprovalRequiredMixin
from finance.models.cash_management import BankAccount, MPesaAccount
from finance.models.chart_of_accounts import ProjectSegment, LocationSegment, Dimension
from finance.models.customer_lifecycle import Receipt
from finance.models.payment_plans import DealPaymentScheduleLine, Deal


class ConnectorConfig(ApprovalRequiredMixin, BaseModel):
    """Gateway/bank connector configuration with dual control."""

    CONNECTOR_CHOICES = [
        ("FLUTTERWAVE", "Flutterwave"),
        ("BANK_API_GENERIC", "Generic Bank API"),
    ]

    connector = models.CharField(max_length=50, choices=CONNECTOR_CHOICES, unique=True)
    config = models.JSONField(default=dict, blank=True, help_text="Non-secret configuration.")
    secret_ref = models.CharField(
        max_length=255,
        help_text="Reference to vault/secret manager entry for API keys and signing secrets.",
    )
    webhook_signing_secret_ref = models.CharField(
        max_length=255,
        help_text="Reference to vault/secret manager entry for webhook signature verification.",
    )
    rate_limit_per_min = models.IntegerField(default=60)
    status = models.CharField(
        max_length=20,
        choices=[("ACTIVE", "Active"), ("DISABLED", "Disabled")],
        default="ACTIVE",
        db_index=True,
    )
    rotated_at = models.DateTimeField(null=True, blank=True)
    admin_approved_by = models.ForeignKey(
        "auth.User", null=True, blank=True, on_delete=models.PROTECT, related_name="connector_admin_approvals"
    )
    second_admin_approved_by = models.ForeignKey(
        "auth.User", null=True, blank=True, on_delete=models.PROTECT, related_name="connector_second_admin_approvals"
    )

    class Meta:
        db_table = "finance_connector_config"

    def mark_rotated(self):
        self.rotated_at = timezone.now()
        self.save(update_fields=["rotated_at", "updated_at"])


class PaymentIntent(ApprovalRequiredMixin, BaseModel):
    """Intent to collect or disburse funds, linked to deal and schedule line."""

    INTENT_TYPES = [
        ("DEPOSIT", "Deposit"),
        ("INSTALLMENT", "Installment"),
        ("REFUND", "Refund"),
        ("VENDOR_PAYOUT", "Vendor Payout"),
        ("COMMISSION_PAYOUT", "Commission Payout"),
    ]
    STATUS_CHOICES = [
        ("CREATED", "Created"),
        ("REQUIRES_ACTION", "Requires Action"),
        ("PROCESSING", "Processing"),
        ("SUCCEEDED", "Succeeded"),
        ("FAILED", "Failed"),
        ("CANCELLED", "Cancelled"),
        ("EXPIRED", "Expired"),
    ]

    intent_type = models.CharField(max_length=30, choices=INTENT_TYPES)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="CREATED", db_index=True)
    deal = models.ForeignKey(Deal, on_delete=models.PROTECT, related_name="payment_intents", null=True, blank=True)
    schedule_line = models.ForeignKey(
        DealPaymentScheduleLine,
        on_delete=models.PROTECT,
        related_name="payment_intents",
        null=True,
        blank=True,
    )
    customer_id = models.CharField(max_length=64, db_index=True)
    amount = models.DecimalField(max_digits=19, decimal_places=4)
    currency = models.CharField(max_length=3, default="KES")
    customer_reference = models.CharField(max_length=40, db_index=True, help_text="Short code shared with customer")
    provider_intent_id = models.CharField(max_length=128, blank=True, db_index=True)
    connector = models.CharField(max_length=50, choices=ConnectorConfig.CONNECTOR_CHOICES)
    idempotency_key = models.CharField(max_length=255, unique=True, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    receipt = models.ForeignKey(Receipt, null=True, blank=True, on_delete=models.PROTECT, related_name="payment_intents")
    journal = models.ForeignKey(
        "finance.Journal", null=True, blank=True, on_delete=models.PROTECT, related_name="payment_intents"
    )
    dual_control_required = models.BooleanField(default=False)
    approved_by = models.ForeignKey(
        "auth.User", null=True, blank=True, on_delete=models.PROTECT, related_name="payment_intents_approved"
    )

    class Meta:
        db_table = "finance_payment_intent"
        indexes = [
            models.Index(fields=["customer_reference", "status"]),
            models.Index(fields=["deal", "status"]),
        ]

    def __str__(self):
        return f"Intent {self.id} {self.intent_type} {self.amount}"


class ExternalTransaction(ImmutableModel):
    """Normalized external transaction from gateways or banks."""

    SOURCE_CHOICES = [
        ("GATEWAY_WEBHOOK", "Gateway Webhook"),
        ("BANK_STATEMENT", "Bank Statement"),
        ("MANUAL_UPLOAD", "Manual Upload"),
    ]
    STATUS_CHOICES = [
        ("RECEIVED", "Received"),
        ("PENDING_CLEARING", "Pending Clearing"),
        ("SETTLED", "Settled"),
        ("FAILED", "Failed"),
        ("CHARGEDBACK", "Chargeback"),
        ("REFUNDED", "Refunded"),
    ]

    payment_intent = models.ForeignKey(
        PaymentIntent, null=True, blank=True, on_delete=models.PROTECT, related_name="external_transactions"
    )
    source_type = models.CharField(max_length=30, choices=SOURCE_CHOICES, db_index=True)
    source_id = models.CharField(max_length=128, db_index=True, help_text="Provider transaction id")
    amount = models.DecimalField(max_digits=19, decimal_places=4)
    currency = models.CharField(max_length=3, default="KES")
    fee_amount = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    net_amount = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default="RECEIVED", db_index=True)
    raw_payload = models.JSONField()
    payload_hash = models.CharField(max_length=128, db_index=True)
    connector_version = models.CharField(max_length=50)
    processor_version = models.CharField(max_length=50)
    occurred_at = models.DateTimeField(db_index=True)
    settled_at = models.DateTimeField(null=True, blank=True)
    idempotency_key = models.CharField(max_length=255, unique=True, db_index=True)
    account = models.ForeignKey(
        BankAccount, on_delete=models.PROTECT, null=True, blank=True, related_name="external_transactions"
    )
    mpesa_account = models.ForeignKey(
        MPesaAccount, on_delete=models.PROTECT, null=True, blank=True, related_name="external_transactions"
    )
    statement_line = models.ForeignKey(
        "finance.StatementLine", on_delete=models.PROTECT, null=True, blank=True, related_name="external_transactions"
    )

    class Meta:
        db_table = "finance_external_transaction"
        unique_together = [["source_type", "source_id"]]
        indexes = [
            models.Index(fields=["status", "occurred_at"]),
            models.Index(fields=["payment_intent", "status"]),
        ]

    def __str__(self):
        return f"{self.source_type}:{self.source_id}:{self.amount}"


class SettlementBatch(BaseModel):
    """Batch of settlements from connector to bank account."""

    connector = models.CharField(max_length=50, choices=ConnectorConfig.CONNECTOR_CHOICES)
    batch_reference = models.CharField(max_length=128, db_index=True)
    payout_account = models.ForeignKey(
        BankAccount, on_delete=models.PROTECT, related_name="settlement_batches", null=True, blank=True
    )
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    total_gross = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    total_fees = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    total_net = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    currency = models.CharField(max_length=3, default="KES")
    status = models.CharField(
        max_length=20, choices=[("OPEN", "Open"), ("POSTED", "Posted"), ("RECONCILED", "Reconciled")], default="OPEN"
    )

    class Meta:
        db_table = "finance_settlement_batch"
        indexes = [models.Index(fields=["connector", "batch_reference"])]

    def __str__(self):
        return f"SettlementBatch {self.batch_reference}"


class SettlementBatchItem(BaseModel):
    """Allocation of an external transaction into a settlement batch."""

    batch = models.ForeignKey(
        SettlementBatch, on_delete=models.PROTECT, related_name="items", db_index=True
    )
    external_transaction = models.ForeignKey(
        ExternalTransaction, on_delete=models.PROTECT, related_name="settlement_items"
    )
    allocated_gross = models.DecimalField(max_digits=19, decimal_places=4)
    allocated_fee = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    allocated_net = models.DecimalField(max_digits=19, decimal_places=4)

    class Meta:
        db_table = "finance_settlement_batch_item"
        unique_together = [["batch", "external_transaction"]]


class StatementLine(ImmutableModel):
    """Normalized bank/connector statement line."""

    SOURCE_CHOICES = [("API_PULL", "API Pull"), ("FILE_UPLOAD", "File Upload"), ("MANUAL_UPLOAD", "Manual Upload")]

    account = models.ForeignKey(BankAccount, on_delete=models.PROTECT, related_name="statement_lines")
    statement_date = models.DateField()
    value_date = models.DateField()
    amount = models.DecimalField(max_digits=19, decimal_places=4)
    currency = models.CharField(max_length=3, default="KES")
    reference = models.CharField(max_length=140, db_index=True)
    narrative = models.CharField(max_length=255, blank=True)
    hash = models.CharField(max_length=128, db_index=True)
    raw_payload = models.JSONField()
    connector = models.CharField(max_length=50, choices=ConnectorConfig.CONNECTOR_CHOICES)
    ingestion_method = models.CharField(max_length=30, choices=SOURCE_CHOICES, default="API_PULL")
    status = models.CharField(
        max_length=20,
        choices=[("UNMATCHED", "Unmatched"), ("MATCHED", "Matched"), ("POSTED", "Posted")],
        default="UNMATCHED",
        db_index=True,
    )
    county = models.ForeignKey(LocationSegment, on_delete=models.PROTECT, null=True, blank=True)
    project = models.ForeignKey(ProjectSegment, on_delete=models.PROTECT, null=True, blank=True)
    channel_dimension = models.ForeignKey(
        Dimension, on_delete=models.PROTECT, null=True, blank=True, related_name="statement_channel_dimensions"
    )

    class Meta:
        db_table = "finance_statement_line"
        unique_together = [["account", "hash"]]
        indexes = [models.Index(fields=["statement_date", "status"])]

    def __str__(self):
        return f"Stmt {self.account_id} {self.statement_date} {self.amount}"
