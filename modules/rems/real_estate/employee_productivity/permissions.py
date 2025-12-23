from rest_framework.permissions import BasePermission


class Admin1Or2Permission(BasePermission):
    """
    Only allow Admin 1 and Admin 2 roles to access.
    Assumes roles are defined in user model or groups.
    """
    def has_permission(self, request, view):
        user = request.user
        # Assuming roles are stored in user.groups or custom field
        # In real implementation, check against shared_rbac
        allowed_roles = ['Admin1', 'Admin2']
        return any(group.name in allowed_roles for group in user.groups.all())
