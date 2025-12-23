"""
Canonical data contracts and event payload shapes for the Payment Gateway Hub.

These are intentionally light-weight (dict/TypedDict) to stay framework-agnostic.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional


# ---- Core IDs ----

PartyId = str
DealId = str
ProjectId = str
PlotId = str
PaymentScheduleId = str
ScheduleLineId = str
InvoiceId = str
ReceiptId = str
InboundTransactionId = str
SettlementBatchId = str
JournalId = str
DocumentPackId = str


# ---- Gateway payloads ----

@dataclass
class PaymentIntentPayload:
    intent_id: str
    provider_code: str
    amount: Decimal
    currency: str
    customer_reference: str
    deal_id: DealId
    schedule_line_id: ScheduleLineId
    status: str
    provider_intent_id: Optional[str] = None
    expires_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class InboundTransactionPayload:
    inbound_transaction_id: InboundTransactionId
    provider_code: str
    provider_tx_id: str
    amount: Decimal
    fee_amount: Decimal
    net_amount: Decimal
    currency: str
    status: str
    reference: Optional[str] = None
    payer_phone: Optional[str] = None
    payer_name: Optional[str] = None
    schedule_line_ref: Optional[str] = None
    raw_payload: Dict[str, Any] = field(default_factory=dict)
    payload_hash: str = ""
    connector_version: str = "v1"
    processor_version: str = "v1"
    occurred_at: Optional[datetime] = None
    settled_at: Optional[datetime] = None
    settlement_batch_id: Optional[SettlementBatchId] = None
    idempotency_key: str = ""


@dataclass
class SettlementBatchPayload:
    settlement_batch_id: SettlementBatchId
    provider_code: str
    period_start: datetime
    period_end: datetime
    currency: str
    total_gross: Decimal
    total_fees: Decimal
    total_net: Decimal
    raw_payload: Dict[str, Any]
    payload_hash: str = ""
    received_at: Optional[datetime] = None


@dataclass
class MatchingProposalPayload:
    proposal_id: str
    inbound_transaction_id: InboundTransactionId
    schedule_line_id: ScheduleLineId
    confidence: Decimal
    reasons: List[str]
    amount_delta: Decimal
    date_delta_days: int


# ---- Events ----

@dataclass
class EventEnvelope:
    event_type: str
    correlation_id: str
    idempotency_key: str
    occurred_at: datetime
    connector_version: str
    processor_version: str
    payload: Dict[str, Any]
