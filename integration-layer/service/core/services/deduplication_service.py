"""
Deduplication service for leads.
"""
from typing import Optional
from core.models.lead import Lead
import hashlib


class DeduplicationService:
    """Service for lead deduplication."""
    
    def find_duplicate(self, email: str, phone: str = "") -> Optional[Lead]:
        """Find duplicate lead by email or phone."""
        email = email.lower().strip()
        phone = phone.strip()
        
        # Try email first
        try:
            return Lead.objects.get(email=email)
        except Lead.DoesNotExist:
            pass
        
        # Try phone if provided
        if phone:
            try:
                return Lead.objects.get(phone=phone)
            except Lead.DoesNotExist:
                pass
        
        # Try fingerprint
        fingerprint = self._generate_fingerprint(email, phone)
        try:
            return Lead.objects.get(fingerprint=fingerprint)
        except Lead.DoesNotExist:
            pass
        
        return None
    
    def _generate_fingerprint(self, email: str, phone: str) -> str:
        """Generate deterministic fingerprint."""
        data = f"{email.lower().strip()}|{phone.strip()}"
        return hashlib.sha256(data.encode()).hexdigest()





