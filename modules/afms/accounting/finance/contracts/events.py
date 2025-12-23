"""
AFMS-to-REMS Event Contracts

These events represent confirmed financial outcomes from AFMS that REMS must react to.
REMS subscribes to these events via the Integration Layer to update operational state.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, date
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .base import (
    EventBase,
    EventType,
    Money,
    DealId,
    CustomerId,
    PlotId,
    PaymentScheduleId,
    ScheduleLineId,
    ReceiptId,
    InvoiceId,
    JournalId,
    EmployeeId,
    DocumentPackId,
)


# ============================================================================
# SCHEDULE EVENTS
# ============================================================================

@dataclass
class ScheduleLineInfo:
    """Information about a payment schedule line."""
    line_id: ScheduleLineId
    line_number: int
    line_type: str  # deposit, installment, final
    amount: Money
    due_date: date
    status: str  # pending, paid, overdue, cancelled


@dataclass
class PaymentScheduleActivatedEvent(EventBase):
    """
    Emitted when a payment schedule is created or rescheduled.
    
    REMS should:
        - Update deal.payment_schedule_status = 'active'
        - Enable customer self-service payment views
        - Update customer portal with payment plan details
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    schedule_id: PaymentScheduleId = ""
    
    # Schedule summary
    total_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    deposit_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    installment_count: int = 0
    
    # Schedule lines
    schedule_lines: List[ScheduleLineInfo] = field(default_factory=list)
    
    # Invoice created
    invoice_id: InvoiceId = ""
    invoice_number: str = ""
    
    # Is this a reschedule?
    is_reschedule: bool = False
    previous_schedule_id: Optional[PaymentScheduleId] = None
    reschedule_reason: str = ""
    
    @property
    def event_type(self) -> EventType:
        return EventType.PAYMENT_SCHEDULE_ACTIVATED
    
    @property
    def aggregate_type(self) -> str:
        return "PaymentSchedule"


# ============================================================================
# RECEIPT EVENTS
# ============================================================================

@dataclass
class ReceiptPostedEvent(EventBase):
    """
    Emitted when a receipt is posted in AFMS.
    
    REMS should:
        - Update deal.last_payment_date
        - Log payment in deal timeline
        - Update customer portal payment history
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    schedule_line_id: ScheduleLineId = ""
    
    # Receipt details
    receipt_id: ReceiptId = ""
    receipt_number: str = ""
    receipt_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    receipt_date: Optional[datetime] = None
    
    # Payment method
    payment_method: str = ""  # mpesa, bank_transfer, cash
    payment_reference: str = ""  # M-Pesa code or bank reference
    
    # Journal posted
    journal_id: JournalId = ""
    
    @property
    def event_type(self) -> EventType:
        return EventType.RECEIPT_POSTED
    
    @property
    def aggregate_type(self) -> str:
        return "Receipt"


@dataclass
class ClearedDepositConfirmedEvent(EventBase):
    """
    Emitted when deposit payment is cleared and confirmed.
    
    This is the GATE event that allows REMS to transition Plot.status to 'Reserved'.
    
    REMS should:
        - Transition plot.status to 'Reserved'
        - Block plot from other reservations
        - Send customer confirmation SMS
        - Update listing status on website
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    plot_id: PlotId = ""
    
    # Deposit details
    deposit_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    deposit_receipt_id: ReceiptId = ""
    deposit_cleared_at: Optional[datetime] = None
    
    # Schedule status after deposit
    remaining_balance: Money = field(default_factory=lambda: Money(Decimal("0")))
    next_payment_due_date: Optional[date] = None
    next_payment_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    
    @property
    def event_type(self) -> EventType:
        return EventType.CLEARED_DEPOSIT_CONFIRMED
    
    @property
    def aggregate_type(self) -> str:
        return "Deal"


@dataclass
class ClearedInstallmentConfirmedEvent(EventBase):
    """
    Emitted when an installment payment is cleared and confirmed.
    
    REMS should:
        - Update deal.installments_paid counter
        - Update customer portal progress bar
        - Log in deal timeline
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    schedule_line_id: ScheduleLineId = ""
    
    # Installment details
    installment_number: int = 0
    installment_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    installment_receipt_id: ReceiptId = ""
    installment_cleared_at: Optional[datetime] = None
    
    # Progress
    total_installments: int = 0
    installments_paid: int = 0
    remaining_balance: Money = field(default_factory=lambda: Money(Decimal("0")))
    
    # Next payment
    next_payment_due_date: Optional[date] = None
    next_payment_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    
    @property
    def event_type(self) -> EventType:
        return EventType.CLEARED_INSTALLMENT_CONFIRMED
    
    @property
    def aggregate_type(self) -> str:
        return "Deal"


@dataclass
class ClearedFinalPaymentConfirmedEvent(EventBase):
    """
    Emitted when final payment is cleared and deal is fully paid.
    
    This is a GATE event that enables (but doesn't complete) ownership transfer.
    REMS can create the transfer task, but completion requires DocumentPack to be complete.
    
    REMS should:
        - Mark deal.fully_paid = true
        - Enable transfer task creation
        - Send customer celebration notification
        - Update customer portal to show completion
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    plot_id: PlotId = ""
    
    # Final payment details
    final_payment_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    final_receipt_id: ReceiptId = ""
    final_payment_cleared_at: Optional[datetime] = None
    
    # Deal summary
    total_paid: Money = field(default_factory=lambda: Money(Decimal("0")))
    total_receipts: int = 0
    
    # Transfer readiness
    pending_transfer_checks: List[str] = field(default_factory=list)
    document_pack_status: str = ""  # complete, incomplete, pending
    
    @property
    def event_type(self) -> EventType:
        return EventType.CLEARED_FINAL_PAYMENT_CONFIRMED
    
    @property
    def aggregate_type(self) -> str:
        return "Deal"


# ============================================================================
# STATUS EVENTS
# ============================================================================

@dataclass
class ArrearsStateChangedEvent(EventBase):
    """
    Emitted when a deal's arrears status changes.
    
    REMS should:
        - Update deal.arrears_status
        - Trigger reminder workflow if arrears_days > threshold
        - Block certain actions if in severe arrears (e.g., reschedule without approval)
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    
    # Arrears details
    previous_status: str = ""  # current, mild_arrears, moderate_arrears, severe_arrears
    new_status: str = ""
    arrears_days: int = 0
    arrears_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    
    # Overdue lines
    overdue_schedule_lines: List[ScheduleLineId] = field(default_factory=list)
    oldest_overdue_date: Optional[date] = None
    
    # Penalty applied
    penalty_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    
    @property
    def event_type(self) -> EventType:
        return EventType.ARREARS_STATE_CHANGED
    
    @property
    def aggregate_type(self) -> str:
        return "Deal"


# ============================================================================
# ADJUSTMENT EVENTS
# ============================================================================

@dataclass
class RefundPostedEvent(EventBase):
    """
    Emitted when a refund is posted and processed.
    
    REMS should:
        - Update deal.refund_status
        - Log refund in deal timeline
        - If full refund, may trigger plot release workflow
        - Update customer portal
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    
    # Refund details
    refund_id: str = ""
    refund_number: str = ""
    refund_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    refund_reason_code: str = ""
    refund_reason_description: str = ""
    
    # Payout
    payout_method: str = ""
    payout_reference: str = ""
    payout_status: str = ""  # pending, sent, completed, failed
    
    # Journal posted
    journal_id: JournalId = ""
    
    # Impact
    is_full_refund: bool = False
    deal_cancelled: bool = False
    
    @property
    def event_type(self) -> EventType:
        return EventType.REFUND_POSTED
    
    @property
    def aggregate_type(self) -> str:
        return "Refund"


@dataclass
class ReversalPostedEvent(EventBase):
    """
    Emitted when a receipt or journal is reversed.
    
    REMS should:
        - Log reversal in deal timeline
        - May need to revert previous status changes
        - Update customer portal payment history
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    
    # Reversed item
    reversed_type: str = ""  # receipt, journal
    reversed_item_id: str = ""
    reversed_item_number: str = ""
    
    # Reversal details
    reversal_id: str = ""
    reversal_number: str = ""
    reversal_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    reversal_reason_code: str = ""
    reversal_reason_description: str = ""
    
    # Journal posted
    journal_id: JournalId = ""
    
    @property
    def event_type(self) -> EventType:
        return EventType.REVERSAL_POSTED
    
    @property
    def aggregate_type(self) -> str:
        return "Reversal"


# ============================================================================
# COMMISSION EVENTS
# ============================================================================

@dataclass
class CommissionAccruedEvent(EventBase):
    """
    Emitted when commission is calculated and accrued.
    
    REMS should:
        - Update staff.accrued_commission for display
        - No status changes (informational only)
    """
    employee_id: EmployeeId = ""
    
    # Period
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    
    # Commission details
    commission_scheme: str = ""
    cleared_collections: Money = field(default_factory=lambda: Money(Decimal("0")))
    refunds_deducted: Money = field(default_factory=lambda: Money(Decimal("0")))
    net_collections: Money = field(default_factory=lambda: Money(Decimal("0")))
    commission_rate: Decimal = Decimal("0")
    gross_commission: Money = field(default_factory=lambda: Money(Decimal("0")))
    clawbacks: Money = field(default_factory=lambda: Money(Decimal("0")))
    net_commission: Money = field(default_factory=lambda: Money(Decimal("0")))
    
    # Journal posted
    journal_id: JournalId = ""
    
    # Deals contributing to commission
    deal_ids: List[DealId] = field(default_factory=list)
    
    @property
    def event_type(self) -> EventType:
        return EventType.COMMISSION_ACCRUED
    
    @property
    def aggregate_type(self) -> str:
        return "Commission"


@dataclass
class CommissionPayableEvent(EventBase):
    """
    Emitted when commission is approved for payment.
    
    REMS should:
        - Update staff.payable_commission
        - Trigger payroll integration notification
        - Update staff portal
    """
    employee_id: EmployeeId = ""
    
    # Period
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    
    # Payable details
    payable_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    payment_due_date: Optional[date] = None
    
    # Approval
    approved_by: str = ""
    approved_at: Optional[datetime] = None
    
    # Payroll integration
    payroll_batch_id: str = ""
    
    @property
    def event_type(self) -> EventType:
        return EventType.COMMISSION_PAYABLE
    
    @property
    def aggregate_type(self) -> str:
        return "Commission"


# ============================================================================
# TRANSFER EVENTS
# ============================================================================

@dataclass
class TransferFundsClearedEvent(EventBase):
    """
    Emitted when AFMS confirms all financial requirements for transfer are met.
    
    This is the FINAL GATE that allows REMS to complete ownership transfer.
    Combined with DocumentPack completion, enables the transfer.
    
    REMS should:
        - Enable transfer_task.complete() action
        - With DocumentPack complete, proceed with ownership transfer
        - Generate title transfer documents
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    plot_id: PlotId = ""
    document_pack_id: DocumentPackId = ""
    
    # Verification results
    all_payments_cleared: bool = False
    no_outstanding_balance: bool = False
    document_pack_complete: bool = False
    taxes_verified: bool = False
    
    # Summary
    total_paid: Money = field(default_factory=lambda: Money(Decimal("0")))
    total_price: Money = field(default_factory=lambda: Money(Decimal("0")))
    
    # Transfer readiness
    ready_for_transfer: bool = False
    blocking_items: List[str] = field(default_factory=list)
    
    # Tax artifacts
    stamp_duty_paid: bool = False
    stamp_duty_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    stamp_duty_receipt: str = ""
    
    @property
    def event_type(self) -> EventType:
        return EventType.TRANSFER_FUNDS_CLEARED
    
    @property
    def aggregate_type(self) -> str:
        return "Transfer"


# ============================================================================
# PERIOD EVENTS
# ============================================================================

@dataclass
class PeriodClosedEvent(EventBase):
    """
    Emitted when an accounting period is closed.
    
    REMS should:
        - Log period closure in audit trail
        - Block any backdated financial actions to closed period
        - Update any cached period status
    """
    # Period details
    period_id: str = ""
    period_code: str = ""  # e.g., "2025-01"
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    fiscal_year: int = 0
    
    # Close details
    closed_at: Optional[datetime] = None
    closed_by: str = ""
    close_type: str = ""  # soft_close, hard_close
    
    # Summary
    total_revenue: Money = field(default_factory=lambda: Money(Decimal("0")))
    total_receipts: int = 0
    total_journals: int = 0
    
    # Carry forward
    next_period_code: str = ""
    
    @property
    def event_type(self) -> EventType:
        return EventType.PERIOD_CLOSED
    
    @property
    def aggregate_type(self) -> str:
        return "Period"









