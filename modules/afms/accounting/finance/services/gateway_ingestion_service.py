"""Finance-side ingestion of gateway hub events into vault, matching, and posting."""

from __future__ import annotations

import hashlib
from decimal import Decimal
from typing import Dict, Any, Optional

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from finance.models.gateway_ingestion import InboundTransactionVault
from finance.models.reconciliation_ext import MatchingRuleSet, ReconciliationMatch, ReconciliationRun
from finance.models.customer_lifecycle import Receipt
from finance.models.payment_plans import DealPaymentScheduleLine
from finance.models.journal import Journal, PostingProfile
from finance.services.reconciliation_ext_service import MatchingEngine
from finance.services.journal_service import JournalService
from finance.services.payment_plan_service import PaymentPlanService


def _hash_payload(payload: Dict[str, Any]) -> str:
    return hashlib.sha256(str(payload).encode("utf-8")).hexdigest()


class GatewayIngestionService:
    """Persist inbound transactions and trigger matching/posting."""

    @staticmethod
    @transaction.atomic
    def ingest_webhook_payload(payload: Dict[str, Any]) -> InboundTransactionVault:
        idem = payload.get("idempotency_key")
        existing = InboundTransactionVault.objects.filter(idempotency_key=idem).first()
        if existing:
            return existing
        tx = InboundTransactionVault.objects.create(
            provider_code=payload.get("provider_code", ""),
            provider_tx_id=str(payload.get("provider_tx_id", "")),
            payment_intent_id=payload.get("payment_intent_id", ""),
            schedule_line_ref=payload.get("schedule_line_ref", ""),
            amount=Decimal(str(payload.get("amount", "0"))),
            fee_amount=Decimal(str(payload.get("fee_amount", "0"))),
            net_amount=Decimal(str(payload.get("net_amount", payload.get("amount", "0")))),
            currency=payload.get("currency", "KES"),
            status="PENDING_MATCH",
            payer_phone=payload.get("payer_phone", "") or "",
            payer_name=payload.get("payer_name", "") or "",
            reference=payload.get("reference", "") or "",
            raw_payload=payload.get("raw_payload", payload),
            payload_hash=payload.get("payload_hash") or _hash_payload(payload),
            connector_version=payload.get("connector_version", "v1"),
            processor_version=payload.get("processor_version", "v1"),
            occurred_at=payload.get("occurred_at") or timezone.now(),
            settled_at=payload.get("settled_at"),
            settlement_batch_id=payload.get("settlement_batch_id", ""),
            idempotency_key=idem,
        )
        return tx

    @staticmethod
    @transaction.atomic
    def propose_match(tx: InboundTransactionVault, rule_set: Optional[MatchingRuleSet] = None) -> ReconciliationMatch:
        if not rule_set:
            rule_set = MatchingRuleSet.objects.order_by("-created_at").first()
        engine = MatchingEngine(rule_set)
        proposal = engine.propose(tx)
        match = ReconciliationMatch.objects.create(
            inbound_transaction=tx,
            schedule_line=proposal.schedule_line if proposal and proposal.schedule_line else None,
            confidence=proposal.confidence if proposal else Decimal("0"),
            status="PROPOSED",
            reasons=proposal.reasons if proposal else [],
            amount_delta=proposal.amount_delta if proposal else Decimal("0"),
            date_delta=proposal.date_delta_days if proposal else 0,
        )
        tx.status = "MATCHED" if match.schedule_line else "PENDING_MATCH"
        tx.matched_line = match.schedule_line
        tx.match_confidence = match.confidence
        tx.save(update_fields=["status", "matched_line", "match_confidence", "updated_at"])
        return match

    @staticmethod
    @transaction.atomic
    def post_receipt_from_match(match: ReconciliationMatch, posting_profile: PostingProfile) -> Receipt:
        if not match.schedule_line:
            raise ValidationError("Match must have schedule_line to post receipt")
        schedule_line: DealPaymentScheduleLine = match.schedule_line
        amount = match.inbound_transaction.amount

        # Apply allocation via PaymentPlanService
        PaymentPlanService.allocate_payment(schedule_line, amount)

        receipt = Receipt.objects.create(
            receipt_number=f"RC-{match.inbound_transaction.id}",
            receipt_date=timezone.now().date(),
            customer_id=schedule_line.schedule.deal.customer_id,
            customer_name=schedule_line.schedule.deal.customer_name,
            payment_method="BANK_TRANSFER",
            payment_reference=match.inbound_transaction.reference,
            amount=amount,
            bank_account=None,
            mpesa_transaction=None,
            journal=None,
        )

        journal = JournalService.create_from_receipt(receipt, posting_profile)
        receipt.journal = journal
        receipt.gateway_inbound = match.inbound_transaction
        receipt.save(update_fields=["journal", "gateway_inbound"])

        match.status = "ACCEPTED"
        match.decided_at = timezone.now()
        match.save(update_fields=["status", "decided_at"])

        return receipt
