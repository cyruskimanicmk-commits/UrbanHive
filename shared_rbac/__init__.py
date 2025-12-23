"""
Shared RBAC Package
Re-exports from shared.rbac for backward compatibility and consistent imports.
"""
# Re-export all from shared.rbac
from shared.rbac.decorators import (
    require_permission,
    step_up_required,
    permission_required,
)
from shared.rbac.permissions import has_permission
# check_permission is an alias for has_permission (defined in shared.rbac.__init__)
# We define it here to avoid circular imports
check_permission = has_permission

# Note: TokenRevocationMiddleware is not imported here to avoid AppRegistryNotReady errors
# Import it directly from shared.rbac.middleware when needed:
# from shared.rbac.middleware import TokenRevocationMiddleware

__all__ = [
    'require_permission',
    'step_up_required',
    'permission_required',
    'has_permission',
    'check_permission',
]

