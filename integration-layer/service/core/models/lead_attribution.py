"""
Lead Attribution Models.

Provides durable attribution tracking from lead through deal,
linking to listings, locations, and marketing sources.
"""
import uuid
from django.db import models
from django.utils import timezone


class MeasurementLinkage(models.Model):
    """
    Measurement linkage for attribution tracking.
    
    Ties every event to ListingId, LocationId, LeadId, DealId
    for reliable drill-downs and ROAS calculations.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Core entity linkages
    lead_id = models.UUIDField(db_index=True)
    listing_id = models.UUIDField(null=True, blank=True, db_index=True)
    location_id = models.UUIDField(null=True, blank=True, db_index=True)
    deal_id = models.UUIDField(null=True, blank=True, db_index=True)
    customer_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Campaign linkages
    campaign_id = models.UUIDField(null=True, blank=True, db_index=True)
    ad_set_id = models.UUIDField(null=True, blank=True)
    ad_id = models.UUIDField(null=True, blank=True)
    landing_page_variant_id = models.UUIDField(null=True, blank=True)
    
    # Source tracking
    source = models.CharField(max_length=50, db_index=True)
    medium = models.CharField(max_length=50, blank=True)
    campaign_name = models.CharField(max_length=255, blank=True)
    content = models.CharField(max_length=255, blank=True)
    term = models.CharField(max_length=255, blank=True)
    
    # Click IDs (immutable once captured)
    gclid = models.CharField(max_length=255, blank=True, db_index=True)
    fbclid = models.CharField(max_length=255, blank=True, db_index=True)
    ttclid = models.CharField(max_length=255, blank=True)
    li_fat_id = models.CharField(max_length=255, blank=True)
    
    # Session tracking
    first_session_id = models.CharField(max_length=255, blank=True)
    first_touch_at = models.DateTimeField(null=True, blank=True)
    last_session_id = models.CharField(max_length=255, blank=True)
    last_touch_at = models.DateTimeField(null=True, blank=True)
    
    # Referrer
    first_referrer = models.URLField(max_length=500, blank=True)
    
    # Conversion tracking
    converted = models.BooleanField(default=False)
    converted_at = models.DateTimeField(null=True, blank=True)
    conversion_value = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    
    # Offline conversion upload status
    meta_uploaded = models.BooleanField(default=False)
    meta_uploaded_at = models.DateTimeField(null=True, blank=True)
    google_uploaded = models.BooleanField(default=False)
    google_uploaded_at = models.DateTimeField(null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = "core"
        db_table = "measurement_linkages"
        indexes = [
            models.Index(fields=["lead_id", "created_at"]),
            models.Index(fields=["listing_id", "converted"]),
            models.Index(fields=["gclid"]),
            models.Index(fields=["fbclid"]),
            models.Index(fields=["source", "converted"]),
        ]
    
    def __str__(self):
        return f"Linkage for Lead {self.lead_id} ({self.source})"
    
    def link_deal(self, deal_id: uuid.UUID):
        """Link this attribution to a deal."""
        self.deal_id = deal_id
        self.save(update_fields=["deal_id", "updated_at"])
    
    def mark_converted(self, value: float = None):
        """Mark as converted with optional value."""
        self.converted = True
        self.converted_at = timezone.now()
        if value:
            self.conversion_value = value
        self.save(update_fields=[
            "converted", "converted_at", "conversion_value", "updated_at"
        ])
    
    def mark_meta_uploaded(self):
        """Mark as uploaded to Meta CAPI."""
        self.meta_uploaded = True
        self.meta_uploaded_at = timezone.now()
        self.save(update_fields=["meta_uploaded", "meta_uploaded_at", "updated_at"])
    
    def mark_google_uploaded(self):
        """Mark as uploaded to Google Measurement."""
        self.google_uploaded = True
        self.google_uploaded_at = timezone.now()
        self.save(update_fields=["google_uploaded", "google_uploaded_at", "updated_at"])


class LeadAttribution(models.Model):
    """
    Lead attribution record capturing first-touch and last-touch sources.
    
    Stored on the Lead for quick access.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lead_id = models.UUIDField(unique=True, db_index=True)
    
    # First touch attribution
    first_touch_source = models.CharField(max_length=50, blank=True)
    first_touch_medium = models.CharField(max_length=50, blank=True)
    first_touch_campaign = models.CharField(max_length=255, blank=True)
    first_touch_gclid = models.CharField(max_length=255, blank=True)
    first_touch_fbclid = models.CharField(max_length=255, blank=True)
    first_touch_at = models.DateTimeField(null=True, blank=True)
    
    # Last touch attribution (updated on each visit)
    last_touch_source = models.CharField(max_length=50, blank=True)
    last_touch_medium = models.CharField(max_length=50, blank=True)
    last_touch_campaign = models.CharField(max_length=255, blank=True)
    last_touch_gclid = models.CharField(max_length=255, blank=True)
    last_touch_fbclid = models.CharField(max_length=255, blank=True)
    last_touch_at = models.DateTimeField(null=True, blank=True)
    
    # Engagement metrics
    total_sessions = models.IntegerField(default=0)
    total_page_views = models.IntegerField(default=0)
    total_listing_views = models.IntegerField(default=0)
    
    # Engagement score (0.0 - 1.0)
    engagement_score = models.FloatField(default=0.0)
    
    # Preferred listing interests
    preferred_listings = models.JSONField(default=list, blank=True)
    preferred_locations = models.JSONField(default=list, blank=True)
    budget_range = models.JSONField(
        default=dict,
        blank=True,
        help_text='{"min": 1000000, "max": 5000000}'
    )
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = "core"
        db_table = "lead_attributions"
        indexes = [
            models.Index(fields=["lead_id"]),
            models.Index(fields=["engagement_score"]),
            models.Index(fields=["first_touch_source"]),
        ]
    
    def __str__(self):
        return f"Attribution for Lead {self.lead_id}"
    
    def update_last_touch(
        self,
        source: str,
        medium: str = None,
        campaign: str = None,
        gclid: str = None,
        fbclid: str = None,
    ):
        """Update last touch attribution."""
        self.last_touch_source = source
        self.last_touch_medium = medium or ""
        self.last_touch_campaign = campaign or ""
        self.last_touch_gclid = gclid or ""
        self.last_touch_fbclid = fbclid or ""
        self.last_touch_at = timezone.now()
        self.total_sessions += 1
        self.save()
    
    def calculate_engagement_score(self) -> float:
        """
        Calculate engagement score based on activity.
        
        Factors:
        - Session count
        - Listing views
        - Recency of last touch
        - Diversity of interests
        """
        score = 0.0
        
        # Session factor (max 0.3)
        session_score = min(self.total_sessions / 10, 0.3)
        score += session_score
        
        # Listing views factor (max 0.3)
        views_score = min(self.total_listing_views / 20, 0.3)
        score += views_score
        
        # Recency factor (max 0.2)
        if self.last_touch_at:
            days_since = (timezone.now() - self.last_touch_at).days
            if days_since <= 7:
                score += 0.2
            elif days_since <= 30:
                score += 0.1
            elif days_since <= 90:
                score += 0.05
        
        # Interest diversity factor (max 0.2)
        listing_count = len(self.preferred_listings)
        location_count = len(self.preferred_locations)
        diversity_score = min((listing_count + location_count) / 10, 0.2)
        score += diversity_score
        
        return min(score, 1.0)
    
    def update_engagement(self):
        """Recalculate and save engagement score."""
        self.engagement_score = self.calculate_engagement_score()
        self.save(update_fields=["engagement_score", "updated_at"])


class SessionAttribution(models.Model):
    """
    Session-level attribution for detailed tracking.
    
    Captures UTM context and click IDs per session.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    session_id = models.CharField(max_length=255, unique=True, db_index=True)
    lead_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Attribution
    source = models.CharField(max_length=50, blank=True)
    medium = models.CharField(max_length=50, blank=True)
    campaign = models.CharField(max_length=255, blank=True)
    content = models.CharField(max_length=255, blank=True)
    term = models.CharField(max_length=255, blank=True)
    
    # Click IDs
    gclid = models.CharField(max_length=255, blank=True)
    fbclid = models.CharField(max_length=255, blank=True)
    ttclid = models.CharField(max_length=255, blank=True)
    
    # Landing page
    landing_page_url = models.URLField(max_length=500, blank=True)
    landing_page_variant_id = models.UUIDField(null=True, blank=True)
    referrer = models.URLField(max_length=500, blank=True)
    
    # Device info
    device_type = models.CharField(max_length=50, blank=True)
    browser = models.CharField(max_length=100, blank=True)
    os = models.CharField(max_length=100, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    # Geo
    country = models.CharField(max_length=100, blank=True)
    region = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    
    # Session metrics
    page_views = models.IntegerField(default=0)
    listing_views = models.IntegerField(default=0)
    duration_seconds = models.IntegerField(default=0)
    
    # Conversion in session
    form_submitted = models.BooleanField(default=False)
    
    # Timestamps
    started_at = models.DateTimeField(auto_now_add=True)
    last_activity_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = "core"
        db_table = "session_attributions"
        indexes = [
            models.Index(fields=["session_id"]),
            models.Index(fields=["lead_id", "started_at"]),
            models.Index(fields=["gclid"]),
            models.Index(fields=["fbclid"]),
        ]
    
    def __str__(self):
        return f"Session {self.session_id[:16]}... ({self.source or 'direct'})"

