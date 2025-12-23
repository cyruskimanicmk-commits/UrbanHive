"""
REMS-to-AFMS Command Contracts

These commands represent controlled requests from REMS to AFMS for financial operations.
REMS cannot directly modify financial state - it must issue commands through the Integration Layer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, date
from decimal import Decimal
from typing import Any, Dict, List, Optional

from .base import (
    CommandBase,
    CommandType,
    Money,
    DateRange,
    DealId,
    CustomerId,
    PlotId,
    ListingId,
    ProjectId,
    PaymentScheduleId,
    ScheduleLineId,
    ReceiptId,
    DocumentPackId,
    EmployeeId,
)


# ============================================================================
# DEAL & ACCOUNT COMMANDS
# ============================================================================

@dataclass
class CreateDealAccountCommand(CommandBase):
    """
    Request AFMS to create a customer account for a new deal.
    
    Issued when: A new deal is created in REMS
    AFMS actions:
        - Create customer account in customer subledger
        - Post opening journal if required
        - Return customer account ID
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    plot_id: PlotId = ""
    listing_id: ListingId = ""
    project_id: ProjectId = ""
    
    # Customer details for account creation
    customer_name: str = ""
    customer_email: str = ""
    customer_phone: str = ""
    customer_id_number: str = ""
    customer_kra_pin: Optional[str] = None
    
    # Deal financial terms
    total_price: Money = field(default_factory=lambda: Money(Decimal("0")))
    deposit_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    
    # Payment terms
    payment_terms: str = "installment"  # cash, installment
    installment_months: int = 0
    
    # Attribution
    sales_agent_id: Optional[EmployeeId] = None
    lead_source: str = ""
    
    @property
    def command_type(self) -> CommandType:
        return CommandType.CREATE_DEAL_ACCOUNT


@dataclass
class ScheduleLineRequest:
    """Request for a single payment schedule line."""
    line_number: int
    line_type: str  # deposit, installment, final
    amount: Money
    due_date: date
    description: str = ""


@dataclass
class RequestPaymentScheduleCommand(CommandBase):
    """
    Request AFMS to generate a payment schedule for a deal.
    
    Issued when: A reservation is confirmed in REMS
    AFMS actions:
        - Validate deal account exists
        - Generate schedule lines based on terms
        - Create customer invoice
        - Return PaymentScheduleId
        - Emit PaymentScheduleActivated event
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    
    # Schedule terms
    total_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    deposit_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    deposit_due_date: Optional[date] = None
    
    # Installment terms
    installment_count: int = 0
    installment_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    first_installment_date: Optional[date] = None
    installment_frequency: str = "monthly"  # monthly, quarterly
    
    # Grace period and penalties
    grace_period_days: int = 7
    penalty_rate: Decimal = Decimal("0.02")  # 2% per month
    
    # Custom schedule lines (if not using standard terms)
    custom_schedule: List[ScheduleLineRequest] = field(default_factory=list)
    
    # Linked documents
    contract_reference: str = ""
    
    @property
    def command_type(self) -> CommandType:
        return CommandType.REQUEST_PAYMENT_SCHEDULE


@dataclass
class RequestRescheduleCommand(CommandBase):
    """
    Request AFMS to reschedule remaining payments for a deal.
    
    Issued when: Customer requests reschedule, approved by REMS
    AFMS actions:
        - Validate current schedule exists
        - Version the current schedule (preserve history)
        - Cancel remaining unpaid lines
        - Create new schedule version with new terms
        - Return new PaymentScheduleId
        - Emit PaymentScheduleActivated event
    """
    deal_id: DealId = ""
    current_schedule_id: PaymentScheduleId = ""
    
    # Reschedule reason
    reason_code: str = ""  # financial_hardship, early_payment, term_extension
    reason_description: str = ""
    
    # New terms
    new_installment_count: int = 0
    new_installment_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    new_first_installment_date: Optional[date] = None
    new_installment_frequency: str = "monthly"
    
    # Fees
    reschedule_fee: Money = field(default_factory=lambda: Money(Decimal("0")))
    waive_penalties: bool = False
    
    # Custom schedule lines (if not using standard terms)
    custom_schedule: List[ScheduleLineRequest] = field(default_factory=list)
    
    # Approvals
    approved_by_customer: bool = False
    approved_by_rems: bool = False
    rems_approver_id: Optional[str] = None
    
    @property
    def command_type(self) -> CommandType:
        return CommandType.REQUEST_RESCHEDULE


# ============================================================================
# PAYMENT & RECEIPT COMMANDS
# ============================================================================

@dataclass
class RequestDepositReceiptingCommand(CommandBase):
    """
    Request AFMS to receipt a deposit payment.
    
    Issued when: Payment gateway confirms deposit payment
    AFMS actions:
        - Validate transaction with gateway
        - Match to schedule line
        - Create receipt
        - Post receipt journal
        - Emit ReceiptPosted event
        - If deposit clears threshold, emit ClearedDepositConfirmed event
    """
    deal_id: DealId = ""
    schedule_line_id: ScheduleLineId = ""
    
    # Transaction details from gateway
    provider_code: str = ""  # mpesa, flutterwave, bank
    provider_transaction_id: str = ""
    transaction_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    transaction_fee: Money = field(default_factory=lambda: Money(Decimal("0")))
    net_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    transaction_timestamp: Optional[datetime] = None
    
    # Payer details
    payer_phone: str = ""
    payer_name: str = ""
    payer_reference: str = ""
    
    # Gateway evidence
    raw_payload_hash: str = ""
    connector_version: str = "v1"
    
    @property
    def command_type(self) -> CommandType:
        return CommandType.REQUEST_DEPOSIT_RECEIPTING


@dataclass
class PaymentEvidence:
    """Evidence attachment for a payment claim."""
    evidence_type: str  # bank_slip, mpesa_screenshot, receipt_photo
    file_reference: str
    file_hash: str
    uploaded_at: datetime
    uploaded_by: str


@dataclass
class SubmitPaymentClaimWithEvidenceCommand(CommandBase):
    """
    Submit a payment claim with evidence for manual reconciliation.
    
    Issued when: Customer/staff uploads payment evidence not auto-matched
    AFMS actions:
        - Validate claim details
        - Store evidence attachments
        - Queue for reconciliation review
        - Match to schedule line if possible
        - Create pending receipt for Finance approval
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    schedule_line_id: Optional[ScheduleLineId] = None  # May not be known
    
    # Claimed payment details
    claimed_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    payment_date: Optional[date] = None
    payment_method: str = ""  # mpesa, bank_transfer, cash
    
    # Payment references
    transaction_reference: str = ""  # M-Pesa code or bank reference
    bank_name: str = ""
    account_number: str = ""
    
    # Evidence
    evidence_attachments: List[PaymentEvidence] = field(default_factory=list)
    
    # Claim metadata
    claim_notes: str = ""
    submitted_by_customer: bool = True
    
    @property
    def command_type(self) -> CommandType:
        return CommandType.SUBMIT_PAYMENT_CLAIM_WITH_EVIDENCE


# ============================================================================
# ADJUSTMENT COMMANDS
# ============================================================================

@dataclass
class RequestRefundCommand(CommandBase):
    """
    Request AFMS to process a refund for a deal.
    
    Issued when: Refund is approved in REMS (after customer service review)
    AFMS actions:
        - Verify entitlement (customer has paid amount)
        - Require dual approval for high-value refunds
        - Calculate refund amount (net of fees if applicable)
        - Create refund record
        - Post refund journal
        - Initiate payout via gateway
        - Emit RefundPosted event
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    
    # Refund details
    refund_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    refund_reason_code: str = ""  # cancellation, partial_cancellation, error_correction, goodwill
    refund_reason_description: str = ""
    
    # Receipts to apply refund against
    receipt_ids: List[ReceiptId] = field(default_factory=list)
    
    # Payout details
    payout_method: str = ""  # mpesa, bank_transfer
    payout_phone: str = ""  # For M-Pesa
    payout_bank_name: str = ""
    payout_account_number: str = ""
    payout_account_name: str = ""
    
    # Supporting documents
    supporting_document_pack_id: Optional[DocumentPackId] = None
    
    # Approvals from REMS side
    rems_approved_by: str = ""
    rems_approval_date: Optional[datetime] = None
    
    @property
    def command_type(self) -> CommandType:
        return CommandType.REQUEST_REFUND


@dataclass
class RequestWriteOffCommand(CommandBase):
    """
    Request AFMS to write off a bad debt.
    
    Issued when: Debt is deemed uncollectible after all recovery attempts
    AFMS actions:
        - Verify aging and collection history
        - Require dual approval
        - Post write-off journal
        - Update aging reports
        - Link to recovery documentation
    """
    deal_id: DealId = ""
    customer_id: CustomerId = ""
    
    # Write-off details
    write_off_amount: Money = field(default_factory=lambda: Money(Decimal("0")))
    write_off_reason_code: str = ""  # uncollectible, bankruptcy, deceased, fraud
    write_off_reason_description: str = ""
    
    # Outstanding schedule lines being written off
    schedule_line_ids: List[ScheduleLineId] = field(default_factory=list)
    
    # Collection history
    collection_attempts: int = 0
    last_collection_attempt: Optional[date] = None
    legal_action_taken: bool = False
    
    # Supporting documents
    supporting_document_pack_id: Optional[DocumentPackId] = None
    
    # Approvals
    rems_approved_by: str = ""
    rems_approval_date: Optional[datetime] = None
    
    @property
    def command_type(self) -> CommandType:
        return CommandType.REQUEST_WRITE_OFF


# ============================================================================
# COMMISSION COMMANDS
# ============================================================================

@dataclass
class RequestCommissionCalculationCommand(CommandBase):
    """
    Request AFMS to calculate commissions for a period.
    
    Issued when: Commission calculation period ends (monthly/quarterly)
    AFMS actions:
        - Query cleared collections for period
        - Apply commission scheme rules
        - Calculate splits if applicable
        - Apply clawbacks for refunds
        - Post commission accrual journals
        - Emit CommissionAccrued event
        - When approved, emit CommissionPayable event
    """
    # Period
    period_start: date = field(default_factory=date.today)
    period_end: date = field(default_factory=date.today)
    
    # Scope (optional filters)
    employee_ids: List[EmployeeId] = field(default_factory=list)  # Empty = all
    project_ids: List[ProjectId] = field(default_factory=list)  # Empty = all
    
    # Commission scheme reference
    commission_scheme_code: str = "standard"
    
    # Options
    include_clawbacks: bool = True
    preview_only: bool = False  # If true, calculate but don't post
    
    @property
    def command_type(self) -> CommandType:
        return CommandType.REQUEST_COMMISSION_CALCULATION


# ============================================================================
# TRANSFER COMMANDS
# ============================================================================

@dataclass
class RequestTransferFinanceCheckCommand(CommandBase):
    """
    Request AFMS to verify financial readiness for ownership transfer.
    
    Issued when: REMS is ready to complete ownership transfer
    AFMS actions:
        - Verify all payments cleared
        - Verify no outstanding balance
        - Verify document pack complete (financial artifacts linked)
        - If all clear, emit TransferFundsCleared event
        - If not, return list of blocking items
    """
    deal_id: DealId = ""
    plot_id: PlotId = ""
    customer_id: CustomerId = ""
    document_pack_id: DocumentPackId = ""
    
    # Transfer details
    transfer_date: date = field(default_factory=date.today)
    transfer_type: str = "sale"  # sale, gift, inheritance
    
    # Required verifications
    verify_payments_complete: bool = True
    verify_no_arrears: bool = True
    verify_document_pack_complete: bool = True
    verify_taxes_paid: bool = True
    
    @property
    def command_type(self) -> CommandType:
        return CommandType.REQUEST_TRANSFER_FINANCE_CHECK









