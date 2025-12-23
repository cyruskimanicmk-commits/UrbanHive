"""
Django permissions integration for Social Publishing Service.
"""
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from django.db import models
from .rbac_roles import SocialPublishingPermission, RBACManager


class SocialPublishingPermissionManager:
    """Manager for creating and managing social publishing permissions in Django."""

    @staticmethod
    def create_permissions():
        """Create Django permissions for social publishing."""
        # Get or create content type for our app
        content_type, created = ContentType.objects.get_or_create(
            app_label='social_publishing',
            model='socialjob',  # Use SocialJob as the representative model
            defaults={'name': 'Social Publishing'}
        )

        permissions_to_create = []
        for perm in SocialPublishingPermission:
            permissions_to_create.append(
                Permission(
                    codename=perm.value.replace('.', '_'),
                    name=f"Can {perm.value}",
                    content_type=content_type
                )
            )

        # Bulk create permissions
        Permission.objects.bulk_create(
            permissions_to_create,
            ignore_conflicts=True
        )

    @staticmethod
    def get_django_permission(perm: SocialPublishingPermission) -> Permission:
        """Get the Django permission object for a SocialPublishingPermission."""
        return Permission.objects.get(
            codename=perm.value.replace('.', '_'),
            content_type__app_label='social_publishing'
        )


class SocialPublishingBackend:
    """
    Custom Django authentication backend for social publishing permissions.
    This integrates with the RBAC system.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        # Not implementing authentication here
        return None

    def get_user(self, user_id):
        # Not implementing user retrieval here
        return None

    def has_perm(self, user, perm, obj=None):
        """Check if user has the given permission."""
        if not isinstance(perm, str):
            return False

        # Convert Django permission format to our enum
        try:
            perm_enum = SocialPublishingPermission(perm.replace('_', '.'))
            return RBACManager.has_permission(user, perm_enum, obj)
        except ValueError:
            return False

    def has_module_perms(self, user, app_label):
        """Check if user has any permissions for the given app."""
        if app_label == 'social_publishing':
            return bool(RBACManager.get_user_permissions(user))
        return False

    def get_user_permissions(self, user, obj=None):
        """Get all permissions for the user."""
        perms = RBACManager.get_user_permissions(user)
        return {perm.value.replace('.', '_') for perm in perms}

    def get_group_permissions(self, user, obj=None):
        """Get permissions from user's groups."""
        # We don't use Django groups for our RBAC system
        return set()

    def get_all_permissions(self, user, obj=None):
        """Get all permissions for the user."""
        return self.get_user_permissions(user, obj).union(
            self.get_group_permissions(user, obj)
        )


# Permission checking decorators
def requires_permission(permission: SocialPublishingPermission):
    """Decorator to require a specific permission."""
    def decorator(func):
        def wrapper(request, *args, **kwargs):
            if not RBACManager.has_permission(request.user, permission):
                from django.core.exceptions import PermissionDenied
                raise PermissionDenied(f"Permission required: {permission.value}")
            return func(request, *args, **kwargs)
        return wrapper
    return decorator


def requires_any_permission(permissions: list[SocialPublishingPermission]):
    """Decorator to require any of the specified permissions."""
    def decorator(func):
        def wrapper(request, *args, **kwargs):
            if not RBACManager.has_any_permission(request.user, permissions):
                from django.core.exceptions import PermissionDenied
                perm_names = [p.value for p in permissions]
                raise PermissionDenied(f"One of these permissions required: {perm_names}")
            return func(request, *args, **kwargs)
        return wrapper
    return decorator


def requires_dual_admin(permission: SocialPublishingPermission):
    """Decorator to require dual admin approval for sensitive operations."""
    def decorator(func):
        def wrapper(request, *args, **kwargs):
            if RBACManager.require_dual_admin(permission):
                # This would implement dual admin verification
                # For now, just check if user can bypass
                if not RBACManager.can_bypass_approval(request.user, permission):
                    from django.core.exceptions import PermissionDenied
                    raise PermissionDenied(f"Dual admin approval required for: {permission.value}")
            return func(request, *args, **kwargs)
        return wrapper
    return decorator
