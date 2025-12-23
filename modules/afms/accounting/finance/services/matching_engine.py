"""
AFMS Matching Engine

Proposes matches between StatementLines and expected items (ScheduleLineId, InvoiceId, ReceiptId).
Uses reference strings, payer phone, amount tolerances, and date windows.
Requires Finance approval for exceptions, reallocations, and write-offs.
"""

import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple
from django.db import transaction
from django.db.models import Q
from django.utils import timezone


@dataclass
class MatchCandidate:
    """A potential match for a statement line."""
    candidate_type: str  # schedule_line, invoice, receipt
    candidate_id: str
    candidate_reference: str
    match_score: Decimal
    match_reasons: List[str]
    amount_delta: Decimal
    date_delta_days: int
    is_exact_match: bool
    requires_approval: bool
    approval_reason: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class MatchProposal:
    """Proposed match for Finance review."""
    proposal_id: str
    statement_line_id: str
    candidates: List[MatchCandidate]
    best_match: Optional[MatchCandidate]
    auto_matched: bool
    requires_approval: bool
    approval_reason: str
    created_at: datetime


class MatchingEngineConfig:
    """Configuration for the matching engine."""
    
    # Amount tolerances
    EXACT_AMOUNT_TOLERANCE = Decimal("0.01")  # KES 0.01
    MINOR_AMOUNT_TOLERANCE = Decimal("100.00")  # KES 100
    APPROVAL_AMOUNT_TOLERANCE = Decimal("1000.00")  # Amounts over this need approval
    
    # Date tolerances
    DATE_WINDOW_DAYS = 7  # Look for matches within 7 days
    LATE_PAYMENT_DAYS = 30  # Consider payments up to 30 days after due date
    
    # Score thresholds
    AUTO_MATCH_THRESHOLD = Decimal("0.95")  # 95% confidence for auto-match
    PROPOSAL_THRESHOLD = Decimal("0.50")  # 50% confidence to propose
    
    # High value threshold for step-up authentication
    HIGH_VALUE_THRESHOLD = Decimal("500000.00")  # KES 500,000
    
    # Reference patterns
    MPESA_PATTERN = re.compile(r'^[A-Z0-9]{10,12}$')  # M-Pesa reference format
    BANK_REF_PATTERN = re.compile(r'.*')  # Generic bank reference
    
    # Score weights
    WEIGHT_REFERENCE_MATCH = Decimal("40")
    WEIGHT_AMOUNT_MATCH = Decimal("30")
    WEIGHT_PHONE_MATCH = Decimal("20")
    WEIGHT_DATE_MATCH = Decimal("10")


class MatchingEngine:
    """
    Engine for matching statement lines to expected payments.
    
    Implements configurable matching rules with audit trail.
    """
    
    def __init__(self, config: MatchingEngineConfig = None):
        self.config = config or MatchingEngineConfig()
    
    def propose_matches(
        self,
        statement_line_id: str,
        deal_context: Dict[str, Any] = None
    ) -> MatchProposal:
        """
        Generate match proposals for a statement line.
        
        Args:
            statement_line_id: UUID of the statement line to match
            deal_context: Optional context to narrow search (deal_id, customer_id, etc.)
        
        Returns:
            MatchProposal with candidates and recommendation
        """
        from ..models.cashbook import StatementLine
        from ..models.payment_plans import PaymentScheduleLine
        
        statement_line = StatementLine.objects.get(id=statement_line_id)
        candidates: List[MatchCandidate] = []
        
        # Extract matching criteria from statement line
        amount = abs(statement_line.net_amount)
        phone = self._normalize_phone(statement_line.counterparty_phone)
        reference = statement_line.counterparty_reference.upper().strip()
        transaction_date = statement_line.transaction_date.date()
        
        # Build query for potential schedule lines
        query = Q(status__in=['pending', 'overdue'])
        
        if deal_context and deal_context.get('deal_id'):
            query &= Q(payment_schedule__deal_id=deal_context['deal_id'])
        
        if deal_context and deal_context.get('customer_id'):
            query &= Q(payment_schedule__customer_id=deal_context['customer_id'])
        
        # Search for matching schedule lines
        schedule_lines = PaymentScheduleLine.objects.filter(query).select_related(
            'payment_schedule'
        )
        
        for schedule_line in schedule_lines:
            candidate = self._evaluate_schedule_line_match(
                statement_line=statement_line,
                schedule_line=schedule_line,
                amount=amount,
                phone=phone,
                reference=reference,
                transaction_date=transaction_date
            )
            if candidate.match_score >= self.config.PROPOSAL_THRESHOLD:
                candidates.append(candidate)
        
        # Sort by match score descending
        candidates.sort(key=lambda x: x.match_score, reverse=True)
        
        # Determine best match and auto-match eligibility
        best_match = candidates[0] if candidates else None
        auto_matched = False
        requires_approval = True
        approval_reason = "No matches found"
        
        if best_match:
            if best_match.match_score >= self.config.AUTO_MATCH_THRESHOLD:
                if best_match.is_exact_match and not best_match.requires_approval:
                    auto_matched = True
                    requires_approval = False
                    approval_reason = ""
                else:
                    requires_approval = True
                    approval_reason = best_match.approval_reason or "High confidence match requires verification"
            else:
                approval_reason = f"Match confidence {best_match.match_score}% below threshold"
        
        return MatchProposal(
            proposal_id=str(uuid.uuid4()),
            statement_line_id=statement_line_id,
            candidates=candidates,
            best_match=best_match,
            auto_matched=auto_matched,
            requires_approval=requires_approval,
            approval_reason=approval_reason,
            created_at=timezone.now()
        )
    
    def _evaluate_schedule_line_match(
        self,
        statement_line,
        schedule_line,
        amount: Decimal,
        phone: str,
        reference: str,
        transaction_date
    ) -> MatchCandidate:
        """Evaluate match quality for a schedule line."""
        
        score = Decimal("0")
        reasons = []
        
        # Amount matching
        amount_delta = abs(schedule_line.amount - amount)
        amount_score, amount_reason = self._score_amount_match(
            schedule_line.amount, amount
        )
        score += amount_score * self.config.WEIGHT_AMOUNT_MATCH / 100
        if amount_reason:
            reasons.append(amount_reason)
        
        # Reference matching
        ref_score, ref_reason = self._score_reference_match(
            schedule_line.reference_code or "",
            reference
        )
        score += ref_score * self.config.WEIGHT_REFERENCE_MATCH / 100
        if ref_reason:
            reasons.append(ref_reason)
        
        # Phone matching (from customer)
        customer_phone = self._get_customer_phone(schedule_line)
        phone_score, phone_reason = self._score_phone_match(customer_phone, phone)
        score += phone_score * self.config.WEIGHT_PHONE_MATCH / 100
        if phone_reason:
            reasons.append(phone_reason)
        
        # Date matching
        due_date = schedule_line.due_date
        date_delta_days = (transaction_date - due_date).days
        date_score, date_reason = self._score_date_match(due_date, transaction_date)
        score += date_score * self.config.WEIGHT_DATE_MATCH / 100
        if date_reason:
            reasons.append(date_reason)
        
        # Determine if exact match and approval requirements
        is_exact = (
            amount_delta <= self.config.EXACT_AMOUNT_TOLERANCE
            and ref_score >= Decimal("0.9")
        )
        
        requires_approval = False
        approval_reason = ""
        
        if amount_delta > self.config.APPROVAL_AMOUNT_TOLERANCE:
            requires_approval = True
            approval_reason = f"Amount difference of {amount_delta} exceeds threshold"
        
        if amount > self.config.HIGH_VALUE_THRESHOLD:
            requires_approval = True
            approval_reason = f"High value transaction ({amount}) requires approval"
        
        return MatchCandidate(
            candidate_type="schedule_line",
            candidate_id=str(schedule_line.id),
            candidate_reference=schedule_line.reference_code or f"Line #{schedule_line.line_number}",
            match_score=min(score, Decimal("1.0")),
            match_reasons=reasons,
            amount_delta=amount_delta,
            date_delta_days=date_delta_days,
            is_exact_match=is_exact,
            requires_approval=requires_approval,
            approval_reason=approval_reason,
            metadata={
                'deal_id': str(schedule_line.payment_schedule.deal_id),
                'schedule_id': str(schedule_line.payment_schedule_id),
                'expected_amount': str(schedule_line.amount),
                'due_date': str(due_date),
                'line_type': schedule_line.line_type,
            }
        )
    
    def _score_amount_match(
        self, expected: Decimal, actual: Decimal
    ) -> Tuple[Decimal, str]:
        """Score amount match and return reason."""
        delta = abs(expected - actual)
        
        if delta <= self.config.EXACT_AMOUNT_TOLERANCE:
            return Decimal("1.0"), "Exact amount match"
        
        if delta <= self.config.MINOR_AMOUNT_TOLERANCE:
            # Linear scale from 1.0 to 0.8 based on delta
            score = Decimal("1.0") - (delta / self.config.MINOR_AMOUNT_TOLERANCE) * Decimal("0.2")
            return score, f"Amount within tolerance (Δ{delta})"
        
        if delta <= self.config.APPROVAL_AMOUNT_TOLERANCE:
            score = Decimal("0.6") - (delta / self.config.APPROVAL_AMOUNT_TOLERANCE) * Decimal("0.3")
            return max(score, Decimal("0.3")), f"Amount difference {delta}"
        
        # Large difference
        percentage_diff = delta / expected if expected > 0 else Decimal("1")
        if percentage_diff < Decimal("0.1"):  # Within 10%
            return Decimal("0.3"), f"Amount {percentage_diff*100:.1f}% different"
        
        return Decimal("0.1"), f"Significant amount difference ({delta})"
    
    def _score_reference_match(
        self, expected_ref: str, actual_ref: str
    ) -> Tuple[Decimal, str]:
        """Score reference string match."""
        expected_ref = expected_ref.upper().strip()
        actual_ref = actual_ref.upper().strip()
        
        if not expected_ref or not actual_ref:
            return Decimal("0"), ""
        
        # Exact match
        if expected_ref == actual_ref:
            return Decimal("1.0"), "Exact reference match"
        
        # Contains match
        if expected_ref in actual_ref or actual_ref in expected_ref:
            return Decimal("0.8"), "Partial reference match"
        
        # Check if either contains the other with common prefixes removed
        clean_expected = self._clean_reference(expected_ref)
        clean_actual = self._clean_reference(actual_ref)
        
        if clean_expected and clean_actual:
            if clean_expected == clean_actual:
                return Decimal("0.9"), "Reference match (cleaned)"
            if clean_expected in clean_actual or clean_actual in clean_expected:
                return Decimal("0.7"), "Partial reference match (cleaned)"
        
        return Decimal("0"), ""
    
    def _score_phone_match(
        self, expected_phone: str, actual_phone: str
    ) -> Tuple[Decimal, str]:
        """Score phone number match."""
        expected_phone = self._normalize_phone(expected_phone)
        actual_phone = self._normalize_phone(actual_phone)
        
        if not expected_phone or not actual_phone:
            return Decimal("0"), ""
        
        if expected_phone == actual_phone:
            return Decimal("1.0"), "Phone number match"
        
        # Check last 9 digits (without country code)
        if expected_phone[-9:] == actual_phone[-9:]:
            return Decimal("0.9"), "Phone match (normalized)"
        
        return Decimal("0"), ""
    
    def _score_date_match(self, due_date, actual_date) -> Tuple[Decimal, str]:
        """Score date proximity match."""
        delta_days = (actual_date - due_date).days
        
        if delta_days == 0:
            return Decimal("1.0"), "Payment on due date"
        
        if delta_days < 0:  # Early payment
            if abs(delta_days) <= self.config.DATE_WINDOW_DAYS:
                return Decimal("0.9"), f"Early payment ({abs(delta_days)} days)"
            return Decimal("0.7"), f"Early payment ({abs(delta_days)} days)"
        
        # Late payment
        if delta_days <= self.config.DATE_WINDOW_DAYS:
            score = Decimal("0.8") - (Decimal(str(delta_days)) / Decimal("7")) * Decimal("0.2")
            return max(score, Decimal("0.6")), f"Late by {delta_days} days"
        
        if delta_days <= self.config.LATE_PAYMENT_DAYS:
            return Decimal("0.5"), f"Late by {delta_days} days"
        
        return Decimal("0.3"), f"Very late ({delta_days} days)"
    
    def _normalize_phone(self, phone: str) -> str:
        """Normalize phone number for comparison."""
        if not phone:
            return ""
        # Remove all non-digits
        digits = re.sub(r'\D', '', phone)
        # Handle Kenya country code
        if digits.startswith('254'):
            digits = '0' + digits[3:]
        elif digits.startswith('+254'):
            digits = '0' + digits[4:]
        return digits
    
    def _clean_reference(self, ref: str) -> str:
        """Clean reference by removing common prefixes/suffixes."""
        ref = ref.upper().strip()
        # Remove common prefixes
        for prefix in ['REF:', 'REF', 'TXN:', 'TXN', 'PAY:', 'PAY']:
            if ref.startswith(prefix):
                ref = ref[len(prefix):].strip()
        return ref
    
    def _get_customer_phone(self, schedule_line) -> str:
        """Get customer phone from schedule line context."""
        # This would be implemented to fetch from customer subledger
        try:
            return schedule_line.payment_schedule.customer_phone or ""
        except AttributeError:
            return ""
    
    @transaction.atomic
    def apply_match(
        self,
        statement_line_id: str,
        candidate: MatchCandidate,
        user_id: str,
        approval_notes: str = ""
    ) -> Dict[str, Any]:
        """
        Apply a match to a statement line.
        
        Creates the necessary financial entries and updates statuses.
        """
        from ..models.cashbook import StatementLine, StatementLineStatus
        
        statement_line = StatementLine.objects.select_for_update().get(
            id=statement_line_id
        )
        
        if statement_line.status != StatementLineStatus.PENDING:
            raise ValueError(f"Statement line is not pending: {statement_line.status}")
        
        # Update statement line with match
        statement_line.status = StatementLineStatus.MATCHED
        statement_line.matched_schedule_line_id = uuid.UUID(candidate.candidate_id) \
            if candidate.candidate_type == "schedule_line" else None
        statement_line.match_confidence = candidate.match_score
        statement_line.match_method = "auto" if not candidate.requires_approval else "manual"
        statement_line.match_reasons = candidate.match_reasons
        statement_line.approved_at = timezone.now()
        statement_line.approved_by = uuid.UUID(user_id)
        statement_line.save()
        
        # Create receipt and post journal
        result = self._create_receipt_from_match(
            statement_line=statement_line,
            candidate=candidate,
            user_id=user_id
        )
        
        return {
            'statement_line_id': str(statement_line_id),
            'match_applied': True,
            'receipt_id': result.get('receipt_id'),
            'journal_id': result.get('journal_id'),
            'matched_to': candidate.candidate_id,
            'match_type': candidate.candidate_type,
        }
    
    def _create_receipt_from_match(
        self,
        statement_line,
        candidate: MatchCandidate,
        user_id: str
    ) -> Dict[str, Any]:
        """Create receipt and journal entries from a match."""
        # This would integrate with the receipt posting service
        # Placeholder for the actual implementation
        return {
            'receipt_id': str(uuid.uuid4()),
            'journal_id': str(uuid.uuid4()),
        }
    
    @transaction.atomic
    def mark_exception(
        self,
        statement_line_id: str,
        exception_reason: str,
        user_id: str
    ) -> None:
        """Mark a statement line as an exception requiring investigation."""
        from ..models.cashbook import StatementLine, StatementLineStatus
        
        statement_line = StatementLine.objects.select_for_update().get(
            id=statement_line_id
        )
        
        statement_line.status = StatementLineStatus.EXCEPTION
        statement_line.exception_reason = exception_reason
        statement_line.exception_escalated_at = timezone.now()
        statement_line.requires_approval = True
        statement_line.save()
    
    @transaction.atomic
    def write_off_unmatched(
        self,
        statement_line_id: str,
        write_off_reason: str,
        user_id: str,
        approver_id: str  # Requires dual approval
    ) -> Dict[str, Any]:
        """
        Write off an unmatched statement line.
        
        Requires dual control approval for write-offs.
        """
        from ..models.cashbook import StatementLine, StatementLineStatus
        
        if user_id == approver_id:
            raise ValueError("Write-off requires different approver than initiator")
        
        statement_line = StatementLine.objects.select_for_update().get(
            id=statement_line_id
        )
        
        statement_line.status = StatementLineStatus.WRITTEN_OFF
        statement_line.exception_reason = write_off_reason
        statement_line.exception_resolved_at = timezone.now()
        statement_line.exception_resolved_by = uuid.UUID(approver_id)
        statement_line.save()
        
        # TODO: Create write-off journal entry
        
        return {
            'statement_line_id': str(statement_line_id),
            'written_off': True,
            'reason': write_off_reason,
        }


class ReconciliationWorkflow:
    """
    Orchestrates the reconciliation workflow.
    
    Manages the flow from statement import through matching to approval.
    """
    
    def __init__(self, matching_engine: MatchingEngine = None):
        self.matching_engine = matching_engine or MatchingEngine()
    
    def process_new_statements(self, cashbook_id: str) -> Dict[str, Any]:
        """
        Process all pending statement lines for a cashbook.
        
        Returns summary of auto-matched, proposed, and exceptions.
        """
        from ..models.cashbook import StatementLine, StatementLineStatus
        
        pending_lines = StatementLine.objects.filter(
            cashbook_id=cashbook_id,
            status=StatementLineStatus.PENDING
        )
        
        results = {
            'total': pending_lines.count(),
            'auto_matched': 0,
            'proposed': 0,
            'exceptions': 0,
            'proposals': [],
        }
        
        for line in pending_lines:
            try:
                proposal = self.matching_engine.propose_matches(str(line.id))
                
                if proposal.auto_matched and proposal.best_match:
                    # Auto-match without approval
                    self.matching_engine.apply_match(
                        str(line.id),
                        proposal.best_match,
                        "system",  # System user for auto-matches
                    )
                    results['auto_matched'] += 1
                elif proposal.best_match:
                    # Needs approval
                    results['proposed'] += 1
                    results['proposals'].append({
                        'statement_line_id': str(line.id),
                        'proposal_id': proposal.proposal_id,
                        'best_match': {
                            'candidate_id': proposal.best_match.candidate_id,
                            'score': float(proposal.best_match.match_score),
                            'reasons': proposal.best_match.match_reasons,
                        },
                        'approval_reason': proposal.approval_reason,
                    })
                else:
                    # No matches - mark as exception
                    self.matching_engine.mark_exception(
                        str(line.id),
                        "No matching candidates found",
                        "system"
                    )
                    results['exceptions'] += 1
                    
            except Exception as e:
                # Mark as exception on error
                self.matching_engine.mark_exception(
                    str(line.id),
                    f"Matching error: {str(e)}",
                    "system"
                )
                results['exceptions'] += 1
        
        return results









