from functools import wraps
from django.core.exceptions import PermissionDenied
from .permissions import has_permission


def require_permission(permission, scope=None):
    """Decorator to require a specific permission."""
    def decorator(func):
        @wraps(func)
        def wrapper(request, *args, **kwargs):
            if not has_permission(request.user, permission, scope):
                raise PermissionDenied()
            return func(request, *args, **kwargs)
        return wrapper
    return decorator


def permission_required(permission, scope=None):
    """Alias for require_permission for compatibility."""
    return require_permission(permission, scope)


def step_up_required(func):
    """Decorator to require step-up authentication for sensitive operations."""
    @wraps(func)
    def wrapper(request, *args, **kwargs):
        # Check for step-up token in header
        step_up_token = request.META.get('HTTP_X_STEP_UP_TOKEN')
        if not step_up_token:
            from rest_framework.response import Response
            from rest_framework import status
            return Response(
                {"detail": "Step-up authentication required"},
                status=status.HTTP_403_FORBIDDEN
            )
        # TODO: Validate step-up token
        return func(request, *args, **kwargs)
    return wrapper
