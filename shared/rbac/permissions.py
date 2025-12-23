from django.conf import settings
from django.contrib.auth import get_user_model


def has_permission(user, permission, scope=None):
    # Check Django permissions
    if not user.has_perm(permission):
        return False
    
    # Check scopes if provided
    if scope:
        if hasattr(scope, 'id'):  # Assume scope is a model instance
            from core.models.location import County
            from properties.models import Project
            if isinstance(scope, County):
                return user.county_scope.filter(id=scope.id).exists()
            elif isinstance(scope, Project):
                return user.project_scope.filter(id=scope.id).exists()
        else:
            # Assume scope is a string, check groups
            return user.groups.filter(name=scope).exists()
    
    return True
