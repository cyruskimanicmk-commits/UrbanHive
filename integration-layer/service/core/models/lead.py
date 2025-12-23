"""
Lead and Contact models - master data model.
"""
import uuid
import hashlib
from django.db import models
from django.core.validators import EmailValidator
from core.models.user import User


class LeadStatus(models.TextChoices):
    NEW = "new", "New"
    CONTACTED = "contacted", "Contacted"
    QUALIFIED = "qualified", "Qualified"
    SITE_VISIT = "site_visit", "Site Visit"
    CONVERTED = "converted", "Converted"
    UNQUALIFIED = "unqualified", "Unqualified"


class LeadSource(models.TextChoices):
    WEBSITE = "website", "Website"
    LANDING_PAGE = "landing_page", "Landing Page"
    SOCIAL_MEDIA = "social_media", "Social Media"
    EMAIL_CAMPAIGN = "email_campaign", "Email Campaign"
    REFERRAL = "referral", "Referral"
    COLD_CALL = "cold_call", "Cold Call"
    EVENT = "event", "Event"
    WEBINAR = "webinar", "Webinar"
    PARTNER = "partner", "Partner"
    OTHER = "other", "Other"


class ConsentStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    GRANTED = "granted", "Granted"
    REVOKED = "revoked", "Revoked"
    EXPIRED = "expired", "Expired"


class SyncStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    SYNCED = "synced", "Synced"
    ERROR = "error", "Error"


class Lead(models.Model):
    """Master Lead/Contact entity."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Identity
    email = models.EmailField(db_index=True, validators=[EmailValidator()])
    phone = models.CharField(max_length=20, db_index=True, blank=True)
    
    # Attributes
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    company = models.CharField(max_length=255, blank=True)
    
    # Source and Attribution
    source = models.CharField(max_length=50, choices=LeadSource.choices, default=LeadSource.WEBSITE)
    status = models.CharField(max_length=50, choices=LeadStatus.choices, default=LeadStatus.NEW)
    
    # UTM Parameters
    utm_source = models.CharField(max_length=255, blank=True)
    utm_medium = models.CharField(max_length=255, blank=True)
    utm_campaign = models.CharField(max_length=255, blank=True)
    utm_term = models.CharField(max_length=255, blank=True)
    utm_content = models.CharField(max_length=255, blank=True)
    
    # Click IDs
    gclid = models.CharField(max_length=255, blank=True, db_index=True)  # Google Click ID
    fbclid = models.CharField(max_length=255, blank=True, db_index=True)  # Facebook Click ID
    
    # Consent
    consent_status = models.CharField(
        max_length=50,
        choices=ConsentStatus.choices,
        default=ConsentStatus.PENDING
    )
    consent_granted_at = models.DateTimeField(null=True, blank=True)
    consent_expires_at = models.DateTimeField(null=True, blank=True)
    
    # Sync
    last_synced_at = models.DateTimeField(null=True, blank=True)
    sync_status = models.CharField(
        max_length=50,
        choices=SyncStatus.choices,
        default=SyncStatus.PENDING
    )
    sync_errors = models.JSONField(default=list, blank=True)
    
    # Deduplication
    fingerprint = models.CharField(max_length=64, db_index=True, unique=True)
    
    # Metadata
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_leads"
    )
    
    class Meta:
        app_label = "core"
        db_table = "leads"
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["phone"]),
            models.Index(fields=["status"]),
            models.Index(fields=["source"]),
            models.Index(fields=["fingerprint"]),
            models.Index(fields=["created_at"]),
            models.Index(fields=["sync_status"]),
        ]
    
    def __str__(self):
        return f"{self.email} ({self.status})"
    
    def save(self, *args, **kwargs):
        """Generate fingerprint for deduplication."""
        if not self.fingerprint:
            self.fingerprint = self._generate_fingerprint()
        super().save(*args, **kwargs)
    
    def _generate_fingerprint(self):
        """Generate deterministic fingerprint from email and phone."""
        data = f"{self.email.lower().strip()}|{self.phone.strip()}"
        return hashlib.sha256(data.encode()).hexdigest()
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip() or self.email


class ExternalIdentity(models.Model):
    """Mapping between Lead and external system identities."""
    
    PROVIDER_CHOICES = [
        ("zoho_crm", "Zoho CRM"),
        ("zoho_projects", "Zoho Projects"),
        ("meta", "Meta (Facebook/Instagram)"),
        ("google_ads", "Google Ads"),
        ("linkedin", "LinkedIn"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="external_identities")
    provider = models.CharField(max_length=50, choices=PROVIDER_CHOICES, db_index=True)
    external_id = models.CharField(max_length=255, db_index=True)
    external_data = models.JSONField(default=dict, blank=True)
    last_synced_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = "core"
        db_table = "external_identities"
        unique_together = [["lead", "provider"]]
        indexes = [
            models.Index(fields=["lead", "provider"]),
            models.Index(fields=["provider", "external_id"]),
        ]
    
    def __str__(self):
        return f"{self.lead.email} - {self.provider} ({self.external_id})"


class Consent(models.Model):
    """Consent records for GDPR/CCPA compliance."""
    
    CONSENT_TYPE_CHOICES = [
        ("marketing", "Marketing Communications"),
        ("email", "Email Notifications"),
        ("sms", "SMS Notifications"),
        ("analytics", "Analytics Tracking"),
        ("cookies", "Cookie Consent"),
        ("data_processing", "Data Processing"),
        ("third_party", "Third Party Sharing"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lead = models.ForeignKey(Lead, on_delete=models.CASCADE, related_name="consents")
    consent_type = models.CharField(max_length=50, choices=CONSENT_TYPE_CHOICES, db_index=True)
    status = models.CharField(max_length=50, choices=ConsentStatus.choices, default=ConsentStatus.PENDING)
    granted_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = "core"
        db_table = "consents"
        unique_together = [["lead", "consent_type"]]
        indexes = [
            models.Index(fields=["lead", "consent_type"]),
            models.Index(fields=["status"]),
            models.Index(fields=["expires_at"]),
        ]
    
    def __str__(self):
        return f"{self.lead.email} - {self.consent_type} ({self.status})"





