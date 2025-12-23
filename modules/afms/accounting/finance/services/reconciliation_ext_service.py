"""Extended reconciliation services: ingestion, claims, matching, dual control."""

import hashlib
from decimal import Decimal
from typing import Dict, Optional, Tuple
from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from finance.models import (
    InboundTransaction,
    PaymentClaim,
    MatchingRuleSet,
    ReconciliationRun,
    ReconciliationMatch,
    Receipt,
    DealPaymentScheduleLine,
    Journal,
)
from integration_layer.core.services.outbox import enqueue_outbox


def _hash_payload(payload: Dict) -> str:
    raw = str(payload).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class IngestionService:
    """Handle webhook/statement ingestion with idempotency + immutability."""

    @staticmethod
    @transaction.atomic
    def ingest(source_type: str, source_id: str, payload: Dict, connector_version: str, processor_version: str,
               idempotency_key: str, ingestion_method: str = "WEBHOOK") -> InboundTransaction:
        existing = InboundTransaction.objects.filter(idempotency_key=idempotency_key).first()
        if existing:
            return existing

        payload_hash = _hash_payload(payload)
        tx = InboundTransaction.objects.create(
            source_type=source_type,
            source_id=source_id,
            transaction_date=payload.get("transaction_date", timezone.now()),
            amount=Decimal(str(payload.get("amount"))),
            currency=payload.get("currency", "KES"),
            payer_phone=payload.get("payer_phone", ""),
            payer_name=payload.get("payer_name", ""),
            narrative=payload.get("narrative", ""),
            reference=payload.get("reference", ""),
            raw_payload=payload,
            payload_hash=payload_hash,
            connector_version=connector_version,
            processor_version=processor_version,
            ingestion_method=ingestion_method,
            idempotency_key=idempotency_key,
        )
        return tx


class PaymentClaimService:
    """Workflow for payment claims without clearing funds."""

    @staticmethod
    @transaction.atomic
    def submit(deal, schedule_line: Optional[DealPaymentScheduleLine], amount, payer_phone, reference,
               evidence_links, notes, user) -> PaymentClaim:
        claim = PaymentClaim.objects.create(
            deal=deal,
            schedule_line=schedule_line,
            claimed_amount=Decimal(str(amount)),
            payer_phone=payer_phone or "",
            claimed_reference=reference or "",
            evidence_links=evidence_links or [],
            notes=notes or "",
            created_by=user,
            approval_status="PENDING",
            status="SUBMITTED",
        )
        return claim

    @staticmethod
    @transaction.atomic
    def request_more_info(claim: PaymentClaim, notes: str, user):
        if claim.status not in ["SUBMITTED", "UNDER_REVIEW"]:
            raise ValidationError("Cannot request info in current status")
        claim.status = "MORE_INFO"
        claim.notes = notes
        claim.reviewed_by = user
        claim.save(update_fields=["status", "notes", "reviewed_by", "updated_at"])
        return claim

    @staticmethod
    @transaction.atomic
    def reject(claim: PaymentClaim, reason_code: str, notes: str, user):
        if claim.status not in ["SUBMITTED", "UNDER_REVIEW", "MORE_INFO"]:
            raise ValidationError("Cannot reject in current status")
        claim.status = "REJECTED"
        claim.reason_code = reason_code
        claim.notes = notes
        claim.reviewed_by = user
        claim.approval_status = "REJECTED"
        claim.save(update_fields=["status", "reason_code", "notes", "reviewed_by", "approval_status", "updated_at"])
        return claim

    @staticmethod
    @transaction.atomic
    def match_claim(claim: PaymentClaim, inbound: InboundTransaction, receipt: Optional[Receipt], user):
        claim.status = "MATCHED"
        claim.matched_inbound = inbound
        claim.matched_receipt = receipt
        claim.reviewed_by = user
        claim.approval_status = "APPROVED"
        claim.save(update_fields=["status", "matched_inbound", "matched_receipt", "reviewed_by", "approval_status"])
        return claim


class MatchingEngine:
    """Score and create matches with per-project weights."""

    @staticmethod
    def score(inbound: InboundTransaction, receipt: Receipt, rules: MatchingRuleSet) -> Decimal:
        score = Decimal("0.0")
        # amount tolerance
        amt_diff = abs(Decimal(receipt.amount) - Decimal(inbound.amount))
        if amt_diff <= rules.amount_tolerance:
            score += rules.amount_weight
        else:
            score += max(Decimal("0"), rules.amount_weight * Decimal(1 - (amt_diff / max(Decimal("1"), inbound.amount))))
        # phone
        if inbound.payer_phone and inbound.payer_phone in getattr(receipt, "customer_phone", inbound.payer_phone):
            score += rules.phone_weight
        # reference
        if inbound.reference and receipt.payment_reference and inbound.reference in receipt.payment_reference:
            score += rules.reference_weight
        return min(score, Decimal("1.0"))

    @staticmethod
    @transaction.atomic
    def auto_match(inbound: InboundTransaction, project_rules: MatchingRuleSet, run: ReconciliationRun) -> Optional[ReconciliationMatch]:
        candidates = Receipt.objects.filter(
            payment_reference__isnull=False,
            status="POSTED",
            receipt_date__gte=inbound.transaction_date.date() - timezone.timedelta(days=project_rules.timing_window_days),
            receipt_date__lte=inbound.transaction_date.date() + timezone.timedelta(days=project_rules.timing_window_days),
        )
        best: Tuple[Optional[Receipt], Decimal] = (None, Decimal("0"))
        for r in candidates:
            score = MatchingEngine.score(inbound, r, project_rules)
            if score > best[1]:
                best = (r, score)
        receipt, score = best
        if receipt and score >= project_rules.auto_match_threshold:
            match = ReconciliationMatch.objects.create(
                inbound=inbound,
                receipt=receipt,
                run=run,
                method="AUTO",
                confidence=score,
                allocated_amount=receipt.amount,
                allocation_detail={"auto": True},
                requires_dual_control=False,
                created_by=run.started_by,
            )
            inbound.status = "MATCHED"
            inbound.matched_receipt = receipt
            inbound.match_confidence = score
            inbound.save(update_fields=["status", "matched_receipt", "match_confidence", "updated_at"])
            run.auto_match_count += 1
            run.save(update_fields=["auto_match_count", "updated_at"])
            enqueue_outbox(
                event_type="MatchConfirmed",
                aggregate_id=str(receipt.id),
                payload={
                    "inbound_transaction_id": str(inbound.id),
                    "receipt_id": str(receipt.id),
                    "deal_id": getattr(receipt, "deal_id", None),
                    "amount": str(receipt.amount),
                    "method": "AUTO",
                    "confidence": str(score),
                },
            )
            return match
        return None


class ReconciliationRunService:
    """Manage segregation-of-duties lifecycle."""

    @staticmethod
    @transaction.atomic
    def start(project, mpesa_account, bank_account, user) -> ReconciliationRun:
        return ReconciliationRun.objects.create(
            project=project,
            mpesa_account=mpesa_account,
            bank_account=bank_account,
            run_type="AUTO",
            started_by=user,
            status="IN_PROGRESS",
        )

    @staticmethod
    @transaction.atomic
    def submit_for_review(run: ReconciliationRun, notes: str, user):
        if run.status != "IN_PROGRESS":
            raise ValidationError("Run not in progress")
        run.status = "REVIEW_PENDING"
        run.notes = notes or ""
        run.reviewed_by = user
        run.save(update_fields=["status", "notes", "reviewed_by", "updated_at"])
        return run

    @staticmethod
    @transaction.atomic
    def approve(run: ReconciliationRun, user):
        if run.status != "REVIEW_PENDING":
            raise ValidationError("Run must be in review state")
        if run.reviewed_by and run.reviewed_by == user:
            raise ValidationError("Dual control required - different approver")
        run.status = "POSTED"
        run.approved_by = user
        run.save(update_fields=["status", "approved_by", "updated_at"])
        return run

    @staticmethod
    @transaction.atomic
    def record_manual_match(run: ReconciliationRun, inbound: InboundTransaction, receipt: Receipt,
                            schedule_line: Optional[DealPaymentScheduleLine], allocated_amount: Decimal,
                            allocation_detail: Dict, user) -> ReconciliationMatch:
        requires_dual = bool(schedule_line and schedule_line.schedule.deal.customer_id != getattr(receipt, "customer_id", None))
        match = ReconciliationMatch.objects.create(
            inbound=inbound,
            receipt=receipt,
            schedule_line=schedule_line,
            run=run,
            method="MANUAL",
            confidence=Decimal("0.0"),
            allocated_amount=allocated_amount,
            allocation_detail=allocation_detail or {},
            requires_dual_control=requires_dual,
            created_by=user,
        )
        inbound.status = "MATCHED"
        inbound.matched_receipt = receipt
        inbound.match_confidence = Decimal("0.0")
        inbound.save(update_fields=["status", "matched_receipt", "match_confidence", "updated_at"])
        run.manual_match_count += 1
        run.save(update_fields=["manual_match_count", "updated_at"])
        enqueue_outbox(
            event_type="MatchConfirmed",
            aggregate_id=str(receipt.id),
            payload={
                "inbound_transaction_id": str(inbound.id),
                "receipt_id": str(receipt.id),
                "deal_id": getattr(receipt, "deal_id", None),
                "line_ref": getattr(schedule_line, "line_ref", None),
                "allocated_amount": str(allocated_amount),
                "method": "MANUAL",
                "requires_dual_control": requires_dual,
            },
        )
        return match


class PostingIntegrity:
    """Guard posting with idempotency and journal linkage."""

    @staticmethod
    def ensure_not_posted(match: ReconciliationMatch):
        if match.posted_journal_id:
            raise ValidationError("Match already posted")

    @staticmethod
    def link_journal(match: ReconciliationMatch, journal: Journal):
        PostingIntegrity.ensure_not_posted(match)
        match.posted_journal = journal
        match.save(update_fields=["posted_journal", "updated_at"])
        inbound = match.inbound
        inbound.status = "POSTED"
        inbound.save(update_fields=["status", "updated_at"])
        enqueue_outbox(
            event_type="ClearedPaymentConfirmed",
            aggregate_id=str(journal.id),
            payload={
                "journal_id": str(journal.id),
                "receipt_id": str(match.receipt_id),
                "inbound_transaction_id": str(inbound.id) if inbound else None,
                "match_id": str(match.id),
                "schedule_line_id": str(match.schedule_line_id) if match.schedule_line_id else None,
            },
        )
