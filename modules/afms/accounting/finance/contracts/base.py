"""
Base classes and contracts for AFMS commands and events.

All commands from REMS to AFMS and events from AFMS to REMS inherit from these base classes.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional, Union


class CommandStatus(str, Enum):
    """Status of command processing."""
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class EventType(str, Enum):
    """Canonical event types for AFMS-to-REMS events."""
    # Schedule Events
    PAYMENT_SCHEDULE_ACTIVATED = "PaymentScheduleActivated"
    
    # Receipt Events
    RECEIPT_POSTED = "ReceiptPosted"
    CLEARED_DEPOSIT_CONFIRMED = "ClearedDepositConfirmed"
    CLEARED_INSTALLMENT_CONFIRMED = "ClearedInstallmentConfirmed"
    CLEARED_FINAL_PAYMENT_CONFIRMED = "ClearedFinalPaymentConfirmed"
    
    # Status Events
    ARREARS_STATE_CHANGED = "ArrearsStateChanged"
    
    # Adjustment Events
    REFUND_POSTED = "RefundPosted"
    REVERSAL_POSTED = "ReversalPosted"
    
    # Commission Events
    COMMISSION_ACCRUED = "CommissionAccrued"
    COMMISSION_PAYABLE = "CommissionPayable"
    
    # Transfer Events
    TRANSFER_FUNDS_CLEARED = "TransferFundsCleared"
    
    # Period Events
    PERIOD_CLOSED = "PeriodClosed"


class CommandType(str, Enum):
    """Canonical command types for REMS-to-AFMS commands."""
    CREATE_DEAL_ACCOUNT = "CreateDealAccount"
    REQUEST_PAYMENT_SCHEDULE = "RequestPaymentSchedule"
    REQUEST_DEPOSIT_RECEIPTING = "RequestDepositReceipting"
    SUBMIT_PAYMENT_CLAIM_WITH_EVIDENCE = "SubmitPaymentClaimWithEvidence"
    REQUEST_RESCHEDULE = "RequestReschedule"
    REQUEST_REFUND = "RequestRefund"
    REQUEST_WRITE_OFF = "RequestWriteOff"
    REQUEST_COMMISSION_CALCULATION = "RequestCommissionCalculation"
    REQUEST_TRANSFER_FINANCE_CHECK = "RequestTransferFinanceCheck"


@dataclass
class CommandBase:
    """
    Base class for all REMS-to-AFMS commands.
    
    All commands must include:
    - idempotency_key: Unique key to prevent duplicate processing
    - correlation_id: Trace ID for distributed tracing
    - source_system: Originating system identifier
    - timestamp: When command was created
    - actor_id: User or system initiating the command
    """
    idempotency_key: str
    correlation_id: str
    source_system: str = "REMS"
    timestamp: datetime = field(default_factory=datetime.utcnow)
    actor_id: Optional[str] = None
    actor_roles: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def command_type(self) -> CommandType:
        """Return the command type. Must be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement command_type")
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize command to dictionary."""
        data = asdict(self)
        data['command_type'] = self.command_type.value
        data['timestamp'] = self.timestamp.isoformat()
        return data
    
    def to_json(self) -> str:
        """Serialize command to JSON string."""
        return json.dumps(self.to_dict(), default=str)
    
    def compute_hash(self) -> str:
        """Compute deterministic hash of command for audit."""
        payload = json.dumps(self.to_dict(), sort_keys=True, default=str)
        return hashlib.sha256(payload.encode()).hexdigest()


@dataclass
class CommandResult:
    """
    Result of command processing.
    
    Returned by AFMS after processing a command from REMS.
    """
    command_id: str
    idempotency_key: str
    status: CommandStatus
    correlation_id: str
    processed_at: datetime
    result_data: Dict[str, Any] = field(default_factory=dict)
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
    
    @property
    def is_success(self) -> bool:
        return self.status in (CommandStatus.ACCEPTED, CommandStatus.COMPLETED)
    
    @property
    def is_failure(self) -> bool:
        return self.status in (CommandStatus.REJECTED, CommandStatus.FAILED)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'command_id': self.command_id,
            'idempotency_key': self.idempotency_key,
            'status': self.status.value,
            'correlation_id': self.correlation_id,
            'processed_at': self.processed_at.isoformat(),
            'result_data': self.result_data,
            'error_code': self.error_code,
            'error_message': self.error_message,
            'warnings': self.warnings,
        }


@dataclass
class EventBase:
    """
    Base class for all AFMS-to-REMS events.
    
    All events must include:
    - event_id: Unique identifier for this event instance
    - correlation_id: Trace ID linking to originating command
    - occurred_at: When the event occurred
    - aggregate_id: Primary entity ID this event relates to
    - aggregate_type: Type of the primary entity
    """
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    correlation_id: str = ""
    occurred_at: datetime = field(default_factory=datetime.utcnow)
    aggregate_id: str = ""
    aggregate_type: str = ""
    source_system: str = "AFMS"
    sequence_number: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def event_type(self) -> EventType:
        """Return the event type. Must be implemented by subclasses."""
        raise NotImplementedError("Subclasses must implement event_type")
    
    def to_dict(self) -> Dict[str, Any]:
        """Serialize event to dictionary."""
        data = asdict(self)
        data['event_type'] = self.event_type.value
        data['occurred_at'] = self.occurred_at.isoformat()
        return data
    
    def to_json(self) -> str:
        """Serialize event to JSON string."""
        return json.dumps(self.to_dict(), default=str)
    
    def compute_hash(self) -> str:
        """Compute deterministic hash of event for audit."""
        payload = json.dumps(self.to_dict(), sort_keys=True, default=str)
        return hashlib.sha256(payload.encode()).hexdigest()


@dataclass
class EventEnvelope:
    """
    Wrapper for events with delivery metadata.
    
    Used by the integration layer for event delivery with retries and tracking.
    """
    event: EventBase
    delivery_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=datetime.utcnow)
    delivery_attempts: int = 0
    last_attempt_at: Optional[datetime] = None
    next_retry_at: Optional[datetime] = None
    subscriber_id: str = ""
    signature: str = ""
    connector_version: str = "v1"
    processor_version: str = "v1"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'delivery_id': self.delivery_id,
            'event': self.event.to_dict(),
            'created_at': self.created_at.isoformat(),
            'delivery_attempts': self.delivery_attempts,
            'last_attempt_at': self.last_attempt_at.isoformat() if self.last_attempt_at else None,
            'next_retry_at': self.next_retry_at.isoformat() if self.next_retry_at else None,
            'subscriber_id': self.subscriber_id,
            'signature': self.signature,
            'connector_version': self.connector_version,
            'processor_version': self.processor_version,
        }


# Type aliases for shared identifiers
ListingId = str
PlotId = str
DealId = str
CustomerId = str  # Also known as PartyId
PaymentScheduleId = str
ScheduleLineId = str
ReceiptId = str
InvoiceId = str
JournalId = str
StatementLineId = str
VendorId = str
EmployeeId = str
DocumentPackId = str
ProjectId = str
ParcelId = str
CountyId = str
LocalityId = str


@dataclass
class Money:
    """Represents a monetary amount with currency."""
    amount: Decimal
    currency: str = "KES"
    
    def __post_init__(self):
        if isinstance(self.amount, (int, float, str)):
            self.amount = Decimal(str(self.amount))
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'amount': str(self.amount),
            'currency': self.currency,
        }
    
    def __add__(self, other: 'Money') -> 'Money':
        if self.currency != other.currency:
            raise ValueError(f"Cannot add {self.currency} and {other.currency}")
        return Money(self.amount + other.amount, self.currency)
    
    def __sub__(self, other: 'Money') -> 'Money':
        if self.currency != other.currency:
            raise ValueError(f"Cannot subtract {self.currency} and {other.currency}")
        return Money(self.amount - other.amount, self.currency)
    
    def __neg__(self) -> 'Money':
        return Money(-self.amount, self.currency)
    
    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Money):
            return False
        return self.amount == other.amount and self.currency == other.currency
    
    def is_positive(self) -> bool:
        return self.amount > 0
    
    def is_zero(self) -> bool:
        return self.amount == 0


@dataclass
class DateRange:
    """Represents a date range for periods."""
    start_date: datetime
    end_date: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'start_date': self.start_date.isoformat(),
            'end_date': self.end_date.isoformat(),
        }
    
    def contains(self, date: datetime) -> bool:
        return self.start_date <= date <= self.end_date
    
    @property
    def days(self) -> int:
        return (self.end_date - self.start_date).days









