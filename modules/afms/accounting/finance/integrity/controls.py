"""
Revenue Leakage Prevention Controls

Implements comprehensive controls to prevent revenue leakage:
- Deal Coverage Control
- Cash-to-Receipt Control
- Receipt-to-Journal Control
- Inventory Milestone Control
- Transfer Derecognition Control
"""

import uuid
from decimal import Decimal
from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum

from django.db import transaction
from django.utils import timezone


class ControlStatus(Enum):
    """Control execution status."""
    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"
    SKIPPED = "skipped"


class ControlSeverity(Enum):
    """Control failure severity."""
    CRITICAL = "critical"  # Blocks operation
    HIGH = "high"          # Requires immediate attention
    MEDIUM = "medium"      # Requires resolution within SLA
    LOW = "low"            # Informational


@dataclass
class ControlFailure:
    """Represents a control check failure."""
    control_id: str
    control_name: str
    severity: ControlSeverity
    message: str
    entity_type: str
    entity_id: str
    details: Dict[str, Any] = field(default_factory=dict)
    suggested_action: str = ""
    sla_hours: Optional[int] = None
    
    def to_dict(self) -> Dict:
        return {
            'control_id': self.control_id,
            'control_name': self.control_name,
            'severity': self.severity.value,
            'message': self.message,
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'details': self.details,
            'suggested_action': self.suggested_action,
            'sla_hours': self.sla_hours,
        }


@dataclass
class ControlResult:
    """Result of a control check."""
    control_id: str
    control_name: str
    status: ControlStatus
    executed_at: datetime
    failures: List[ControlFailure] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def passed(self) -> bool:
        return self.status == ControlStatus.PASSED
    
    @property
    def has_critical_failures(self) -> bool:
        return any(f.severity == ControlSeverity.CRITICAL for f in self.failures)
    
    def to_dict(self) -> Dict:
        return {
            'control_id': self.control_id,
            'control_name': self.control_name,
            'status': self.status.value,
            'executed_at': self.executed_at.isoformat(),
            'passed': self.passed,
            'failures': [f.to_dict() for f in self.failures],
            'warnings': self.warnings,
            'metadata': self.metadata,
        }


class BaseControl:
    """Base class for all controls."""
    
    control_id: str = ""
    control_name: str = ""
    description: str = ""
    default_severity: ControlSeverity = ControlSeverity.MEDIUM
    
    def execute(self, **kwargs) -> ControlResult:
        """Execute the control check."""
        raise NotImplementedError
    
    def _create_result(
        self,
        status: ControlStatus,
        failures: List[ControlFailure] = None,
        warnings: List[str] = None,
        metadata: Dict = None,
    ) -> ControlResult:
        return ControlResult(
            control_id=self.control_id,
            control_name=self.control_name,
            status=status,
            executed_at=timezone.now(),
            failures=failures or [],
            warnings=warnings or [],
            metadata=metadata or {},
        )
    
    def _create_failure(
        self,
        message: str,
        entity_type: str,
        entity_id: str,
        severity: ControlSeverity = None,
        details: Dict = None,
        suggested_action: str = "",
        sla_hours: int = None,
    ) -> ControlFailure:
        return ControlFailure(
            control_id=self.control_id,
            control_name=self.control_name,
            severity=severity or self.default_severity,
            message=message,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details or {},
            suggested_action=suggested_action,
            sla_hours=sla_hours,
        )


class DealCoverageControl(BaseControl):
    """
    CONTROL: Deal Coverage
    
    Verifies every Deal has a PaymentSchedule, and every schedule line has:
    - A cleared receipt, OR
    - An approved waiver, OR
    - A write-off, OR
    - An active arrears status
    
    Prevents revenue leakage by ensuring no payment is missed.
    """
    
    control_id = "CTRL-001"
    control_name = "Deal Coverage Control"
    description = "Ensures all deals have complete payment coverage"
    default_severity = ControlSeverity.HIGH
    
    def __init__(self, db_session=None):
        self.db_session = db_session
    
    def execute(self, deal_id: str = None, as_of_date: date = None) -> ControlResult:
        """
        Execute deal coverage check.
        
        Args:
            deal_id: Specific deal to check (optional, checks all if not provided)
            as_of_date: Date to evaluate coverage as of
            
        Returns:
            ControlResult with any failures
        """
        as_of_date = as_of_date or date.today()
        failures = []
        warnings = []
        deals_checked = 0
        lines_checked = 0
        
        # Get deals to check
        deals = self._get_deals(deal_id)
        
        for deal in deals:
            deals_checked += 1
            
            # Check 1: Deal has a payment schedule
            schedule = self._get_payment_schedule(deal['id'])
            
            if not schedule:
                failures.append(self._create_failure(
                    message=f"Deal {deal['deal_number']} has no payment schedule",
                    entity_type="deal",
                    entity_id=deal['id'],
                    severity=ControlSeverity.CRITICAL,
                    suggested_action="Create payment schedule for deal",
                    sla_hours=4,
                    details={
                        'deal_number': deal['deal_number'],
                        'customer_id': deal.get('customer_id'),
                        'deal_amount': str(deal.get('total_amount', 0)),
                    }
                ))
                continue
            
            # Check 2: Every schedule line has valid coverage
            for line in schedule.get('lines', []):
                lines_checked += 1
                
                # Skip future lines
                if line['due_date'] > as_of_date:
                    continue
                
                status = self._get_line_coverage_status(line)
                
                if status == 'uncovered':
                    days_overdue = (as_of_date - line['due_date']).days
                    
                    severity = ControlSeverity.CRITICAL if days_overdue > 30 else (
                        ControlSeverity.HIGH if days_overdue > 7 else ControlSeverity.MEDIUM
                    )
                    
                    failures.append(self._create_failure(
                        message=f"Schedule line {line['line_number']} for deal {deal['deal_number']} is uncovered",
                        entity_type="schedule_line",
                        entity_id=line['id'],
                        severity=severity,
                        suggested_action="Collect payment, create waiver, or initiate write-off process",
                        sla_hours=24 if days_overdue > 7 else 48,
                        details={
                            'deal_id': deal['id'],
                            'deal_number': deal['deal_number'],
                            'line_number': line['line_number'],
                            'due_date': str(line['due_date']),
                            'amount': str(line['amount']),
                            'days_overdue': days_overdue,
                            'current_status': status,
                        }
                    ))
                elif status == 'arrears':
                    # Not a failure but track as warning
                    warnings.append(
                        f"Line {line['line_number']} in deal {deal['deal_number']} is in arrears"
                    )
        
        status = ControlStatus.PASSED if not failures else ControlStatus.FAILED
        
        return self._create_result(
            status=status,
            failures=failures,
            warnings=warnings,
            metadata={
                'deals_checked': deals_checked,
                'lines_checked': lines_checked,
                'as_of_date': str(as_of_date),
            }
        )
    
    def _get_deals(self, deal_id: str = None) -> List[Dict]:
        """Get deals to check."""
        # Would query database in production
        if deal_id:
            return [{'id': deal_id, 'deal_number': f'DEAL-{deal_id[:8]}'}]
        return []
    
    def _get_payment_schedule(self, deal_id: str) -> Optional[Dict]:
        """Get payment schedule for deal."""
        # Would query database in production
        return {
            'id': str(uuid.uuid4()),
            'deal_id': deal_id,
            'lines': [],
        }
    
    def _get_line_coverage_status(self, line: Dict) -> str:
        """
        Determine coverage status of a schedule line.
        
        Returns one of:
        - 'cleared': Has cleared receipt
        - 'waived': Has approved waiver
        - 'written_off': Has approved write-off
        - 'arrears': In arrears tracking
        - 'future': Not yet due
        - 'uncovered': PROBLEM - no coverage!
        """
        if line.get('receipt_id') and line.get('is_cleared'):
            return 'cleared'
        if line.get('waiver_id') and line.get('waiver_approved'):
            return 'waived'
        if line.get('write_off_id') and line.get('write_off_approved'):
            return 'written_off'
        if line.get('is_arrears') and line.get('arrears_tracking_active'):
            return 'arrears'
        if line.get('due_date') > date.today():
            return 'future'
        
        return 'uncovered'


class CashToReceiptControl(BaseControl):
    """
    CONTROL: Cash-to-Receipt
    
    Verifies every cleared inbound transaction is either:
    - Matched to a receipt, OR
    - Parked as Unapplied Cash with defined resolution SLA
    
    Tracks SLA compliance for resolution.
    """
    
    control_id = "CTRL-002"
    control_name = "Cash-to-Receipt Control"
    description = "Ensures all cleared transactions are matched or tracked"
    default_severity = ControlSeverity.HIGH
    
    # Configuration
    MATCH_SLA_HOURS = 48
    UNAPPLIED_SLA_HOURS = 72
    HIGH_VALUE_THRESHOLD = Decimal("500000")  # KES
    
    def __init__(self, db_session=None):
        self.db_session = db_session
    
    def execute(
        self,
        cashbook_id: str = None,
        as_of: datetime = None,
    ) -> ControlResult:
        """
        Execute cash-to-receipt control.
        
        Args:
            cashbook_id: Specific cashbook to check (optional)
            as_of: Point in time to evaluate
            
        Returns:
            ControlResult with any failures
        """
        as_of = as_of or timezone.now()
        failures = []
        warnings = []
        
        transactions_checked = 0
        unmatched_count = 0
        unmatched_amount = Decimal("0")
        
        # Get unmatched transactions
        transactions = self._get_pending_transactions(cashbook_id, as_of)
        
        for txn in transactions:
            transactions_checked += 1
            
            age_hours = (as_of - txn['imported_at']).total_seconds() / 3600
            amount = Decimal(str(txn['amount']))
            
            # Check if exceeds SLA
            if age_hours > self.MATCH_SLA_HOURS:
                unmatched_count += 1
                unmatched_amount += amount
                
                is_high_value = amount >= self.HIGH_VALUE_THRESHOLD
                severity = ControlSeverity.CRITICAL if is_high_value else ControlSeverity.HIGH
                
                failures.append(self._create_failure(
                    message=f"Transaction {txn['reference']} unmatched for {age_hours:.1f} hours",
                    entity_type="statement_line",
                    entity_id=txn['id'],
                    severity=severity,
                    suggested_action="Match to existing receipt, create receipt, or park as unapplied cash",
                    sla_hours=4 if is_high_value else 24,
                    details={
                        'cashbook_id': txn['cashbook_id'],
                        'reference': txn['reference'],
                        'amount': str(amount),
                        'transaction_date': str(txn['transaction_date']),
                        'imported_at': txn['imported_at'].isoformat(),
                        'age_hours': round(age_hours, 1),
                        'is_high_value': is_high_value,
                        'provider': txn.get('provider'),
                        'provider_txn_id': txn.get('provider_txn_id'),
                    }
                ))
        
        # Check unapplied cash items
        unapplied = self._get_aged_unapplied_cash(cashbook_id, as_of)
        
        for item in unapplied:
            age_hours = (as_of - item['created_at']).total_seconds() / 3600
            
            if age_hours > self.UNAPPLIED_SLA_HOURS:
                amount = Decimal(str(item['amount']))
                is_high_value = amount >= self.HIGH_VALUE_THRESHOLD
                
                failures.append(self._create_failure(
                    message=f"Unapplied cash {item['reference']} exceeds {self.UNAPPLIED_SLA_HOURS}h SLA",
                    entity_type="unapplied_cash",
                    entity_id=item['id'],
                    severity=ControlSeverity.HIGH if is_high_value else ControlSeverity.MEDIUM,
                    suggested_action="Allocate to customer account or investigate and refund",
                    sla_hours=24,
                    details={
                        'cashbook_id': item['cashbook_id'],
                        'reference': item['reference'],
                        'amount': str(amount),
                        'age_hours': round(age_hours, 1),
                        'created_at': item['created_at'].isoformat(),
                    }
                ))
        
        status = ControlStatus.PASSED if not failures else ControlStatus.FAILED
        
        return self._create_result(
            status=status,
            failures=failures,
            warnings=warnings,
            metadata={
                'transactions_checked': transactions_checked,
                'unmatched_count': unmatched_count,
                'unmatched_amount': str(unmatched_amount),
                'as_of': as_of.isoformat(),
            }
        )
    
    def _get_pending_transactions(
        self,
        cashbook_id: str,
        as_of: datetime,
    ) -> List[Dict]:
        """Get unmatched/pending transactions."""
        # Would query database in production
        return []
    
    def _get_aged_unapplied_cash(
        self,
        cashbook_id: str,
        as_of: datetime,
    ) -> List[Dict]:
        """Get unapplied cash items exceeding SLA."""
        # Would query database in production
        return []


class ReceiptToJournalControl(BaseControl):
    """
    CONTROL: Receipt-to-Journal
    
    Verifies every receipt produces expected:
    - Journal postings
    - Subledger updates
    - Balanced entries
    """
    
    control_id = "CTRL-003"
    control_name = "Receipt-to-Journal Control"
    description = "Ensures all receipts produce correct journal entries"
    default_severity = ControlSeverity.CRITICAL
    
    def __init__(self, db_session=None):
        self.db_session = db_session
    
    def execute(
        self,
        receipt_id: str = None,
        date_from: date = None,
        date_to: date = None,
    ) -> ControlResult:
        """
        Execute receipt-to-journal control.
        
        Args:
            receipt_id: Specific receipt to check
            date_from: Start of date range
            date_to: End of date range
            
        Returns:
            ControlResult with any failures
        """
        failures = []
        warnings = []
        receipts_checked = 0
        
        # Get receipts to check
        receipts = self._get_receipts(receipt_id, date_from, date_to)
        
        for receipt in receipts:
            receipts_checked += 1
            
            # Check 1: Receipt has journal entry
            if not receipt.get('journal_entry_id'):
                failures.append(self._create_failure(
                    message=f"Receipt {receipt['receipt_number']} has no journal entry",
                    entity_type="receipt",
                    entity_id=receipt['id'],
                    severity=ControlSeverity.CRITICAL,
                    suggested_action="Post journal entry for receipt immediately",
                    sla_hours=1,
                    details={
                        'receipt_number': receipt['receipt_number'],
                        'amount': str(receipt['amount']),
                        'customer_id': receipt.get('customer_id'),
                        'receipt_date': str(receipt.get('receipt_date')),
                    }
                ))
                continue
            
            # Check 2: Journal is posted
            journal = self._get_journal_entry(receipt['journal_entry_id'])
            
            if not journal:
                failures.append(self._create_failure(
                    message=f"Journal {receipt['journal_entry_id']} for receipt not found",
                    entity_type="receipt",
                    entity_id=receipt['id'],
                    severity=ControlSeverity.CRITICAL,
                    suggested_action="Investigate missing journal entry",
                    sla_hours=1,
                ))
                continue
            
            if journal.get('status') != 'posted':
                failures.append(self._create_failure(
                    message=f"Journal for receipt {receipt['receipt_number']} is not posted",
                    entity_type="journal_entry",
                    entity_id=journal['id'],
                    severity=ControlSeverity.HIGH,
                    suggested_action="Complete journal posting process",
                    details={'journal_status': journal.get('status')},
                ))
            
            # Check 3: Journal balances
            total_debit = Decimal(str(journal.get('total_debit', 0)))
            total_credit = Decimal(str(journal.get('total_credit', 0)))
            
            if abs(total_debit - total_credit) > Decimal("0.01"):
                failures.append(self._create_failure(
                    message=f"Journal for receipt {receipt['receipt_number']} does not balance",
                    entity_type="journal_entry",
                    entity_id=journal['id'],
                    severity=ControlSeverity.CRITICAL,
                    suggested_action="Reverse and repost with correct amounts",
                    details={
                        'total_debit': str(total_debit),
                        'total_credit': str(total_credit),
                        'variance': str(abs(total_debit - total_credit)),
                    },
                ))
            
            # Check 4: Subledger entry exists
            subledger_entry = self._get_subledger_entry(receipt['id'], 'receipt')
            
            if not subledger_entry:
                failures.append(self._create_failure(
                    message=f"Receipt {receipt['receipt_number']} has no subledger entry",
                    entity_type="receipt",
                    entity_id=receipt['id'],
                    severity=ControlSeverity.HIGH,
                    suggested_action="Create subledger entry for customer account",
                    details={
                        'customer_id': receipt.get('customer_id'),
                    },
                ))
                continue
            
            # Check 5: Amounts match
            receipt_amount = Decimal(str(receipt['amount']))
            subledger_amount = Decimal(str(subledger_entry.get('credit_amount', 0)))
            
            if receipt_amount != subledger_amount:
                failures.append(self._create_failure(
                    message=f"Receipt and subledger amounts do not match",
                    entity_type="receipt",
                    entity_id=receipt['id'],
                    severity=ControlSeverity.CRITICAL,
                    suggested_action="Investigate and correct amount variance",
                    details={
                        'receipt_amount': str(receipt_amount),
                        'subledger_amount': str(subledger_amount),
                        'variance': str(abs(receipt_amount - subledger_amount)),
                    },
                ))
        
        status = ControlStatus.PASSED if not failures else ControlStatus.FAILED
        
        return self._create_result(
            status=status,
            failures=failures,
            warnings=warnings,
            metadata={
                'receipts_checked': receipts_checked,
            }
        )
    
    def _get_receipts(
        self,
        receipt_id: str,
        date_from: date,
        date_to: date,
    ) -> List[Dict]:
        """Get receipts to check."""
        return []
    
    def _get_journal_entry(self, journal_id: str) -> Optional[Dict]:
        """Get journal entry by ID."""
        return None
    
    def _get_subledger_entry(
        self,
        document_id: str,
        document_type: str,
    ) -> Optional[Dict]:
        """Get subledger entry for a source document."""
        return None


class InventoryMilestoneControl(BaseControl):
    """
    CONTROL: Inventory Milestone
    
    Ensures plot status changes to Reserved or Sold Complete
    can occur ONLY after AFMS confirms cleared funds:
    - Reserved: ClearedDepositConfirmed event
    - Sold Complete: ClearedFinalPaymentConfirmed event
    """
    
    control_id = "CTRL-004"
    control_name = "Inventory Milestone Control"
    description = "Gates plot status changes on AFMS cleared funds confirmation"
    default_severity = ControlSeverity.CRITICAL
    
    # Status transition gates
    MILESTONE_GATES = {
        'reserved': {
            'required_event': 'ClearedDepositConfirmed',
            'description': 'Deposit must be confirmed cleared',
        },
        'sold_complete': {
            'required_event': 'ClearedFinalPaymentConfirmed',
            'description': 'Final payment must be confirmed cleared',
        },
    }
    
    def __init__(self, db_session=None):
        self.db_session = db_session
    
    def execute(
        self,
        plot_id: str,
        new_status: str,
        deal_id: str = None,
    ) -> ControlResult:
        """
        Validate inventory status change.
        
        This is a gate control - if it fails, the status change
        MUST be blocked.
        
        Args:
            plot_id: Plot to change status
            new_status: Proposed new status
            deal_id: Associated deal ID
            
        Returns:
            ControlResult - if failed, status change must be blocked
        """
        failures = []
        
        # Check if this status requires a gate
        gate = self.MILESTONE_GATES.get(new_status)
        
        if not gate:
            # No gate required for this status
            return self._create_result(
                status=ControlStatus.PASSED,
                metadata={
                    'plot_id': plot_id,
                    'new_status': new_status,
                    'gate_required': False,
                }
            )
        
        required_event = gate['required_event']
        
        # Look for the required AFMS event
        event = self._get_afms_event(
            event_type=required_event,
            plot_id=plot_id,
            deal_id=deal_id,
        )
        
        if not event:
            failures.append(self._create_failure(
                message=f"Cannot change plot to '{new_status}' - {gate['description']}",
                entity_type="plot",
                entity_id=plot_id,
                severity=ControlSeverity.CRITICAL,
                suggested_action=f"Wait for {required_event} event from AFMS",
                details={
                    'new_status': new_status,
                    'required_event': required_event,
                    'deal_id': deal_id,
                    'gate_description': gate['description'],
                }
            ))
            
            return self._create_result(
                status=ControlStatus.FAILED,
                failures=failures,
                metadata={
                    'plot_id': plot_id,
                    'new_status': new_status,
                    'gate_required': True,
                    'required_event': required_event,
                    'event_found': False,
                }
            )
        
        # Verify event is confirmed
        if event.get('status') != 'confirmed':
            failures.append(self._create_failure(
                message=f"AFMS event exists but not confirmed",
                entity_type="afms_event",
                entity_id=event['id'],
                severity=ControlSeverity.CRITICAL,
                details={
                    'event_status': event.get('status'),
                }
            ))
            
            return self._create_result(
                status=ControlStatus.FAILED,
                failures=failures,
            )
        
        # Verify cleared amount matches expected
        if new_status == 'reserved':
            is_valid, amount_details = self._verify_deposit_amount(deal_id, event)
        else:
            is_valid, amount_details = self._verify_final_payment(deal_id, event)
        
        if not is_valid:
            failures.append(self._create_failure(
                message="Payment amount verification failed",
                entity_type="afms_event",
                entity_id=event['id'],
                severity=ControlSeverity.CRITICAL,
                details=amount_details,
            ))
            
            return self._create_result(
                status=ControlStatus.FAILED,
                failures=failures,
            )
        
        # All checks passed - status change allowed
        return self._create_result(
            status=ControlStatus.PASSED,
            metadata={
                'plot_id': plot_id,
                'new_status': new_status,
                'gate_required': True,
                'required_event': required_event,
                'event_id': event['id'],
                'event_confirmed_at': event.get('occurred_at'),
            }
        )
    
    def validate_bulk(
        self,
        status_changes: List[Dict],
    ) -> Dict[str, ControlResult]:
        """
        Validate multiple status changes.
        
        Returns dict of plot_id -> ControlResult
        """
        results = {}
        
        for change in status_changes:
            result = self.execute(
                plot_id=change['plot_id'],
                new_status=change['new_status'],
                deal_id=change.get('deal_id'),
            )
            results[change['plot_id']] = result
        
        return results
    
    def _get_afms_event(
        self,
        event_type: str,
        plot_id: str,
        deal_id: str,
    ) -> Optional[Dict]:
        """Get AFMS event for plot/deal."""
        # Would query database in production
        return None
    
    def _verify_deposit_amount(
        self,
        deal_id: str,
        event: Dict,
    ) -> Tuple[bool, Dict]:
        """Verify deposit amount matches expected."""
        # Would verify against deal terms
        return True, {}
    
    def _verify_final_payment(
        self,
        deal_id: str,
        event: Dict,
    ) -> Tuple[bool, Dict]:
        """Verify total payments equal deal amount."""
        # Would verify complete payment
        return True, {}


class TransferDerecognitionControl(BaseControl):
    """
    CONTROL: Transfer Derecognition
    
    Controls inventory derecognition and profit recognition:
    - Legal must mark transfer complete
    - AFMS must confirm cleared funds
    - Document pack must be complete
    - Transaction pack is locked after derecognition
    """
    
    control_id = "CTRL-005"
    control_name = "Transfer Derecognition Control"
    description = "Gates inventory derecognition on legal and funds confirmation"
    default_severity = ControlSeverity.CRITICAL
    
    def __init__(self, db_session=None):
        self.db_session = db_session
    
    def execute(
        self,
        deal_id: str,
        document_pack_id: str,
    ) -> ControlResult:
        """
        Validate transfer is ready for derecognition.
        
        This is a gate control - if it fails, derecognition
        MUST be blocked.
        
        Args:
            deal_id: Deal being transferred
            document_pack_id: Associated document pack
            
        Returns:
            ControlResult - if passed, can proceed with derecognition
        """
        failures = []
        
        # Get deal and pack
        deal = self._get_deal(deal_id)
        pack = self._get_document_pack(document_pack_id)
        
        if not deal:
            failures.append(self._create_failure(
                message=f"Deal {deal_id} not found",
                entity_type="deal",
                entity_id=deal_id,
                severity=ControlSeverity.CRITICAL,
            ))
            return self._create_result(status=ControlStatus.FAILED, failures=failures)
        
        if not pack:
            failures.append(self._create_failure(
                message=f"Document pack {document_pack_id} not found",
                entity_type="document_pack",
                entity_id=document_pack_id,
                severity=ControlSeverity.CRITICAL,
            ))
            return self._create_result(status=ControlStatus.FAILED, failures=failures)
        
        # Check 1: Document pack is complete
        if pack.get('status') != 'complete':
            failures.append(self._create_failure(
                message="Document pack is not complete",
                entity_type="document_pack",
                entity_id=document_pack_id,
                severity=ControlSeverity.CRITICAL,
                suggested_action="Complete all required documents in transfer pack",
                details={
                    'pack_status': pack.get('status'),
                    'missing_documents': pack.get('missing_documents', []),
                }
            ))
        
        # Check 2: Legal has approved transfer
        if not pack.get('legal_approved'):
            failures.append(self._create_failure(
                message="Legal has not approved the transfer",
                entity_type="document_pack",
                entity_id=document_pack_id,
                severity=ControlSeverity.CRITICAL,
                suggested_action="Obtain legal approval for transfer",
            ))
        
        # Check 3: AFMS has confirmed final payment cleared
        cleared_event = self._get_afms_event(
            event_type='ClearedFinalPaymentConfirmed',
            deal_id=deal_id,
        )
        
        if not cleared_event:
            failures.append(self._create_failure(
                message="AFMS has not confirmed final payment cleared",
                entity_type="deal",
                entity_id=deal_id,
                severity=ControlSeverity.CRITICAL,
                suggested_action="Wait for payment clearance confirmation from AFMS",
            ))
        elif cleared_event.get('status') != 'confirmed':
            failures.append(self._create_failure(
                message="Payment clearance event not yet confirmed",
                entity_type="afms_event",
                entity_id=cleared_event['id'],
                severity=ControlSeverity.CRITICAL,
                details={'event_status': cleared_event.get('status')},
            ))
        
        # Check 4: No outstanding balance
        outstanding = self._calculate_outstanding(deal_id)
        
        if outstanding > Decimal("0"):
            failures.append(self._create_failure(
                message=f"Outstanding balance of {outstanding} remains",
                entity_type="deal",
                entity_id=deal_id,
                severity=ControlSeverity.CRITICAL,
                suggested_action="Collect remaining balance before transfer",
                details={
                    'outstanding_amount': str(outstanding),
                    'deal_amount': str(deal.get('total_amount', 0)),
                }
            ))
        
        # Check 5: Pack is not already locked
        if pack.get('locked'):
            failures.append(self._create_failure(
                message="Transaction pack is already locked",
                entity_type="document_pack",
                entity_id=document_pack_id,
                severity=ControlSeverity.CRITICAL,
                details={'locked_at': str(pack.get('locked_at'))},
            ))
        
        if failures:
            return self._create_result(
                status=ControlStatus.FAILED,
                failures=failures,
                metadata={
                    'deal_id': deal_id,
                    'document_pack_id': document_pack_id,
                    'checks_failed': len(failures),
                }
            )
        
        # All checks passed - can proceed with derecognition
        return self._create_result(
            status=ControlStatus.PASSED,
            metadata={
                'deal_id': deal_id,
                'document_pack_id': document_pack_id,
                'cleared_event_id': cleared_event.get('id') if cleared_event else None,
                'plot_id': deal.get('plot_id'),
                'ready_for_derecognition': True,
            }
        )
    
    def execute_derecognition(
        self,
        deal_id: str,
        document_pack_id: str,
        executed_by: str,
    ) -> Dict[str, Any]:
        """
        Execute the full derecognition process.
        
        1. Validate all preconditions
        2. Post inventory derecognition journal
        3. Post profit recognition journal
        4. Lock the transaction pack
        5. Create audit trail
        
        Returns:
            Result with journal IDs and status
        """
        # Validate first
        validation = self.execute(deal_id, document_pack_id)
        
        if not validation.passed:
            return {
                'success': False,
                'error': 'Validation failed',
                'failures': [f.to_dict() for f in validation.failures],
            }
        
        # Get deal details for journal
        deal = self._get_deal(deal_id)
        pack = self._get_document_pack(document_pack_id)
        
        # Post derecognition journal
        # This would call the journal engine in production
        derecognition_journal_id = str(uuid.uuid4())
        
        # Lock the pack
        self._lock_document_pack(document_pack_id, executed_by)
        
        # Create audit event
        audit_event = {
            'id': str(uuid.uuid4()),
            'event_type': 'transfer_derecognition_executed',
            'deal_id': deal_id,
            'document_pack_id': document_pack_id,
            'plot_id': deal.get('plot_id'),
            'journal_id': derecognition_journal_id,
            'executed_by': executed_by,
            'executed_at': timezone.now().isoformat(),
        }
        
        return {
            'success': True,
            'deal_id': deal_id,
            'plot_id': deal.get('plot_id'),
            'derecognition_journal_id': derecognition_journal_id,
            'pack_locked': True,
            'audit_event_id': audit_event['id'],
        }
    
    def _get_deal(self, deal_id: str) -> Optional[Dict]:
        """Get deal by ID."""
        return None
    
    def _get_document_pack(self, pack_id: str) -> Optional[Dict]:
        """Get document pack by ID."""
        return None
    
    def _get_afms_event(
        self,
        event_type: str,
        deal_id: str,
    ) -> Optional[Dict]:
        """Get AFMS event."""
        return None
    
    def _calculate_outstanding(self, deal_id: str) -> Decimal:
        """Calculate outstanding balance for deal."""
        return Decimal("0")
    
    def _lock_document_pack(self, pack_id: str, locked_by: str):
        """Lock a document pack after derecognition."""
        pass


class ControlOrchestrator:
    """
    Orchestrates execution of multiple controls.
    
    Used for:
    - Daily integrity checks
    - Pre-operation validation
    - Audit reporting
    """
    
    def __init__(self):
        self.controls = {
            'deal_coverage': DealCoverageControl(),
            'cash_to_receipt': CashToReceiptControl(),
            'receipt_to_journal': ReceiptToJournalControl(),
            'inventory_milestone': InventoryMilestoneControl(),
            'transfer_derecognition': TransferDerecognitionControl(),
        }
    
    def run_daily_checks(self, as_of: datetime = None) -> Dict[str, ControlResult]:
        """
        Run all daily integrity checks.
        
        Returns results for all controls.
        """
        as_of = as_of or timezone.now()
        results = {}
        
        # Deal coverage check
        results['deal_coverage'] = self.controls['deal_coverage'].execute(
            as_of_date=as_of.date()
        )
        
        # Cash-to-receipt check
        results['cash_to_receipt'] = self.controls['cash_to_receipt'].execute(
            as_of=as_of
        )
        
        # Receipt-to-journal check (last 24 hours)
        results['receipt_to_journal'] = self.controls['receipt_to_journal'].execute(
            date_from=as_of.date() - timedelta(days=1),
            date_to=as_of.date()
        )
        
        return results
    
    def validate_status_change(
        self,
        plot_id: str,
        new_status: str,
        deal_id: str = None,
    ) -> ControlResult:
        """
        Validate a plot status change.
        
        This is a gate - must pass before status change.
        """
        return self.controls['inventory_milestone'].execute(
            plot_id=plot_id,
            new_status=new_status,
            deal_id=deal_id,
        )
    
    def validate_transfer(
        self,
        deal_id: str,
        document_pack_id: str,
    ) -> ControlResult:
        """
        Validate a transfer is ready for derecognition.
        """
        return self.controls['transfer_derecognition'].execute(
            deal_id=deal_id,
            document_pack_id=document_pack_id,
        )
    
    def generate_integrity_report(
        self,
        as_of: datetime = None,
    ) -> Dict[str, Any]:
        """
        Generate comprehensive integrity report.
        
        Used for Admin 1 and Admin 2 daily review.
        """
        as_of = as_of or timezone.now()
        
        results = self.run_daily_checks(as_of)
        
        # Aggregate results
        total_failures = sum(len(r.failures) for r in results.values())
        critical_failures = sum(
            sum(1 for f in r.failures if f.severity == ControlSeverity.CRITICAL)
            for r in results.values()
        )
        
        return {
            'report_date': as_of.date().isoformat(),
            'generated_at': timezone.now().isoformat(),
            'summary': {
                'controls_run': len(results),
                'controls_passed': sum(1 for r in results.values() if r.passed),
                'controls_failed': sum(1 for r in results.values() if not r.passed),
                'total_failures': total_failures,
                'critical_failures': critical_failures,
            },
            'control_results': {
                name: result.to_dict()
                for name, result in results.items()
            },
            'requires_immediate_attention': critical_failures > 0,
        }









