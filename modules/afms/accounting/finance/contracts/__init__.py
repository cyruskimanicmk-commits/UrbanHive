"""
AFMS Finance Contracts - Command and Event Definitions

This module defines the canonical command and event contracts for the REMS-AFMS integration.
All financial operations from REMS must flow through these contracts.
"""

from .commands import (
    # Deal & Account Commands
    CreateDealAccountCommand,
    RequestPaymentScheduleCommand,
    RequestRescheduleCommand,
    
    # Payment & Receipt Commands
    RequestDepositReceiptingCommand,
    SubmitPaymentClaimWithEvidenceCommand,
    
    # Adjustment Commands
    RequestRefundCommand,
    RequestWriteOffCommand,
    
    # Commission Commands
    RequestCommissionCalculationCommand,
    
    # Transfer Commands
    RequestTransferFinanceCheckCommand,
)

from .events import (
    # Schedule Events
    PaymentScheduleActivatedEvent,
    
    # Receipt Events
    ReceiptPostedEvent,
    ClearedDepositConfirmedEvent,
    ClearedInstallmentConfirmedEvent,
    ClearedFinalPaymentConfirmedEvent,
    
    # Status Events
    ArrearsStateChangedEvent,
    
    # Adjustment Events
    RefundPostedEvent,
    ReversalPostedEvent,
    
    # Commission Events
    CommissionAccruedEvent,
    CommissionPayableEvent,
    
    # Transfer Events
    TransferFundsClearedEvent,
    
    # Period Events
    PeriodClosedEvent,
)

from .base import (
    CommandBase,
    EventBase,
    CommandResult,
    EventEnvelope,
)

__all__ = [
    # Base classes
    'CommandBase',
    'EventBase',
    'CommandResult',
    'EventEnvelope',
    
    # Commands
    'CreateDealAccountCommand',
    'RequestPaymentScheduleCommand',
    'RequestRescheduleCommand',
    'RequestDepositReceiptingCommand',
    'SubmitPaymentClaimWithEvidenceCommand',
    'RequestRefundCommand',
    'RequestWriteOffCommand',
    'RequestCommissionCalculationCommand',
    'RequestTransferFinanceCheckCommand',
    
    # Events
    'PaymentScheduleActivatedEvent',
    'ReceiptPostedEvent',
    'ClearedDepositConfirmedEvent',
    'ClearedInstallmentConfirmedEvent',
    'ClearedFinalPaymentConfirmedEvent',
    'ArrearsStateChangedEvent',
    'RefundPostedEvent',
    'ReversalPostedEvent',
    'CommissionAccruedEvent',
    'CommissionPayableEvent',
    'TransferFundsClearedEvent',
    'PeriodClosedEvent',
]









