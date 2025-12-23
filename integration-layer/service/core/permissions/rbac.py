"""
RBAC permission checking.
"""
from typing import List, Set
from core.models.user import User, Role, Permission


def get_user_permissions(user: User) -> Set[str]:
    """Get all permission codenames for a user."""
    if user.is_superuser:
        # Superusers have all permissions
        return set(Permission.objects.values_list("codename", flat=True))
    
    # Get permissions from roles
    user_roles = UserRole.objects.filter(user=user).select_related("role")
    permissions = set()
    
    for user_role in user_roles:
        role_permissions = user_role.role.permissions.values_list("codename", flat=True)
        permissions.update(role_permissions)
    
    return permissions


def has_permission(user: User, permission_codename: str) -> bool:
    """Check if user has a specific permission."""
    permissions = get_user_permissions(user)
    return permission_codename in permissions


def check_permission(user: User, permission_codename: str) -> None:
    """Check permission and raise exception if not granted."""
    if not has_permission(user, permission_codename):
        from rest_framework.exceptions import PermissionDenied
        raise PermissionDenied(f"Permission required: {permission_codename}")





