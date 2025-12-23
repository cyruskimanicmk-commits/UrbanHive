import logging
from typing import Dict, List, Any, Optional
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from shared_rbac.permissions import has_permission
from shared_rbac.decorators import permission_required
from ..models import QueryPlan

User = get_user_model()
logger = logging.getLogger(__name__)


class RBACValidator:
    """
    Validates AI queries against RBAC policies and applies row-level security.
    Ensures users can only access data they are permitted to see.
    """

    # Tool permission mappings
    TOOL_PERMISSIONS = {
        'get_listings': 'ai.listings.read',
        'get_leads': 'ai.leads.read',
        'get_deal_pipeline': 'ai.deals.read',
        'get_receipts': 'ai.finance.receipts.read',
        'get_reconciliation_status': 'ai.finance.reconciliation.read',
        'get_project_profitability': 'ai.finance.profitability.read',
        'get_marketing_insights': 'ai.marketing.insights.read',
        'metrics_query': 'ai.analytics.metrics.read',
        'task_coach': 'ai.tasks.coach',
        'write_proposal': 'ai.write.proposal',
    }

    # Field masking rules by role
    FIELD_MASKING_RULES = {
        'sales_agent': {
            'leads': ['phone', 'email', 'address'],
            'finance': ['all'],  # Mask all finance fields
        },
        'finance_officer': {
            'leads': [],  # No masking for leads
            'finance': [],  # No masking for finance
            'marketing': ['campaign_cost'],  # Mask sensitive marketing costs
        },
        'admin': {
            'leads': [],
            'finance': [],
            'marketing': [],
        },
    }

    def validate_plan(self, query_plan: QueryPlan, user: User) -> Dict[str, Any]:
        """
        Validate entire query plan against user's permissions.

        Args:
            query_plan: The query plan to validate
            user: The user making the request

        Returns:
            Dict with validation result and any violations
        """
        violations = []

        for step in query_plan.plan_steps:
            tool_name = step.get('tool_name')
            required_perm = self.TOOL_PERMISSIONS.get(tool_name)

            if not required_perm:
                violations.append(f"Unknown tool: {tool_name}")
                continue

            if not self._user_has_permission(user, required_perm):
                violations.append(
                    f"Insufficient permissions for {tool_name} (requires {required_perm})"
                )

        return {
            'valid': len(violations) == 0,
            'violations': violations,
            'checked_permissions': [self.TOOL_PERMISSIONS.get(step.get('tool_name'))
                                   for step in query_plan.plan_steps],
        }

    def validate_scopes(self, query_plan: QueryPlan, user: User) -> Dict[str, Any]:
        """
        Validate and apply row-level security scopes.

        Args:
            query_plan: The query plan to scope
            user: The user making the request

        Returns:
            Dict with scope filters to apply
        """
        scope_filters = {}

        # Get user's role and assigned scopes
        user_role = self._get_user_role(user)
        user_scopes = self._get_user_scopes(user)

        for step in query_plan.plan_steps:
            tool_name = step.get('tool_name')
            step_filters = self._get_step_filters(tool_name, user_role, user_scopes)
            if step_filters:
                scope_filters[tool_name] = step_filters

        return {
            'valid': True,  # Scoping doesn't invalidate, just filters
            'filters': scope_filters,
        }

    def get_masking_rules(self, query_plan: QueryPlan, user: User) -> Dict[str, Any]:
        """
        Get field masking rules for the user's role.

        Args:
            query_plan: The query plan being executed
            user: The user making the request

        Returns:
            Dict with masking rules to apply
        """
        user_role = self._get_user_role(user)

        # Get base masking rules for role
        masking_rules = self.FIELD_MASKING_RULES.get(user_role, {}).copy()

        # Apply additional rules based on delegation or context
        # (e.g., more restrictive masking for certain tools)

        return masking_rules

    def _user_has_permission(self, user: User, permission: str) -> bool:
        """
        Check if user has the required permission.

        Args:
            user: The user to check
            permission: The permission string to check

        Returns:
            True if user has permission, False otherwise
        """
        try:
            # Use shared RBAC system
            return has_permission(user, permission)
        except Exception as e:
            logger.error(f"Permission check failed for {user}: {e}")
            return False

    def _get_user_role(self, user: User) -> str:
        """
        Get the primary role for the user.

        Args:
            user: The user to get role for

        Returns:
            String role identifier
        """
        # This would integrate with the actual role system
        # For now, return a default based on user type
        if user.is_superuser:
            return 'admin'
        elif hasattr(user, 'profile') and user.profile:
            return getattr(user.profile, 'role', 'sales_agent')
        else:
            return 'sales_agent'

    def _get_user_scopes(self, user: User) -> Dict[str, Any]:
        """
        Get the row-level security scopes for the user.

        Args:
            user: The user to get scopes for

        Returns:
            Dict with scope filters
        """
        # This would integrate with the actual scope system
        # For now, return basic scopes
        return {
            'projects': [],  # Empty means all, or list of allowed project IDs
            'territories': [],  # Geographic restrictions
            'departments': [],  # Department restrictions
        }

    def _get_step_filters(
        self, tool_name: str, user_role: str, user_scopes: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Get row-level filters to apply for a specific tool and user.

        Args:
            tool_name: The tool being executed
            user_role: The user's role
            user_scopes: The user's assigned scopes

        Returns:
            Dict with filters to apply, or None
        """
        filters = {}

        # Apply project scope filtering
        if tool_name in ['get_listings', 'get_deal_pipeline', 'get_project_profitability']:
            if user_scopes.get('projects'):
                filters['project_id__in'] = user_scopes['projects']

        # Apply territory filtering for location-based data
        if tool_name in ['get_listings', 'get_leads', 'get_deal_pipeline']:
            if user_scopes.get('territories'):
                filters['county__in'] = user_scopes['territories']

        # Apply department filtering for internal data
        if tool_name in ['get_receipts', 'get_reconciliation_status']:
            if user_scopes.get('departments'):
                filters['department__in'] = user_scopes['departments']

        # Role-specific filters
        if user_role == 'sales_agent':
            # Sales agents can only see their assigned leads
            if tool_name == 'get_leads':
                filters['assigned_to'] = 'current_user'
        elif user_role == 'finance_officer':
            # Finance officers see data for their projects only
            if tool_name in ['get_receipts', 'get_reconciliation_status']:
                if user_scopes.get('projects'):
                    filters['project_id__in'] = user_scopes['projects']

        return filters if filters else None

    def validate_write_operation(
        self, operation: str, data: Dict[str, Any], user: User
    ) -> Dict[str, Any]:
        """
        Validate write operations (proposals) against permissions.

        Args:
            operation: The operation type (create, update, delete)
            data: The data being operated on
            user: The user making the request

        Returns:
            Dict with validation result
        """
        violations = []

        # Check basic write permission
        if not self._user_has_permission(user, 'ai.write.proposal'):
            violations.append("No write proposal permission")

        # Check operation-specific permissions
        if operation == 'create':
            if not self._user_has_permission(user, 'ai.write.create'):
                violations.append("No create permission")
        elif operation == 'update':
            if not self._user_has_permission(user, 'ai.write.update'):
                violations.append("No update permission")
        elif operation == 'delete':
            if not self._user_has_permission(user, 'ai.write.delete'):
                violations.append("No delete permission")

        # Check high-risk operations
        if self._is_high_risk_operation(operation, data):
            if not self._user_has_permission(user, 'ai.write.high_risk'):
                violations.append("High-risk operation requires elevated permissions")

        # Check admin-only operations
        if self._is_admin_only_operation(operation, data):
            user_role = self._get_user_role(user)
            if user_role != 'admin':
                violations.append("Admin-only operation")

        return {
            'valid': len(violations) == 0,
            'violations': violations,
            'requires_approval': self._requires_approval(operation, data, user),
            'requires_2fa': self._requires_2fa(operation, data),
        }

    def _is_high_risk_operation(self, operation: str, data: Dict[str, Any]) -> bool:
        """Check if operation is considered high-risk"""
        high_risk_operations = [
            'refund',
            'journal_posting',
            'inventory_state_transition',
            'permission_edit',
            'token_rotation',
        ]

        operation_type = data.get('operation_type', '')
        return operation_type in high_risk_operations

    def _is_admin_only_operation(self, operation: str, data: Dict[str, Any]) -> bool:
        """Check if operation requires admin privileges"""
        admin_only_operations = [
            'user_role_change',
            'system_configuration',
            'bulk_data_operation',
        ]

        operation_type = data.get('operation_type', '')
        return operation_type in admin_only_operations

    def _requires_approval(self, operation: str, data: Dict[str, Any], user: User) -> bool:
        """Check if operation requires approval workflow"""
        # All write operations require approval by default
        if operation in ['create', 'update', 'delete']:
            return True

        # High-risk operations always require approval
        if self._is_high_risk_operation(operation, data):
            return True

        # Admin operations require approval
        if self._is_admin_only_operation(operation, data):
            return True

        return False

    def _requires_2fa(self, operation: str, data: Dict[str, Any]) -> bool:
        """Check if operation requires step-up 2FA"""
        # Sensitive financial operations
        if data.get('operation_type') in ['refund', 'journal_posting']:
            return True

        # Reconciliation operations
        if data.get('operation_type') in ['reconciliation_adjustment']:
            return True

        # Employee-level data access
        if data.get('data_sensitivity') == 'employee':
            return True

        return False
