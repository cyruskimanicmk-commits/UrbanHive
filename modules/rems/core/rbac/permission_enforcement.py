"""
Enhanced Permission Enforcement with Audit Logging and Approval Workflow Integration.

This module provides decorators, middleware, and utilities for enforcing permissions
with comprehensive audit trails and governance controls.
"""
import functools
import logging
from typing import Callable, Optional, Set, List
from datetime import datetime
from django.core.exceptions import PermissionDenied
from django.http import JsonResponse
from rest_framework.exceptions import PermissionDenied as DRFPermissionDenied

logger = logging.getLogger(__name__)


# ============================================================================
# PERMISSION CHECKER
# ============================================================================

class PermissionChecker:
    """
    Enhanced permission checking with data scope and approval workflow support.
    """
    
    @staticmethod
    def check_permission(user, permission: str, raise_exception: bool = True) -> bool:
        """
        Check if user has permission.
        
        Args:
            user: User object
            permission: Permission codename
            raise_exception: Whether to raise exception on failure
        
        Returns:
            bool: True if user has permission
        
        Raises:
            PermissionDenied: If user lacks permission and raise_exception=True
        """
        from integration_layer.core.permissions.rbac import has_permission
        
        if not user or not user.is_authenticated:
            if raise_exception:
                raise DRFPermissionDenied("Authentication required")
            return False
        
        # Superusers have all permissions
        if user.is_superuser:
            return True
        
        # Check permission
        has_perm = has_permission(user, permission)
        
        if not has_perm and raise_exception:
            # Log unauthorized attempt
            PermissionAuditLogger.log_unauthorized_attempt(
                user=user,
                permission=permission,
                resource=None,
                action="permission_check"
            )
            raise DRFPermissionDenied(f"Permission required: {permission}")
        
        return has_perm
    
    @staticmethod
    def check_multiple_permissions(
        user,
        permissions: List[str],
        require_all: bool = True,
        raise_exception: bool = True
    ) -> bool:
        """
        Check if user has multiple permissions.
        
        Args:
            user: User object
            permissions: List of permission codenames
            require_all: If True, require all permissions. If False, require any.
            raise_exception: Whether to raise exception on failure
        """
        results = [
            PermissionChecker.check_permission(user, perm, raise_exception=False)
            for perm in permissions
        ]
        
        has_perms = all(results) if require_all else any(results)
        
        if not has_perms and raise_exception:
            mode = "all" if require_all else "any"
            raise DRFPermissionDenied(f"Required permissions ({mode}): {', '.join(permissions)}")
        
        return has_perms
    
    @staticmethod
    def check_restricted_action(user, action: str, raise_exception: bool = True) -> bool:
        """
        Check if user's role explicitly restricts this action.
        """
        from integration_layer.core.models.user import UserRole
        from core.rbac.role_definitions import RoleRegistry
        
        # Get user's roles
        user_roles = UserRole.objects.filter(user=user).select_related('role')
        
        for user_role in user_roles:
            try:
                role_def = RoleRegistry.get_role(user_role.role.name)
                if role_def.is_restricted(action):
                    if raise_exception:
                        PermissionAuditLogger.log_unauthorized_attempt(
                            user=user,
                            permission=action,
                            resource=None,
                            action="restricted_action"
                        )
                        raise DRFPermissionDenied(f"Action '{action}' is explicitly restricted for your role")
                    return False
            except ValueError:
                # Role not found in definitions
                continue
        
        return True
    
    @staticmethod
    def check_data_scope(user, resource_type: str, resource_id: str) -> bool:
        """
        Check if user has access to resource based on data scope.
        """
        from core.models.rbac import UserDataScope
        
        # Get user's data scopes
        user_scopes = UserDataScope.objects.filter(
            user=user,
            data_scope__scope_type=resource_type,
            data_scope__is_active=True
        ).select_related('data_scope')
        
        # If no scopes defined, allow access (backward compatibility)
        if not user_scopes.exists():
            return True
        
        # Check if resource is in user's scope
        for user_scope in user_scopes:
            if user_scope.data_scope.scope_value == resource_id:
                return True
        
        return False


# ============================================================================
# APPROVAL WORKFLOW ENFORCEMENT
# ============================================================================

class ApprovalRequired(Exception):
    """Exception raised when action requires approval."""
    
    def __init__(self, message: str, approval_request_id: str):
        self.message = message
        self.approval_request_id = approval_request_id
        super().__init__(self.message)


class ApprovalEnforcer:
    """
    Enforces approval workflows for sensitive operations.
    """
    
    @staticmethod
    def check_approval_required(action: str, user, metadata: Optional[dict] = None) -> Optional[str]:
        """
        Check if action requires approval and create approval request if needed.
        
        Returns:
            approval_request_id if approval required, None otherwise
        """
        from core.rbac.governance_framework import GovernancePolicyRegistry, ApprovalWorkflowManager
        
        policy = GovernancePolicyRegistry.get_policy(action)
        
        if not policy or not policy.requires_approval:
            return None
        
        # Check if user has pending approval for this action
        # In production, this would check database
        # For now, create new approval request
        
        workflow_manager = ApprovalWorkflowManager()
        
        reason = metadata.get("reason", "") if metadata else ""
        if policy.requires_reason and not reason:
            raise ValueError(f"Action '{action}' requires a reason")
        
        approval_request = workflow_manager.create_approval_request(
            action=action,
            requested_by=user.email,
            reason=reason,
            metadata=metadata
        )
        
        return approval_request.id
    
    @staticmethod
    def is_action_approved(approval_request_id: str) -> bool:
        """
        Check if approval request has been approved.
        """
        # In production, this would check database
        # For now, return False (requires approval)
        return False


# ============================================================================
# PERMISSION DECORATORS
# ============================================================================

def require_permission(permission: str):
    """
    Decorator to require a specific permission for a view or function.
    
    Usage:
        @require_permission('property.edit')
        def update_property(request, property_id):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Extract request and user
            request = args[0] if args else kwargs.get('request')
            if not request:
                raise ValueError("Could not find request object")
            
            user = request.user
            
            # Check permission
            PermissionChecker.check_permission(user, permission, raise_exception=True)
            
            # Log successful access
            PermissionAuditLogger.log_authorized_access(
                user=user,
                permission=permission,
                resource=func.__name__,
                action="function_call"
            )
            
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


def require_any_permission(*permissions: str):
    """
    Decorator to require any one of multiple permissions.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            request = args[0] if args else kwargs.get('request')
            user = request.user
            
            PermissionChecker.check_multiple_permissions(
                user, list(permissions), require_all=False, raise_exception=True
            )
            
            PermissionAuditLogger.log_authorized_access(
                user=user,
                permission=f"any({', '.join(permissions)})",
                resource=func.__name__,
                action="function_call"
            )
            
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


def require_all_permissions(*permissions: str):
    """
    Decorator to require all specified permissions.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            request = args[0] if args else kwargs.get('request')
            user = request.user
            
            PermissionChecker.check_multiple_permissions(
                user, list(permissions), require_all=True, raise_exception=True
            )
            
            PermissionAuditLogger.log_authorized_access(
                user=user,
                permission=f"all({', '.join(permissions)})",
                resource=func.__name__,
                action="function_call"
            )
            
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


def require_approval(action: str):
    """
    Decorator to enforce approval workflow for sensitive operations.
    
    Usage:
        @require_approval('finance.delete_receipt')
        def delete_receipt(request, receipt_id):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            request = args[0] if args else kwargs.get('request')
            user = request.user
            
            # Extract metadata from request
            metadata = {
                "function": func.__name__,
                "reason": request.data.get("reason", "") if hasattr(request, 'data') else "",
                "kwargs": kwargs
            }
            
            # Check if approval required
            approval_request_id = ApprovalEnforcer.check_approval_required(
                action, user, metadata
            )
            
            if approval_request_id:
                # Check if already approved
                if not ApprovalEnforcer.is_action_approved(approval_request_id):
                    # Log approval required
                    PermissionAuditLogger.log_approval_required(
                        user=user,
                        action=action,
                        approval_request_id=approval_request_id
                    )
                    raise ApprovalRequired(
                        f"Action '{action}' requires approval",
                        approval_request_id
                    )
            
            # Log approved action
            PermissionAuditLogger.log_approved_action(
                user=user,
                action=action,
                approval_request_id=approval_request_id
            )
            
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


def block_if_restricted(action: str):
    """
    Decorator to block actions that are explicitly restricted for user's role.
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            request = args[0] if args else kwargs.get('request')
            user = request.user
            
            # Check if action is restricted
            PermissionChecker.check_restricted_action(user, action, raise_exception=True)
            
            return func(*args, **kwargs)
        
        return wrapper
    return decorator


# ============================================================================
# AUDIT LOGGING
# ============================================================================

class PermissionAuditLogger:
    """
    Comprehensive audit logging for all permission checks and access attempts.
    """
    
    @staticmethod
    def log_authorized_access(user, permission: str, resource: str, action: str):
        """Log successful authorized access."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": "AUTHORIZED_ACCESS",
            "user": user.email,
            "user_id": str(user.id),
            "permission": permission,
            "resource": resource,
            "action": action,
            "status": "SUCCESS"
        }
        
        logger.info(f"[AUTHORIZED] {user.email} accessed {resource} with permission {permission}")
        
        # In production, save to database
        PermissionAuditLogger._save_audit_log(log_entry)
    
    @staticmethod
    def log_unauthorized_attempt(user, permission: str, resource: Optional[str], action: str):
        """Log failed unauthorized access attempt."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": "UNAUTHORIZED_ATTEMPT",
            "user": user.email if user else "anonymous",
            "user_id": str(user.id) if user else None,
            "permission": permission,
            "resource": resource,
            "action": action,
            "status": "DENIED"
        }
        
        logger.warning(f"[UNAUTHORIZED] {user.email if user else 'anonymous'} attempted {action} on {resource} without permission {permission}")
        
        # In production, save to database and trigger security alerts
        PermissionAuditLogger._save_audit_log(log_entry)
    
    @staticmethod
    def log_approval_required(user, action: str, approval_request_id: str):
        """Log when approval is required for an action."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": "APPROVAL_REQUIRED",
            "user": user.email,
            "user_id": str(user.id),
            "action": action,
            "approval_request_id": approval_request_id,
            "status": "PENDING_APPROVAL"
        }
        
        logger.info(f"[APPROVAL_REQUIRED] {user.email} requested {action}, approval ID: {approval_request_id}")
        
        PermissionAuditLogger._save_audit_log(log_entry)
    
    @staticmethod
    def log_approved_action(user, action: str, approval_request_id: Optional[str]):
        """Log execution of approved action."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": "APPROVED_ACTION_EXECUTED",
            "user": user.email,
            "user_id": str(user.id),
            "action": action,
            "approval_request_id": approval_request_id,
            "status": "SUCCESS"
        }
        
        logger.info(f"[APPROVED_ACTION] {user.email} executed approved action {action}")
        
        PermissionAuditLogger._save_audit_log(log_entry)
    
    @staticmethod
    def log_role_assignment(admin_user, target_user, role: str):
        """Log role assignment."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": "ROLE_ASSIGNMENT",
            "admin_user": admin_user.email,
            "admin_user_id": str(admin_user.id),
            "target_user": target_user.email,
            "target_user_id": str(target_user.id),
            "role": role,
            "status": "SUCCESS"
        }
        
        logger.info(f"[ROLE_ASSIGNMENT] {admin_user.email} assigned role {role} to {target_user.email}")
        
        PermissionAuditLogger._save_audit_log(log_entry)
    
    @staticmethod
    def log_role_revocation(admin_user, target_user, role: str):
        """Log role revocation."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": "ROLE_REVOCATION",
            "admin_user": admin_user.email,
            "admin_user_id": str(admin_user.id),
            "target_user": target_user.email,
            "target_user_id": str(target_user.id),
            "role": role,
            "status": "SUCCESS"
        }
        
        logger.warning(f"[ROLE_REVOCATION] {admin_user.email} revoked role {role} from {target_user.email}")
        
        PermissionAuditLogger._save_audit_log(log_entry)
    
    @staticmethod
    def log_permission_modification(admin_user, role: str, permission: str, action: str):
        """Log permission modification."""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "event_type": "PERMISSION_MODIFICATION",
            "admin_user": admin_user.email,
            "admin_user_id": str(admin_user.id),
            "role": role,
            "permission": permission,
            "modification_action": action,  # add or remove
            "status": "SUCCESS"
        }
        
        logger.info(f"[PERMISSION_MOD] {admin_user.email} {action}ed permission {permission} to/from role {role}")
        
        PermissionAuditLogger._save_audit_log(log_entry)
    
    @staticmethod
    def _save_audit_log(log_entry: dict):
        """
        Save audit log to database.
        In production, this would save to AuditLog model.
        """
        # For now, just print for testing
        # In production: AuditLog.objects.create(**log_entry)
        pass


# ============================================================================
# MIDDLEWARE
# ============================================================================

class PermissionAuditMiddleware:
    """
    Middleware to audit all requests for permission compliance.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Log request initiation
        if request.user and request.user.is_authenticated:
            logger.debug(f"Request: {request.method} {request.path} by {request.user.email}")
        
        response = self.get_response(request)
        
        # Log response
        if request.user and request.user.is_authenticated:
            if response.status_code == 403:
                logger.warning(f"Permission denied: {request.method} {request.path} for {request.user.email}")
        
        return response


class ApprovalRequiredException(Exception):
    """Custom exception for approval required."""
    pass


def handle_approval_required_exception(exc, context):
    """
    Exception handler for ApprovalRequired exceptions in DRF.
    """
    if isinstance(exc, ApprovalRequired):
        return JsonResponse({
            "error": "APPROVAL_REQUIRED",
            "message": exc.message,
            "approval_request_id": exc.approval_request_id,
            "next_steps": "Wait for approval or contact an administrator"
        }, status=202)  # 202 Accepted
    
    return None





