"""
Approval Workflow Engine for AI actions.
Manages approval processes for high-risk AI actions.
"""

import logging
from typing import List, Dict, Any
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import ProposedAction, Approval, AITaskTier

User = get_user_model()
logger = logging.getLogger(__name__)


class ApprovalEngine:
    """Engine for managing AI action approval workflows."""

    def start_approval_workflow(self, proposal: ProposedAction) -> None:
        """Start the approval workflow for a proposed action."""
        if proposal.tier == AITaskTier.TIER_3:
            self._start_tier3_approval(proposal)
        elif proposal.tier == AITaskTier.TIER_2:
            self._start_tier2_approval(proposal)
        else:
            # Tier 1 doesn't need approval
            pass

    def _start_tier2_approval(self, proposal: ProposedAction) -> None:
        """Start user confirmation for Tier 2."""
        # Create user confirmation approval
        Approval.objects.create(
            proposed_action=proposal,
            approver=proposal.user,
            approval_type='user_confirm',
            status='pending'
        )

    def _start_tier3_approval(self, proposal: ProposedAction) -> None:
        """Start admin approval for Tier 3."""
        # Get admin users (placeholder - implement based on roles)
        admin_users = self._get_admin_approvers()

        if not admin_users:
            raise ValidationError("No admin approvers available")

        # Create admin approvals
        for admin in admin_users:
            Approval.objects.create(
                proposed_action=proposal,
                approver=admin,
                approval_type='admin_approve',
                status='pending'
            )

        # For dual control, might need additional logic
        # e.g., require approval from both Admin 1 and Admin 2

    def approve_action(self, approval_id: str, approver: User,
                      status: str, reason: str = "") -> bool:
        """
        Process an approval decision.

        Returns True if action can proceed, False otherwise.
        """
        try:
            approval = Approval.objects.get(id=approval_id, approver=approver)
        except Approval.DoesNotExist:
            raise ValidationError("Approval not found or not authorized")

        if approval.status != 'pending':
            raise ValidationError("Approval already processed")

        approval.status = status
        approval.reason = reason
        approval.approved_at = timezone.now()
        approval.save()

        # Check if all required approvals are obtained
        proposal = approval.proposed_action
        if self._check_approval_complete(proposal):
            proposal.status = 'approved' if status == 'approved' else 'rejected'
            proposal.save()
            return status == 'approved'

        return False

    def _check_approval_complete(self, proposal: ProposedAction) -> bool:
        """Check if proposal has all required approvals."""
        approvals = proposal.approvals.all()

        if proposal.tier == AITaskTier.TIER_2:
            # User confirmation required
            return approvals.filter(approval_type='user_confirm', status='approved').exists()

        elif proposal.tier == AITaskTier.TIER_3:
            # Admin approval required
            admin_approvals = approvals.filter(approval_type='admin_approve')
            approved_count = admin_approvals.filter(status='approved').count()
            total_count = admin_approvals.count()

            # For dual control, require all admins to approve
            return approved_count == total_count and total_count > 0

        return False

    def _get_admin_approvers(self) -> List[User]:
        """Get list of admin approvers."""
        # Placeholder - implement based on roles/scopes
        # e.g., users with 'admin' role and specific scopes
        return User.objects.filter(groups__name='Admin').distinct()

    def get_pending_approvals(self, user: User) -> List[ProposedAction]:
        """Get pending approvals for a user."""
        return ProposedAction.objects.filter(
            approvals__approver=user,
            approvals__status='pending'
        ).distinct()

    def send_approval_notifications(self, proposal: ProposedAction) -> None:
        """Send notifications for approval requests."""
        # Placeholder - implement notification logic
        # e.g., email, in-app notifications
        logger.info(f"Sending approval notifications for proposal {proposal.id}")

    def trigger_webhook(self, event_type: str, data: Dict[str, Any]) -> None:
        """Trigger webhook events for approval outcomes."""
        # Placeholder - implement webhook delivery
        logger.info(f"Triggering webhook {event_type}: {data}")
