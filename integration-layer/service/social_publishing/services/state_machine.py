"""
State machine service for managing SocialJob lifecycle.
"""
import logging
from typing import Dict, List, Optional, Tuple
from django.utils import timezone
from django.db import transaction
from core.models.user import User
from ..models.social_job import SocialJob, SocialJobReview, StepUpVerification
from ..models.approval import ApprovalWorkflow, ApprovalRequest
from ..models.audit import AuditEvent

logger = logging.getLogger(__name__)


class SocialJobStateMachine:
    """
    State machine for SocialJob lifecycle management.
    Handles all state transitions, validations, and side effects.
    """

    # Define valid state transitions
    STATE_TRANSITIONS = {
        'draft': ['brand_review', 'compliance_review'],
        'brand_review': ['draft', 'compliance_review', 'approved'],
        'compliance_review': ['draft', 'brand_review', 'approved'],
        'approved': ['stepup_verified', 'failed'],
        'stepup_verified': ['scheduled', 'published', 'failed'],
        'scheduled': ['published', 'failed'],
        'published': ['rolled_back'],
        'failed': ['draft', 'scheduled'],  # Allow retry or reschedule
        'rolled_back': [],  # Terminal state
    }

    # States that require step-up verification before publishing
    STEPUP_REQUIRED_STATES = ['approved', 'scheduled']

    # States that can be published
    PUBLISHABLE_STATES = ['stepup_verified']

    def __init__(self, social_job: SocialJob):
        self.social_job = social_job
        self.user = None  # Will be set by transition methods

    def can_transition_to(self, new_state: str) -> bool:
        """Check if transition to new_state is valid."""
        return new_state in self.STATE_TRANSITIONS.get(self.social_job.state, [])

    def validate_transition(self, new_state: str, user: User) -> Tuple[bool, str]:
        """
        Validate if a state transition is allowed.
        Returns (is_valid, error_message)
        """
        if not self.can_transition_to(new_state):
            return False, f"Invalid transition from {self.social_job.state} to {new_state}"

        # Check user permissions for the transition
        if not self._user_can_transition_to(new_state, user):
            return False, f"User {user.email} does not have permission for this transition"

        # Validate business rules for specific transitions
        validation_error = self._validate_business_rules(new_state, user)
        if validation_error:
            return False, validation_error

        return True, ""

    def transition_to(self, new_state: str, user: User, notes: str = "",
                      force: bool = False) -> Tuple[bool, str]:
        """
        Attempt to transition the job to a new state.
        Returns (success, message)
        """
        self.user = user

        # Validate transition
        if not force:
            is_valid, error_msg = self.validate_transition(new_state, user)
            if not is_valid:
                logger.warning(f"Invalid transition attempt: {error_msg}")
                return False, error_msg

        # Execute transition in a transaction
        try:
            with transaction.atomic():
                old_state = self.social_job.state

                # Update job state
                self.social_job.state = new_state
                self.social_job.save()

                # Execute transition-specific logic
                transition_method = getattr(self, f"_on_transition_to_{new_state}", None)
                if transition_method:
                    transition_method(user, notes)

                # Create audit event
                self._create_audit_event(
                    event_type=f"state_change_{new_state}",
                    actor=user,
                    old_values={'state': old_state},
                    new_values={'state': new_state},
                    event_data={'notes': notes},
                    category='modification'
                )

                logger.info(f"Job {self.social_job.id} transitioned from {old_state} to {new_state} by {user.email}")
                return True, f"Successfully transitioned to {new_state}"

        except Exception as e:
            logger.error(f"Failed to transition job {self.social_job.id}: {str(e)}")
            return False, f"Transition failed: {str(e)}"

    def _user_can_transition_to(self, new_state: str, user: User) -> bool:
        """Check if user has permission to make this transition."""
        # This would integrate with RBAC system
        # For now, implement basic checks

        if new_state in ['brand_review', 'compliance_review']:
            # Content creators can submit for review
            return True  # Would check for 'ContentCreator' role

        elif new_state == 'approved':
            # Reviewers can approve
            return True  # Would check for 'Reviewer', 'Compliance', or 'Admin' roles

        elif new_state == 'stepup_verified':
            # Anyone can attempt step-up, but it requires valid verification
            return True

        elif new_state in ['scheduled', 'published']:
            # Publishers can schedule/publish
            return True  # Would check for 'Publisher' or 'Admin' roles

        elif new_state == 'rolled_back':
            # Only admins can rollback
            return True  # Would check for 'Admin1' or 'Admin2' roles

        return False

    def _validate_business_rules(self, new_state: str, user: User) -> Optional[str]:
        """Validate business rules for the transition."""

        if new_state == 'approved':
            # Must have required reviews completed
            required_reviews = ['brand_review', 'compliance_review']
            completed_reviews = SocialJobReview.objects.filter(
                social_job=self.social_job,
                review_type__in=required_reviews,
                status='approved'
            ).values_list('review_type', flat=True)

            missing_reviews = set(required_reviews) - set(completed_reviews)
            if missing_reviews:
                return f"Missing required reviews: {', '.join(missing_reviews)}"

        elif new_state == 'stepup_verified':
            # Must have valid step-up verification
            valid_verification = StepUpVerification.objects.filter(
                social_job=self.social_job,
                is_valid=True,
                expires_at__gt=timezone.now()
            ).exists()

            if not valid_verification:
                return "Valid step-up verification required"

        elif new_state == 'published':
            # Must be in stepup_verified state and have valid verification
            if self.social_job.state != 'stepup_verified':
                return "Job must be step-up verified before publishing"

            # Check if step-up verification is still valid
            verification = StepUpVerification.objects.filter(
                social_job=self.social_job,
                is_valid=True,
                expires_at__gt=timezone.now()
            ).first()

            if not verification:
                return "Step-up verification has expired"

        return None

    def _on_transition_to_brand_review(self, user: User, notes: str):
        """Handle transition to brand review."""
        # Create review request if not exists
        SocialJobReview.objects.get_or_create(
            social_job=self.social_job,
            review_type='brand_review',
            defaults={
                'reviewer': user,  # This should be assigned to actual reviewer
                'status': 'pending'
            }
        )

    def _on_transition_to_compliance_review(self, user: User, notes: str):
        """Handle transition to compliance review."""
        # Create review request if not exists
        SocialJobReview.objects.get_or_create(
            social_job=self.social_job,
            review_type='compliance_review',
            defaults={
                'reviewer': user,  # This should be assigned to actual reviewer
                'status': 'pending'
            }
        )

    def _on_transition_to_approved(self, user: User, notes: str):
        """Handle transition to approved."""
        # Create approval request for publishing
        workflow = ApprovalWorkflow.objects.filter(is_active=True).first()
        if workflow:
            ApprovalRequest.objects.create(
                social_job=self.social_job,
                workflow=workflow,
                approval_type='final_approval',
                required_approvers=self._get_required_approvers(workflow, self.social_job.risk_score)
            )

    def _on_transition_to_stepup_verified(self, user: User, notes: str):
        """Handle transition to step-up verified."""
        # Mark the verification as used
        verification = StepUpVerification.objects.filter(
            social_job=self.social_job,
            is_valid=True,
            expires_at__gt=timezone.now()
        ).first()

        if verification:
            verification.is_valid = False  # One-time use
            verification.save()

    def _on_transition_to_published(self, user: User, notes: str):
        """Handle transition to published."""
        self.social_job.published_at = timezone.now()
        self.social_job.published_by = user
        self.social_job.save()

    def _on_transition_to_failed(self, user: User, notes: str):
        """Handle transition to failed."""
        # Could trigger retry logic or notifications
        pass

    def _on_transition_to_rolled_back(self, user: User, notes: str):
        """Handle transition to rolled back."""
        # This would trigger platform deletion attempts
        pass

    def _get_required_approvers(self, workflow: ApprovalWorkflow, risk_score: int) -> List[str]:
        """Get list of required approvers based on risk score."""
        approval_config = workflow.get_required_approvals(risk_score)
        return approval_config.get('roles', [])

    def _create_audit_event(self, event_type: str, actor: User,
                           old_values: Dict, new_values: Dict,
                           event_data: Dict, category: str):
        """Create an audit event for the transition."""
        AuditEvent.create_event(
            event_type=event_type,
            actor=actor,
            social_job=self.social_job,
            old_values=old_values,
            new_values=new_values,
            event_data=event_data,
            category=category,
            risk_score_at_event=self.social_job.risk_score
        )

    @classmethod
    def get_transition_options(cls, current_state: str) -> List[str]:
        """Get list of valid next states from current state."""
        return cls.STATE_TRANSITIONS.get(current_state, [])

    @classmethod
    def is_terminal_state(cls, state: str) -> bool:
        """Check if a state is terminal (no further transitions)."""
        return len(cls.STATE_TRANSITIONS.get(state, [])) == 0

    @classmethod
    def requires_stepup(cls, state: str) -> bool:
        """Check if a state requires step-up verification."""
        return state in cls.STEPUP_REQUIRED_STATES

    @classmethod
    def can_publish_from(cls, state: str) -> bool:
        """Check if publishing is allowed from this state."""
        return state in cls.PUBLISHABLE_STATES
