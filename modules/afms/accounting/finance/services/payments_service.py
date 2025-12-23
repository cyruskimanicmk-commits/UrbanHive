"""Payments ingestion, webhook handling, and posting orchestration."""

import hashlib
import hmac
import logging
from decimal import Decimal
from typing import Dict, Optional
import os

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from finance.models import (
    PaymentIntent,
    ExternalTransaction,
    StatementLine,
    ConnectorConfig,
    Receipt,
    DealPaymentScheduleLine,
    Journal,
)
from finance.models.reconciliation_ext import InboundTransaction, MatchingRuleSet, ReconciliationRun, ReconciliationMatch
from finance.services.reconciliation_ext_service import MatchingEngine
from integration_layer.core.services.outbox import enqueue_outbox

logger = logging.getLogger(__name__)


def _hash_payload(payload: Dict) -> str:
    return hashlib.sha256(str(payload).encode("utf-8")).hexdigest()


def resolve_secret(ref: str) -> str:
    """
    Resolve secret by ref.
    Current strategy: if ref is in env, use it; else treat ref as raw secret.
    This is a placeholder for vault integration.
    """
    if not ref:
        return ""
    env_val = os.environ.get(ref)
    return env_val if env_val is not None else ref


class SignatureVerifier:
    """Simple HMAC verifier using stored webhook secret refs."""

    @staticmethod
    def verify(signature: str, body: bytes, secret: str) -> bool:
        computed = hmac.new(secret.encode("utf-8"), body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(computed, signature)


class PaymentIntentService:
    """Manage payment intents lifecycle."""

    @staticmethod
    @transaction.atomic
    def create_intent(**kwargs) -> PaymentIntent:
        intent = PaymentIntent.objects.create(**kwargs)
        return intent

    @staticmethod
    @transaction.atomic
    def mark_status(intent: PaymentIntent, status: str, provider_intent_id: Optional[str] = None):
        intent.status = status
        if provider_intent_id:
            intent.provider_intent_id = provider_intent_id
        intent.save(update_fields=["status", "provider_intent_id", "updated_at"])
        return intent


class IngestionPipeline:
    """Ingest external events/statements into immutable vault + matching."""

    @staticmethod
    @transaction.atomic
    def ingest_external_transaction(
        *,
        payment_intent: Optional[PaymentIntent],
        source_type: str,
        source_id: str,
        payload: Dict,
        connector_version: str,
        processor_version: str,
        status: str,
        account=None,
        mpesa_account=None,
        idempotency_key: str,
    ) -> ExternalTransaction:
        existing = ExternalTransaction.objects.filter(idempotency_key=idempotency_key).first()
        if existing:
            return existing
        payload_hash = _hash_payload(payload)
        amount = Decimal(str(payload.get("amount")))
        fee_amount = Decimal(str(payload.get("fee_amount", "0")))
        net_amount = Decimal(str(payload.get("net_amount", amount - fee_amount)))
        tx = ExternalTransaction.objects.create(
            payment_intent=payment_intent,
            source_type=source_type,
            source_id=source_id,
            amount=amount,
            currency=payload.get("currency", "KES"),
            fee_amount=fee_amount,
            net_amount=net_amount,
            status=status,
            raw_payload=payload,
            payload_hash=payload_hash,
            connector_version=connector_version,
            processor_version=processor_version,
            occurred_at=payload.get("occurred_at", timezone.now()),
            settled_at=payload.get("settled_at"),
            idempotency_key=idempotency_key,
            account=account,
            mpesa_account=mpesa_account,
        )
        return tx

    @staticmethod
    @transaction.atomic
    def ingest_statement_line(
        *,
        account,
        statement_date,
        value_date,
        amount,
        currency,
        reference,
        narrative,
        connector,
        ingestion_method,
        payload: Dict,
    ) -> StatementLine:
        payload_hash = _hash_payload(payload)
        existing = StatementLine.objects.filter(account=account, hash=payload_hash).first()
        if existing:
            return existing
        return StatementLine.objects.create(
            account=account,
            statement_date=statement_date,
            value_date=value_date,
            amount=Decimal(str(amount)),
            currency=currency,
            reference=reference or "",
            narrative=narrative or "",
            hash=payload_hash,
            raw_payload=payload,
            connector=connector,
            ingestion_method=ingestion_method,
        )

    @staticmethod
    @transaction.atomic
    def ingest_inbound_for_matching(external_tx: ExternalTransaction, payload: Dict) -> InboundTransaction:
        existing = InboundTransaction.objects.filter(idempotency_key=external_tx.idempotency_key).first()
        if existing:
            return existing
        inbound = InboundTransaction.objects.create(
            source_type=external_tx.source_type,
            source_id=external_tx.source_id,
            transaction_date=external_tx.occurred_at,
            amount=external_tx.amount,
            currency=external_tx.currency,
            payer_phone=payload.get("payer_phone", ""),
            payer_name=payload.get("payer_name", ""),
            narrative=payload.get("narrative", ""),
            reference=payload.get("reference", ""),
            raw_payload=payload,
            payload_hash=_hash_payload(payload),
            connector_version=external_tx.connector_version,
            processor_version=external_tx.processor_version,
            ingestion_method="WEBHOOK",
            idempotency_key=external_tx.idempotency_key,
        )
        return inbound

    @staticmethod
    @transaction.atomic
    def attempt_auto_match(external_tx: ExternalTransaction, inbound: InboundTransaction) -> Optional[ReconciliationMatch]:
        # Try by linked payment intent receipt first
        if external_tx.payment_intent and external_tx.payment_intent.receipt_id:
            receipt = external_tx.payment_intent.receipt
            run = ReconciliationRun.objects.create(
                project=getattr(receipt, "project", None),
                bank_account=external_tx.account,
                started_by=None,
                status="IN_PROGRESS",
            )
            match = ReconciliationMatch.objects.create(
                inbound=inbound,
                receipt=receipt,
                run=run,
                method="AUTO",
                confidence=Decimal("1.0"),
                allocated_amount=receipt.amount,
                allocation_detail={"by": "payment_intent"},
                requires_dual_control=False,
            )
            inbound.status = "MATCHED"
            inbound.matched_receipt = receipt
            inbound.match_confidence = Decimal("1.0")
            inbound.save(update_fields=["status", "matched_receipt", "match_confidence", "updated_at"])
            enqueue_outbox(
                event_type="MatchConfirmed",
                aggregate_id=str(receipt.id),
                payload={
                    "inbound_transaction_id": str(inbound.id),
                    "receipt_id": str(receipt.id),
                    "deal_id": getattr(receipt, "deal_id", None),
                    "amount": str(receipt.amount),
                    "method": "AUTO",
                    "confidence": "1.0",
                },
            )
            return match

        # Fallback to project matching rules
        rules = None
        # choose rules by project on schedule line if available
        if external_tx.payment_intent and external_tx.payment_intent.schedule_line:
            rules = MatchingRuleSet.objects.filter(project=external_tx.payment_intent.schedule_line.project).first()
        if not rules:
            rules = MatchingRuleSet.objects.first()
        if not rules:
            return None
        run = ReconciliationRun.objects.create(
            project=rules.project,
            bank_account=external_tx.account,
            started_by=None,
            status="IN_PROGRESS",
        )
        return MatchingEngine.auto_match(inbound=inbound, project_rules=rules, run=run)


class PostingService:
    """Simplified posting hooks (placeholder for full journal logic)."""

    @staticmethod
    @transaction.atomic
    def post_receipt_for_settlement(intent: PaymentIntent, external_tx: ExternalTransaction):
        if intent.receipt_id:
            return intent.receipt
        receipt = Receipt.objects.create(
            receipt_number=f"RCT-{timezone.now().strftime('%Y%m%d%H%M%S')}",
            receipt_date=timezone.now().date(),
            customer_id=intent.customer_id,
            customer_name=intent.metadata.get("customer_name", ""),
            payment_method="BANK_TRANSFER",
            payment_reference=external_tx.source_id,
            amount=intent.amount,
            bank_account=external_tx.account,
            status="POSTED",
        )
        intent.receipt = receipt
        intent.status = "SUCCEEDED"
        intent.save(update_fields=["receipt", "status", "updated_at"])
        # Placeholder journal posting
        journal = Journal.objects.create(
            journal_number=f"JNL-{timezone.now().strftime('%Y%m%d%H%M%S')}",
            journal_date=timezone.now().date(),
            journal_type=None,
            posting_profile=None,
            source_module="FINANCE",
            source_document_id=str(intent.id),
            source_document_type="PaymentIntent",
            description="Auto-posted receipt",
            status="POSTED",
            idempotency_key=f"{intent.id}-receipt",
        )
        intent.journal = journal
        intent.save(update_fields=["journal", "updated_at"])
        external_tx.status = "SETTLED"
        external_tx.settled_at = timezone.now()
        external_tx.save(update_fields=["status", "settled_at", "updated_at"])
        return receipt

    @staticmethod
    @transaction.atomic
    def post_refund(intent: PaymentIntent, external_tx: ExternalTransaction):
        # Placeholder refund posting: reverse receipt with new journal
        journal = Journal.objects.create(
            journal_number=f"JNL-R-{timezone.now().strftime('%Y%m%d%H%M%S')}",
            journal_date=timezone.now().date(),
            journal_type=None,
            posting_profile=None,
            source_module="FINANCE",
            source_document_id=str(intent.id),
            source_document_type="PaymentIntentRefund",
            description="Refund posted",
            status="POSTED",
            idempotency_key=f"{intent.id}-refund",
        )
        intent.journal = journal
        intent.status = "SUCCEEDED"
        intent.save(update_fields=["journal", "status", "updated_at"])
        external_tx.status = "REFUNDED"
        external_tx.settled_at = timezone.now()
        external_tx.save(update_fields=["status", "settled_at", "updated_at"])
        return journal

    @staticmethod
    @transaction.atomic
    def post_payout(intent: PaymentIntent, external_tx: ExternalTransaction):
        journal = Journal.objects.create(
            journal_number=f"JNL-PY-{timezone.now().strftime('%Y%m%d%H%M%S')}",
            journal_date=timezone.now().date(),
            journal_type=None,
            posting_profile=None,
            source_module="FINANCE",
            source_document_id=str(intent.id),
            source_document_type="PaymentIntentPayout",
            description="Payout posted",
            status="POSTED",
            idempotency_key=f"{intent.id}-payout",
        )
        intent.journal = journal
        intent.status = "SUCCEEDED"
        intent.save(update_fields=["journal", "status", "updated_at"])
        external_tx.status = "SETTLED"
        external_tx.settled_at = timezone.now()
        external_tx.save(update_fields=["status", "settled_at", "updated_at"])
        return journal
