"""Gateway ingestion models for canonical payment integration."""

from decimal import Decimal
from django.db import models
from finance.models.base import BaseModel, ImmutableModel


class GatewayProviderConfig(BaseModel):
    """Provider config stored with vault references and dual control metadata."""

    STATUS_CHOICES = [("ACTIVE", "Active"), ("PAUSED", "Paused"), ("DISABLED", "Disabled")]

    provider_code = models.CharField(max_length=50, primary_key=True)
    display_name = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PAUSED")
    vault_secret_ref = models.CharField(max_length=255, help_text="Reference to secret bundle in vault")
    webhook_secret_ref = models.CharField(max_length=255, blank=True)
    allowed_ips = models.JSONField(default=list, blank=True)
    features = models.JSONField(default=dict, blank=True)
    created_by_admin = models.CharField(max_length=50, blank=True)
    approved_by_admin = models.CharField(max_length=50, blank=True)
    dual_control_token = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = "finance_gateway_provider_config"
        indexes = [models.Index(fields=["status"])]

    def __str__(self) -> str:
        return f"{self.provider_code} ({self.status})"


class GatewayWebhookLog(BaseModel):
    """Immutable log of webhooks received from providers."""

    provider_code = models.CharField(max_length=50, db_index=True)
    received_at = models.DateTimeField(auto_now_add=True)
    headers = models.JSONField(default=dict)
    body = models.JSONField(default=dict)
    signature_valid = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20, choices=[("ACCEPTED", "Accepted"), ("REJECTED", "Rejected")], default="ACCEPTED"
    )
    idempotency_key = models.CharField(max_length=255, db_index=True)
    raw_hash = models.CharField(max_length=128, db_index=True)

    class Meta:
        db_table = "finance_gateway_webhook_log"
        ordering = ["-received_at"]

    def __str__(self) -> str:
        return f"{self.provider_code}:{self.idempotency_key}"


class InboundTransactionVault(ImmutableModel):
    """Canonical inbound transaction storage (immutable)."""

    STATUS_CHOICES = [
        ("RECEIVED", "Received"),
        ("PENDING_MATCH", "Pending Match"),
        ("MATCHED", "Matched"),
        ("POSTED", "Posted"),
        ("REJECTED", "Rejected"),
    ]

    provider_code = models.CharField(max_length=50, db_index=True)
    provider_tx_id = models.CharField(max_length=128, db_index=True)
    payment_intent_id = models.CharField(max_length=128, blank=True)
    schedule_line_ref = models.CharField(max_length=140, blank=True)
    amount = models.DecimalField(max_digits=19, decimal_places=4)
    fee_amount = models.DecimalField(max_digits=19, decimal_places=4, default=Decimal("0.0000"))
    net_amount = models.DecimalField(max_digits=19, decimal_places=4)
    currency = models.CharField(max_length=3, default="KES")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="RECEIVED", db_index=True)
    payer_phone = models.CharField(max_length=30, blank=True)
    payer_name = models.CharField(max_length=255, blank=True)
    reference = models.CharField(max_length=140, blank=True)
    raw_payload = models.JSONField()
    payload_hash = models.CharField(max_length=128, db_index=True)
    connector_version = models.CharField(max_length=50)
    processor_version = models.CharField(max_length=50)
    occurred_at = models.DateTimeField(null=True, blank=True)
    settled_at = models.DateTimeField(null=True, blank=True)
    settlement_batch_id = models.CharField(max_length=128, blank=True)
    idempotency_key = models.CharField(max_length=255, unique=True, db_index=True)

    class Meta:
        db_table = "finance_inbound_transaction_vault"
        unique_together = [["provider_code", "provider_tx_id"]]
        indexes = [
            models.Index(fields=["provider_code", "status"]),
            models.Index(fields=["reference"]),
            models.Index(fields=["payer_phone", "amount"]),
        ]

    def __str__(self) -> str:
        return f"{self.provider_code}:{self.provider_tx_id}:{self.amount}"


class GatewaySettlementBatch(ImmutableModel):
    """Imported settlement summaries linked to inbound transactions."""

    provider_code = models.CharField(max_length=50, db_index=True)
    settlement_batch_id = models.CharField(max_length=128, db_index=True)
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    currency = models.CharField(max_length=3, default="KES")
    total_gross = models.DecimalField(max_digits=19, decimal_places=4)
    total_fees = models.DecimalField(max_digits=19, decimal_places=4)
    total_net = models.DecimalField(max_digits=19, decimal_places=4)
    raw_payload = models.JSONField()
    payload_hash = models.CharField(max_length=128, db_index=True)

    class Meta:
        db_table = "finance_gateway_settlement_batch"
        unique_together = [["provider_code", "settlement_batch_id"]]

    def __str__(self) -> str:
        return f"{self.provider_code}:{self.settlement_batch_id}"
