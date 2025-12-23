"""
Duplicate Detection Engine

Enforces unique references and anti-duplication rules:
- ReceiptId uniqueness
- ProviderTxnId uniqueness
- BankStatementLineHash uniqueness
- MpesaReceiptNumber uniqueness
- ScheduleLineReference uniqueness
- Idempotency key tracking

Routes duplicates to exception queue with audit events.
"""

import uuid
import hashlib
from decimal import Decimal
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum

from django.db import transaction
from django.utils import timezone


class DuplicateType(Enum):
    """Types of duplicates detected."""
    RECEIPT_ID = "receipt_id"
    PROVIDER_TXN_ID = "provider_txn_id"
    STATEMENT_LINE_HASH = "statement_line_hash"
    MPESA_RECEIPT = "mpesa_receipt"
    SCHEDULE_LINE_REF = "schedule_line_ref"
    IDEMPOTENCY_KEY = "idempotency_key"
    AMOUNT_DATE_PARTY = "amount_date_party"  # Fuzzy duplicate


class DuplicateResolution(Enum):
    """Resolution actions for duplicates."""
    REJECT = "reject"              # Reject the new transaction
    MERGE = "merge"                # Merge with existing
    MANUAL_REVIEW = "manual_review"  # Route to exception queue
    IDEMPOTENT_RETURN = "idempotent_return"  # Return existing result


@dataclass
class DuplicateMatch:
    """Represents a detected duplicate match."""
    duplicate_type: DuplicateType
    match_score: float  # 0.0 to 1.0
    existing_record_id: str
    existing_record_type: str
    matched_fields: Dict[str, Any]
    new_values: Dict[str, Any]
    suggested_resolution: DuplicateResolution
    
    def to_dict(self) -> Dict:
        return {
            'duplicate_type': self.duplicate_type.value,
            'match_score': self.match_score,
            'existing_record_id': self.existing_record_id,
            'existing_record_type': self.existing_record_type,
            'matched_fields': self.matched_fields,
            'new_values': self.new_values,
            'suggested_resolution': self.suggested_resolution.value,
        }


@dataclass
class DuplicateCheckResult:
    """Result of duplicate check."""
    is_duplicate: bool
    matches: List[DuplicateMatch] = field(default_factory=list)
    action: DuplicateResolution = DuplicateResolution.REJECT
    idempotent_result: Optional[Dict] = None
    exception_queue_id: Optional[str] = None
    
    @property
    def is_exact_duplicate(self) -> bool:
        return any(m.match_score == 1.0 for m in self.matches)
    
    @property
    def is_fuzzy_duplicate(self) -> bool:
        return any(0 < m.match_score < 1.0 for m in self.matches)


class DuplicateDetectionEngine:
    """
    Detects and handles duplicate transactions.
    
    Provides:
    - Exact duplicate detection via unique constraints
    - Fuzzy duplicate detection via matching rules
    - Idempotency key handling
    - Exception queue routing
    - Audit trail creation
    """
    
    # Fuzzy matching thresholds
    AMOUNT_TOLERANCE_PERCENT = Decimal("0.01")  # 1%
    AMOUNT_TOLERANCE_ABSOLUTE = Decimal("10")   # KES 10
    DATE_WINDOW_DAYS = 3
    FUZZY_MATCH_THRESHOLD = 0.85
    
    def __init__(self, db_session=None):
        self.db_session = db_session
    
    def check_statement_line(
        self,
        cashbook_id: str,
        provider_txn_id: str,
        mpesa_receipt_number: Optional[str],
        statement_line_hash: str,
        amount: Decimal,
        transaction_date: datetime,
        payer_reference: Optional[str] = None,
    ) -> DuplicateCheckResult:
        """
        Check if an inbound statement line is a duplicate.
        
        Checks in order:
        1. Exact provider transaction ID match
        2. Exact M-Pesa receipt number match
        3. Exact statement line hash match
        4. Fuzzy amount/date/payer match
        """
        matches = []
        
        # Check 1: Provider Transaction ID
        if provider_txn_id:
            existing = self._find_by_provider_txn_id(cashbook_id, provider_txn_id)
            if existing:
                matches.append(DuplicateMatch(
                    duplicate_type=DuplicateType.PROVIDER_TXN_ID,
                    match_score=1.0,
                    existing_record_id=existing['id'],
                    existing_record_type='statement_line',
                    matched_fields={
                        'provider_txn_id': provider_txn_id,
                        'cashbook_id': cashbook_id,
                    },
                    new_values={
                        'amount': str(amount),
                        'transaction_date': str(transaction_date),
                    },
                    suggested_resolution=DuplicateResolution.REJECT,
                ))
        
        # Check 2: M-Pesa Receipt Number
        if mpesa_receipt_number:
            existing = self._find_by_mpesa_receipt(mpesa_receipt_number)
            if existing:
                matches.append(DuplicateMatch(
                    duplicate_type=DuplicateType.MPESA_RECEIPT,
                    match_score=1.0,
                    existing_record_id=existing['id'],
                    existing_record_type='statement_line',
                    matched_fields={
                        'mpesa_receipt_number': mpesa_receipt_number,
                    },
                    new_values={
                        'amount': str(amount),
                        'transaction_date': str(transaction_date),
                    },
                    suggested_resolution=DuplicateResolution.REJECT,
                ))
        
        # Check 3: Statement Line Hash
        existing = self._find_by_hash(cashbook_id, statement_line_hash)
        if existing:
            matches.append(DuplicateMatch(
                duplicate_type=DuplicateType.STATEMENT_LINE_HASH,
                match_score=1.0,
                existing_record_id=existing['id'],
                existing_record_type='statement_line',
                matched_fields={
                    'statement_line_hash': statement_line_hash,
                },
                new_values={},
                suggested_resolution=DuplicateResolution.REJECT,
            ))
        
        # Check 4: Fuzzy matching (if no exact matches)
        if not matches:
            fuzzy_matches = self._find_fuzzy_matches(
                cashbook_id=cashbook_id,
                amount=amount,
                transaction_date=transaction_date,
                payer_reference=payer_reference,
            )
            matches.extend(fuzzy_matches)
        
        if matches:
            # Route to exception queue
            exception_id = self._create_exception_record(
                'statement_line',
                matches,
                {
                    'cashbook_id': cashbook_id,
                    'provider_txn_id': provider_txn_id,
                    'mpesa_receipt_number': mpesa_receipt_number,
                    'amount': str(amount),
                    'transaction_date': str(transaction_date),
                }
            )
            
            return DuplicateCheckResult(
                is_duplicate=True,
                matches=matches,
                action=DuplicateResolution.REJECT if any(m.match_score == 1.0 for m in matches) 
                       else DuplicateResolution.MANUAL_REVIEW,
                exception_queue_id=exception_id,
            )
        
        return DuplicateCheckResult(is_duplicate=False)
    
    def check_receipt(
        self,
        receipt_id: str,
        customer_id: str,
        deal_id: str,
        amount: Decimal,
        receipt_date: datetime,
    ) -> DuplicateCheckResult:
        """
        Check if a receipt is a duplicate.
        """
        matches = []
        
        # Check exact receipt ID
        existing = self._find_receipt_by_id(receipt_id)
        if existing:
            matches.append(DuplicateMatch(
                duplicate_type=DuplicateType.RECEIPT_ID,
                match_score=1.0,
                existing_record_id=existing['id'],
                existing_record_type='receipt',
                matched_fields={'receipt_id': receipt_id},
                new_values={
                    'amount': str(amount),
                    'customer_id': customer_id,
                },
                suggested_resolution=DuplicateResolution.REJECT,
            ))
        
        # Check for fuzzy duplicate (same customer, amount, date)
        if not matches:
            fuzzy = self._find_receipt_fuzzy(
                customer_id=customer_id,
                deal_id=deal_id,
                amount=amount,
                receipt_date=receipt_date,
            )
            if fuzzy:
                matches.append(fuzzy)
        
        if matches:
            return DuplicateCheckResult(
                is_duplicate=True,
                matches=matches,
                action=DuplicateResolution.REJECT if any(m.match_score == 1.0 for m in matches)
                       else DuplicateResolution.MANUAL_REVIEW,
            )
        
        return DuplicateCheckResult(is_duplicate=False)
    
    def check_idempotency_key(
        self,
        idempotency_key: str,
    ) -> DuplicateCheckResult:
        """
        Check if an idempotency key has been used.
        
        If key exists, returns the original result for idempotent return.
        """
        if not idempotency_key:
            return DuplicateCheckResult(is_duplicate=False)
        
        existing = self._find_idempotency_key(idempotency_key)
        
        if existing:
            return DuplicateCheckResult(
                is_duplicate=True,
                matches=[DuplicateMatch(
                    duplicate_type=DuplicateType.IDEMPOTENCY_KEY,
                    match_score=1.0,
                    existing_record_id=existing['original_request_id'],
                    existing_record_type='idempotency_key',
                    matched_fields={'idempotency_key': idempotency_key},
                    new_values={},
                    suggested_resolution=DuplicateResolution.IDEMPOTENT_RETURN,
                )],
                action=DuplicateResolution.IDEMPOTENT_RETURN,
                idempotent_result=existing.get('response_data'),
            )
        
        return DuplicateCheckResult(is_duplicate=False)
    
    def register_idempotency_key(
        self,
        idempotency_key: str,
        request_id: str,
        response_data: Dict,
        ttl_hours: int = 24,
    ):
        """
        Register an idempotency key with its result.
        """
        key_hash = self._hash_key(idempotency_key)
        
        record = {
            'key_hash': key_hash,
            'original_request_id': request_id,
            'response_data': response_data,
            'created_at': timezone.now(),
            'expires_at': timezone.now() + timedelta(hours=ttl_hours),
        }
        
        # Would insert into database in production
        self._store_idempotency_record(record)
    
    def compute_statement_hash(
        self,
        cashbook_id: str,
        provider_txn_id: str,
        amount: Decimal,
        transaction_date: datetime,
        raw_payload: str,
    ) -> str:
        """
        Compute unique hash for a statement line.
        
        Hash includes:
        - Cashbook ID
        - Provider transaction ID
        - Amount
        - Transaction date
        - Raw payload hash
        """
        components = [
            str(cashbook_id),
            str(provider_txn_id or ''),
            str(amount),
            transaction_date.isoformat(),
            hashlib.sha256(raw_payload.encode()).hexdigest()[:16],
        ]
        
        combined = '|'.join(components)
        return hashlib.sha256(combined.encode()).hexdigest()
    
    def _find_by_provider_txn_id(
        self,
        cashbook_id: str,
        provider_txn_id: str,
    ) -> Optional[Dict]:
        """Find statement line by provider transaction ID."""
        # Would query database in production
        return None
    
    def _find_by_mpesa_receipt(
        self,
        mpesa_receipt_number: str,
    ) -> Optional[Dict]:
        """Find statement line by M-Pesa receipt number."""
        # Would query database in production
        return None
    
    def _find_by_hash(
        self,
        cashbook_id: str,
        statement_line_hash: str,
    ) -> Optional[Dict]:
        """Find statement line by hash."""
        # Would query database in production
        return None
    
    def _find_fuzzy_matches(
        self,
        cashbook_id: str,
        amount: Decimal,
        transaction_date: datetime,
        payer_reference: Optional[str],
    ) -> List[DuplicateMatch]:
        """
        Find potential fuzzy matches.
        
        Uses:
        - Amount within tolerance
        - Date within window
        - Similar payer reference (if provided)
        """
        matches = []
        
        # Date window
        date_from = transaction_date - timedelta(days=self.DATE_WINDOW_DAYS)
        date_to = transaction_date + timedelta(days=self.DATE_WINDOW_DAYS)
        
        # Amount tolerance
        amount_tolerance = max(
            amount * self.AMOUNT_TOLERANCE_PERCENT,
            self.AMOUNT_TOLERANCE_ABSOLUTE
        )
        amount_min = amount - amount_tolerance
        amount_max = amount + amount_tolerance
        
        # Would query database for potential matches
        candidates = self._find_statement_line_candidates(
            cashbook_id=cashbook_id,
            amount_min=amount_min,
            amount_max=amount_max,
            date_from=date_from,
            date_to=date_to,
        )
        
        for candidate in candidates:
            score = self._calculate_fuzzy_score(
                candidate=candidate,
                amount=amount,
                transaction_date=transaction_date,
                payer_reference=payer_reference,
            )
            
            if score >= self.FUZZY_MATCH_THRESHOLD:
                matches.append(DuplicateMatch(
                    duplicate_type=DuplicateType.AMOUNT_DATE_PARTY,
                    match_score=score,
                    existing_record_id=candidate['id'],
                    existing_record_type='statement_line',
                    matched_fields={
                        'amount': str(candidate['amount']),
                        'transaction_date': str(candidate['transaction_date']),
                        'payer_reference': candidate.get('payer_reference'),
                    },
                    new_values={
                        'amount': str(amount),
                        'transaction_date': str(transaction_date),
                        'payer_reference': payer_reference,
                    },
                    suggested_resolution=DuplicateResolution.MANUAL_REVIEW,
                ))
        
        return matches
    
    def _calculate_fuzzy_score(
        self,
        candidate: Dict,
        amount: Decimal,
        transaction_date: datetime,
        payer_reference: Optional[str],
    ) -> float:
        """Calculate fuzzy match score between 0 and 1."""
        scores = []
        
        # Amount similarity (0-1)
        candidate_amount = Decimal(str(candidate['amount']))
        amount_diff = abs(amount - candidate_amount)
        max_diff = max(
            amount * self.AMOUNT_TOLERANCE_PERCENT,
            self.AMOUNT_TOLERANCE_ABSOLUTE
        )
        amount_score = 1.0 - min(float(amount_diff / max_diff), 1.0)
        scores.append(('amount', amount_score, 0.4))  # 40% weight
        
        # Date similarity (0-1)
        candidate_date = candidate['transaction_date']
        if isinstance(candidate_date, str):
            candidate_date = datetime.fromisoformat(candidate_date)
        
        date_diff_days = abs((transaction_date - candidate_date).days)
        date_score = 1.0 - min(date_diff_days / self.DATE_WINDOW_DAYS, 1.0)
        scores.append(('date', date_score, 0.3))  # 30% weight
        
        # Payer reference similarity (0-1)
        if payer_reference and candidate.get('payer_reference'):
            ref_score = self._string_similarity(
                payer_reference,
                candidate['payer_reference']
            )
        else:
            ref_score = 0.5  # Neutral if missing
        scores.append(('reference', ref_score, 0.3))  # 30% weight
        
        # Weighted average
        total_score = sum(score * weight for _, score, weight in scores)
        
        return total_score
    
    def _string_similarity(self, s1: str, s2: str) -> float:
        """Calculate string similarity using Levenshtein distance."""
        if not s1 or not s2:
            return 0.0
        
        s1 = s1.lower().strip()
        s2 = s2.lower().strip()
        
        if s1 == s2:
            return 1.0
        
        # Simple character overlap for efficiency
        set1 = set(s1)
        set2 = set(s2)
        
        intersection = len(set1 & set2)
        union = len(set1 | set2)
        
        return intersection / union if union > 0 else 0.0
    
    def _find_statement_line_candidates(
        self,
        cashbook_id: str,
        amount_min: Decimal,
        amount_max: Decimal,
        date_from: datetime,
        date_to: datetime,
    ) -> List[Dict]:
        """Find candidate statement lines for fuzzy matching."""
        # Would query database in production
        return []
    
    def _find_receipt_by_id(self, receipt_id: str) -> Optional[Dict]:
        """Find receipt by ID."""
        return None
    
    def _find_receipt_fuzzy(
        self,
        customer_id: str,
        deal_id: str,
        amount: Decimal,
        receipt_date: datetime,
    ) -> Optional[DuplicateMatch]:
        """Find potential fuzzy receipt duplicate."""
        return None
    
    def _find_idempotency_key(self, key: str) -> Optional[Dict]:
        """Find existing idempotency key record."""
        return None
    
    def _hash_key(self, key: str) -> str:
        """Hash an idempotency key."""
        return hashlib.sha256(key.encode()).hexdigest()
    
    def _store_idempotency_record(self, record: Dict):
        """Store idempotency record in database."""
        pass
    
    def _create_exception_record(
        self,
        entity_type: str,
        matches: List[DuplicateMatch],
        new_record: Dict,
    ) -> str:
        """
        Create exception queue record for duplicate detection.
        
        Returns exception queue ID.
        """
        exception_id = str(uuid.uuid4())
        
        exception_record = {
            'id': exception_id,
            'exception_type': 'duplicate_detected',
            'entity_type': entity_type,
            'status': 'pending_review',
            'created_at': timezone.now(),
            'new_record': new_record,
            'matches': [m.to_dict() for m in matches],
            'priority': 'high' if any(m.match_score == 1.0 for m in matches) else 'medium',
        }
        
        # Would insert into exception queue table
        # Would also create audit event
        
        self._create_audit_event(
            event_type='duplicate_detected',
            entity_type=entity_type,
            entity_id=exception_id,
            data=exception_record,
        )
        
        return exception_id
    
    def _create_audit_event(
        self,
        event_type: str,
        entity_type: str,
        entity_id: str,
        data: Dict,
    ):
        """Create audit event for duplicate detection."""
        pass


class DuplicateExceptionQueue:
    """
    Manages the duplicate exception queue.
    
    Provides:
    - Exception listing and filtering
    - Resolution workflow
    - Audit trail
    """
    
    def __init__(self, db_session=None):
        self.db_session = db_session
    
    def get_pending_exceptions(
        self,
        exception_type: str = None,
        priority: str = None,
        limit: int = 100,
    ) -> List[Dict]:
        """Get pending duplicate exceptions."""
        # Would query database in production
        return []
    
    def resolve_exception(
        self,
        exception_id: str,
        resolution: DuplicateResolution,
        notes: str,
        resolved_by: str,
        merge_with: str = None,
    ) -> Dict:
        """
        Resolve a duplicate exception.
        
        Args:
            exception_id: Exception to resolve
            resolution: Resolution action
            notes: Resolution notes
            resolved_by: User resolving
            merge_with: If merging, the target record ID
            
        Returns:
            Resolution result
        """
        exception = self._get_exception(exception_id)
        
        if not exception:
            return {'success': False, 'error': 'Exception not found'}
        
        if exception['status'] != 'pending_review':
            return {'success': False, 'error': 'Exception already resolved'}
        
        # Apply resolution
        result = {
            'exception_id': exception_id,
            'resolution': resolution.value,
            'resolved_by': resolved_by,
            'resolved_at': timezone.now().isoformat(),
        }
        
        if resolution == DuplicateResolution.REJECT:
            # Mark as rejected, no further action
            result['action_taken'] = 'Transaction rejected as duplicate'
            
        elif resolution == DuplicateResolution.MERGE:
            if not merge_with:
                return {'success': False, 'error': 'merge_with required for merge resolution'}
            
            # Merge logic would be implemented here
            result['action_taken'] = f'Merged with {merge_with}'
            result['merged_with'] = merge_with
            
        elif resolution == DuplicateResolution.MANUAL_REVIEW:
            # Accept as non-duplicate, allow processing
            result['action_taken'] = 'Accepted as non-duplicate after manual review'
        
        # Update exception status
        # Would update database in production
        
        # Create audit event
        self._create_audit_event(
            event_type='duplicate_resolved',
            entity_type='exception',
            entity_id=exception_id,
            data={
                'resolution': resolution.value,
                'notes': notes,
                'resolved_by': resolved_by,
                'result': result,
            },
        )
        
        result['success'] = True
        return result
    
    def get_exception_statistics(
        self,
        date_from: datetime = None,
        date_to: datetime = None,
    ) -> Dict:
        """Get exception statistics for reporting."""
        # Would query database in production
        return {
            'total_pending': 0,
            'total_resolved_today': 0,
            'by_type': {},
            'average_resolution_hours': 0,
        }
    
    def _get_exception(self, exception_id: str) -> Optional[Dict]:
        """Get exception by ID."""
        return None
    
    def _create_audit_event(
        self,
        event_type: str,
        entity_type: str,
        entity_id: str,
        data: Dict,
    ):
        """Create audit event."""
        pass









