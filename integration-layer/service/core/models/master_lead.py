"""
Master Lead Model with Deterministic Deduplication.

Single source of truth for all lead data. Deduplicates deterministically
across all touchpoints using phone, email, national ID, and cookie identifiers.

Routes all captured leads from landing pages, website forms, WhatsApp clicks,
and call requests into one master Lead record.
"""
import uuid
import hashlib
from typing import Optional, Dict, List, Any
from decimal import Decimal

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone
from django.core.validators import EmailValidator


class ConsentType(models.TextChoices):
    """Types of marketing consent."""
    MARKETING = 'marketing', 'Marketing Communications'
    EMAIL = 'email', 'Email Notifications'
    SMS = 'sms', 'SMS Notifications'
    WHATSAPP = 'whatsapp', 'WhatsApp Messages'
    PHONE = 'phone', 'Phone Calls'


class LeadStatus(models.TextChoices):
    """Lead lifecycle status."""
    NEW = 'new', 'New'
    CONTACTED = 'contacted', 'Contacted'
    QUALIFIED = 'qualified', 'Qualified'
    SITE_VISIT = 'site_visit', 'Site Visit Scheduled'
    VISITED = 'visited', 'Site Visit Completed'
    NEGOTIATION = 'negotiation', 'In Negotiation'
    CONVERTED = 'converted', 'Converted'
    LOST = 'lost', 'Lost'
    UNQUALIFIED = 'unqualified', 'Unqualified'


class LeadSource(models.TextChoices):
    """Lead acquisition sources."""
    FACEBOOK_ADS = 'facebook_ads', 'Facebook Ads'
    INSTAGRAM_ADS = 'instagram_ads', 'Instagram Ads'
    GOOGLE_ADS = 'google_ads', 'Google Ads'
    GOOGLE_ORGANIC = 'google_organic', 'Google Organic'
    WEBSITE = 'website', 'Website Direct'
    LANDING_PAGE = 'landing_page', 'Landing Page'
    WHATSAPP = 'whatsapp', 'WhatsApp'
    REFERRAL = 'referral', 'Referral'
    EMAIL_CAMPAIGN = 'email_campaign', 'Email Campaign'
    SMS_CAMPAIGN = 'sms_campaign', 'SMS Campaign'
    COLD_CALL = 'cold_call', 'Cold Call'
    EVENT = 'event', 'Event'
    PARTNER = 'partner', 'Partner'
    OTHER = 'other', 'Other'


class NurtureState(models.TextChoices):
    """Lead nurture state for remarketing."""
    ACTIVE = 'active', 'Active Nurture'
    SUPPRESSED = 'suppressed', 'Suppressed'
    CONVERTED = 'converted', 'Converted'
    UNSUBSCRIBED = 'unsubscribed', 'Unsubscribed'
    AFTER_SALES = 'after_sales', 'After Sales Track'
    REFERRAL = 'referral', 'Referral Track'


class BudgetBand(models.TextChoices):
    """Budget ranges for segmentation."""
    UNDER_1M = 'under_1m', 'Under KES 1M'
    BAND_1M_2M = '1m_2m', 'KES 1M - 2M'
    BAND_2M_5M = '2m_5m', 'KES 2M - 5M'
    BAND_5M_10M = '5m_10m', 'KES 5M - 10M'
    OVER_10M = 'over_10m', 'Over KES 10M'


class MasterLead(models.Model):
    """
    Master Lead record - single source of truth across all touchpoints.
    
    Deduplicates deterministically using:
    - phone_hash (primary)
    - email_hash (secondary)
    - national_id_hash (tertiary)
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Deduplication Keys (SHA256 hashes for matching)
    phone_hash = models.CharField(max_length=64, db_index=True, blank=True)
    email_hash = models.CharField(max_length=64, db_index=True, blank=True)
    national_id_hash = models.CharField(max_length=64, db_index=True, blank=True)
    
    # Contact Information
    email = models.EmailField(blank=True, db_index=True)
    phone = models.CharField(max_length=20, db_index=True)
    phone_normalized = models.CharField(max_length=20, blank=True, db_index=True)
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    full_name = models.CharField(max_length=200, blank=True)
    
    # Consent & Preferences
    marketing_consent = models.BooleanField(default=False)
    email_consent = models.BooleanField(default=False)
    sms_consent = models.BooleanField(default=False)
    whatsapp_consent = models.BooleanField(default=False)
    phone_consent = models.BooleanField(default=False)
    consent_granted_at = models.DateTimeField(null=True, blank=True)
    consent_ip = models.GenericIPAddressField(null=True, blank=True)
    consent_user_agent = models.TextField(blank=True)
    consent_text = models.TextField(blank=True, help_text="Copy of consent text shown to user")
    
    # First Touch Attribution
    first_touch_source = models.CharField(max_length=50, choices=LeadSource.choices, default=LeadSource.WEBSITE)
    first_touch_medium = models.CharField(max_length=50, blank=True)  # cpc, organic, referral
    first_touch_campaign = models.CharField(max_length=255, blank=True)
    first_touch_content = models.CharField(max_length=255, blank=True)
    first_touch_term = models.CharField(max_length=255, blank=True)
    first_touch_listing_id = models.UUIDField(null=True, blank=True, db_index=True)
    first_touch_location_id = models.UUIDField(null=True, blank=True)
    first_touch_landing_page = models.URLField(max_length=500, blank=True)
    first_touch_referrer = models.URLField(max_length=500, blank=True)
    first_touch_at = models.DateTimeField(null=True, blank=True)
    
    # Platform Click IDs (for attribution)
    fbclid = models.CharField(max_length=255, blank=True, db_index=True)  # Facebook Click ID
    fbp = models.CharField(max_length=255, blank=True)  # Facebook Browser ID
    fbc = models.CharField(max_length=255, blank=True)  # Facebook Click Cookie
    gclid = models.CharField(max_length=255, blank=True, db_index=True)  # Google Click ID
    dclid = models.CharField(max_length=255, blank=True)  # DoubleClick Click ID
    ttclid = models.CharField(max_length=255, blank=True)  # TikTok Click ID
    
    # Session Tracking
    session_id = models.CharField(max_length=255, blank=True, db_index=True)
    client_id = models.CharField(max_length=255, blank=True)  # GA client ID
    
    # Pipeline State
    status = models.CharField(max_length=20, choices=LeadStatus.choices, default=LeadStatus.NEW, db_index=True)
    status_changed_at = models.DateTimeField(null=True, blank=True)
    
    # Ownership
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='owned_master_leads'
    )
    owner_assigned_at = models.DateTimeField(null=True, blank=True)
    
    # Engagement
    engagement_score = models.IntegerField(default=0, db_index=True)
    last_engagement_at = models.DateTimeField(null=True, blank=True)
    total_page_views = models.IntegerField(default=0)
    total_listing_views = models.IntegerField(default=0)
    total_form_submissions = models.IntegerField(default=0)
    
    # Segmentation
    interests = models.JSONField(default=list, blank=True)  # listing_ids, project_ids
    budget_band = models.CharField(max_length=20, choices=BudgetBand.choices, blank=True)
    preferred_locations = models.JSONField(default=list, blank=True)  # county/subcounty IDs
    preferred_property_types = models.JSONField(default=list, blank=True)
    timeline = models.CharField(max_length=50, blank=True)  # immediate, 3_months, 6_months, 1_year
    
    # Nurture State
    nurture_state = models.CharField(max_length=20, choices=NurtureState.choices, default=NurtureState.ACTIVE)
    suppressed_until = models.DateTimeField(null=True, blank=True)
    suppression_reason = models.CharField(max_length=100, blank=True)
    nurture_segments = models.JSONField(default=list, blank=True)  # segment slugs
    
    # CRM Sync
    crm_provider = models.CharField(max_length=50, blank=True)  # hubspot, zoho
    crm_id = models.CharField(max_length=255, blank=True, db_index=True)
    crm_sync_status = models.CharField(max_length=20, default='pending', choices=[
        ('pending', 'Pending'),
        ('synced', 'Synced'),
        ('failed', 'Failed'),
        ('manual', 'Manual'),
    ])
    last_crm_sync = models.DateTimeField(null=True, blank=True)
    crm_sync_error = models.TextField(blank=True)
    
    # Device & Location
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    device_type = models.CharField(max_length=20, blank=True)  # mobile, desktop, tablet
    geo_country = models.CharField(max_length=2, blank=True)
    geo_region = models.CharField(max_length=100, blank=True)
    geo_city = models.CharField(max_length=100, blank=True)
    
    # Deal Link (when converted)
    deal_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Metadata
    tags = models.JSONField(default=list, blank=True)
    notes = models.TextField(blank=True)
    custom_fields = models.JSONField(default=dict, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = "core"
        db_table = 'master_leads'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['phone_hash']),
            models.Index(fields=['email_hash']),
            models.Index(fields=['status', 'owner']),
            models.Index(fields=['crm_id']),
            models.Index(fields=['engagement_score']),
            models.Index(fields=['first_touch_source', 'created_at']),
            models.Index(fields=['nurture_state', 'suppressed_until']),
            models.Index(fields=['fbclid']),
            models.Index(fields=['gclid']),
        ]
    
    def __str__(self):
        return f"{self.full_name or self.phone} ({self.status})"
    
    def save(self, *args, **kwargs):
        """Override save to compute hashes and normalize data."""
        # Compute phone hash
        if self.phone:
            self.phone_normalized = self.normalize_phone(self.phone)
            self.phone_hash = self.hash_value(self.phone_normalized)
        
        # Compute email hash
        if self.email:
            self.email_hash = self.hash_value(self.email.lower().strip())
        
        # Set full name
        if self.first_name or self.last_name:
            self.full_name = f"{self.first_name or ''} {self.last_name or ''}".strip()
        
        # Set first touch timestamp
        if not self.first_touch_at:
            self.first_touch_at = timezone.now()
        
        super().save(*args, **kwargs)
    
    @staticmethod
    def normalize_phone(phone: str) -> str:
        """Normalize phone to E.164 format for Kenya."""
        if not phone:
            return ''
        
        # Remove all non-digits
        digits = ''.join(filter(str.isdigit, phone))
        
        # Handle Kenya phone numbers
        if digits.startswith('254'):
            return digits
        elif digits.startswith('0'):
            return '254' + digits[1:]
        elif digits.startswith('7') or digits.startswith('1'):
            return '254' + digits
        else:
            return '254' + digits
    
    @staticmethod
    def hash_value(value: str) -> str:
        """Hash a value using SHA256."""
        if not value:
            return ''
        return hashlib.sha256(value.encode('utf-8')).hexdigest()
    
    @classmethod
    def deduplicate_and_get_or_create(
        cls,
        phone: str = None,
        email: str = None,
        national_id: str = None,
        **defaults
    ) -> tuple:
        """
        Find existing lead by deterministic keys or create new one.
        Returns (lead, created) tuple.
        
        Deduplication priority:
        1. Phone (primary - most reliable in Kenya)
        2. Email (secondary)
        3. National ID (tertiary - if available)
        """
        with transaction.atomic():
            # Try phone first (primary key in Kenya)
            if phone:
                phone_normalized = cls.normalize_phone(phone)
                phone_hash = cls.hash_value(phone_normalized)
                existing = cls.objects.filter(phone_hash=phone_hash).first()
                if existing:
                    # Update with new data
                    cls._merge_lead_data(existing, email=email, **defaults)
                    return existing, False
            
            # Try email
            if email:
                email_hash = cls.hash_value(email.lower().strip())
                existing = cls.objects.filter(email_hash=email_hash).first()
                if existing:
                    # Update with new data
                    cls._merge_lead_data(existing, phone=phone, **defaults)
                    return existing, False
            
            # Try national ID
            if national_id:
                id_hash = cls.hash_value(national_id)
                existing = cls.objects.filter(national_id_hash=id_hash).first()
                if existing:
                    cls._merge_lead_data(existing, phone=phone, email=email, **defaults)
                    return existing, False
            
            # Create new lead
            lead = cls.objects.create(
                phone=phone or '',
                email=email or '',
                **defaults
            )
            return lead, True
    
    @classmethod
    def _merge_lead_data(cls, lead, **new_data):
        """Merge new data into existing lead without overwriting."""
        update_fields = []
        
        for field, value in new_data.items():
            if value and not getattr(lead, field, None):
                setattr(lead, field, value)
                update_fields.append(field)
        
        # Update engagement
        lead.last_engagement_at = timezone.now()
        update_fields.append('last_engagement_at')
        update_fields.append('updated_at')
        
        if update_fields:
            lead.save(update_fields=update_fields)
    
    def update_engagement_score(self):
        """Recalculate engagement score based on activity."""
        score = 0
        
        # Base activity
        score += self.total_page_views * 1
        score += self.total_listing_views * 3
        score += self.total_form_submissions * 10
        
        # Status progression
        status_scores = {
            LeadStatus.NEW: 5,
            LeadStatus.CONTACTED: 10,
            LeadStatus.QUALIFIED: 20,
            LeadStatus.SITE_VISIT: 30,
            LeadStatus.VISITED: 40,
            LeadStatus.NEGOTIATION: 50,
            LeadStatus.CONVERTED: 100,
        }
        score += status_scores.get(self.status, 0)
        
        # Recency bonus
        if self.last_engagement_at:
            days_since = (timezone.now() - self.last_engagement_at).days
            if days_since <= 7:
                score += 20
            elif days_since <= 30:
                score += 10
            elif days_since <= 90:
                score += 5
        
        self.engagement_score = min(score, 100)
        self.save(update_fields=['engagement_score', 'updated_at'])


class LeadTouchpoint(models.Model):
    """
    Records each touchpoint/interaction with a lead.
    Preserves attribution history even after deduplication.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lead = models.ForeignKey(MasterLead, on_delete=models.CASCADE, related_name='touchpoints')
    
    # Touchpoint Type
    touchpoint_type = models.CharField(max_length=50, choices=[
        ('form_submit', 'Form Submission'),
        ('page_view', 'Page View'),
        ('listing_view', 'Listing View'),
        ('whatsapp_click', 'WhatsApp Click'),
        ('phone_call', 'Phone Call'),
        ('site_visit', 'Site Visit'),
        ('email_open', 'Email Open'),
        ('email_click', 'Email Click'),
        ('sms_click', 'SMS Click'),
        ('ad_click', 'Ad Click'),
        ('chat', 'Chat Message'),
        ('callback_request', 'Callback Request'),
    ])
    
    # Source
    source = models.CharField(max_length=50, choices=LeadSource.choices)
    medium = models.CharField(max_length=50, blank=True)
    campaign = models.CharField(max_length=255, blank=True)
    content = models.CharField(max_length=255, blank=True)
    term = models.CharField(max_length=255, blank=True)
    
    # Platform Click IDs
    fbclid = models.CharField(max_length=255, blank=True)
    gclid = models.CharField(max_length=255, blank=True)
    
    # Context
    listing_id = models.UUIDField(null=True, blank=True)
    landing_page = models.URLField(max_length=500, blank=True)
    referrer = models.URLField(max_length=500, blank=True)
    
    # Session
    session_id = models.CharField(max_length=255, blank=True)
    
    # Device
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    device_type = models.CharField(max_length=20, blank=True)
    
    # Additional Data
    data = models.JSONField(default=dict, blank=True)
    
    # Timestamp
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        app_label = "core"
        db_table = 'lead_touchpoints'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['lead', 'touchpoint_type']),
            models.Index(fields=['lead', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.lead} - {self.touchpoint_type} - {self.created_at}"


class LeadSegment(models.Model):
    """
    Segment definition for nurture campaigns.
    Synced to email, SMS, and ad audiences through integration layer.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    
    # Criteria (JSON query)
    criteria = models.JSONField(default=dict, help_text="""
    Example:
    {
        "listing_interests": ["listing-id-1", "listing-id-2"],
        "location_interests": ["nairobi", "machakos"],
        "budget_band": ["2m_5m", "5m_10m"],
        "engagement_score_min": 30,
        "last_activity_days": 30,
        "status": ["qualified", "site_visit"],
        "consent": {"email": true}
    }
    """)
    
    # Sync Destinations
    sync_to_email = models.BooleanField(default=True)
    sync_to_sms = models.BooleanField(default=True)
    sync_to_meta_audience = models.BooleanField(default=False)
    sync_to_google_audience = models.BooleanField(default=False)
    
    # Platform Audience IDs
    meta_audience_id = models.CharField(max_length=100, blank=True)
    google_audience_id = models.CharField(max_length=100, blank=True)
    mailchimp_list_id = models.CharField(max_length=100, blank=True)
    
    # Stats
    member_count = models.IntegerField(default=0)
    last_synced_at = models.DateTimeField(null=True, blank=True)
    
    # Status
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_segments'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = "core"
        db_table = 'lead_segments'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.member_count} members)"
    
    def get_members(self):
        """Get leads matching segment criteria."""
        queryset = MasterLead.objects.filter(nurture_state=NurtureState.ACTIVE)
        criteria = self.criteria
        
        # Apply filters based on criteria
        if criteria.get('status'):
            queryset = queryset.filter(status__in=criteria['status'])
        
        if criteria.get('engagement_score_min'):
            queryset = queryset.filter(engagement_score__gte=criteria['engagement_score_min'])
        
        if criteria.get('budget_band'):
            queryset = queryset.filter(budget_band__in=criteria['budget_band'])
        
        if criteria.get('last_activity_days'):
            cutoff = timezone.now() - timezone.timedelta(days=criteria['last_activity_days'])
            queryset = queryset.filter(last_engagement_at__gte=cutoff)
        
        if criteria.get('consent', {}).get('email'):
            queryset = queryset.filter(email_consent=True)
        
        if criteria.get('consent', {}).get('sms'):
            queryset = queryset.filter(sms_consent=True)
        
        return queryset
    
    def update_member_count(self):
        """Update cached member count."""
        self.member_count = self.get_members().count()
        self.save(update_fields=['member_count', 'updated_at'])

