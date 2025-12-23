"""Middleware for RBAC token revocation checks."""
from django.http import JsonResponse
from rest_framework_simplejwt.tokens import AccessToken, TokenError

# Try to import RevokedToken from integration layer, fallback to None if not available
try:
    from integration_layer.core.models import RevokedToken
except ImportError:
    try:
        from core.models import RevokedToken
    except ImportError:
        RevokedToken = None


class TokenRevocationMiddleware:
    """
    Reject requests whose JWT jti is revoked.
    Assumes Authorization: Bearer <token> header.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Skip token revocation check if RevokedToken model is not available
        if RevokedToken is None:
            return self.get_response(request)
            
        auth = request.META.get("HTTP_AUTHORIZATION", "")
        if auth.startswith("Bearer "):
            raw = auth.split(" ", 1)[1].strip()
            try:
                token = AccessToken(raw)
                jti = token.get("jti")
                if jti and RevokedToken.objects.filter(jti=jti).exists():
                    return JsonResponse({"detail": "Token revoked"}, status=401)
            except TokenError:
                return JsonResponse({"detail": "Invalid token"}, status=401)
            except Exception:
                # Fail closed on unexpected errors to avoid silent bypass
                return JsonResponse({"detail": "Token check failed"}, status=401)

        return self.get_response(request)
