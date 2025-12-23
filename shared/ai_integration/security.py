"""
Security and data minimization for AI operations.
"""
import hashlib
import re
import logging
from typing import Dict, Any, List
from django.contrib.auth import get_user_model

User = get_user_model()
logger = logging.getLogger(__name__)


class DataMinimizer:
    """Minimize data sent to AI platforms."""
    
    # Patterns for PII detection
    EMAIL_PATTERN = re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b')
    PHONE_PATTERN = re.compile(r'(\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}')
    SSN_PATTERN = re.compile(r'\b\d{3}-\d{2}-\d{4}\b')
    CREDIT_CARD_PATTERN = re.compile(r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b')
    
    def __init__(self):
        """Initialize data minimizer."""
        self.fields_to_exclude = [
            'password', 'secret', 'token', 'api_key', 'private_key',
            'ssn', 'social_security', 'national_id', 'kra_pin',
        ]
    
    def minimize_messages(self, messages: List[Dict[str, str]], user: User) -> List[Dict[str, str]]:
        """
        Minimize data in messages before sending to AI.
        
        Args:
            messages: List of message dicts
            user: User making the request
        
        Returns:
            Minimized messages
        """
        minimized = []
        for msg in messages:
            minimized_msg = {
                'role': msg['role'],
                'content': self.minimize_text(msg['content'])
            }
            minimized.append(minimized_msg)
        
        return minimized
    
    def minimize_text(self, text: str) -> str:
        """
        Remove or hash PII from text.
        
        Args:
            text: Input text
        
        Returns:
            Minimized text
        """
        if not text:
            return text
        
        # Hash emails
        text = self.EMAIL_PATTERN.sub(
            lambda m: f"[EMAIL:{self._hash_value(m.group())}]",
            text
        )
        
        # Hash phone numbers
        text = self.PHONE_PATTERN.sub(
            lambda m: f"[PHONE:{self._hash_value(m.group())}]",
            text
        )
        
        # Hash SSN
        text = self.SSN_PATTERN.sub(
            lambda m: f"[SSN:{self._hash_value(m.group())}]",
            text
        )
        
        # Hash credit card numbers
        text = self.CREDIT_CARD_PATTERN.sub(
            lambda m: f"[CARD:{self._hash_value(m.group())}]",
            text
        )
        
        return text
    
    def minimize_dict(self, data: Dict[str, Any], exclude_fields: List[str] = None) -> Dict[str, Any]:
        """
        Minimize dictionary data.
        
        Args:
            data: Input dictionary
            exclude_fields: Additional fields to exclude
        
        Returns:
            Minimized dictionary
        """
        excluded = set(self.fields_to_exclude)
        if exclude_fields:
            excluded.update(exclude_fields)
        
        minimized = {}
        for key, value in data.items():
            key_lower = key.lower()
            
            # Skip excluded fields
            if any(excluded_field in key_lower for excluded_field in excluded):
                continue
            
            # Minimize value based on type
            if isinstance(value, str):
                minimized[key] = self.minimize_text(value)
            elif isinstance(value, dict):
                minimized[key] = self.minimize_dict(value, exclude_fields)
            elif isinstance(value, list):
                minimized[key] = [
                    self.minimize_dict(item, exclude_fields) if isinstance(item, dict)
                    else self.minimize_text(item) if isinstance(item, str)
                    else item
                    for item in value
                ]
            else:
                minimized[key] = value
        
        return minimized
    
    def _hash_value(self, value: str) -> str:
        """Hash a value for privacy."""
        return hashlib.sha256(value.encode()).hexdigest()[:8]


class ConsentValidator:
    """Validate user consent for AI operations."""
    
    def __init__(self):
        """Initialize consent validator."""
        pass
    
    def validate_consents(self, user: User, consent_types: List[str]) -> bool:
        """
        Validate that user has active consent for all required types.
        
        Args:
            user: User to check
            consent_types: List of consent type codes
        
        Returns:
            True if all consents are active
        
        Raises:
            PermissionDenied if consent is missing or expired
        """
        from .models import AIConsent, AIConsentType
        from django.core.exceptions import PermissionDenied
        from django.utils import timezone
        
        for consent_type in consent_types:
            try:
                consent = AIConsent.objects.get(
                    user=user,
                    consent_type=consent_type
                )
                
                if not consent.is_active():
                    raise PermissionDenied(
                        f"Consent for {consent_type} is not active. "
                        f"Status: {consent.status}"
                    )
            except AIConsent.DoesNotExist:
                raise PermissionDenied(
                    f"Consent required for {consent_type} but not found"
                )
        
        return True
    
    def get_user_consents(self, user: User) -> Dict[str, bool]:
        """
        Get all consent statuses for a user.
        
        Args:
            user: User to check
        
        Returns:
            Dict mapping consent types to active status
        """
        from .models import AIConsent, AIConsentType
        
        consents = {}
        for consent_type, _ in AIConsentType.choices:
            try:
                consent = AIConsent.objects.get(user=user, consent_type=consent_type)
                consents[consent_type] = consent.is_active()
            except AIConsent.DoesNotExist:
                consents[consent_type] = False
        
        return consents





