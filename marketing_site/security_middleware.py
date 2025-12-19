from django.utils.deprecation import MiddlewareMixin
from django.conf import settings


class SecurityHeadersMiddleware(MiddlewareMixin):
    """Add security headers: HSTS, CSP, X-Frame-Options, Referrer-Policy."""

    def process_response(self, request, response):
        # HSTS
        if getattr(settings, "SECURE_HSTS_SECONDS", 0):
            value = f"max-age={settings.SECURE_HSTS_SECONDS}; includeSubDomains"
            if getattr(settings, "SECURE_HSTS_PRELOAD", False):
                value += "; preload"
            response["Strict-Transport-Security"] = value

        # X-Frame-Options
        response["X-Frame-Options"] = getattr(settings, "X_FRAME_OPTIONS", "DENY")

        # Referrer-Policy
        response["Referrer-Policy"] = getattr(settings, "REFERRER_POLICY", "strict-origin-when-cross-origin")

        # Content-Security-Policy
        csp = getattr(settings, "CONTENT_SECURITY_POLICY", None)
        if csp:
            response["Content-Security-Policy"] = csp

        return response


