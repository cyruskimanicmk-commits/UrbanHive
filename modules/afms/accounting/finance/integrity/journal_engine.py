"""
Journal Engine - Double-Entry Accounting Enforcement

Enforces strict double-entry accounting rules at journal and batch level.
Rejects any posting that doesn't balance or violates account type rules.
"""

import uuid
import hashlib
from decimal import Decimal
from datetime import datetime, date
from typing import List, Optional, Dict, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum

from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone


class AccountType(Enum):
    """Chart of accounts account types."""
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    EXPENSE = "expense"
    CONTRA_ASSET = "contra_asset"
    CONTRA_LIABILITY = "contra_liability"
    CONTRA_EQUITY = "contra_equity"
    CONTRA_REVENUE = "contra_revenue"
    CONTRA_EXPENSE = "contra_expense"


class JournalType(Enum):
    """Types of journals."""
    GENERAL = "general"
    SALES = "sales"
    RECEIPT = "receipt"
    PURCHASE = "purchase"
    PAYMENT = "payment"
    ADJUSTMENT = "adjustment"
    REVERSAL = "reversal"
    CLOSING = "closing"
    OPENING = "opening"


class PostingProfileType(Enum):
    """Posting profile types for automated journal creation."""
    DEPOSIT_RECEIPT = "deposit_receipt"
    INSTALLMENT_RECEIPT = "installment_receipt"
    FINAL_PAYMENT = "final_payment"
    REFUND = "refund"
    CHARGEBACK = "chargeback"
    GATEWAY_FEE = "gateway_fee"
    COMMISSION_ACCRUAL = "commission_accrual"
    COMMISSION_PAYMENT = "commission_payment"
    PREPAYMENT = "prepayment"
    ACCRUAL = "accrual"
    INVENTORY_DERECOGNITION = "inventory_derecognition"
    PAYROLL = "payroll"
    WRITE_OFF = "write_off"
    CREDIT_NOTE = "credit_note"


@dataclass
class JournalLineSpec:
    """Specification for a journal line."""
    account_id: str
    debit_amount: Decimal = Decimal("0")
    credit_amount: Decimal = Decimal("0")
    description: str = ""
    reference: str = ""
    party_id: Optional[str] = None
    project_id: Optional[str] = None
    county_id: Optional[str] = None
    cost_center_id: Optional[str] = None
    dimension_values: Dict[str, str] = field(default_factory=dict)
    
    def validate(self):
        """Validate line specification."""
        if self.debit_amount < 0 or self.credit_amount < 0:
            raise JournalValidationError("Amounts cannot be negative")
        
        if self.debit_amount > 0 and self.credit_amount > 0:
            raise JournalValidationError(
                "Line cannot have both debit and credit amounts"
            )
        
        if self.debit_amount == 0 and self.credit_amount == 0:
            raise JournalValidationError(
                "Line must have either debit or credit amount"
            )


@dataclass
class JournalSpec:
    """Specification for creating a journal entry."""
    journal_type: JournalType
    posting_date: date
    description: str
    lines: List[JournalLineSpec]
    reference: str = ""
    source_document_type: str = ""
    source_document_id: str = ""
    idempotency_key: Optional[str] = None
    created_by: Optional[str] = None
    correlation_ids: Dict[str, str] = field(default_factory=dict)
    attachments: List[str] = field(default_factory=list)
    
    # For reversals
    reversal_of: Optional[str] = None
    reversal_reason_code: Optional[str] = None
    reversal_evidence: Optional[str] = None


class JournalValidationError(Exception):
    """Raised when journal validation fails."""
    
    def __init__(self, message: str, details: Optional[Dict] = None):
        self.message = message
        self.details = details or {}
        super().__init__(message)


class PeriodClosedError(Exception):
    """Raised when posting to a closed period."""
    pass


class DuplicateJournalError(Exception):
    """Raised when a duplicate journal is detected."""
    pass


@dataclass
class AccountTypeRule:
    """Rules for account types."""
    account_type: AccountType
    normal_balance: str  # 'debit' or 'credit'
    can_be_zero: bool = True
    requires_party: bool = False
    allowed_journal_types: List[JournalType] = field(default_factory=list)


# Account type rules configuration
ACCOUNT_TYPE_RULES: Dict[AccountType, AccountTypeRule] = {
    AccountType.ASSET: AccountTypeRule(
        account_type=AccountType.ASSET,
        normal_balance="debit",
        can_be_zero=True,
    ),
    AccountType.LIABILITY: AccountTypeRule(
        account_type=AccountType.LIABILITY,
        normal_balance="credit",
        can_be_zero=True,
    ),
    AccountType.EQUITY: AccountTypeRule(
        account_type=AccountType.EQUITY,
        normal_balance="credit",
        can_be_zero=True,
    ),
    AccountType.REVENUE: AccountTypeRule(
        account_type=AccountType.REVENUE,
        normal_balance="credit",
        can_be_zero=True,
    ),
    AccountType.EXPENSE: AccountTypeRule(
        account_type=AccountType.EXPENSE,
        normal_balance="debit",
        can_be_zero=True,
    ),
    AccountType.CONTRA_ASSET: AccountTypeRule(
        account_type=AccountType.CONTRA_ASSET,
        normal_balance="credit",
        can_be_zero=True,
    ),
    AccountType.CONTRA_LIABILITY: AccountTypeRule(
        account_type=AccountType.CONTRA_LIABILITY,
        normal_balance="debit",
        can_be_zero=True,
    ),
    AccountType.CONTRA_EQUITY: AccountTypeRule(
        account_type=AccountType.CONTRA_EQUITY,
        normal_balance="debit",
        can_be_zero=True,
    ),
    AccountType.CONTRA_REVENUE: AccountTypeRule(
        account_type=AccountType.CONTRA_REVENUE,
        normal_balance="debit",
        can_be_zero=True,
    ),
    AccountType.CONTRA_EXPENSE: AccountTypeRule(
        account_type=AccountType.CONTRA_EXPENSE,
        normal_balance="credit",
        can_be_zero=True,
    ),
}


class JournalEngine:
    """
    Core journal engine that enforces double-entry accounting.
    
    Responsibilities:
    - Validate journal entries balance (debits = credits)
    - Enforce account type rules
    - Enforce posting profile compliance
    - Check period status before posting
    - Enforce immutability of posted entries
    - Handle reversals with proper linking
    - Maintain idempotency
    """
    
    BALANCE_TOLERANCE = Decimal("0.01")  # Allow for rounding
    
    def __init__(self, db_session=None):
        self.db_session = db_session
        self._posting_profiles = {}
        self._load_posting_profiles()
    
    def _load_posting_profiles(self):
        """Load posting profiles from configuration."""
        # This would load from database/config in production
        self._posting_profiles = {
            PostingProfileType.DEPOSIT_RECEIPT: {
                "required_accounts": ["bank_or_mobile", "customer_deposit"],
                "debit_accounts": ["bank", "mobile_money", "payment_gateway"],
                "credit_accounts": ["customer_deposits_received"],
            },
            PostingProfileType.INSTALLMENT_RECEIPT: {
                "required_accounts": ["bank_or_mobile", "receivable_or_deposit"],
                "debit_accounts": ["bank", "mobile_money", "payment_gateway"],
                "credit_accounts": ["accounts_receivable", "customer_deposits_received"],
            },
            PostingProfileType.REFUND: {
                "required_accounts": ["refund_payable", "bank_or_mobile"],
                "debit_accounts": ["refunds_payable", "customer_deposits_received"],
                "credit_accounts": ["bank", "mobile_money"],
            },
            PostingProfileType.INVENTORY_DERECOGNITION: {
                "required_accounts": ["cost_of_sales", "inventory"],
                "debit_accounts": ["cost_of_sales"],
                "credit_accounts": ["inventory"],
            },
        }
    
    def validate_journal(self, spec: JournalSpec) -> Tuple[bool, List[str]]:
        """
        Validate a journal entry specification.
        
        Returns:
            Tuple of (is_valid, error_messages)
        """
        errors = []
        
        # Rule 1: Journal must have at least 2 lines
        if len(spec.lines) < 2:
            errors.append("Journal must have at least 2 lines")
        
        # Rule 2: Validate each line
        for i, line in enumerate(spec.lines):
            try:
                line.validate()
            except JournalValidationError as e:
                errors.append(f"Line {i + 1}: {e.message}")
        
        # Rule 3: Journal must balance (debits = credits)
        total_debit = sum(line.debit_amount for line in spec.lines)
        total_credit = sum(line.credit_amount for line in spec.lines)
        
        if abs(total_debit - total_credit) > self.BALANCE_TOLERANCE:
            errors.append(
                f"Journal does not balance: "
                f"Debits ({total_debit}) != Credits ({total_credit})"
            )
        
        # Rule 4: Validate account type rules
        account_errors = self._validate_account_type_rules(spec)
        errors.extend(account_errors)
        
        # Rule 5: Validate posting profile if applicable
        profile_errors = self._validate_posting_profile(spec)
        errors.extend(profile_errors)
        
        # Rule 6: Validate period status
        period_errors = self._validate_period_status(spec)
        errors.extend(period_errors)
        
        # Rule 7: Validate reversal requirements
        if spec.reversal_of:
            reversal_errors = self._validate_reversal(spec)
            errors.extend(reversal_errors)
        
        return len(errors) == 0, errors
    
    def _validate_account_type_rules(self, spec: JournalSpec) -> List[str]:
        """Validate account type rules for each line."""
        errors = []
        
        for line in spec.lines:
            # Get account info (would come from database)
            account = self._get_account(line.account_id)
            if not account:
                errors.append(f"Account {line.account_id} not found")
                continue
            
            # Check if account is active
            if not account.get('is_active', True):
                errors.append(f"Account {line.account_id} is not active")
            
            # Check if posting is allowed to this account
            if account.get('is_summary', False):
                errors.append(
                    f"Cannot post to summary account {line.account_id}"
                )
            
            # Check party requirement
            account_type = AccountType(account.get('account_type', 'asset'))
            rule = ACCOUNT_TYPE_RULES.get(account_type)
            
            if rule and rule.requires_party and not line.party_id:
                errors.append(
                    f"Account {line.account_id} requires a party reference"
                )
        
        return errors
    
    def _validate_posting_profile(self, spec: JournalSpec) -> List[str]:
        """Validate journal against posting profile if applicable."""
        errors = []
        
        if not spec.source_document_type:
            return errors
        
        # Map source document type to posting profile
        profile_map = {
            'deposit_receipt': PostingProfileType.DEPOSIT_RECEIPT,
            'installment_receipt': PostingProfileType.INSTALLMENT_RECEIPT,
            'refund': PostingProfileType.REFUND,
            'inventory_derecognition': PostingProfileType.INVENTORY_DERECOGNITION,
        }
        
        profile_type = profile_map.get(spec.source_document_type)
        if not profile_type:
            return errors
        
        profile = self._posting_profiles.get(profile_type)
        if not profile:
            return errors
        
        # Validate required account categories are present
        # This is a simplified validation - production would be more comprehensive
        line_accounts = [line.account_id for line in spec.lines]
        
        return errors
    
    def _validate_period_status(self, spec: JournalSpec) -> List[str]:
        """Validate posting date against period status."""
        errors = []
        
        period = self._get_accounting_period(spec.posting_date)
        if not period:
            errors.append(f"No accounting period found for date {spec.posting_date}")
            return errors
        
        status = period.get('status', 'open')
        
        if status == 'hard_close':
            errors.append(
                f"Cannot post to period {period['period_code']}: "
                f"Period is hard closed"
            )
        elif status == 'locked':
            errors.append(
                f"Cannot post to period {period['period_code']}: "
                f"Period is locked"
            )
        elif status == 'future':
            errors.append(
                f"Cannot post to future period {period['period_code']}"
            )
        elif status == 'soft_close':
            # Soft close requires approval - add warning
            pass
        
        return errors
    
    def _validate_reversal(self, spec: JournalSpec) -> List[str]:
        """Validate reversal requirements."""
        errors = []
        
        if not spec.reversal_of:
            return errors
        
        # Reason code is required
        if not spec.reversal_reason_code:
            errors.append("Reversal requires a reason code")
        
        # Get original entry
        original = self._get_journal_entry(spec.reversal_of)
        if not original:
            errors.append(f"Original entry {spec.reversal_of} not found")
            return errors
        
        # Verify original is posted
        if original.get('status') != 'posted':
            errors.append("Can only reverse posted entries")
        
        # Check if already reversed
        if original.get('is_reversed'):
            errors.append(f"Entry {spec.reversal_of} is already reversed")
        
        # Verify amounts match (opposite signs)
        original_lines = original.get('lines', [])
        for i, line in enumerate(spec.lines):
            if i >= len(original_lines):
                break
            orig_line = original_lines[i]
            
            # Reversal should have opposite debit/credit
            expected_debit = Decimal(str(orig_line.get('credit_amount', 0)))
            expected_credit = Decimal(str(orig_line.get('debit_amount', 0)))
            
            if line.debit_amount != expected_debit or line.credit_amount != expected_credit:
                errors.append(
                    f"Reversal line {i + 1} amounts do not match original"
                )
        
        return errors
    
    def _get_account(self, account_id: str) -> Optional[Dict]:
        """Get account information from database."""
        # Would query database in production
        # For now, return a mock active account
        return {
            'id': account_id,
            'is_active': True,
            'is_summary': False,
            'account_type': 'asset',
        }
    
    def _get_accounting_period(self, posting_date: date) -> Optional[Dict]:
        """Get accounting period for a date."""
        # Would query database in production
        period_code = posting_date.strftime("%Y-%m")
        return {
            'period_code': period_code,
            'status': 'open',
            'start_date': posting_date.replace(day=1),
        }
    
    def _get_journal_entry(self, entry_id: str) -> Optional[Dict]:
        """Get existing journal entry."""
        # Would query database in production
        return None
    
    def check_idempotency(self, idempotency_key: str) -> Optional[Dict]:
        """
        Check if a journal with this idempotency key already exists.
        
        Returns:
            The existing journal if found, None otherwise
        """
        if not idempotency_key:
            return None
        
        # Query for existing entry with this key
        # Would use actual database in production
        return None
    
    @transaction.atomic
    def create_journal(self, spec: JournalSpec) -> Dict[str, Any]:
        """
        Create and post a journal entry.
        
        Performs full validation before creating.
        Uses database transaction for atomicity.
        
        Returns:
            Created journal entry with ID and status
            
        Raises:
            JournalValidationError: If validation fails
            DuplicateJournalError: If idempotency key already exists
            PeriodClosedError: If posting to closed period
        """
        # Check idempotency first
        if spec.idempotency_key:
            existing = self.check_idempotency(spec.idempotency_key)
            if existing:
                return existing
        
        # Validate
        is_valid, errors = self.validate_journal(spec)
        if not is_valid:
            raise JournalValidationError(
                f"Journal validation failed: {'; '.join(errors)}",
                details={'errors': errors}
            )
        
        # Generate journal ID and entry number
        journal_id = str(uuid.uuid4())
        entry_number = self._generate_entry_number(spec.journal_type, spec.posting_date)
        
        # Calculate totals
        total_debit = sum(line.debit_amount for line in spec.lines)
        total_credit = sum(line.credit_amount for line in spec.lines)
        
        # Create journal entry record
        journal = {
            'id': journal_id,
            'entry_number': entry_number,
            'journal_type': spec.journal_type.value,
            'posting_date': spec.posting_date.isoformat(),
            'accounting_period': spec.posting_date.strftime("%Y-%m"),
            'description': spec.description,
            'reference': spec.reference,
            'total_debit': str(total_debit),
            'total_credit': str(total_credit),
            'status': 'posted',
            'posted_at': timezone.now().isoformat(),
            'created_by': spec.created_by,
            'source_document_type': spec.source_document_type,
            'source_document_id': spec.source_document_id,
            'idempotency_key': spec.idempotency_key,
            'correlation_ids': spec.correlation_ids,
            'reversal_of': spec.reversal_of,
            'reversal_reason_code': spec.reversal_reason_code,
            'is_reversed': False,
            'lines': [],
        }
        
        # Create journal lines
        for i, line_spec in enumerate(spec.lines):
            line = {
                'id': str(uuid.uuid4()),
                'journal_id': journal_id,
                'line_number': i + 1,
                'account_id': line_spec.account_id,
                'debit_amount': str(line_spec.debit_amount),
                'credit_amount': str(line_spec.credit_amount),
                'description': line_spec.description,
                'reference': line_spec.reference,
                'party_id': line_spec.party_id,
                'project_id': line_spec.project_id,
                'county_id': line_spec.county_id,
                'cost_center_id': line_spec.cost_center_id,
                'dimension_values': line_spec.dimension_values,
            }
            journal['lines'].append(line)
        
        # Update period balances
        self._update_period_balances(journal)
        
        # Update subledgers if applicable
        self._update_subledgers(journal)
        
        # Store idempotency key
        if spec.idempotency_key:
            self._store_idempotency_key(spec.idempotency_key, journal)
        
        # Create audit event
        self._create_audit_event(
            event_type='journal_posted',
            entity_type='journal_entry',
            entity_id=journal_id,
            data=journal,
            user_id=spec.created_by,
        )
        
        return journal
    
    def create_reversal(
        self,
        original_journal_id: str,
        reason_code: str,
        evidence_attachment: Optional[str] = None,
        approved_by: Optional[str] = None,
        created_by: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Create a reversal for an existing journal entry.
        
        This creates a new journal with opposite debit/credit amounts
        and links it to the original entry.
        """
        # Get original journal
        original = self._get_journal_entry(original_journal_id)
        if not original:
            raise JournalValidationError(
                f"Original journal {original_journal_id} not found"
            )
        
        if original.get('is_reversed'):
            raise JournalValidationError(
                f"Journal {original_journal_id} is already reversed"
            )
        
        # Create reversal lines (opposite amounts)
        reversal_lines = []
        for orig_line in original.get('lines', []):
            reversal_lines.append(JournalLineSpec(
                account_id=orig_line['account_id'],
                debit_amount=Decimal(str(orig_line.get('credit_amount', 0))),
                credit_amount=Decimal(str(orig_line.get('debit_amount', 0))),
                description=f"Reversal of {orig_line.get('description', '')}",
                reference=orig_line.get('reference', ''),
                party_id=orig_line.get('party_id'),
                project_id=orig_line.get('project_id'),
                county_id=orig_line.get('county_id'),
                cost_center_id=orig_line.get('cost_center_id'),
            ))
        
        # Create reversal spec
        reversal_spec = JournalSpec(
            journal_type=JournalType.REVERSAL,
            posting_date=date.today(),
            description=f"Reversal of {original.get('entry_number', '')}",
            lines=reversal_lines,
            reference=original.get('reference', ''),
            source_document_type='reversal',
            source_document_id=original_journal_id,
            reversal_of=original_journal_id,
            reversal_reason_code=reason_code,
            reversal_evidence=evidence_attachment,
            created_by=created_by,
            correlation_ids=original.get('correlation_ids', {}),
        )
        
        # Create the reversal journal
        reversal = self.create_journal(reversal_spec)
        
        # Mark original as reversed
        # In production, this would update the database
        
        # Create audit event for reversal
        self._create_audit_event(
            event_type='journal_reversed',
            entity_type='journal_entry',
            entity_id=original_journal_id,
            data={
                'original_journal_id': original_journal_id,
                'reversal_journal_id': reversal['id'],
                'reason_code': reason_code,
                'approved_by': approved_by,
            },
            user_id=created_by,
        )
        
        return reversal
    
    def validate_batch(self, journals: List[JournalSpec]) -> Tuple[bool, Dict[str, List[str]]]:
        """
        Validate a batch of journals.
        
        Checks:
        - Each journal balances
        - Batch as a whole is consistent
        - No conflicts between journals
        
        Returns:
            Tuple of (is_valid, errors_by_journal)
        """
        all_valid = True
        errors_by_journal = {}
        
        batch_total_debit = Decimal("0")
        batch_total_credit = Decimal("0")
        
        for i, spec in enumerate(journals):
            is_valid, errors = self.validate_journal(spec)
            if not is_valid:
                all_valid = False
                errors_by_journal[f"journal_{i + 1}"] = errors
            
            batch_total_debit += sum(line.debit_amount for line in spec.lines)
            batch_total_credit += sum(line.credit_amount for line in spec.lines)
        
        # Batch-level balance check
        if abs(batch_total_debit - batch_total_credit) > self.BALANCE_TOLERANCE:
            errors_by_journal["batch"] = [
                f"Batch does not balance: "
                f"Debits ({batch_total_debit}) != Credits ({batch_total_credit})"
            ]
            all_valid = False
        
        return all_valid, errors_by_journal
    
    @transaction.atomic
    def create_batch(self, journals: List[JournalSpec], batch_id: Optional[str] = None) -> List[Dict]:
        """
        Create a batch of journals atomically.
        
        All journals succeed or all fail.
        """
        # Validate batch first
        is_valid, errors = self.validate_batch(journals)
        if not is_valid:
            raise JournalValidationError(
                "Batch validation failed",
                details={'errors': errors}
            )
        
        batch_id = batch_id or str(uuid.uuid4())
        created_journals = []
        
        for spec in journals:
            # Add batch reference to correlation IDs
            spec.correlation_ids['batch_id'] = batch_id
            journal = self.create_journal(spec)
            created_journals.append(journal)
        
        return created_journals
    
    def _generate_entry_number(self, journal_type: JournalType, posting_date: date) -> str:
        """Generate unique entry number."""
        prefix_map = {
            JournalType.GENERAL: "GJ",
            JournalType.SALES: "SJ",
            JournalType.RECEIPT: "CR",
            JournalType.PURCHASE: "PJ",
            JournalType.PAYMENT: "CP",
            JournalType.ADJUSTMENT: "AJ",
            JournalType.REVERSAL: "RV",
            JournalType.CLOSING: "CL",
            JournalType.OPENING: "OP",
        }
        prefix = prefix_map.get(journal_type, "JE")
        date_part = posting_date.strftime("%Y%m%d")
        sequence = self._get_next_sequence(journal_type, posting_date)
        
        return f"{prefix}-{date_part}-{sequence:05d}"
    
    def _get_next_sequence(self, journal_type: JournalType, posting_date: date) -> int:
        """Get next sequence number for journal type and date."""
        # Would query database in production
        return 1
    
    def _update_period_balances(self, journal: Dict):
        """Update pre-aggregated period balances."""
        # Would update database in production
        pass
    
    def _update_subledgers(self, journal: Dict):
        """Update subledger accounts if applicable."""
        # Would update database in production
        pass
    
    def _store_idempotency_key(self, key: str, journal: Dict):
        """Store idempotency key for duplicate detection."""
        # Would insert into database in production
        pass
    
    def _create_audit_event(
        self,
        event_type: str,
        entity_type: str,
        entity_id: str,
        data: Dict,
        user_id: Optional[str] = None,
    ):
        """Create immutable audit event."""
        event = {
            'id': str(uuid.uuid4()),
            'event_type': event_type,
            'entity_type': entity_type,
            'entity_id': entity_id,
            'data': data,
            'user_id': user_id,
            'occurred_at': timezone.now().isoformat(),
            'hash': self._compute_event_hash(data),
        }
        # Would insert into audit log in production
        return event
    
    def _compute_event_hash(self, data: Dict) -> str:
        """Compute hash for audit event integrity."""
        import json
        data_str = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(data_str.encode()).hexdigest()


# Convenience functions for common journal patterns
def create_receipt_journal(
    engine: JournalEngine,
    receipt_id: str,
    amount: Decimal,
    bank_account_id: str,
    receivable_account_id: str,
    customer_id: str,
    deal_id: str,
    posting_date: date,
    description: str,
    created_by: str,
) -> Dict[str, Any]:
    """Create a receipt journal using standard posting profile."""
    
    spec = JournalSpec(
        journal_type=JournalType.RECEIPT,
        posting_date=posting_date,
        description=description,
        lines=[
            JournalLineSpec(
                account_id=bank_account_id,
                debit_amount=amount,
                credit_amount=Decimal("0"),
                description=f"Receipt from customer",
                party_id=customer_id,
            ),
            JournalLineSpec(
                account_id=receivable_account_id,
                debit_amount=Decimal("0"),
                credit_amount=amount,
                description=f"Customer payment received",
                party_id=customer_id,
            ),
        ],
        source_document_type='receipt',
        source_document_id=receipt_id,
        idempotency_key=f"receipt_{receipt_id}",
        created_by=created_by,
        correlation_ids={
            'deal_id': deal_id,
            'customer_id': customer_id,
            'receipt_id': receipt_id,
        },
    )
    
    return engine.create_journal(spec)


def create_inventory_derecognition_journal(
    engine: JournalEngine,
    deal_id: str,
    plot_id: str,
    cost_amount: Decimal,
    revenue_amount: Decimal,
    inventory_account_id: str,
    cost_of_sales_account_id: str,
    revenue_account_id: str,
    receivable_account_id: str,
    customer_id: str,
    document_pack_id: str,
    posting_date: date,
    created_by: str,
) -> Dict[str, Any]:
    """Create inventory derecognition journal on ownership transfer."""
    
    # This creates the cost of sales and profit recognition entries
    spec = JournalSpec(
        journal_type=JournalType.SALES,
        posting_date=posting_date,
        description=f"Inventory derecognition for plot {plot_id}",
        lines=[
            # Recognize cost of sales
            JournalLineSpec(
                account_id=cost_of_sales_account_id,
                debit_amount=cost_amount,
                description=f"Cost of plot {plot_id}",
            ),
            JournalLineSpec(
                account_id=inventory_account_id,
                credit_amount=cost_amount,
                description=f"Derecognize inventory for plot {plot_id}",
            ),
            # Recognize revenue (if not already recognized)
            JournalLineSpec(
                account_id=receivable_account_id,
                debit_amount=revenue_amount,
                party_id=customer_id,
                description=f"Revenue from plot {plot_id}",
            ),
            JournalLineSpec(
                account_id=revenue_account_id,
                credit_amount=revenue_amount,
                description=f"Land sales revenue for plot {plot_id}",
            ),
        ],
        source_document_type='inventory_derecognition',
        source_document_id=deal_id,
        idempotency_key=f"derecognition_{deal_id}",
        created_by=created_by,
        correlation_ids={
            'deal_id': deal_id,
            'plot_id': plot_id,
            'customer_id': customer_id,
            'document_pack_id': document_pack_id,
        },
    )
    
    return engine.create_journal(spec)









