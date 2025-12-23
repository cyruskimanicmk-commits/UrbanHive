"""
Action Ledger Writer for AI operations.
Maintains immutable audit ledger of all AI suggestions, executions, and approvals.
"""

import hashlib
import json
import logging
from typing import Dict, Any, Optional
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import ProposedAction, Approval, AIActionLedger

User = get_user_model()
logger = logging.getLogger(__name__)


class LedgerWriter:
    """Handles writing to the AI Action Ledger with immutability."""

    def log_proposal(self, proposal: ProposedAction) -> None:
        """Log a proposal submission."""
        data = self._build_ledger_data(
            user=proposal.user,
            proposed_action=proposal,
            action_executed=False,
            api_calls_made=[],
            before_values={},
            after_values={}
        )
        self._write_entry(data)

    def log_execution(self, user: User, task_catalog, action_executed: bool,
                     api_calls_made: list, before_values: Dict[str, Any],
                     after_values: Dict[str, Any], approval: Optional[Approval] = None,
                     error_message: str = "") -> None:
        """Log an action execution."""
        # Create a dummy proposal if not provided (for direct executions)
        proposal = ProposedAction.objects.create(
            user=user,
            task_catalog=task_catalog,
            action_type=task_catalog.name,
            description=f"Direct execution of {task_catalog.name}",
            proposed_changes={},
            tier=task_catalog.tier,
            status='executed'
        )

        data = self._build_ledger_data(
            user=user,
            proposed_action=proposal,
            approval=approval,
            action_executed=action_executed,
            api_calls_made=api_calls_made,
            before_values=before_values,
            after_values=after_values,
            error_message=error_message
        )
        self._write_entry(data)

    def log_approval(self, approval: Approval) -> None:
        """Log an approval decision."""
        data = self._build_ledger_data(
            user=approval.approver,
            proposed_action=approval.proposed_action,
            approval=approval,
            action_executed=False,
            api_calls_made=[],
            before_values={},
            after_values={}
        )
        self._write_entry(data)

    def _build_ledger_data(self, user: User, proposed_action: ProposedAction,
                          approval: Optional[Approval] = None, action_executed: bool = False,
                          api_calls_made: list = None, before_values: Dict[str, Any] = None,
                          after_values: Dict[str, Any] = None, error_message: str = "") -> Dict[str, Any]:
        """Build the data structure for a ledger entry."""
        data = {
            'user_id': str(user.id) if user else None,
            'proposed_action_id': str(proposed_action.id),
            'approval_id': str(approval.id) if approval else None,
            'action_executed': action_executed,
            'execution_timestamp': timezone.now().isoformat() if action_executed else None,
            'api_calls_made': api_calls_made or [],
            'before_values': before_values or {},
            'after_values': after_values or {},
            'error_message': error_message,
            'timestamp': timezone.now().isoformat(),
        }
        return data

    def _write_entry(self, data: Dict[str, Any]) -> None:
        """Write an entry to the ledger with immutable hash."""
        # Create immutable hash
        data_str = json.dumps(data, sort_keys=True)
        immutable_hash = hashlib.sha256(data_str.encode()).hexdigest()

        # Create ledger entry
        ledger_entry = AIActionLedger.objects.create(
            user_id=data['user_id'],
            proposed_action_id=data['proposed_action_id'],
            approval_id=data['approval_id'],
            action_executed=data['action_executed'],
            execution_timestamp=data.get('execution_timestamp'),
            api_calls_made=data['api_calls_made'],
            before_values=data['before_values'],
            after_values=data['after_values'],
            error_message=data['error_message'],
            immutable_hash=immutable_hash
        )

        logger.info(f"Ledger entry created: {ledger_entry.id}")
        return ledger_entry

    def verify_ledger_integrity(self) -> bool:
        """Verify the integrity of the entire ledger."""
        entries = AIActionLedger.objects.order_by('created_at')
        for entry in entries:
            data = {
                'user_id': str(entry.user.id) if entry.user else None,
                'proposed_action_id': str(entry.proposed_action.id),
                'approval_id': str(entry.approval.id) if entry.approval else None,
                'action_executed': entry.action_executed,
                'execution_timestamp': entry.execution_timestamp.isoformat() if entry.execution_timestamp else None,
                'api_calls_made': entry.api_calls_made,
                'before_values': entry.before_values,
                'after_values': entry.after_values,
                'error_message': entry.error_message,
                'timestamp': entry.created_at.isoformat(),
            }
            data_str = json.dumps(data, sort_keys=True)
            calculated_hash = hashlib.sha256(data_str.encode()).hexdigest()

            if calculated_hash != entry.immutable_hash:
                logger.error(f"Ledger integrity violation for entry {entry.id}")
                return False

        return True

    def export_ledger(self, start_date: Optional[timezone.datetime] = None,
                     end_date: Optional[timezone.datetime] = None) -> list:
        """Export ledger entries for audit."""
        queryset = AIActionLedger.objects.all()
        if start_date:
            queryset = queryset.filter(created_at__gte=start_date)
        if end_date:
            queryset = queryset.filter(created_at__lte=end_date)

        return list(queryset.values(
            'id', 'user_id', 'proposed_action_id', 'approval_id',
            'action_executed', 'execution_timestamp', 'api_calls_made',
            'before_values', 'after_values', 'error_message',
            'immutable_hash', 'created_at'
        ))
