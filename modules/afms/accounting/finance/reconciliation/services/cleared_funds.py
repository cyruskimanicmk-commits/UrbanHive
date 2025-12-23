# AFMS Finance - Cleared Funds Service
# Kenya Land Real Estate Platform - Payments and Reconciliation Capability

"""
Cleared funds confirmation service.

Responsibilities:
- Issue cleared fund confirmations to REMS
- Determine milestone events (deposit, final payment)
- Emit events for inventory state changes
- Block transfers until all conditions met
"""

import logging
from decimal import Decimal
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from enum import Enum

from django.db import transaction as db_transaction
from django.utils import timezone

from ..models import (
    DealPaymentSchedule,
    DealPaymentScheduleLine,
    ReconciliationMatch,
)

logger = logging.getLogger(__name__)


class PaymentMilestone(Enum):
    """Payment milestones that trigger inventory changes."""
    DEPOSIT_CLEARED = 'deposit_cleared'
    INSTALLMENT_CLEARED = 'installment_cleared'
    FINAL_PAYMENT_CLEARED = 'final_payment_cleared'


@dataclass
class ClearedFundsEvent:
    """Event emitted when funds are confirmed cleared."""
    event_type: str
    correlation: Dict[str, str]
    milestone: Optional[PaymentMilestone]
    cleared_amount: Decimal
    total_cleared: Decimal
    total_outstanding: Decimal
    inventory_action: Optional[str]
    transfer_eligible: bool
    document_pack_complete: bool
    timestamp: str


class ClearedFundsService:
    """
    Service for confirming cleared funds and emitting milestone events.
    
    Integration with REMS:
    - ClearedDepositConfirmed → Plot status changes to Reserved
    - ClearedFinalPaymentConfirmed → Plot status changes to Sold Complete
    - Transfer blocked until final payment + document pack complete
    """
    
    # Deposit threshold (percentage of total that constitutes deposit)
    DEPOSIT_THRESHOLD_PERCENT = Decimal('20.0')
    
    def __init__(self, event_publisher=None):
        """
        Initialize cleared funds service.
        
        Args:
            event_publisher: Optional event publisher for emitting events
        """
        self.event_publisher = event_publisher
    
    @db_transaction.atomic
    def confirm_cleared(
        self,
        match: ReconciliationMatch,
        receipt_id: str,
        journal_id: str,
        confirmed_by: str,
        document_pack_id: Optional[str] = None
    ) -> ClearedFundsEvent:
        """
        Confirm that matched funds are cleared and available.
        
        Args:
            match: Reconciliation match record
            receipt_id: Posted receipt ID
            journal_id: Journal entry ID
            confirmed_by: User confirming the clear
            document_pack_id: Optional source document pack ID
            
        Returns:
            ClearedFundsEvent with milestone and actions
        """
        # Get schedule line and schedule
        schedule_line = DealPaymentScheduleLine.objects.select_for_update().get(
            id=match.schedule_line_id
        )
        schedule = schedule_line.schedule
        
        # Update line with payment
        schedule_line.amount_paid += match.allocated_amount
        schedule_line.last_payment_at = timezone.now()
        
        # Update line status
        if schedule_line.amount_paid >= schedule_line.amount:
            schedule_line.status = DealPaymentScheduleLine.Status.PAID
        else:
            schedule_line.status = DealPaymentScheduleLine.Status.PARTIAL
        
        schedule_line.save()
        
        # Update match record
        match.receipt_id = receipt_id
        match.journal_id = journal_id
        match.status = ReconciliationMatch.Status.ACCEPTED
        match.add_audit_entry(
            action='cleared',
            user_id=confirmed_by,
            details={'receipt_id': receipt_id, 'journal_id': journal_id}
        )
        match.save()
        
        # Calculate totals
        total_cleared = sum(
            line.amount_paid for line in schedule.lines.all()
        )
        total_amount = schedule.total_amount
        total_outstanding = total_amount - total_cleared
        
        # Determine milestone
        milestone = self._determine_milestone(
            schedule,
            schedule_line,
            total_cleared,
            total_amount
        )
        
        # Determine inventory action
        inventory_action = None
        if milestone == PaymentMilestone.DEPOSIT_CLEARED:
            inventory_action = 'RESERVE'
        elif milestone == PaymentMilestone.FINAL_PAYMENT_CLEARED:
            inventory_action = 'COMPLETE_SALE'
        
        # Check document pack completeness (placeholder for integration)
        document_pack_complete = self._check_document_pack(
            schedule.deal_id,
            document_pack_id
        )
        
        # Determine transfer eligibility
        transfer_eligible = (
            milestone == PaymentMilestone.FINAL_PAYMENT_CLEARED and
            document_pack_complete
        )
        
        # Build event
        event = ClearedFundsEvent(
            event_type=self._get_event_type(milestone),
            correlation={
                'party_id': str(schedule.party_id),
                'deal_id': str(schedule.deal_id),
                'plot_id': str(schedule.plot_id),
                'project_id': str(schedule.project_id),
                'receipt_id': receipt_id,
                'journal_id': journal_id,
                'source_document_pack_id': document_pack_id or ''
            },
            milestone=milestone,
            cleared_amount=match.allocated_amount,
            total_cleared=total_cleared,
            total_outstanding=total_outstanding,
            inventory_action=inventory_action,
            transfer_eligible=transfer_eligible,
            document_pack_complete=document_pack_complete,
            timestamp=timezone.now().isoformat()
        )
        
        # Emit event
        if self.event_publisher:
            self._emit_event(event)
        
        # Update schedule status if complete
        if total_outstanding <= 0:
            schedule.status = DealPaymentSchedule.Status.COMPLETED
            schedule.save()
        
        logger.info(
            f"Cleared funds confirmed for deal {schedule.deal_id}: "
            f"{match.allocated_amount} cleared, milestone: {milestone}"
        )
        
        return event
    
    def _determine_milestone(
        self,
        schedule: DealPaymentSchedule,
        line: DealPaymentScheduleLine,
        total_cleared: Decimal,
        total_amount: Decimal
    ) -> Optional[PaymentMilestone]:
        """Determine which milestone has been reached."""
        
        # Check if this is the deposit
        if line.line_type == DealPaymentScheduleLine.LineType.DEPOSIT:
            if line.is_fully_paid:
                return PaymentMilestone.DEPOSIT_CLEARED
        
        # Check if this is the final payment
        if line.line_type == DealPaymentScheduleLine.LineType.FINAL:
            if line.is_fully_paid:
                return PaymentMilestone.FINAL_PAYMENT_CLEARED
        
        # Check by total percentage
        cleared_percent = (total_cleared / total_amount * 100) if total_amount > 0 else 0
        
        # First time crossing deposit threshold
        previous_cleared = total_cleared - line.amount_paid
        previous_percent = (previous_cleared / total_amount * 100) if total_amount > 0 else 0
        
        if (previous_percent < self.DEPOSIT_THRESHOLD_PERCENT and 
            cleared_percent >= self.DEPOSIT_THRESHOLD_PERCENT):
            return PaymentMilestone.DEPOSIT_CLEARED
        
        # Check if fully paid
        if total_cleared >= total_amount:
            return PaymentMilestone.FINAL_PAYMENT_CLEARED
        
        # Regular installment
        if line.is_fully_paid:
            return PaymentMilestone.INSTALLMENT_CLEARED
        
        return None
    
    def _get_event_type(self, milestone: Optional[PaymentMilestone]) -> str:
        """Get event type name for milestone."""
        if milestone == PaymentMilestone.DEPOSIT_CLEARED:
            return 'ClearedDepositConfirmed'
        elif milestone == PaymentMilestone.FINAL_PAYMENT_CLEARED:
            return 'ClearedFinalPaymentConfirmed'
        elif milestone == PaymentMilestone.INSTALLMENT_CLEARED:
            return 'ClearedPaymentConfirmed'
        else:
            return 'ClearedPaymentConfirmed'
    
    def _check_document_pack(
        self,
        deal_id: str,
        document_pack_id: Optional[str]
    ) -> bool:
        """
        Check if document pack is complete for transfer.
        
        Args:
            deal_id: Deal ID to check
            document_pack_id: Document pack to verify
            
        Returns:
            True if document pack is complete
        """
        # TODO: Integrate with document pack service
        # For now, return True if document pack provided
        if not document_pack_id:
            return False
        
        try:
            from modules.rems.core.models.document_pack import DocumentPack
            pack = DocumentPack.objects.get(id=document_pack_id)
            return pack.is_complete
        except Exception:
            return False
    
    def _emit_event(self, event: ClearedFundsEvent):
        """Emit event to event bus."""
        try:
            if self.event_publisher:
                self.event_publisher.publish(
                    event_type=event.event_type,
                    payload={
                        'correlation': event.correlation,
                        'milestone': event.milestone.value if event.milestone else None,
                        'cleared_amount': str(event.cleared_amount),
                        'total_cleared': str(event.total_cleared),
                        'total_outstanding': str(event.total_outstanding),
                        'inventory_action': event.inventory_action,
                        'transfer_eligible': event.transfer_eligible,
                        'document_pack_complete': event.document_pack_complete,
                        'timestamp': event.timestamp
                    },
                    correlation_id=event.correlation.get('deal_id')
                )
        except Exception as e:
            logger.exception(f"Error emitting cleared funds event: {e}")
    
    def get_balance_snapshot(
        self,
        deal_id: str
    ) -> Dict[str, Any]:
        """
        Get current balance snapshot for a deal.
        
        Args:
            deal_id: Deal ID to get balance for
            
        Returns:
            Balance snapshot dict
        """
        try:
            schedule = DealPaymentSchedule.objects.get(deal_id=deal_id)
            lines = list(schedule.lines.all().order_by('line_number'))
            
            total_invoiced = schedule.total_amount
            total_received = sum(line.amount_paid for line in lines)
            total_cleared = total_received  # Assuming all received is cleared
            outstanding = total_invoiced - total_received
            
            # Calculate arrears
            arrears_amount = Decimal('0')
            arrears_days = 0
            today = timezone.now().date()
            
            for line in lines:
                if line.due_date < today and line.amount_outstanding > 0:
                    arrears_amount += line.amount_outstanding
                    days_overdue = (today - line.due_date).days
                    arrears_days = max(arrears_days, days_overdue)
            
            # Get next due
            next_line = next(
                (l for l in lines if l.status in ['pending', 'partial', 'overdue']),
                None
            )
            
            return {
                'deal_id': deal_id,
                'total_invoiced': str(total_invoiced),
                'total_received': str(total_received),
                'total_cleared': str(total_cleared),
                'outstanding_balance': str(outstanding),
                'arrears_amount': str(arrears_amount),
                'arrears_days': arrears_days,
                'next_due_date': next_line.due_date.isoformat() if next_line else None,
                'next_due_amount': str(next_line.amount_outstanding) if next_line else None,
                'currency': schedule.currency,
                'snapshot_at': timezone.now().isoformat()
            }
            
        except DealPaymentSchedule.DoesNotExist:
            return {
                'deal_id': deal_id,
                'error': 'Schedule not found'
            }
    
    def check_transfer_eligibility(
        self,
        deal_id: str
    ) -> Dict[str, Any]:
        """
        Check if deal is eligible for ownership transfer.
        
        Args:
            deal_id: Deal ID to check
            
        Returns:
            Eligibility check result
        """
        result = {
            'deal_id': deal_id,
            'eligible': False,
            'reasons': []
        }
        
        try:
            schedule = DealPaymentSchedule.objects.get(deal_id=deal_id)
            
            # Check payment status
            if schedule.status != DealPaymentSchedule.Status.COMPLETED:
                result['reasons'].append('Payment schedule not completed')
            
            # Check outstanding balance
            outstanding = sum(
                line.amount_outstanding for line in schedule.lines.all()
            )
            if outstanding > 0:
                result['reasons'].append(
                    f'Outstanding balance: {outstanding} {schedule.currency}'
                )
            
            # Check document pack
            # TODO: Integrate with document pack service
            
            if not result['reasons']:
                result['eligible'] = True
            
        except DealPaymentSchedule.DoesNotExist:
            result['reasons'].append('Payment schedule not found')
        
        return result









