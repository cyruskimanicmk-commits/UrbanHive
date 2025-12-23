# AFMS Finance - Matching Engine Service
# Kenya Land Real Estate Platform - Payments and Reconciliation Capability

"""
Reconciliation Matching Engine with configurable rules.

Features:
- Configurable per-project tolerances and weights
- Multiple matching strategies (reference, phone, amount)
- Auto-match for high-confidence matches
- Manual review routing for uncertain matches
- Support for partial payments and overpayments
"""

import hashlib
import logging
from decimal import Decimal
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
from dataclasses import dataclass, field
from enum import Enum

from django.db import transaction
from django.utils import timezone

from ..models import (
    InboundTransactionVault,
    MatchingRuleSet,
    MatchingRule,
    ReconciliationRun,
    ReconciliationMatch,
    DealPaymentScheduleLine,
)
from .payment_reference import PaymentReferenceService

logger = logging.getLogger(__name__)


class MatchConfidence(Enum):
    """Match confidence levels."""
    HIGH = 'high'  # Auto-match eligible
    MEDIUM = 'medium'  # Review required
    LOW = 'low'  # Likely no match
    NONE = 'none'  # No matching candidates


@dataclass
class MatchCandidate:
    """Candidate match for a transaction."""
    schedule_line: DealPaymentScheduleLine
    confidence_score: Decimal
    match_reasons: List[Dict[str, Any]]
    amount_delta: Decimal
    date_delta_days: int
    rule_applied: Optional[MatchingRule]
    requires_review: bool
    requires_approval: bool


@dataclass
class MatchResult:
    """Result of matching attempt."""
    transaction_id: str
    confidence_level: MatchConfidence
    candidates: List[MatchCandidate] = field(default_factory=list)
    auto_matched: bool = False
    matched_candidate: Optional[MatchCandidate] = None
    error: Optional[str] = None


class MatchingEngineService:
    """
    Service for matching inbound transactions to payment schedule lines.
    
    Matching pipeline:
    1. Reference extraction from narrative
    2. Candidate selection based on reference/phone/amount
    3. Confidence scoring using weighted rules
    4. Ranking and auto-match decision
    5. Route to review if below threshold
    """
    
    def __init__(self, rule_set: Optional[MatchingRuleSet] = None):
        """
        Initialize matching engine.
        
        Args:
            rule_set: Matching rule set to use. If None, uses active rule set.
        """
        self.rule_set = rule_set or self._get_active_rule_set()
        self.reference_service = PaymentReferenceService
    
    def _get_active_rule_set(self) -> MatchingRuleSet:
        """Get the currently active matching rule set."""
        now = timezone.now()
        rule_set = MatchingRuleSet.objects.filter(
            is_active=True,
            active_from__lte=now
        ).filter(
            models.Q(active_to__isnull=True) | models.Q(active_to__gte=now)
        ).order_by('-active_from').first()
        
        if not rule_set:
            raise ValueError("No active matching rule set found")
        
        return rule_set
    
    def match_transaction(
        self,
        transaction: InboundTransactionVault,
        project_id: Optional[str] = None
    ) -> MatchResult:
        """
        Match a single inbound transaction to schedule lines.
        
        Args:
            transaction: Inbound transaction to match
            project_id: Optional project ID for project-specific rules
            
        Returns:
            MatchResult with candidates and auto-match decision
        """
        try:
            # Get project-specific configuration
            config = self.rule_set.get_project_config(project_id)
            
            # Step 1: Extract reference from narrative
            extracted_ref = self._extract_reference(transaction)
            
            # Step 2: Find candidate schedule lines
            candidates = self._find_candidates(transaction, extracted_ref, config)
            
            if not candidates:
                return MatchResult(
                    transaction_id=str(transaction.id),
                    confidence_level=MatchConfidence.NONE,
                    candidates=[],
                    auto_matched=False
                )
            
            # Step 3: Score and rank candidates
            scored_candidates = self._score_candidates(
                transaction, 
                candidates, 
                extracted_ref,
                config
            )
            
            # Step 4: Determine confidence level and auto-match eligibility
            best_candidate = scored_candidates[0] if scored_candidates else None
            confidence_level = self._determine_confidence_level(
                best_candidate, 
                config
            )
            
            # Step 5: Auto-match if eligible
            auto_matched = False
            if (best_candidate and 
                confidence_level == MatchConfidence.HIGH and
                not best_candidate.requires_review and
                len(scored_candidates) == 1):
                auto_matched = True
            
            return MatchResult(
                transaction_id=str(transaction.id),
                confidence_level=confidence_level,
                candidates=scored_candidates,
                auto_matched=auto_matched,
                matched_candidate=best_candidate if auto_matched else None
            )
            
        except Exception as e:
            logger.exception(f"Error matching transaction {transaction.id}")
            return MatchResult(
                transaction_id=str(transaction.id),
                confidence_level=MatchConfidence.NONE,
                error=str(e)
            )
    
    def run_reconciliation(
        self,
        run: ReconciliationRun,
        batch_size: int = 100
    ) -> Dict[str, int]:
        """
        Run reconciliation for a batch of transactions.
        
        Args:
            run: Reconciliation run configuration
            batch_size: Number of transactions to process per batch
            
        Returns:
            Statistics dict with counts
        """
        stats = {
            'processed': 0,
            'auto_matched': 0,
            'pending_review': 0,
            'unmatched': 0,
            'errors': 0
        }
        
        # Get unmatched transactions in date range
        transactions = InboundTransactionVault.objects.filter(
            processing_status=InboundTransactionVault.ProcessingStatus.PENDING,
            occurred_at__date__gte=run.date_from,
            occurred_at__date__lte=run.date_to
        )
        
        # Apply provider filter
        if run.provider_codes:
            transactions = transactions.filter(provider_code__in=run.provider_codes)
        
        # Apply project filter
        if run.project_ids:
            transactions = transactions.filter(project_id__in=run.project_ids)
        
        # Process in batches
        for transaction in transactions.iterator(chunk_size=batch_size):
            try:
                result = self.match_transaction(transaction)
                stats['processed'] += 1
                
                if result.auto_matched and result.matched_candidate:
                    # Create auto-match record
                    self._create_match_record(
                        transaction,
                        result.matched_candidate,
                        run,
                        auto=True
                    )
                    stats['auto_matched'] += 1
                    
                elif result.candidates:
                    # Create proposals for review
                    for candidate in result.candidates[:3]:  # Top 3 candidates
                        self._create_match_record(
                            transaction,
                            candidate,
                            run,
                            auto=False
                        )
                    stats['pending_review'] += 1
                    
                else:
                    stats['unmatched'] += 1
                    
            except Exception as e:
                logger.exception(f"Error processing transaction {transaction.id}")
                stats['errors'] += 1
        
        # Update run statistics
        run.transactions_processed = stats['processed']
        run.auto_matched = stats['auto_matched']
        run.pending_review = stats['pending_review']
        run.unmatched = stats['unmatched']
        run.errors = stats['errors']
        run.completed_at = timezone.now()
        run.status = ReconciliationRun.Status.COMPLETED
        run.save()
        
        return stats
    
    def _extract_reference(
        self, 
        transaction: InboundTransactionVault
    ) -> Optional[str]:
        """Extract payment reference from transaction narrative."""
        # Check if reference already extracted
        if transaction.extracted_reference:
            return transaction.extracted_reference
        
        # Try narrative
        if transaction.narrative:
            ref = self.reference_service.extract_from_narrative(transaction.narrative)
            if ref:
                # Save extracted reference
                transaction.extracted_reference = ref
                transaction.save(update_fields=['extracted_reference'])
                return ref
        
        # Try payment_reference field
        if transaction.payment_reference:
            is_valid, _ = self.reference_service.validate(transaction.payment_reference)
            if is_valid:
                return transaction.payment_reference
        
        return None
    
    def _find_candidates(
        self,
        transaction: InboundTransactionVault,
        extracted_ref: Optional[str],
        config: Dict[str, Any]
    ) -> List[DealPaymentScheduleLine]:
        """Find candidate schedule lines for matching."""
        candidates = []
        
        # Strategy 1: Exact reference match
        if extracted_ref and not extracted_ref.endswith('-*'):
            candidates = list(DealPaymentScheduleLine.objects.filter(
                payment_reference=extracted_ref,
                status__in=['pending', 'partial', 'overdue']
            ))
            if candidates:
                return candidates
        
        # Strategy 2: Partial reference match (project + deal)
        if extracted_ref and extracted_ref.endswith('-*'):
            partial = extracted_ref[:-2]  # Remove -* suffix
            candidates = list(DealPaymentScheduleLine.objects.filter(
                payment_reference__startswith=partial,
                status__in=['pending', 'partial', 'overdue']
            ))
            if candidates:
                return candidates
        
        # Strategy 3: Phone number match
        if transaction.payer_phone_hash:
            # Find schedule lines where party's phone matches
            from modules.rems.core.models.party import Party
            parties = Party.objects.filter(
                phone_hash=transaction.payer_phone_hash
            ).values_list('id', flat=True)
            
            candidates = list(DealPaymentScheduleLine.objects.filter(
                schedule__party_id__in=parties,
                status__in=['pending', 'partial', 'overdue']
            ))
            if candidates:
                return candidates
        
        # Strategy 4: Amount-based search within tolerance
        amount_tolerance = Decimal(str(config['amount_tolerance_percent'])) / 100
        min_amount = transaction.amount * (1 - amount_tolerance)
        max_amount = transaction.amount * (1 + amount_tolerance)
        
        date_window = config['date_window_days']
        min_date = transaction.occurred_at.date() - timedelta(days=date_window)
        max_date = transaction.occurred_at.date() + timedelta(days=date_window)
        
        candidates = list(DealPaymentScheduleLine.objects.filter(
            amount__gte=min_amount,
            amount__lte=max_amount,
            due_date__gte=min_date,
            due_date__lte=max_date,
            status__in=['pending', 'partial', 'overdue']
        ))
        
        return candidates
    
    def _score_candidates(
        self,
        transaction: InboundTransactionVault,
        candidates: List[DealPaymentScheduleLine],
        extracted_ref: Optional[str],
        config: Dict[str, Any]
    ) -> List[MatchCandidate]:
        """Score and rank candidate matches."""
        scored = []
        
        for line in candidates:
            score = Decimal('0.0')
            reasons = []
            rule_applied = None
            requires_review = True
            requires_approval = False
            
            # Check each matching rule
            for rule in self.rule_set.rules.filter(is_active=True).order_by('priority'):
                rule_score, rule_reasons = self._evaluate_rule(
                    rule, transaction, line, extracted_ref, config
                )
                
                if rule_score > 0:
                    score += rule_score
                    reasons.extend(rule_reasons)
                    
                    if rule_applied is None or rule.priority < rule_applied.priority:
                        rule_applied = rule
                        requires_review = rule.requires_review
                        requires_approval = rule.requires_approval
            
            # Normalize score to 0-1 range
            normalized_score = min(score / Decimal('100.0'), Decimal('1.0'))
            
            # Calculate deltas
            amount_delta = transaction.amount - line.amount
            date_delta = abs((transaction.occurred_at.date() - line.due_date).days)
            
            # Check for overpayment/underpayment
            if amount_delta > 0:
                requires_approval = True  # Overpayments need approval
            elif amount_delta < 0 and line.amount_paid == 0:
                # Underpayment on first payment
                requires_approval = True
            
            # High value step-up
            if transaction.amount >= self.rule_set.high_value_step_up_threshold:
                requires_review = True
            
            scored.append(MatchCandidate(
                schedule_line=line,
                confidence_score=normalized_score,
                match_reasons=reasons,
                amount_delta=amount_delta,
                date_delta_days=date_delta,
                rule_applied=rule_applied,
                requires_review=requires_review,
                requires_approval=requires_approval
            ))
        
        # Sort by confidence score (descending)
        scored.sort(key=lambda x: x.confidence_score, reverse=True)
        
        return scored
    
    def _evaluate_rule(
        self,
        rule: MatchingRule,
        transaction: InboundTransactionVault,
        line: DealPaymentScheduleLine,
        extracted_ref: Optional[str],
        config: Dict[str, Any]
    ) -> Tuple[Decimal, List[Dict[str, Any]]]:
        """Evaluate a single matching rule."""
        score = Decimal('0')
        reasons = []
        
        if rule.match_type == MatchingRule.MatchType.EXACT_REFERENCE:
            if extracted_ref and line.payment_reference == extracted_ref:
                score = Decimal(str(rule.weight))
                reasons.append({
                    'type': 'exact_reference',
                    'detail': f'Reference matched: {extracted_ref}',
                    'weight': rule.weight
                })
                
        elif rule.match_type == MatchingRule.MatchType.SUBSTRING_REFERENCE:
            if extracted_ref and extracted_ref in (transaction.narrative or ''):
                score = Decimal(str(rule.weight))
                reasons.append({
                    'type': 'substring_reference',
                    'detail': f'Reference found in narrative',
                    'weight': rule.weight
                })
                
        elif rule.match_type == MatchingRule.MatchType.PHONE_AMOUNT:
            if transaction.payer_phone_hash:
                # Check phone match
                from modules.rems.core.models.party import Party
                party_match = Party.objects.filter(
                    id=line.schedule.party_id,
                    phone_hash=transaction.payer_phone_hash
                ).exists()
                
                if party_match:
                    # Check amount within tolerance
                    tolerance = Decimal(str(config['amount_tolerance_percent'])) / 100
                    amount_diff = abs(transaction.amount - line.amount) / line.amount
                    
                    if amount_diff <= tolerance:
                        score = Decimal(str(rule.weight))
                        reasons.append({
                            'type': 'phone_amount',
                            'detail': f'Phone matched with amount tolerance',
                            'weight': rule.weight
                        })
                        
        elif rule.match_type == MatchingRule.MatchType.AMOUNT_ONLY:
            if transaction.amount == line.amount:
                date_window = config['date_window_days']
                date_diff = abs((transaction.occurred_at.date() - line.due_date).days)
                
                if date_diff <= date_window:
                    score = Decimal(str(rule.weight))
                    reasons.append({
                        'type': 'amount_only',
                        'detail': f'Exact amount match within date window',
                        'weight': rule.weight
                    })
                    
        elif rule.match_type == MatchingRule.MatchType.PARTIAL_PAYMENT:
            if transaction.amount < line.amount and line.amount_paid == 0:
                score = Decimal(str(rule.weight)) * Decimal('0.7')  # Lower confidence
                reasons.append({
                    'type': 'partial_payment',
                    'detail': f'Possible partial payment',
                    'weight': int(score)
                })
                
        elif rule.match_type == MatchingRule.MatchType.OVERPAYMENT:
            if transaction.amount > line.amount_outstanding:
                score = Decimal(str(rule.weight)) * Decimal('0.6')
                reasons.append({
                    'type': 'overpayment',
                    'detail': f'Overpayment detected',
                    'weight': int(score)
                })
        
        # Apply confidence boost
        if score > 0 and rule.confidence_boost:
            score += rule.confidence_boost * 100
        
        return score, reasons
    
    def _determine_confidence_level(
        self,
        candidate: Optional[MatchCandidate],
        config: Dict[str, Any]
    ) -> MatchConfidence:
        """Determine overall confidence level."""
        if not candidate:
            return MatchConfidence.NONE
        
        score = candidate.confidence_score
        
        if score >= Decimal(str(config['auto_match_confidence'])):
            return MatchConfidence.HIGH
        elif score >= Decimal(str(config['review_required_confidence'])):
            return MatchConfidence.MEDIUM
        else:
            return MatchConfidence.LOW
    
    @transaction.atomic
    def _create_match_record(
        self,
        transaction: InboundTransactionVault,
        candidate: MatchCandidate,
        run: ReconciliationRun,
        auto: bool
    ) -> ReconciliationMatch:
        """Create a match record in the database."""
        match_record = ReconciliationMatch.objects.create(
            reconciliation_run=run,
            inbound_transaction=transaction,
            schedule_line_id=candidate.schedule_line.id,
            deal_id=candidate.schedule_line.schedule.deal_id,
            party_id=candidate.schedule_line.schedule.party_id,
            rule_applied=candidate.rule_applied,
            confidence_score=candidate.confidence_score,
            match_method=ReconciliationMatch.MatchMethod.AUTO if auto else ReconciliationMatch.MatchMethod.MANUAL_SINGLE,
            match_reasons=candidate.match_reasons,
            allocated_amount=min(transaction.amount, candidate.schedule_line.amount_outstanding),
            amount_delta=candidate.amount_delta,
            date_delta_days=candidate.date_delta_days,
            overpayment_amount=max(Decimal('0'), candidate.amount_delta),
            requires_step_up=transaction.amount >= self.rule_set.high_value_step_up_threshold,
            status=ReconciliationMatch.Status.ACCEPTED if auto else ReconciliationMatch.Status.PROPOSED
        )
        
        # Update transaction status
        if auto:
            transaction.processing_status = InboundTransactionVault.ProcessingStatus.MATCHED
            transaction.save(update_fields=['processing_status'])
        
        # Add audit entry
        match_record.add_audit_entry(
            action='created',
            user_id=run.started_by,
            details={
                'method': 'auto' if auto else 'proposed',
                'confidence': float(candidate.confidence_score),
                'run_id': str(run.id)
            }
        )
        match_record.save()
        
        return match_record


# Import models for type hints
from django.db import models









