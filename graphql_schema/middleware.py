"""
GraphQL middleware for authentication.
"""
from django.contrib.auth import get_user_model
from graphql import GraphQLError

User = get_user_model()


class AuthenticationMiddleware:
    """
    GraphQL middleware to add authentication context.
    
    Checks for JWT token in Authorization header and sets user context.
    """
    
    def resolve(self, next, root, info, **args):
        """
        Resolve function that adds user to context.
        """
        request = info.context
        
        # Try to get user from request (set by DRF JWT authentication if used)
        if hasattr(request, "user") and request.user.is_authenticated:
            info.context.user = request.user
            return next(root, info, **args)
        
        # Check Authorization header for JWT token
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        if auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            try:
                from rest_framework_simplejwt.tokens import AccessToken
                access_token = AccessToken(token)
                user_id = access_token["user_id"]
                user = User.objects.get(id=user_id)
                info.context.user = user
            except Exception:
                info.context.user = None
        else:
            info.context.user = None
        
        return next(root, info, **args)

