# AFMS Finance - Reconciliation Workbench Service
# Kenya Land Real Estate Platform - Payments and Reconciliation Capability

"""
Manual review workbench with strict segregation of duties.

Features:
- Role-based action permissions
- Step-up authentication for high-value operations
- Cross-customer reallocation with dual approval
- Complete audit trail for all decisions
"""

import logging
from decimal import Decimal
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass
from enum import Enum

from django.db import transaction as db_transaction
from django.utils import timezone
from django.core.exceptions import PermissionDenied

from ..models import (
    InboundTransactionVault,
    ReconciliationMatch,
    PaymentClaim,
    DealPaymentScheduleLine,
    MatchingRuleSet,
)

logger = logging.getLogger(__name__)


class WorkbenchAction(Enum):
    """Actions available in the workbench."""
    VIEW = 'view'
    MATCH_SINGLE = 'match_single'
    MATCH_SPLIT = 'match_split'
    REQUEST_EVIDENCE = 'request_evidence'
    REJECT_CLAIM = 'reject_claim'
    REALLOCATE = 'reallocate'
    APPROVE = 'approve'
    POST = 'post'


class FinanceRole(Enum):
    """Finance department roles."""
    FINANCE_CLERK = 'finance_clerk'
    FINANCE_OFFICER = 'finance_officer'
    FINANCE_SUPERVISOR = 'finance_supervisor'
    FINANCE_MANAGER = 'finance_manager'
    FINANCE_CONTROLLER = 'finance_controller'


@dataclass
class StepUpRequirement:
    """Step-up authentication requirement."""
    required: bool
    reason: str
    method: str  # 'mfa_totp', 'dual_approval', etc.
    additional_approver_role: Optional[str] = None


@dataclass
class ActionResult:
    """Result of a workbench action."""
    success: bool
    action: str
    message: str
    data: Optional[Dict[str, Any]] = None
    audit_id: Optional[str] = None


class ReconciliationWorkbenchService:
    """
    Service for manual review and decision-making in reconciliation.
    
    Segregation of duties:
    - Finance Clerk: Data entry only
    - Finance Officer: Review, no approval
    - Finance Supervisor: Approve and post
    - Finance Manager: All actions including reversals
    - Finance Controller: All actions including period close
    
    Step-up authentication triggers:
    - High value clears (> KES 500,000)
    - Cross-customer reallocations
    - Period overrides
    """
    
    # Role permissions matrix
    ROLE_PERMISSIONS = {
        FinanceRole.FINANCE_CLERK: {
            WorkbenchAction.VIEW,
        },
        FinanceRole.FINANCE_OFFICER: {
            WorkbenchAction.VIEW,
            WorkbenchAction.MATCH_SINGLE,
            WorkbenchAction.REQUEST_EVIDENCE,
        },
        FinanceRole.FINANCE_SUPERVISOR: {
            WorkbenchAction.VIEW,
            WorkbenchAction.MATCH_SINGLE,
            WorkbenchAction.MATCH_SPLIT,
            WorkbenchAction.REQUEST_EVIDENCE,
            WorkbenchAction.REJECT_CLAIM,
            WorkbenchAction.APPROVE,
            WorkbenchAction.POST,
        },
        FinanceRole.FINANCE_MANAGER: {
            WorkbenchAction.VIEW,
            WorkbenchAction.MATCH_SINGLE,
            WorkbenchAction.MATCH_SPLIT,
            WorkbenchAction.REQUEST_EVIDENCE,
            WorkbenchAction.REJECT_CLAIM,
            WorkbenchAction.REALLOCATE,
            WorkbenchAction.APPROVE,
            WorkbenchAction.POST,
        },
        FinanceRole.FINANCE_CONTROLLER: {
            WorkbenchAction.VIEW,
            WorkbenchAction.MATCH_SINGLE,
            WorkbenchAction.MATCH_SPLIT,
            WorkbenchAction.REQUEST_EVIDENCE,
            WorkbenchAction.REJECT_CLAIM,
            WorkbenchAction.REALLOCATE,
            WorkbenchAction.APPROVE,
            WorkbenchAction.POST,
        },
    }
    
    # High value threshold for step-up
    HIGH_VALUE_THRESHOLD = Decimal('500000.00')
    
    def __init__(
        self,
        user_id: str,
        user_role: FinanceRole,
        county_scope: Optional[List[str]] = None,
        project_scope: Optional[List[str]] = None
    ):
        """
        Initialize workbench for a user.
        
        Args:
            user_id: User ID
            user_role: User's finance role
            county_scope: Counties user has access to
            project_scope: Projects user has access to
        """
        self.user_id = user_id
        self.user_role = user_role
        self.county_scope = county_scope or []
        self.project_scope = project_scope or []
    
    def check_permission(
        self,
        action: WorkbenchAction,
        raise_exception: bool = True
    ) -> bool:
        """
        Check if user has permission for action.
        
        Args:
            action: Action to check
            raise_exception: Whether to raise exception if denied
            
        Returns:
            True if permitted
            
        Raises:
            PermissionDenied: If not permitted and raise_exception is True
        """
        permitted = action in self.ROLE_PERMISSIONS.get(self.user_role, set())
        
        if not permitted and raise_exception:
            raise PermissionDenied(
                f"Role {self.user_role.value} cannot perform {action.value}"
            )
        
        return permitted
    
    def check_scope(
        self,
        county_code: Optional[str] = None,
        project_id: Optional[str] = None
    ) -> bool:
        """
        Check if user has scope access.
        
        Args:
            county_code: County to check
            project_id: Project to check
            
        Returns:
            True if in scope
        """
        # Controller and Manager have full scope
        if self.user_role in [FinanceRole.FINANCE_MANAGER, FinanceRole.FINANCE_CONTROLLER]:
            return True
        
        # Check county scope
        if county_code and self.county_scope:
            if county_code not in self.county_scope:
                return False
        
        # Check project scope
        if project_id and self.project_scope:
            if project_id not in self.project_scope:
                return False
        
        return True
    
    def get_step_up_requirement(
        self,
        action: WorkbenchAction,
        amount: Optional[Decimal] = None,
        is_cross_customer: bool = False
    ) -> StepUpRequirement:
        """
        Determine if step-up authentication is required.
        
        Args:
            action: Action being performed
            amount: Amount involved
            is_cross_customer: Whether action crosses customers
            
        Returns:
            StepUpRequirement
        """
        # High value transactions
        if amount and amount >= self.HIGH_VALUE_THRESHOLD:
            return StepUpRequirement(
                required=True,
                reason=f"High value transaction: {amount}",
                method='mfa_totp',
                additional_approver_role=FinanceRole.FINANCE_SUPERVISOR.value
            )
        
        # Cross-customer reallocation
        if is_cross_customer:
            return StepUpRequirement(
                required=True,
                reason="Cross-customer reallocation requires dual approval",
                method='dual_approval',
                additional_approver_role=FinanceRole.FINANCE_CONTROLLER.value
            )
        
        # Reallocation always needs step-up
        if action == WorkbenchAction.REALLOCATE:
            return StepUpRequirement(
                required=True,
                reason="Reallocation requires step-up authentication",
                method='mfa_totp'
            )
        
        return StepUpRequirement(
            required=False,
            reason='',
            method=''
        )
    
    def get_pending_proposals(
        self,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ReconciliationMatch]:
        """
        Get pending match proposals for review.
        
        Args:
            filters: Optional filters
            
        Returns:
            List of pending proposals
        """
        self.check_permission(WorkbenchAction.VIEW)
        
        queryset = ReconciliationMatch.objects.filter(
            status=ReconciliationMatch.Status.PROPOSED
        ).select_related(
            'inbound_transaction',
            'rule_applied'
        ).order_by('-confidence_score', '-created_at')
        
        # Apply scope filters
        if self.county_scope:
            queryset = queryset.filter(
                inbound_transaction__county_code__in=self.county_scope
            )
        
        # Apply custom filters
        if filters:
            if 'project_id' in filters:
                queryset = queryset.filter(
                    inbound_transaction__project_id=filters['project_id']
                )
            if 'min_amount' in filters:
                queryset = queryset.filter(
                    allocated_amount__gte=filters['min_amount']
                )
            if 'max_amount' in filters:
                queryset = queryset.filter(
                    allocated_amount__lte=filters['max_amount']
                )
            if 'confidence_min' in filters:
                queryset = queryset.filter(
                    confidence_score__gte=filters['confidence_min']
                )
        
        return list(queryset)
    
    def get_pending_claims(
        self,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[PaymentClaim]:
        """
        Get pending payment claims for review.
        
        Args:
            filters: Optional filters
            
        Returns:
            List of pending claims
        """
        self.check_permission(WorkbenchAction.VIEW)
        
        queryset = PaymentClaim.objects.filter(
            status__in=[
                PaymentClaim.Status.SUBMITTED,
                PaymentClaim.Status.UNDER_REVIEW
            ]
        ).order_by('-created_at')
        
        # Apply scope filters
        if self.county_scope:
            queryset = queryset.filter(county_code__in=self.county_scope)
        
        if self.project_scope:
            queryset = queryset.filter(project_id__in=self.project_scope)
        
        return list(queryset)
    
    @db_transaction.atomic
    def accept_match(
        self,
        match_id: str,
        step_up_token: Optional[str] = None,
        notes: Optional[str] = None
    ) -> ActionResult:
        """
        Accept a proposed match.
        
        Args:
            match_id: Match ID to accept
            step_up_token: Step-up authentication token if required
            notes: Optional notes
            
        Returns:
            ActionResult
        """
        self.check_permission(WorkbenchAction.APPROVE)
        
        try:
            match = ReconciliationMatch.objects.select_for_update().get(
                id=match_id,
                status=ReconciliationMatch.Status.PROPOSED
            )
            
            # Check scope
            if not self.check_scope(
                county_code=match.inbound_transaction.county_code,
                project_id=str(match.inbound_transaction.project_id)
            ):
                raise PermissionDenied("Match not in user scope")
            
            # Check step-up requirement
            step_up = self.get_step_up_requirement(
                WorkbenchAction.APPROVE,
                amount=match.allocated_amount
            )
            
            if step_up.required:
                if not step_up_token:
                    return ActionResult(
                        success=False,
                        action='accept_match',
                        message='Step-up authentication required',
                        data={'step_up': step_up.__dict__}
                    )
                
                # Validate step-up token (placeholder)
                if not self._validate_step_up(step_up_token, step_up.method):
                    return ActionResult(
                        success=False,
                        action='accept_match',
                        message='Invalid step-up token'
                    )
                
                match.step_up_completed = True
                match.step_up_method = step_up.method
            
            # Accept the match
            match.status = ReconciliationMatch.Status.ACCEPTED
            match.decided_by = self.user_id
            match.decided_at = timezone.now()
            match.decision_notes = notes or ''
            
            match.add_audit_entry(
                action='accepted',
                user_id=self.user_id,
                details={'notes': notes, 'step_up': step_up.required}
            )
            match.save()
            
            # Update transaction status
            transaction = match.inbound_transaction
            transaction.processing_status = InboundTransactionVault.ProcessingStatus.MATCHED
            transaction.save()
            
            logger.info(f"Match {match_id} accepted by {self.user_id}")
            
            return ActionResult(
                success=True,
                action='accept_match',
                message='Match accepted',
                data={'match_id': str(match.id)},
                audit_id=str(match.id)
            )
            
        except ReconciliationMatch.DoesNotExist:
            return ActionResult(
                success=False,
                action='accept_match',
                message='Match not found or not in proposed status'
            )
    
    @db_transaction.atomic
    def reject_match(
        self,
        match_id: str,
        reason: str
    ) -> ActionResult:
        """
        Reject a proposed match.
        
        Args:
            match_id: Match ID to reject
            reason: Rejection reason
            
        Returns:
            ActionResult
        """
        self.check_permission(WorkbenchAction.APPROVE)
        
        if not reason:
            return ActionResult(
                success=False,
                action='reject_match',
                message='Rejection reason is required'
            )
        
        try:
            match = ReconciliationMatch.objects.select_for_update().get(
                id=match_id,
                status=ReconciliationMatch.Status.PROPOSED
            )
            
            match.status = ReconciliationMatch.Status.REJECTED
            match.decided_by = self.user_id
            match.decided_at = timezone.now()
            match.decision_notes = reason
            
            match.add_audit_entry(
                action='rejected',
                user_id=self.user_id,
                details={'reason': reason}
            )
            match.save()
            
            logger.info(f"Match {match_id} rejected by {self.user_id}")
            
            return ActionResult(
                success=True,
                action='reject_match',
                message='Match rejected',
                data={'match_id': str(match.id)}
            )
            
        except ReconciliationMatch.DoesNotExist:
            return ActionResult(
                success=False,
                action='reject_match',
                message='Match not found'
            )
    
    @db_transaction.atomic
    def request_evidence(
        self,
        claim_id: str,
        request_notes: str
    ) -> ActionResult:
        """
        Request additional evidence for a claim.
        
        Args:
            claim_id: Claim ID
            request_notes: What evidence is needed
            
        Returns:
            ActionResult
        """
        self.check_permission(WorkbenchAction.REQUEST_EVIDENCE)
        
        try:
            claim = PaymentClaim.objects.select_for_update().get(
                id=claim_id,
                status__in=[
                    PaymentClaim.Status.SUBMITTED,
                    PaymentClaim.Status.UNDER_REVIEW
                ]
            )
            
            claim.status = PaymentClaim.Status.EVIDENCE_REQUESTED
            claim.evidence_requested_by = self.user_id
            claim.evidence_requested_at = timezone.now()
            claim.evidence_request_notes = request_notes
            
            claim.add_audit_entry(
                action='evidence_requested',
                user_id=self.user_id,
                details={'notes': request_notes}
            )
            claim.save()
            
            # TODO: Send notification to claim submitter
            
            return ActionResult(
                success=True,
                action='request_evidence',
                message='Evidence requested',
                data={'claim_id': str(claim.id)}
            )
            
        except PaymentClaim.DoesNotExist:
            return ActionResult(
                success=False,
                action='request_evidence',
                message='Claim not found'
            )
    
    @db_transaction.atomic
    def reject_claim(
        self,
        claim_id: str,
        reason_code: str,
        reason: str
    ) -> ActionResult:
        """
        Reject a payment claim.
        
        Args:
            claim_id: Claim ID
            reason_code: Rejection reason code
            reason: Detailed rejection reason
            
        Returns:
            ActionResult
        """
        self.check_permission(WorkbenchAction.REJECT_CLAIM)
        
        if not reason_code or not reason:
            return ActionResult(
                success=False,
                action='reject_claim',
                message='Reason code and reason are required'
            )
        
        try:
            claim = PaymentClaim.objects.select_for_update().get(
                id=claim_id,
                status__in=[
                    PaymentClaim.Status.SUBMITTED,
                    PaymentClaim.Status.UNDER_REVIEW,
                    PaymentClaim.Status.EVIDENCE_REQUESTED
                ]
            )
            
            claim.status = PaymentClaim.Status.REJECTED
            claim.rejected_by = self.user_id
            claim.rejected_at = timezone.now()
            claim.rejection_code = reason_code
            claim.rejection_reason = reason
            
            claim.add_audit_entry(
                action='rejected',
                user_id=self.user_id,
                details={'reason_code': reason_code, 'reason': reason}
            )
            claim.save()
            
            # TODO: Send notification to claim submitter
            
            return ActionResult(
                success=True,
                action='reject_claim',
                message='Claim rejected',
                data={'claim_id': str(claim.id)}
            )
            
        except PaymentClaim.DoesNotExist:
            return ActionResult(
                success=False,
                action='reject_claim',
                message='Claim not found'
            )
    
    @db_transaction.atomic
    def match_claim_to_transaction(
        self,
        claim_id: str,
        transaction_id: str,
        notes: Optional[str] = None,
        step_up_token: Optional[str] = None
    ) -> ActionResult:
        """
        Match a claim to an inbound transaction.
        
        Args:
            claim_id: Claim ID
            transaction_id: Transaction ID to match
            notes: Optional notes
            step_up_token: Step-up token if required
            
        Returns:
            ActionResult
        """
        self.check_permission(WorkbenchAction.MATCH_SINGLE)
        
        try:
            claim = PaymentClaim.objects.select_for_update().get(
                id=claim_id,
                status__in=[
                    PaymentClaim.Status.SUBMITTED,
                    PaymentClaim.Status.UNDER_REVIEW
                ]
            )
            
            transaction = InboundTransactionVault.objects.get(
                id=transaction_id,
                processing_status=InboundTransactionVault.ProcessingStatus.PENDING
            )
            
            # Check step-up requirement
            step_up = self.get_step_up_requirement(
                WorkbenchAction.MATCH_SINGLE,
                amount=transaction.amount
            )
            
            if step_up.required and not step_up_token:
                return ActionResult(
                    success=False,
                    action='match_claim',
                    message='Step-up authentication required',
                    data={'step_up': step_up.__dict__}
                )
            
            # Update claim
            claim.status = PaymentClaim.Status.MATCHED
            claim.matched_transaction = transaction
            claim.matched_by = self.user_id
            claim.matched_at = timezone.now()
            
            claim.add_audit_entry(
                action='matched',
                user_id=self.user_id,
                details={
                    'transaction_id': transaction_id,
                    'notes': notes
                }
            )
            claim.save()
            
            # Create match record
            match = ReconciliationMatch.objects.create(
                inbound_transaction=transaction,
                schedule_line_id=claim.schedule_line_id,
                deal_id=claim.deal_id,
                party_id=claim.party_id,
                confidence_score=Decimal('1.0'),  # Manual match = full confidence
                match_method=ReconciliationMatch.MatchMethod.CLAIM,
                match_reasons=[{
                    'type': 'payment_claim',
                    'detail': f'Matched via claim {claim.claim_number}',
                    'weight': 100
                }],
                allocated_amount=min(transaction.amount, claim.claimed_amount),
                status=ReconciliationMatch.Status.ACCEPTED,
                decided_by=self.user_id,
                decided_at=timezone.now()
            )
            
            # Update transaction
            transaction.processing_status = InboundTransactionVault.ProcessingStatus.MATCHED
            transaction.save()
            
            logger.info(
                f"Claim {claim_id} matched to transaction {transaction_id} "
                f"by {self.user_id}"
            )
            
            return ActionResult(
                success=True,
                action='match_claim',
                message='Claim matched to transaction',
                data={
                    'claim_id': str(claim.id),
                    'transaction_id': str(transaction.id),
                    'match_id': str(match.id)
                }
            )
            
        except PaymentClaim.DoesNotExist:
            return ActionResult(
                success=False,
                action='match_claim',
                message='Claim not found'
            )
        except InboundTransactionVault.DoesNotExist:
            return ActionResult(
                success=False,
                action='match_claim',
                message='Transaction not found or already matched'
            )
    
    @db_transaction.atomic
    def reallocate_match(
        self,
        match_id: str,
        new_schedule_line_id: str,
        new_deal_id: str,
        new_party_id: str,
        justification: str,
        step_up_token: str,
        second_approver_id: Optional[str] = None
    ) -> ActionResult:
        """
        Reallocate a match to a different customer/deal.
        
        Requires step-up and potentially dual approval.
        
        Args:
            match_id: Match to reallocate
            new_schedule_line_id: New schedule line
            new_deal_id: New deal ID
            new_party_id: New party ID
            justification: Justification for reallocation
            step_up_token: Step-up authentication token
            second_approver_id: Second approver for dual control
            
        Returns:
            ActionResult
        """
        self.check_permission(WorkbenchAction.REALLOCATE)
        
        if not justification:
            return ActionResult(
                success=False,
                action='reallocate',
                message='Justification is required'
            )
        
        try:
            match = ReconciliationMatch.objects.select_for_update().get(
                id=match_id,
                status=ReconciliationMatch.Status.ACCEPTED
            )
            
            # Check if cross-customer
            is_cross_customer = str(match.party_id) != new_party_id
            
            # Check step-up requirement
            step_up = self.get_step_up_requirement(
                WorkbenchAction.REALLOCATE,
                amount=match.allocated_amount,
                is_cross_customer=is_cross_customer
            )
            
            if not step_up_token:
                return ActionResult(
                    success=False,
                    action='reallocate',
                    message='Step-up authentication required',
                    data={'step_up': step_up.__dict__}
                )
            
            # Validate step-up
            if not self._validate_step_up(step_up_token, step_up.method):
                return ActionResult(
                    success=False,
                    action='reallocate',
                    message='Invalid step-up token'
                )
            
            # Check dual approval for cross-customer
            if is_cross_customer and not second_approver_id:
                return ActionResult(
                    success=False,
                    action='reallocate',
                    message='Cross-customer reallocation requires dual approval'
                )
            
            # Store old values for audit
            old_values = {
                'schedule_line_id': str(match.schedule_line_id),
                'deal_id': str(match.deal_id),
                'party_id': str(match.party_id)
            }
            
            # Mark old match as superseded
            match.status = ReconciliationMatch.Status.SUPERSEDED
            match.add_audit_entry(
                action='superseded_for_reallocation',
                user_id=self.user_id,
                details={
                    'old_values': old_values,
                    'justification': justification
                }
            )
            match.save()
            
            # Create new match
            new_match = ReconciliationMatch.objects.create(
                inbound_transaction=match.inbound_transaction,
                schedule_line_id=new_schedule_line_id,
                deal_id=new_deal_id,
                party_id=new_party_id,
                confidence_score=Decimal('1.0'),
                match_method=ReconciliationMatch.MatchMethod.MANUAL_SINGLE,
                match_reasons=[{
                    'type': 'reallocation',
                    'detail': f'Reallocated from {old_values}',
                    'weight': 100
                }],
                allocated_amount=match.allocated_amount,
                status=ReconciliationMatch.Status.ACCEPTED,
                decided_by=self.user_id,
                decided_at=timezone.now(),
                step_up_completed=True,
                step_up_method=step_up.method
            )
            
            new_match.add_audit_entry(
                action='created_from_reallocation',
                user_id=self.user_id,
                details={
                    'original_match_id': str(match.id),
                    'justification': justification,
                    'second_approver': second_approver_id
                }
            )
            new_match.save()
            
            logger.info(
                f"Match {match_id} reallocated to {new_deal_id} by {self.user_id}"
            )
            
            return ActionResult(
                success=True,
                action='reallocate',
                message='Match reallocated',
                data={
                    'old_match_id': str(match.id),
                    'new_match_id': str(new_match.id)
                }
            )
            
        except ReconciliationMatch.DoesNotExist:
            return ActionResult(
                success=False,
                action='reallocate',
                message='Match not found'
            )
    
    def _validate_step_up(self, token: str, method: str) -> bool:
        """
        Validate step-up authentication token.
        
        Args:
            token: Authentication token
            method: Authentication method
            
        Returns:
            True if valid
        """
        # TODO: Implement actual step-up validation
        # This would integrate with MFA service, dual approval system, etc.
        if method == 'mfa_totp':
            # Validate TOTP token
            return len(token) == 6 and token.isdigit()
        elif method == 'dual_approval':
            # Validate dual approval token
            return token.startswith('DUAL-')
        
        return False
    
    def get_workbench_stats(self) -> Dict[str, Any]:
        """Get statistics for the workbench dashboard."""
        self.check_permission(WorkbenchAction.VIEW)
        
        pending_proposals = ReconciliationMatch.objects.filter(
            status=ReconciliationMatch.Status.PROPOSED
        ).count()
        
        pending_claims = PaymentClaim.objects.filter(
            status__in=[
                PaymentClaim.Status.SUBMITTED,
                PaymentClaim.Status.UNDER_REVIEW
            ]
        ).count()
        
        evidence_requested = PaymentClaim.objects.filter(
            status=PaymentClaim.Status.EVIDENCE_REQUESTED
        ).count()
        
        unmatched_transactions = InboundTransactionVault.objects.filter(
            processing_status=InboundTransactionVault.ProcessingStatus.PENDING
        ).count()
        
        return {
            'pending_proposals': pending_proposals,
            'pending_claims': pending_claims,
            'evidence_requested': evidence_requested,
            'unmatched_transactions': unmatched_transactions,
            'user_role': self.user_role.value,
            'timestamp': timezone.now().isoformat()
        }









