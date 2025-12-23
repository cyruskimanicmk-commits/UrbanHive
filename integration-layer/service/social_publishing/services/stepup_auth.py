"""
Step-up authentication service for social publishing.
Handles WebAuthn, TOTP, and push notification verification.
"""
import secrets
import hashlib
import json
import time
import logging
from typing import Dict, Optional, Tuple
from django.utils import timezone
from django.core.cache import cache
try:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import rsa, padding
    from cryptography.hazmat.primitives import serialization
    from cryptography.exceptions import InvalidSignature
    CRYPTOGRAPHY_AVAILABLE = True
except ImportError:
    CRYPTOGRAPHY_AVAILABLE = False
    hashes = None
    rsa = None
    padding = None
    serialization = None
    InvalidSignature = Exception
from core.models.user import User
from ..models.social_job import SocialJob, StepUpVerification

logger = logging.getLogger(__name__)


class StepUpAuthenticationService:
    """
    Service for handling step-up authentication before publishing.
    Supports WebAuthn, TOTP, and push notifications.
    """

    # Step-up window duration (30 minutes)
    STEPUP_WINDOW_SECONDS = 30 * 60

    # Challenge validity (5 minutes)
    CHALLENGE_VALIDITY_SECONDS = 5 * 60

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def initiate_stepup(self, social_job: SocialJob, user: User,
                       method: str = 'webauthn') -> Dict:
        """
        Initiate step-up verification for a social job.
        Returns challenge data for the client.
        """
        if method not in ['webauthn', 'totp', 'push']:
            raise ValueError(f"Unsupported step-up method: {method}")

        # Check if step-up is required for this job state
        if not self._requires_stepup(social_job):
            raise ValueError("Step-up verification not required for this job")

        # Generate challenge
        challenge = self._generate_challenge()

        # Create step-up verification record
        verification = StepUpVerification.objects.create(
            social_job=social_job,
            method=method,
            user=user,
            challenge=challenge,
            expires_at=timezone.now() + timezone.timedelta(seconds=self.STEPUP_WINDOW_SECONDS)
        )

        # Store challenge in cache for verification
        cache_key = f"stepup_challenge_{verification.id}"
        cache.set(cache_key, {
            'challenge': challenge,
            'user_id': str(user.id),
            'social_job_id': str(social_job.id),
            'method': method,
            'created_at': time.time()
        }, timeout=self.CHALLENGE_VALIDITY_SECONDS)

        # Generate method-specific challenge data
        challenge_data = self._generate_method_challenge(method, challenge, user)

        return {
            'verification_id': str(verification.id),
            'method': method,
            'challenge_data': challenge_data,
            'expires_at': verification.expires_at.isoformat(),
        }

    def verify_stepup(self, verification_id: str, response_data: Dict,
                     user: User) -> Tuple[bool, str]:
        """
        Verify step-up response.
        Returns (success, message)
        """
        try:
            verification = StepUpVerification.objects.get(
                id=verification_id,
                user=user,
                is_valid=True
            )
        except StepUpVerification.DoesNotExist:
            return False, "Invalid verification request"

        # Check expiration
        if verification.is_expired():
            return False, "Step-up verification has expired"

        # Check if already used
        if verification.is_valid is False:
            return False, "Step-up verification has already been used"

        # Verify based on method
        success = False
        error_message = "Verification failed"

        if verification.method == 'webauthn':
            success, error_message = self._verify_webauthn(verification, response_data)
        elif verification.method == 'totp':
            success, error_message = self._verify_totp(verification, response_data, user)
        elif verification.method == 'push':
            success, error_message = self._verify_push(verification, response_data)
        else:
            return False, f"Unsupported verification method: {verification.method}"

        if success:
            # Mark as verified and record audit data
            verification.response = json.dumps(response_data)
            verification.verified_at = timezone.now()
            verification.is_valid = False  # One-time use
            verification.save()

            # Create signed audit event
            self._create_signed_audit_event(verification)

            return True, "Step-up verification successful"
        else:
            return False, error_message

    def _requires_stepup(self, social_job: SocialJob) -> bool:
        """Check if step-up verification is required for this job."""
        # Step-up required for jobs that are approved and ready for publishing
        return social_job.state in ['approved', 'scheduled']

    def _generate_challenge(self) -> str:
        """Generate a cryptographically secure challenge."""
        return secrets.token_hex(32)

    def _generate_method_challenge(self, method: str, challenge: str, user: User) -> Dict:
        """Generate method-specific challenge data."""
        if method == 'webauthn':
            return self._generate_webauthn_challenge(challenge, user)
        elif method == 'totp':
            return self._generate_totp_challenge(challenge)
        elif method == 'push':
            return self._generate_push_challenge(challenge, user)
        else:
            raise ValueError(f"Unsupported method: {method}")

    def _generate_webauthn_challenge(self, challenge: str, user: User) -> Dict:
        """Generate WebAuthn challenge data."""
        # In a real implementation, this would integrate with WebAuthn spec
        # For now, return mock challenge data
        return {
            'challenge': challenge,
            'rpId': 'urbanhive.com',
            'user': {
                'id': str(user.id),
                'name': user.email,
                'displayName': f"{user.first_name} {user.last_name}".strip()
            },
            'pubKeyCredParams': [
                {'type': 'public-key', 'alg': -7},  # ES256
                {'type': 'public-key', 'alg': -257}  # RS256
            ],
            'timeout': 60000,
            'attestation': 'direct'
        }

    def _generate_totp_challenge(self, challenge: str) -> Dict:
        """Generate TOTP challenge data."""
        return {
            'challenge': challenge,
            'message': 'Enter your TOTP code to verify publishing',
            'digits': 6,
            'period': 30
        }

    def _generate_push_challenge(self, challenge: str, user: User) -> Dict:
        """Generate push notification challenge data."""
        # In real implementation, would send push notification
        # For now, return challenge data
        return {
            'challenge': challenge,
            'message': f'Approve publishing for job?',
            'device_info': 'mock_device'  # Would get from user's registered devices
        }

    def _verify_webauthn(self, verification: StepUpVerification,
                        response_data: Dict) -> Tuple[bool, str]:
        """Verify WebAuthn response."""
        try:
            # In real implementation, this would verify WebAuthn assertion
            # For now, mock verification
            credential_id = response_data.get('credentialId')
            authenticator_data = response_data.get('authenticatorData')
            client_data_json = response_data.get('clientDataJSON')
            signature = response_data.get('signature')

            if not all([credential_id, authenticator_data, client_data_json, signature]):
                return False, "Incomplete WebAuthn response"

            # Mock verification - in real implementation would:
            # 1. Verify client data JSON challenge matches
            # 2. Verify signature with stored public key
            # 3. Check authenticator data

            return True, "WebAuthn verification successful"

        except Exception as e:
            self.logger.error(f"WebAuthn verification error: {str(e)}")
            return False, f"WebAuthn verification failed: {str(e)}"

    def _verify_totp(self, verification: StepUpVerification,
                    response_data: Dict, user: User) -> Tuple[bool, str]:
        """Verify TOTP response."""
        try:
            totp_code = response_data.get('totp_code')
            if not totp_code or len(str(totp_code)) != 6:
                return False, "Invalid TOTP code format"

            # In real implementation, would verify against user's TOTP secret
            # For now, mock verification
            expected_code = self._generate_mock_totp(user, verification.challenge)
            if str(totp_code) == expected_code:
                return True, "TOTP verification successful"
            else:
                return False, "Invalid TOTP code"

        except Exception as e:
            self.logger.error(f"TOTP verification error: {str(e)}")
            return False, f"TOTP verification failed: {str(e)}"

    def _verify_push(self, verification: StepUpVerification,
                    response_data: Dict) -> Tuple[bool, str]:
        """Verify push notification response."""
        try:
            approved = response_data.get('approved', False)
            if not approved:
                return False, "Publishing not approved"

            # In real implementation, would verify push response authenticity
            # For now, mock verification
            return True, "Push verification successful"

        except Exception as e:
            self.logger.error(f"Push verification error: {str(e)}")
            return False, f"Push verification failed: {str(e)}"

    def _generate_mock_totp(self, user: User, challenge: str) -> str:
        """Generate mock TOTP for testing (NOT SECURE)."""
        # This is just for demonstration - real implementation would use proper TOTP
        import hmac
        import struct

        # Use user ID + challenge as mock secret
        secret = f"{user.id}:{challenge}".encode()
        counter = int(time.time() // 30)

        # HMAC-SHA1
        hmac_hash = hmac.new(secret, struct.pack('>Q', counter), 'sha1').digest()

        # Dynamic truncation
        offset = hmac_hash[-1] & 0x0F
        code = (struct.unpack('>I', hmac_hash[offset:offset+4])[0] & 0x7FFFFFFF) % 1000000

        return f"{code:06d}"

    def _create_signed_audit_event(self, verification: StepUpVerification):
        """Create a signed audit event for the step-up verification."""
        from ..models.audit import AuditEvent

        # Calculate content hash
        content_hash = self._calculate_verification_hash(verification)

        # Create signature (mock implementation)
        signature = self._sign_verification(content_hash)

        # Create audit event
        AuditEvent.create_event(
            event_type='stepup_verification',
            actor=verification.user,
            social_job=verification.social_job,
            event_data={
                'method': verification.method,
                'device_fingerprint': verification.device_fingerprint,
                'ip_address': str(verification.ip_address) if verification.ip_address else None,
                'content_hash': content_hash,
                'signature': signature,
            },
            category='security',
            severity='medium'
        )

    def _calculate_verification_hash(self, verification: StepUpVerification) -> str:
        """Calculate hash of verification data for integrity."""
        data = {
            'social_job_id': str(verification.social_job.id),
            'user_id': str(verification.user.id),
            'method': verification.method,
            'challenge': verification.challenge,
            'verified_at': verification.verified_at.isoformat() if verification.verified_at else None,
        }

        canonical_json = json.dumps(data, sort_keys=True, default=str)
        return hashlib.sha256(canonical_json.encode()).hexdigest()

    def _sign_verification(self, content_hash: str) -> str:
        """Create cryptographic signature for verification."""
        # In real implementation, would use private key
        # For now, mock signature
        return f"mock_signature_{content_hash[:16]}"

    def get_verification_status(self, social_job: SocialJob) -> Dict:
        """Get step-up verification status for a job."""
        try:
            verification = StepUpVerification.objects.filter(
                social_job=social_job,
                is_valid=True
            ).latest('created_at')

            return {
                'has_valid_verification': True,
                'method': verification.method,
                'expires_at': verification.expires_at.isoformat(),
                'time_remaining_seconds': max(0, int((verification.expires_at - timezone.now()).total_seconds()))
            }
        except StepUpVerification.DoesNotExist:
            return {
                'has_valid_verification': False,
                'requires_stepup': self._requires_stepup(social_job)
            }

    def invalidate_expired_verifications(self):
        """Clean up expired step-up verifications."""
        expired_count = StepUpVerification.objects.filter(
            is_valid=True,
            expires_at__lt=timezone.now()
        ).update(is_valid=False, invalidation_reason='expired')

        if expired_count > 0:
            self.logger.info(f"Invalidated {expired_count} expired step-up verifications")


class WebAuthnService:
    """
    WebAuthn credential management service.
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def register_credential(self, user: User, credential_data: Dict) -> bool:
        """Register a WebAuthn credential for a user."""
        # In real implementation, would store credential in database
        # For now, mock registration
        try:
            credential_id = credential_data.get('credentialId')
            public_key = credential_data.get('publicKey')

            if not credential_id or not public_key:
                return False

            # Mock: store in cache (real implementation would use database)
            cache_key = f"webauthn_cred_{user.id}_{credential_id}"
            cache.set(cache_key, {
                'public_key': public_key,
                'registered_at': time.time()
            }, timeout=None)  # Permanent storage

            return True
        except Exception as e:
            self.logger.error(f"WebAuthn registration error: {str(e)}")
            return False

    def get_user_credentials(self, user: User) -> List[Dict]:
        """Get registered WebAuthn credentials for a user."""
        # Mock implementation - real would query database
        # Return mock credential data
        return [{
            'credentialId': f"mock_cred_{user.id}",
            'publicKey': 'mock_public_key',
            'registered_at': time.time()
        }]


class TOTPService:
    """
    TOTP (Time-based One-Time Password) service.
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)

    def generate_secret(self, user: User) -> str:
        """Generate TOTP secret for a user."""
        # In real implementation, would generate and store secret securely
        secret = secrets.token_hex(20)  # 160-bit secret

        # Mock: store in cache
        cache_key = f"totp_secret_{user.id}"
        cache.set(cache_key, secret, timeout=None)

        return secret

    def get_totp_uri(self, user: User, secret: str) -> str:
        """Generate TOTP URI for QR code."""
        import urllib.parse
        return f"otpauth://totp/UrbanHive:{user.email}?secret={secret}&issuer=UrbanHive"

    def verify_totp_code(self, user: User, code: str) -> bool:
        """Verify a TOTP code for a user."""
        # Mock implementation
        cache_key = f"totp_secret_{user.id}"
        secret = cache.get(cache_key)

        if not secret:
            return False

        # Generate expected codes for current and adjacent time windows
        current_time = int(time.time())
        for offset in [-1, 0, 1]:  # Check previous, current, next
            check_time = current_time + (offset * 30)
            expected_code = self._generate_totp(secret, check_time)
            if expected_code == code:
                return True

        return False

    def _generate_totp(self, secret: str, timestamp: int) -> str:
        """Generate TOTP code."""
        import hmac
        import struct
        import base64

        # Decode secret
        key = base64.b32decode(secret.upper() + '=' * ((8 - len(secret)) % 8))

        # Time counter
        counter = timestamp // 30

        # HMAC-SHA1
        hmac_hash = hmac.new(key, struct.pack('>Q', counter), 'sha1').digest()

        # Dynamic truncation
        offset = hmac_hash[-1] & 0x0F
        code = (struct.unpack('>I', hmac_hash[offset:offset+4])[0] & 0x7FFFFFFF) % 1000000

        return f"{code:06d}"
