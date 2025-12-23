"""
RBAC Enforcement for AI operations.
Middleware and utilities to enforce role-based access control on AI tool calls.
"""

import logging
from typing import Optional
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest
from django.utils.deprecation import MiddlewareMixin

from .models import AITaskCatalog, DelegationPolicy
from .permissions import has_permission

User = get_user_model()
logger = logging.getLogger(__name__)


class AIActionRBACMiddleware(MiddlewareMixin):
    """Middleware to enforce RBAC on AI-related API calls."""

    def process_view(self, request: HttpRequest, view_func, view_args, view_kwargs):
        """Check RBAC for AI tool calls and proposals."""
        if not hasattr(view_func, 'ai_rbac_required'):
            return None

        user = request.user
        if not user.is_authenticated:
            raise PermissionDenied("Authentication required for AI operations")

        # Check if it's an AI tool call
        tool_name = getattr(view_func, 'ai_tool_name', None)
        if tool_name:
            task = AITaskCatalog.objects.filter(name=tool_name, enabled=True).first()
            if not task:
                raise PermissionDenied(f"AI tool '{tool_name}' not available")

            delegation_id = request.data.get('delegation_policy_id') if hasattr(request, 'data') else None
            delegation = None
            if delegation_id:
                delegation = DelegationPolicy.objects.filter(
                    id=delegation_id,
                    user=user,
                    enabled=True
                ).first()

            if not check_ai_action_permissions(user, task, delegation):
                raise PermissionDenied(f"Insufficient permissions for AI tool '{tool_name}'")

        return None


def check_ai_action_permissions(user: User, task: AITaskCatalog,
                               delegation: Optional[DelegationPolicy] = None) -> bool:
    """
    Check if user has permissions for AI action.

    Args:
        user: The user making the request
        task: The AI task catalog entry
        delegation: Optional delegation policy

    Returns:
        True if permitted, False otherwise
    """
    # Check required permissions from task
    for perm in task.required_permissions:
        if not has_permission(user, perm):
            return False

    # Check delegation constraints
    if delegation:
        if task.tier not in delegation.allowed_tiers:
            return False

        # Check scope constraints (placeholder - implement based on business logic)
        # e.g., check if user's scope matches delegation scope

    return True


def get_permission_basis(user: User, task: AITaskCatalog,
                        delegation: Optional[DelegationPolicy] = None) -> Dict[str, Any]:
    """
    Get the permission basis for an AI action.

    Returns structured info about roles, scopes, and checks.
    """
    roles = user.groups.values_list('name', flat=True)
    permissions = []

    for perm in task.required_permissions:
        has_perm = has_permission(user, perm)
        permissions.append({
            'permission': perm,
            'granted': has_perm
        })

    basis = {
        'user_id': str(user.id),
        'roles': list(roles),
        'permissions': permissions,
        'tier': task.tier,
        'delegation_applied': delegation is not None
    }

    if delegation:
        basis['delegation_policy'] = {
            'id': str(delegation.id),
            'module': delegation.module,
            'allowed_tiers': delegation.allowed_tiers
        }

    return basis
