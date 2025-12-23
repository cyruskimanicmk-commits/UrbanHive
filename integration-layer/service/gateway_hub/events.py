# Integration Layer - Payment Event Contracts
# Kenya Land Real Estate Platform - Payments and Reconciliation Capability

"""
Canonical event types and payload contracts for the payments ecosystem.

All events include:
- Standard envelope with correlation IDs
- Idempotency key for deduplication
- Source system and version tracking
- Department ownership for routing
"""

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field, asdict
from enum import Enum


class EventType(Enum):
    """All payment-related event types."""
    
    # Schedule Events
    PAYMENT_SCHEDULE_REQUESTED = 'PaymentScheduleRequested'
    PAYMENT_SCHEDULE_ACTIVATED = 'PaymentScheduleActivated'
    PAYMENT_SCHEDULE_AMENDED = 'PaymentScheduleAmended'
    
    # Transaction Ingestion
    INBOUND_TRANSACTION_INGESTED = 'InboundTransactionIngested'
    PROVIDER_WEBHOOK_RECEIVED = 'ProviderWebhookReceived'
    PAYMENT_ATTEMPT_CREATED = 'PaymentAttemptCreated'
    PAYMENT_CONFIRMED_BY_PROVIDER = 'PaymentConfirmedByProvider'
    
    # Matching Events
    MATCH_PROPOSED = 'MatchProposed'
    MATCH_CONFIRMED = 'MatchConfirmed'
    MATCH_REJECTED = 'MatchRejected'
    
    # Receipt Events
    RECEIPT_POSTED = 'ReceiptPosted'
    
    # Cleared Fund Events
    CLEARED_PAYMENT_CONFIRMED = 'ClearedPaymentConfirmed'
    CLEARED_DEPOSIT_CONFIRMED = 'ClearedDepositConfirmed'
    CLEARED_INSTALLMENT_CONFIRMED = 'ClearedInstallmentConfirmed'
    CLEARED_FINAL_PAYMENT_CONFIRMED = 'ClearedFinalPaymentConfirmed'
    
    # Adjustment Events
    REFUND_APPROVED = 'RefundApproved'
    REFUND_POSTED = 'RefundPosted'
    REVERSAL_POSTED = 'ReversalPosted'
    WRITEOFF_APPROVED = 'WriteOffApproved'
    
    # Settlement Events
    SETTLEMENT_BATCH_IMPORTED = 'SettlementBatchImported'
    PROVIDER_FEE_RECOGNIZED = 'ProviderFeeRecognized'
    
    # Dispute Events
    DISPUTE_OPENED = 'DisputeOpened'
    DISPUTE_RESOLVED = 'DisputeResolved'
    
    # Period Events
    PERIOD_CLOSED = 'PeriodClosed'
    
    # Arrears Events
    ARREARS_STATE_CHANGED = 'ArrearsStateChanged'


@dataclass
class CorrelationIds:
    """Standard correlation IDs for all events."""
    party_id: Optional[str] = None
    deal_id: Optional[str] = None
    plot_id: Optional[str] = None
    project_id: Optional[str] = None
    receipt_id: Optional[str] = None
    journal_id: Optional[str] = None
    source_document_pack_id: Optional[str] = None
    inbound_transaction_id: Optional[str] = None
    schedule_line_id: Optional[str] = None


@dataclass
class EventEnvelope:
    """Standard event envelope."""
    event_id: str
    event_type: str
    event_version: str
    occurred_at: str
    emitted_at: str
    idempotency_key: str
    correlation: CorrelationIds
    source_system: str
    connector_version: str
    processor_version: str
    department_owner: str
    supporting_departments: List[str]
    payload: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['correlation'] = asdict(self.correlation)
        return result


class PaymentEventFactory:
    """Factory for creating payment events."""
    
    EVENT_VERSION = 'v1'
    SOURCE_SYSTEM = 'integration_layer'
    CONNECTOR_VERSION = '1.0.0'
    PROCESSOR_VERSION = '1.0.0'
    
    @classmethod
    def create_envelope(
        cls,
        event_type: EventType,
        payload: Dict[str, Any],
        correlation: CorrelationIds,
        occurred_at: Optional[datetime] = None,
        department_owner: str = 'finance',
        supporting_departments: Optional[List[str]] = None
    ) -> EventEnvelope:
        """Create a standard event envelope."""
        now = datetime.utcnow()
        
        return EventEnvelope(
            event_id=str(uuid.uuid4()),
            event_type=event_type.value,
            event_version=cls.EVENT_VERSION,
            occurred_at=(occurred_at or now).isoformat() + 'Z',
            emitted_at=now.isoformat() + 'Z',
            idempotency_key=str(uuid.uuid4()),
            correlation=correlation,
            source_system=cls.SOURCE_SYSTEM,
            connector_version=cls.CONNECTOR_VERSION,
            processor_version=cls.PROCESSOR_VERSION,
            department_owner=department_owner,
            supporting_departments=supporting_departments or [],
            payload=payload
        )
    
    # ========================================
    # Schedule Events
    # ========================================
    
    @classmethod
    def payment_schedule_requested(
        cls,
        schedule_id: str,
        deal_id: str,
        party_id: str,
        plot_id: str,
        project_id: str,
        county_code: str,
        total_amount: Decimal,
        currency: str,
        lines_count: int,
        requested_by: str
    ) -> EventEnvelope:
        """Create PaymentScheduleRequested event."""
        return cls.create_envelope(
            event_type=EventType.PAYMENT_SCHEDULE_REQUESTED,
            payload={
                'schedule_id': schedule_id,
                'deal_id': deal_id,
                'party_id': party_id,
                'plot_id': plot_id,
                'project_id': project_id,
                'county_code': county_code,
                'total_amount': str(total_amount),
                'currency': currency,
                'lines_count': lines_count,
                'requested_by': requested_by
            },
            correlation=CorrelationIds(
                party_id=party_id,
                deal_id=deal_id,
                plot_id=plot_id,
                project_id=project_id
            ),
            department_owner='sales',
            supporting_departments=['finance']
        )
    
    @classmethod
    def payment_schedule_activated(
        cls,
        schedule_id: str,
        deal_id: str,
        activated_by: str,
        lines: List[Dict[str, Any]]
    ) -> EventEnvelope:
        """Create PaymentScheduleActivated event."""
        return cls.create_envelope(
            event_type=EventType.PAYMENT_SCHEDULE_ACTIVATED,
            payload={
                'schedule_id': schedule_id,
                'deal_id': deal_id,
                'activated_by': activated_by,
                'lines': lines
            },
            correlation=CorrelationIds(deal_id=deal_id),
            department_owner='finance',
            supporting_departments=['sales']
        )
    
    # ========================================
    # Transaction Ingestion Events
    # ========================================
    
    @classmethod
    def inbound_transaction_ingested(
        cls,
        inbound_transaction_id: str,
        provider_code: str,
        provider_tx_id: str,
        amount: Decimal,
        fee_amount: Decimal,
        currency: str,
        payer_phone: Optional[str],
        payer_reference: Optional[str],
        narrative: Optional[str],
        raw_payload_hash: str,
        connector_version: str,
        processor_version: str,
        occurred_at: datetime,
        project_id: Optional[str] = None,
        county_code: Optional[str] = None
    ) -> EventEnvelope:
        """Create InboundTransactionIngested event."""
        return cls.create_envelope(
            event_type=EventType.INBOUND_TRANSACTION_INGESTED,
            payload={
                'inbound_transaction_id': inbound_transaction_id,
                'provider_code': provider_code,
                'provider_tx_id': provider_tx_id,
                'amount': str(amount),
                'fee_amount': str(fee_amount),
                'net_amount': str(amount - fee_amount),
                'currency': currency,
                'payer_phone': payer_phone,
                'payer_reference': payer_reference,
                'narrative': narrative,
                'raw_payload_hash': raw_payload_hash,
                'connector_version': connector_version,
                'processor_version': processor_version,
                'project_id': project_id,
                'county_code': county_code
            },
            correlation=CorrelationIds(
                inbound_transaction_id=inbound_transaction_id,
                project_id=project_id
            ),
            occurred_at=occurred_at,
            department_owner='finance'
        )
    
    # ========================================
    # Matching Events
    # ========================================
    
    @classmethod
    def match_proposed(
        cls,
        proposal_id: str,
        inbound_transaction_id: str,
        schedule_line_id: str,
        deal_id: str,
        party_id: str,
        confidence_score: Decimal,
        match_reasons: List[Dict[str, Any]],
        amount_delta: Decimal,
        date_delta_days: int,
        requires_review: bool
    ) -> EventEnvelope:
        """Create MatchProposed event."""
        return cls.create_envelope(
            event_type=EventType.MATCH_PROPOSED,
            payload={
                'proposal_id': proposal_id,
                'inbound_transaction_id': inbound_transaction_id,
                'schedule_line_id': schedule_line_id,
                'confidence_score': str(confidence_score),
                'match_reasons': match_reasons,
                'amount_delta': str(amount_delta),
                'date_delta_days': date_delta_days,
                'requires_review': requires_review,
                'auto_match_eligible': not requires_review and confidence_score >= Decimal('0.85')
            },
            correlation=CorrelationIds(
                party_id=party_id,
                deal_id=deal_id,
                inbound_transaction_id=inbound_transaction_id,
                schedule_line_id=schedule_line_id
            ),
            department_owner='finance'
        )
    
    @classmethod
    def match_confirmed(
        cls,
        match_id: str,
        inbound_transaction_id: str,
        schedule_line_id: str,
        deal_id: str,
        party_id: str,
        match_type: str,
        allocated_amount: Decimal,
        overpayment_amount: Decimal,
        overpayment_handling: Optional[str],
        confirmed_by: Optional[str]
    ) -> EventEnvelope:
        """Create MatchConfirmed event."""
        return cls.create_envelope(
            event_type=EventType.MATCH_CONFIRMED,
            payload={
                'match_id': match_id,
                'inbound_transaction_id': inbound_transaction_id,
                'schedule_line_id': schedule_line_id,
                'match_type': match_type,
                'allocated_amount': str(allocated_amount),
                'overpayment_amount': str(overpayment_amount),
                'overpayment_handling': overpayment_handling,
                'confirmed_by': confirmed_by
            },
            correlation=CorrelationIds(
                party_id=party_id,
                deal_id=deal_id,
                inbound_transaction_id=inbound_transaction_id,
                schedule_line_id=schedule_line_id
            ),
            department_owner='finance'
        )
    
    # ========================================
    # Receipt Events
    # ========================================
    
    @classmethod
    def receipt_posted(
        cls,
        receipt_id: str,
        receipt_number: str,
        deal_id: str,
        party_id: str,
        plot_id: str,
        project_id: str,
        amount: Decimal,
        currency: str,
        payment_method: str,
        journal_id: str,
        allocations: List[Dict[str, Any]],
        posted_by: str,
        dimensions: Dict[str, str]
    ) -> EventEnvelope:
        """Create ReceiptPosted event."""
        return cls.create_envelope(
            event_type=EventType.RECEIPT_POSTED,
            payload={
                'receipt_id': receipt_id,
                'receipt_number': receipt_number,
                'amount': str(amount),
                'currency': currency,
                'payment_method': payment_method,
                'allocations': allocations,
                'posted_by': posted_by,
                'dimensions': dimensions
            },
            correlation=CorrelationIds(
                party_id=party_id,
                deal_id=deal_id,
                plot_id=plot_id,
                project_id=project_id,
                receipt_id=receipt_id,
                journal_id=journal_id
            ),
            department_owner='finance'
        )
    
    # ========================================
    # Cleared Fund Events
    # ========================================
    
    @classmethod
    def cleared_deposit_confirmed(
        cls,
        receipt_id: str,
        deal_id: str,
        party_id: str,
        plot_id: str,
        project_id: str,
        journal_id: str,
        deposit_amount: Decimal,
        deposit_percentage: Decimal,
        source_document_pack_id: Optional[str] = None
    ) -> EventEnvelope:
        """Create ClearedDepositConfirmed event - triggers Reserved status."""
        return cls.create_envelope(
            event_type=EventType.CLEARED_DEPOSIT_CONFIRMED,
            payload={
                'milestone': 'DEPOSIT_CLEARED',
                'deposit_amount': str(deposit_amount),
                'deposit_percentage': str(deposit_percentage),
                'inventory_action': 'RESERVE'
            },
            correlation=CorrelationIds(
                party_id=party_id,
                deal_id=deal_id,
                plot_id=plot_id,
                project_id=project_id,
                receipt_id=receipt_id,
                journal_id=journal_id,
                source_document_pack_id=source_document_pack_id
            ),
            department_owner='finance',
            supporting_departments=['sales', 'land_inventory']
        )
    
    @classmethod
    def cleared_final_payment_confirmed(
        cls,
        receipt_id: str,
        deal_id: str,
        party_id: str,
        plot_id: str,
        project_id: str,
        journal_id: str,
        total_paid: Decimal,
        document_pack_complete: bool,
        transfer_eligible: bool,
        source_document_pack_id: Optional[str] = None
    ) -> EventEnvelope:
        """Create ClearedFinalPaymentConfirmed event - triggers Sold Complete."""
        return cls.create_envelope(
            event_type=EventType.CLEARED_FINAL_PAYMENT_CONFIRMED,
            payload={
                'milestone': 'FINAL_PAYMENT_CLEARED',
                'total_paid': str(total_paid),
                'document_pack_complete': document_pack_complete,
                'transfer_eligible': transfer_eligible,
                'inventory_action': 'COMPLETE_SALE'
            },
            correlation=CorrelationIds(
                party_id=party_id,
                deal_id=deal_id,
                plot_id=plot_id,
                project_id=project_id,
                receipt_id=receipt_id,
                journal_id=journal_id,
                source_document_pack_id=source_document_pack_id
            ),
            department_owner='finance',
            supporting_departments=['sales', 'land_inventory', 'legal']
        )
    
    # ========================================
    # Adjustment Events
    # ========================================
    
    @classmethod
    def refund_approved(
        cls,
        refund_id: str,
        original_receipt_id: str,
        deal_id: str,
        party_id: str,
        refund_amount: Decimal,
        reason_code: str,
        approved_by: str,
        approval_notes: str
    ) -> EventEnvelope:
        """Create RefundApproved event."""
        return cls.create_envelope(
            event_type=EventType.REFUND_APPROVED,
            payload={
                'refund_id': refund_id,
                'original_receipt_id': original_receipt_id,
                'refund_amount': str(refund_amount),
                'reason_code': reason_code,
                'approved_by': approved_by,
                'approval_notes': approval_notes
            },
            correlation=CorrelationIds(
                party_id=party_id,
                deal_id=deal_id,
                receipt_id=original_receipt_id
            ),
            department_owner='finance'
        )
    
    @classmethod
    def refund_posted(
        cls,
        refund_id: str,
        journal_id: str,
        disbursement_reference: str,
        deal_id: str,
        party_id: str
    ) -> EventEnvelope:
        """Create RefundPosted event."""
        return cls.create_envelope(
            event_type=EventType.REFUND_POSTED,
            payload={
                'refund_id': refund_id,
                'disbursement_reference': disbursement_reference
            },
            correlation=CorrelationIds(
                party_id=party_id,
                deal_id=deal_id,
                journal_id=journal_id
            ),
            department_owner='finance'
        )
    
    @classmethod
    def reversal_posted(
        cls,
        reversal_id: str,
        original_receipt_id: str,
        original_journal_id: str,
        reversal_journal_id: str,
        reason_code: str,
        reversal_amount: Decimal,
        posted_by: str,
        approved_by: str,
        deal_id: str,
        party_id: str
    ) -> EventEnvelope:
        """Create ReversalPosted event."""
        return cls.create_envelope(
            event_type=EventType.REVERSAL_POSTED,
            payload={
                'reversal_id': reversal_id,
                'original_receipt_id': original_receipt_id,
                'original_journal_id': original_journal_id,
                'reversal_journal_id': reversal_journal_id,
                'reason_code': reason_code,
                'reversal_amount': str(reversal_amount),
                'posted_by': posted_by,
                'approved_by': approved_by
            },
            correlation=CorrelationIds(
                party_id=party_id,
                deal_id=deal_id,
                receipt_id=original_receipt_id,
                journal_id=reversal_journal_id
            ),
            department_owner='finance'
        )
    
    @classmethod
    def writeoff_approved(
        cls,
        writeoff_id: str,
        deal_id: str,
        party_id: str,
        writeoff_amount: Decimal,
        reason_code: str,
        approved_by: List[str],
        journal_id: str
    ) -> EventEnvelope:
        """Create WriteOffApproved event."""
        return cls.create_envelope(
            event_type=EventType.WRITEOFF_APPROVED,
            payload={
                'writeoff_id': writeoff_id,
                'writeoff_amount': str(writeoff_amount),
                'reason_code': reason_code,
                'approved_by': approved_by,
                'dual_approval': len(approved_by) >= 2
            },
            correlation=CorrelationIds(
                party_id=party_id,
                deal_id=deal_id,
                journal_id=journal_id
            ),
            department_owner='finance'
        )
    
    # ========================================
    # Period Events
    # ========================================
    
    @classmethod
    def period_closed(
        cls,
        period: str,
        closed_by: str,
        locked_journals_count: int,
        closing_balance_summary: Dict[str, Any]
    ) -> EventEnvelope:
        """Create PeriodClosed event."""
        return cls.create_envelope(
            event_type=EventType.PERIOD_CLOSED,
        payload={
                'period': period,
                'closed_by': closed_by,
                'locked_journals_count': locked_journals_count,
                'closing_balance_summary': closing_balance_summary
            },
            correlation=CorrelationIds(),
            department_owner='finance'
        )
    
    # ========================================
    # Arrears Events
    # ========================================
    
    @classmethod
    def arrears_state_changed(
        cls,
        deal_id: str,
        party_id: str,
        previous_state: str,
        new_state: str,
        arrears_amount: Decimal,
        days_overdue: int
    ) -> EventEnvelope:
        """Create ArrearsStateChanged event."""
        return cls.create_envelope(
            event_type=EventType.ARREARS_STATE_CHANGED,
            payload={
                'previous_state': previous_state,
                'new_state': new_state,
                'arrears_amount': str(arrears_amount),
                'days_overdue': days_overdue
            },
            correlation=CorrelationIds(
                party_id=party_id,
                deal_id=deal_id
            ),
            department_owner='finance',
            supporting_departments=['sales', 'customer_service']
    )
