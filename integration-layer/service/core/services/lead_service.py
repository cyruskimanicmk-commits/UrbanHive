"""
Lead service for business logic.
"""
from typing import Optional, Dict, Any
from django.db import transaction
from django.utils import timezone
from core.models.lead import Lead, Consent, ConsentStatus, LeadStatus
from core.services.deduplication_service import DeduplicationService


class LeadService:
    """Service for lead management."""
    
    def __init__(self):
        self.deduplication_service = DeduplicationService()
    
    @transaction.atomic
    def create_lead(
        self,
        email: str,
        phone: str = "",
        first_name: str = "",
        last_name: str = "",
        source: str = "website",
        utm_params: Optional[Dict[str, str]] = None,
        gclid: str = "",
        fbclid: str = "",
        consent_data: Optional[Dict[str, bool]] = None,
        created_by=None,
    ) -> Lead:
        """Create a new lead with deduplication."""
        # Check for duplicates
        existing_lead = self.deduplication_service.find_duplicate(email, phone)
        if existing_lead:
            # Update existing lead instead of creating duplicate
            return self.update_lead(
                existing_lead.id,
                first_name=first_name or existing_lead.first_name,
                last_name=last_name or existing_lead.last_name,
                source=source,
                utm_params=utm_params,
                gclid=gclid or existing_lead.gclid,
                fbclid=fbclid or existing_lead.fbclid,
            )
        
        # Create new lead
        lead = Lead(
            email=email.lower().strip(),
            phone=phone.strip(),
            first_name=first_name.strip(),
            last_name=last_name.strip(),
            source=source,
            created_by=created_by,
        )
        
        # Set UTM parameters
        if utm_params:
            lead.utm_source = utm_params.get("utm_source", "")
            lead.utm_medium = utm_params.get("utm_medium", "")
            lead.utm_campaign = utm_params.get("utm_campaign", "")
            lead.utm_term = utm_params.get("utm_term", "")
            lead.utm_content = utm_params.get("utm_content", "")
        
        # Set click IDs
        if gclid:
            lead.gclid = gclid
        if fbclid:
            lead.fbclid = fbclid
        
        # Set consent
        if consent_data:
            consent_status = ConsentStatus.GRANTED if any(consent_data.values()) else ConsentStatus.PENDING
            lead.consent_status = consent_status
            if consent_status == ConsentStatus.GRANTED:
                lead.consent_granted_at = timezone.now()
                # Default expiration: 12 months
                from datetime import timedelta
                lead.consent_expires_at = timezone.now() + timedelta(days=365)
        
        lead.save()
        
        # Create consent records
        if consent_data:
            for consent_type, granted in consent_data.items():
                Consent.objects.update_or_create(
                    lead=lead,
                    consent_type=consent_type,
                    defaults={
                        "status": ConsentStatus.GRANTED if granted else ConsentStatus.PENDING,
                        "granted_at": timezone.now() if granted else None,
                        "expires_at": timezone.now() + timedelta(days=365) if granted else None,
                    }
                )
        
        return lead
    
    def update_lead(
        self,
        lead_id: str,
        **kwargs
    ) -> Lead:
        """Update lead attributes."""
        lead = Lead.objects.get(id=lead_id)
        
        for field, value in kwargs.items():
            if hasattr(lead, field) and value is not None:
                setattr(lead, field, value)
        
        lead.save()
        return lead
    
    def update_lead_status(self, lead_id: str, status: str) -> Lead:
        """Update lead status."""
        lead = Lead.objects.get(id=lead_id)
        lead.status = status
        lead.save()
        return lead
    
    def get_lead(self, lead_id: str) -> Lead:
        """Get lead by ID."""
        return Lead.objects.get(id=lead_id)
    
    def find_lead_by_email(self, email: str) -> Optional[Lead]:
        """Find lead by email."""
        try:
            return Lead.objects.get(email=email.lower().strip())
        except Lead.DoesNotExist:
            return None





