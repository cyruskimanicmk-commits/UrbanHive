"""
WebSocket middleware for authentication.
"""
from channels.middleware import BaseMiddleware
from channels.auth import AuthMiddlewareStack
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from urllib.parse import parse_qs

User = get_user_model()


class JWTAuthMiddleware(BaseMiddleware):
    """
    Middleware to authenticate WebSocket connections using JWT tokens.
    
    Token can be provided via:
    1. Query string: ?token=JWT_TOKEN
    2. Subprotocol header (not standard, but possible)
    """
    
    async def __call__(self, scope, receive, send):
        """
        Authenticate user from JWT token in query string.
        """
        # Extract token from query string
        query_string = scope.get("query_string", b"").decode()
        query_params = parse_qs(query_string)
        token = query_params.get("token", [None])[0]
        
        if token:
            try:
                from rest_framework_simplejwt.tokens import AccessToken
                from rest_framework_simplejwt.exceptions import InvalidToken
                
                # Validate token
                access_token = AccessToken(token)
                user_id = access_token["user_id"]
                
                # Get user from database
                scope["user"] = await database_sync_to_async(User.objects.get)(id=user_id)
                
            except (InvalidToken, User.DoesNotExist, KeyError) as e:
                # Invalid token or user not found
                scope["user"] = AnonymousUser()
        else:
            # No token provided
            scope["user"] = AnonymousUser()
        
        return await super().__call__(scope, receive, send)


def JWTAuthMiddlewareStack(inner):
    """Stack JWT auth middleware with Channels auth."""
    return JWTAuthMiddleware(AuthMiddlewareStack(inner))

