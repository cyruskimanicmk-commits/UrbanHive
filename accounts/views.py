import logging
import hmac
import hashlib
import uuid

import pyotp
from django.conf import settings
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from rest_framework.response import Response
from rest_framework_simplejwt.exceptions import TokenError as JWTTokenError, TokenBackendError
from rest_framework_simplejwt.tokens import RefreshToken, TokenError
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from django.contrib.auth import get_user_model
from marketing_site.throttling import AuthRateThrottle, AnonAuthRateThrottle
from .serializers import LoginSerializer, UserSerializer, UserRegistrationSerializer
from .models import AuditEvent, SessionFamily

User = get_user_model()
logger = logging.getLogger(__name__)


def _get_device_id(request):
    """
    Extract a device identifier from headers. This is a simple binding to help
    detect token reuse across devices. Clients should send X-Device-ID.
    """
    device_id = request.headers.get("X-Device-ID")
    if not device_id:
        return None
    return device_id.strip()


def _issue_tokens_for_user(user, device_id: str, family_id: str | None = None):
    """
    Issue refresh/access pair with device binding claim to allow rotation checks.
    """
    refresh = RefreshToken.for_user(user)
    family = family_id or uuid.uuid4().hex
    refresh["fam"] = family
    if device_id:
        refresh["device_id"] = device_id
    SessionFamily.objects.get_or_create(family_id=family, defaults={"user": user})
    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
        "family_id": family,
    }


def _blacklist_token_str(token_str: str):
    try:
        t = RefreshToken(token_str)
        t.blacklist()
    except Exception:
        logger.warning("Failed to blacklist token", exc_info=True)


def _verify_totp(user, code: str) -> bool:
    if not user.totp_secret:
        return False
    try:
        totp = pyotp.TOTP(user.totp_secret)
        ok = totp.verify(code, valid_window=1)
        if not ok:
            logger.info("totp_verify_failed", extra={"user_id": user.id})
        return ok
    except Exception:
        logger.warning("TOTP verification failed", exc_info=True)
        return False


def _generate_totp_secret():
    return pyotp.random_base32()


def _provisioning_uri(user, secret: str):
    issuer = getattr(settings, "TOTP_ISSUER", "UrbanHive")
    return pyotp.totp.TOTP(secret).provisioning_uri(name=user.email, issuer_name=issuer)


def _sign_token(purpose: str, max_age: int = None):
    from django.core import signing

    signer = signing.TimestampSigner(salt=f"{purpose}-token")
    token = signer.sign("ok")
    ttl = max_age or getattr(settings, "STEP_UP_TOKEN_MAX_AGE_SECONDS", 300)
    return token, ttl


def _is_blacklisted(refresh_token_obj: RefreshToken) -> bool:
    try:
        return BlacklistedToken.objects.filter(token__jti=str(refresh_token_obj["jti"])).exists()
    except Exception:
        return False


def _client_meta(request):
    return {
        "ip": request.META.get("REMOTE_ADDR"),
        "ua": request.META.get("HTTP_USER_AGENT", ""),
    }


def _audit(user, action: str, device_id: str = "", metadata: dict | None = None, request=None):
    md = metadata or {}
    ip = request.META.get("REMOTE_ADDR") if request else None
    ua = request.META.get("HTTP_USER_AGENT", "") if request else ""
    try:
        AuditEvent.objects.create(
            user=user if user and getattr(user, "id", None) else None,
            action=action,
            ip_address=ip,
            user_agent=ua,
            device_id=device_id or "",
            metadata=md,
        )
    except Exception:
        logger.warning("audit_write_failed", exc_info=True)


def _verify_device_attestation(device_id: str, attestation_sig: str, user_agent: str = "") -> bool:
    """
    Verify device attestation using a shared secret HMAC over device_id + user_agent.
    This is a lightweight guard; replace with real EDR/MDM attestation when available.
    """
    secret = getattr(settings, "DEVICE_POSTURE_SHARED_SECRET", None)
    if not secret:
        return False
    if not device_id or not attestation_sig:
        return False
    payload = f"{device_id}:{user_agent}".encode()
    expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, attestation_sig)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AnonAuthRateThrottle])
def login_view(request):
    """Login endpoint that returns JWT tokens with optional device binding."""
    serializer = LoginSerializer(data=request.data, context={"request": request})
    device_id = _get_device_id(request)

    if serializer.is_valid():
        if not device_id:
            return Response(
                {"error": "X-Device-ID header is required for login"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = serializer.validated_data["user"]

        # If MFA enabled, require totp_code
        if getattr(user, "mfa_enabled", False):
            totp_code = request.data.get("totp_code")
            if not totp_code:
                return Response(
                    {"error": "totp_code is required"},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            if not _verify_totp(user, totp_code):
                logger.info("login_mfa_failed", extra={"user_id": user.id})
                _audit(user, "LOGIN_MFA_FAILED", device_id=device_id, metadata=_client_meta(request), request=request)
                return Response(
                    {"error": "Invalid TOTP code"},
                    status=status.HTTP_401_UNAUTHORIZED,
                )
        logger.info("login_success", extra={"user_id": user.id, "device_id": device_id})
        _audit(user, "LOGIN_SUCCESS", device_id=device_id, metadata=_client_meta(request), request=request)

        tokens = _issue_tokens_for_user(user, device_id)

        return Response(
            {
                "message": "Login successful",
                "user": UserSerializer(user).data,
                "tokens": tokens,
            },
            status=status.HTTP_200_OK,
        )

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([AuthRateThrottle])
def logout_view(request):
    """Logout endpoint that blacklists the refresh token."""
    try:
        refresh_token = request.data.get("refresh_token")

        if not refresh_token:
            return Response(
                {"error": "refresh_token is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        # Blacklist the refresh token
        token = RefreshToken(refresh_token)
        token.blacklist()
        
        return Response(
            {"message": "Logout successful"},
            status=status.HTTP_200_OK,
        )
    except Exception as e:
        return Response(
            {"error": "Invalid token"},
            status=status.HTTP_400_BAD_REQUEST,
        )


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AnonAuthRateThrottle])
def refresh_token_view(request):
    """
    Refresh token endpoint with rotation, blacklist of old token, and device binding check.
    Requires X-Device-ID header to match the original token claim.
    """
    device_id = _get_device_id(request)
    refresh_token = request.data.get("refresh_token")

    if not refresh_token:
        return Response(
            {"error": "refresh_token is required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not device_id:
        return Response(
            {"error": "X-Device-ID header is required"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    try:
        current_refresh = RefreshToken(refresh_token)
    except (TokenError, JWTTokenError, TokenBackendError):
        return Response(
            {"error": "Invalid or expired refresh token"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    # Reuse detection: token already blacklisted means reuse
    if _is_blacklisted(current_refresh):
        return Response(
            {"error": "Refresh token reuse detected; session revoked"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    family_id = current_refresh.payload.get("fam")
    family = SessionFamily.objects.filter(family_id=family_id).first() if family_id else None
    if family and family.revoked:
        return Response(
            {"error": "Session family revoked; re-authenticate"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    # Device binding check
    token_device = current_refresh.payload.get("device_id")
    if token_device and token_device != device_id:
        # Bind mismatch: revoke and block refresh
        try:
            current_refresh.blacklist()
        except Exception:
            logger.warning("Failed to blacklist device-mismatched refresh token", exc_info=True)
        logger.info("device_bind_mismatch", extra={"device_claim": token_device, "device_hdr": device_id})
        _audit(request.user if request.user.is_authenticated else None, "DEVICE_BIND_MISMATCH", device_id=device_id, metadata={"token_device": token_device}, request=request)
        if family:
            family.revoked = True
            family.revoked_at = timezone.now()
            family.reason = "device_bind_mismatch"
            family.save(update_fields=["revoked", "revoked_at", "reason"])
        return Response(
            {"error": "Device mismatch for refresh token"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    # Rotate: blacklist the current refresh, then issue new pair
    try:
        current_refresh.blacklist()
    except Exception:
        # If blacklist app not enabled, continue issuing but note the limitation
        logger.warning("Blacklist not available; reuse detection limited")

    user = request.user if request.user and request.user.is_authenticated else None
    if not user:
        user = User.objects.filter(id=current_refresh.get("user_id")).first()

    if not user:
        return Response(
            {"error": "User not found for token"},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    new_tokens = _issue_tokens_for_user(user, device_id, family_id=family_id)

    return Response(
        {
            "message": "Token refreshed successfully",
            "tokens": new_tokens,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
@throttle_classes([AuthRateThrottle])
def user_profile_view(request):
    """Get current user profile."""
    serializer = UserSerializer(request.user)
    return Response(serializer.data, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AnonAuthRateThrottle])
def register_view(request):
    """User registration endpoint."""
    serializer = UserRegistrationSerializer(data=request.data)
    
    if serializer.is_valid():
        user = serializer.save()
        refresh = RefreshToken.for_user(user)
        
        return Response(
            {
                "message": "Registration successful",
                "user": UserSerializer(user).data,
                "tokens": {
                    "refresh": str(refresh),
                    "access": str(refresh.access_token),
                },
            },
            status=status.HTTP_201_CREATED,
        )
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([AuthRateThrottle])
def step_up_verify_view(request):
    """
    TOTP step-up verification for sensitive actions.
    Clients should call this with a valid totp_code; server responds with success,
    and clients must include X-Step-Up-Verified: true on the subsequent request.
    """
    totp_code = request.data.get("totp_code")
    if not totp_code:
        return Response({"error": "totp_code is required"}, status=status.HTTP_400_BAD_REQUEST)
    if not _verify_totp(request.user, totp_code):
        _audit(request.user, "STEP_UP_FAILED", device_id=_get_device_id(request), metadata=_client_meta(request), request=request)
        return Response({"error": "Invalid TOTP code"}, status=status.HTTP_401_UNAUTHORIZED)
    token, ttl = _sign_token("step_up")
    logger.info("step_up_verified", extra={"user_id": request.user.id, "ttl": ttl})
    _audit(request.user, "STEP_UP_VERIFIED", device_id=_get_device_id(request), metadata={"ttl": ttl, **_client_meta(request)}, request=request)
    return Response({"message": "Step-up verified", "step_up_token": token, "expires_in": ttl}, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([AuthRateThrottle])
def device_posture_view(request):
    """
    Placeholder endpoint for device posture attestation.
    Expects X-Device-ID header and a 'device_trust' field in body.
    """
    device_id = _get_device_id(request)
    device_trust = request.data.get("device_trust")
    attestation_sig = request.data.get("attestation_sig")
    user_agent = request.META.get("HTTP_USER_AGENT", "")
    if not device_id:
        return Response({"error": "X-Device-ID header is required"}, status=status.HTTP_400_BAD_REQUEST)
    if device_trust != "trusted":
        _audit(request.user, "DEVICE_POSTURE_FAILED", device_id=device_id, metadata=_client_meta(request), request=request)
        return Response({"error": "Device posture not trusted"}, status=status.HTTP_401_UNAUTHORIZED)
    if not _verify_device_attestation(device_id, attestation_sig, user_agent=user_agent):
        _audit(request.user, "DEVICE_POSTURE_FAILED", device_id=device_id, metadata={"reason": "attestation_failed", **_client_meta(request)}, request=request)
        return Response({"error": "Device attestation failed"}, status=status.HTTP_401_UNAUTHORIZED)
    token, ttl = _sign_token("device_trust")
    logger.info("device_posture_trusted", extra={"user_id": request.user.id, "device_id": device_id, "ttl": ttl})
    _audit(request.user, "DEVICE_POSTURE_TRUSTED", device_id=device_id, metadata={"ttl": ttl, **_client_meta(request)}, request=request)
    return Response({"message": "Device posture accepted", "device_id": device_id, "device_trust_token": token, "expires_in": ttl}, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([AuthRateThrottle])
def force_logout_view(request):
    """
    Force logout by blacklisting a refresh token (self-initiated or admin-initiated).
    """
    refresh_token = request.data.get("refresh_token")
    if not refresh_token:
        return Response({"error": "refresh_token is required"}, status=status.HTTP_400_BAD_REQUEST)
    _blacklist_token_str(refresh_token)
    _audit(request.user, "FORCE_LOGOUT", metadata=_client_meta(request), request=request)
    return Response({"message": "Session revoked"}, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAdminUser])
@throttle_classes([AuthRateThrottle])
def offboard_user_view(request):
    """
    Simple offboarding stub: deactivate user and expect client to supply any active refresh tokens to revoke.
    """
    user_id = request.data.get("user_id")
    tokens = request.data.get("refresh_tokens", []) or []
    if not user_id:
        return Response({"error": "user_id is required"}, status=status.HTTP_400_BAD_REQUEST)
    user = User.objects.filter(id=user_id).first()
    if not user:
        return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)
    user.is_active = False
    user.save(update_fields=["is_active"])
    for token in tokens:
        _blacklist_token_str(token)
    _audit(request.user if request.user.is_authenticated else None, "OFFBOARD", metadata={"offboarded_user": user_id, **_client_meta(request)}, request=request)
    return Response({"message": "User offboarded and sessions revoked"}, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([AuthRateThrottle])
def totp_enroll_start_view(request):
    """
    Start TOTP enrollment: generate secret and provisioning URI (for QR).
    """
    user = request.user
    secret = _generate_totp_secret()
    user.totp_secret = secret
    user.mfa_enabled = False
    user.save(update_fields=["totp_secret", "mfa_enabled"])
    return Response(
        {
            "secret": secret,
            "provisioning_uri": _provisioning_uri(user, secret),
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([AuthRateThrottle])
def totp_enroll_confirm_view(request):
    """
    Confirm TOTP enrollment by verifying a code; enables MFA.
    """
    user = request.user
    totp_code = request.data.get("totp_code")
    if not totp_code:
        return Response({"error": "totp_code is required"}, status=status.HTTP_400_BAD_REQUEST)
    if not _verify_totp(user, totp_code):
        return Response({"error": "Invalid TOTP code"}, status=status.HTTP_401_UNAUTHORIZED)
    user.mfa_enabled = True
    user.save(update_fields=["mfa_enabled"])
    return Response({"message": "MFA enabled"}, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([AuthRateThrottle])
def totp_disable_view(request):
    """
    Disable TOTP after verifying a code.
    """
    user = request.user
    totp_code = request.data.get("totp_code")
    if not totp_code:
        return Response({"error": "totp_code is required"}, status=status.HTTP_400_BAD_REQUEST)
    if not _verify_totp(user, totp_code):
        return Response({"error": "Invalid TOTP code"}, status=status.HTTP_401_UNAUTHORIZED)
    user.mfa_enabled = False
    user.totp_secret = None
    user.save(update_fields=["mfa_enabled", "totp_secret"])
    return Response({"message": "MFA disabled"}, status=status.HTTP_200_OK)
