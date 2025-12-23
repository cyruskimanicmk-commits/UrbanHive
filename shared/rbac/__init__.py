"""
Shared RBAC Module
Provides role-based access control functionality.
"""
from .decorators import require_permission, step_up_required, permission_required
from .permissions import has_permission
# Note: TokenRevocationMiddleware is not imported here to avoid AppRegistryNotReady errors
# Import it directly when needed: from shared.rbac.middleware import TokenRevocationMiddleware

# Alias for compatibility
check_permission = has_permission

__all__ = [
    'require_permission',
    'step_up_required',
    'permission_required',
    'has_permission',
    'check_permission',
]

