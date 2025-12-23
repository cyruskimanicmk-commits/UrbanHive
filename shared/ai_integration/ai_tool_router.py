"""
AI Tool Router for delegation and approval system.
Handles tool calls from AI assistants, enforces RBAC, and routes to appropriate handlers.
"""

import logging
from typing import Dict, Any, Optional
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.utils import timezone

from .models import AITaskCatalog, DelegationPolicy, ProposedAction, AIActionLedger
from .permissions import check_ai_permissions
from .ledger_writer import LedgerWriter

User = get_user_model()
logger = logging.getLogger(__name__)


class AIToolRouter:
    """Routes AI tool calls with approval and delegation checks."""

    def __init__(self, user: User):
        self.user = user
        self.ledger_writer = LedgerWriter()

    def call_tool(self, tool_name: str, parameters: Dict[str, Any],
                  delegation_policy_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Execute an AI tool call with all checks.

        Args:
            tool_name: Name of the tool to call
            parameters: Tool parameters
            delegation_policy_id: Optional delegation policy

        Returns:
            Tool execution result

        Raises:
            PermissionDenied: If user lacks permissions
        """
        # Get task catalog entry
        try:
            task = AITaskCatalog.objects.get(name=tool_name, enabled=True)
        except AITaskCatalog.DoesNotExist:
            raise PermissionDenied(f"Tool '{tool_name}' not found or disabled")

        # Check delegation policy
        delegation = None
        if delegation_policy_id:
            try:
                delegation = DelegationPolicy.objects.get(
                    id=delegation_policy_id,
                    user=self.user,
                    enabled=True,
                    effective_from__lte=timezone.now(),
                    effective_to__gte=timezone.now()
                )
            except DelegationPolicy.DoesNotExist:
                raise PermissionDenied("Invalid delegation policy")

        # Check permissions
        if not check_ai_permissions(self.user, task, delegation):
            raise PermissionDenied(f"Insufficient permissions for tool '{tool_name}'")

        # Handle based on tier
        if task.tier == 'tier_1':
            return self._execute_tier1(task, parameters)
        elif task.tier == 'tier_2':
            return self._handle_tier2_proposal(task, parameters, delegation)
        elif task.tier == 'tier_3':
            return self._handle_tier3_proposal(task, parameters, delegation)
        else:
            raise PermissionDenied(f"Unknown tier: {task.tier}")

    def _execute_tier1(self, task: AITaskCatalog, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Execute Tier 1 tool directly."""
        result = self._call_integration_api(task, parameters)

        # Log to ledger
        self.ledger_writer.log_execution(
            user=self.user,
            task_catalog=task,
            action_executed=True,
            api_calls_made=[{'tool': task.name, 'params': parameters}],
            before_values={},
            after_values=result
        )

        return result

    def _handle_tier2_proposal(self, task: AITaskCatalog, parameters: Dict[str, Any],
                              delegation: Optional[DelegationPolicy]) -> Dict[str, Any]:
        """Create proposal for Tier 2 action."""
        proposal = ProposedAction.objects.create(
            user=self.user,
            task_catalog=task,
            action_type=task.name,
            description=f"AI proposed {task.name}",
            proposed_changes=parameters,
            tier=task.tier,
            delegation_policy=delegation,
            status='draft'
        )

        # Log proposal to ledger
        self.ledger_writer.log_proposal(proposal)

        return {
            'proposal_id': str(proposal.id),
            'status': 'pending_user_confirmation',
            'message': 'Please confirm this action in the UI'
        }

    def _handle_tier3_proposal(self, task: AITaskCatalog, parameters: Dict[str, Any],
                              delegation: Optional[DelegationPolicy]) -> Dict[str, Any]:
        """Create proposal for Tier 3 action requiring admin approval."""
        proposal = ProposedAction.objects.create(
            user=self.user,
            task_catalog=task,
            action_type=task.name,
            description=f"AI proposed {task.name} - requires admin approval",
            proposed_changes=parameters,
            tier=task.tier,
            delegation_policy=delegation,
            status='submitted'
        )

        # Trigger approval workflow
        from .approval_engine import ApprovalEngine
        ApprovalEngine().start_approval_workflow(proposal)

        # Log proposal to ledger
        self.ledger_writer.log_proposal(proposal)

        return {
            'proposal_id': str(proposal.id),
            'status': 'pending_admin_approval',
            'message': 'Action submitted for admin approval'
        }

    def _call_integration_api(self, task: AITaskCatalog, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """Call the appropriate integration layer API."""
        # Placeholder - implement actual API calls
        # This would route to specific API endpoints based on task
        logger.info(f"Calling integration API for {task.name} with params {parameters}")
        return {'status': 'success', 'data': 'placeholder_result'}
