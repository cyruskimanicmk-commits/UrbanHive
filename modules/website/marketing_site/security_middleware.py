from django.utils.deprecation import MiddlewareMixin
from django.conf import settings
from django.core import signing
from django.http import JsonResponse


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


class StepUpAndDevicePostureMiddleware(MiddlewareMixin):
    """
    Enforce step-up verification for sensitive actions and basic device posture
    requirements for finance endpoints. Uses signed tokens from step-up and
    device posture endpoints for verification.
    """

    def process_request(self, request):
        path = request.path or ""

        # Device posture: block finance endpoints if untrusted device
        finance_prefixes = getattr(settings, "FINANCE_PROTECTED_PATH_PREFIXES", [])
        if any(path.startswith(prefix) for prefix in finance_prefixes):
            device_trust = request.headers.get("X-Device-Trust")
            device_token = request.headers.get("X-Device-Trust-Token")
            if not self._verify_signed_token(device_token, "device_trust"):
                return JsonResponse(
                    {"error": "Device posture required for finance actions"},
                    status=401,
                )

        # Step-up MFA: require header flag on sensitive operations
        step_up_prefixes = getattr(settings, "STEP_UP_PROTECTED_PATH_PREFIXES", [])
        if any(path.startswith(prefix) for prefix in step_up_prefixes):
            step_up_token = request.headers.get("X-Step-Up-Token")
            if not self._verify_signed_token(step_up_token, "step_up"):
                return JsonResponse(
                    {"error": "Step-up verification required"},
                    status=401,
                )

        return None

    def _verify_signed_token(self, token_value: str, purpose: str) -> bool:
        if not token_value:
            return False
        signer = signing.TimestampSigner(salt=f"{purpose}-token")
        max_age = getattr(settings, "STEP_UP_TOKEN_MAX_AGE_SECONDS", 300)
        try:
            signer.unsign(token_value, max_age=max_age)
            return True
        except Exception:
            return False


class AbacSodMiddleware(MiddlewareMixin):
    """
    Optional ABAC and SoD enforcement based on request headers and path prefixes.
    Defaults to no-op if no rules are configured.
    """

    def process_request(self, request):
        path = request.path or ""
        self._enforce_abac(request, path)
        self._enforce_sod(request, path)
        return None

    def _enforce_abac(self, request, path: str):
        rules = getattr(settings, "ABAC_RULES", [])
        if not rules:
            return
        for rule in rules:
            prefix = rule.get("prefix")
            required = rule.get("required_attributes", [])
            if not prefix or not required:
                continue
            if path.startswith(prefix):
                missing = []
                for attr in required:
                    header_name = f"HTTP_X_ATTR_{attr.upper().replace('-', '_')}"
                    if not request.META.get(header_name):
                        missing.append(attr)
                if missing:
                    return JsonResponse(
                        {"error": "ABAC attributes missing", "missing": missing},
                        status=403,
                    )

    def _enforce_sod(self, request, path: str):
        rules = getattr(settings, "SOD_RULES", [])
        if not rules:
            return
        roles_header = request.META.get("HTTP_X_USER_ROLES", "")
        roles = {r.strip() for r in roles_header.split(",") if r.strip()}
        for rule in rules:
            prefix = rule.get("prefix")
            conflict = rule.get("conflicting_roles", [])
            if not prefix or len(conflict) != 2:
                continue
            if path.startswith(prefix):
                if conflict[0] in roles and conflict[1] in roles:
                    return JsonResponse(
                        {"error": "Segregation of duties violation"},
                        status=403,
                    )


