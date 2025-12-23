"""
Dynamic demand ranking service for listings.
Demand-driven, time-aware, and resistant to gaming by repeated views.
"""
import uuid
from decimal import Decimal
from django.db import models
from django.contrib.contenttypes.fields import GenericForeignKey
from django.utils import timezone
from django.core.cache import cache
from django.conf import settings
from .land_assets import Project, Parcel, Plot
from .party import Party


class DemandScore(models.Model):
    """
    Single Demand Score that is recalculated frequently and cached for fast website loading.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Target listing (can be Project, Parcel, or Plot)
    content_type = models.ForeignKey(
        "contenttypes.ContentType",
        on_delete=models.CASCADE
    )
    object_id = models.UUIDField()
    listing = GenericForeignKey("content_type", "object_id")
    
    # Location normalization
    location = models.CharField(max_length=255, db_index=True)  # e.g., "Machakos Matatuu", "Kiambu Juja Farm"
    inventory_count = models.PositiveIntegerField(
        default=1,
        help_text="Number of available listings in this location for normalization"
    )
    
    # Demand Score (recalculated frequently)
    score = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        default=Decimal("0"),
        db_index=True
    )
    normalized_score = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        default=Decimal("0"),
        db_index=True,
        help_text="Score normalized by inventory count"
    )
    
    # Weighted signals (strong signals)
    qualified_inquiries_count = models.PositiveIntegerField(default=0)
    site_visit_bookings_count = models.PositiveIntegerField(default=0)
    reservation_holds_count = models.PositiveIntegerField(default=0)
    deposit_receipts_count = models.PositiveIntegerField(default=0)
    crm_stage_progression_count = models.PositiveIntegerField(default=0)
    
    # Softer signals
    saves_count = models.PositiveIntegerField(default=0)
    map_pin_clicks_count = models.PositiveIntegerField(default=0)
    phone_taps_count = models.PositiveIntegerField(default=0)
    whatsapp_starts_count = models.PositiveIntegerField(default=0)
    repeat_searches_count = models.PositiveIntegerField(default=0)
    
    # Time decay tracking
    last_signal_at = models.DateTimeField(null=True, blank=True)
    signals_7d = models.PositiveIntegerField(default=0)
    signals_30d = models.PositiveIntegerField(default=0)
    signals_90d = models.PositiveIntegerField(default=0)
    
    # Exploration rate
    exploration_boost = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        default=Decimal("0"),
        help_text="Controlled exploration rate for new listings"
    )
    
    # Manual boost (requires approval)
    manual_boost = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        default=Decimal("0")
    )
    manual_boost_reason = models.TextField(blank=True)
    manual_boost_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_demand_boosts"
    )
    manual_boost_approved_at = models.DateTimeField(null=True, blank=True)
    
    # Ranking metadata
    rank = models.PositiveIntegerField(null=True, blank=True, db_index=True)
    previous_rank = models.PositiveIntegerField(null=True, blank=True)
    rank_change = models.IntegerField(default=0)
    
    # Cache timestamp
    calculated_at = models.DateTimeField(auto_now=True)
    cache_key = models.CharField(max_length=255, blank=True)
    
    class Meta:
        db_table = "demand_scores"
        unique_together = [["content_type", "object_id"]]
        indexes = [
            models.Index(fields=["location", "-normalized_score"]),
            models.Index(fields=["-score"]),
            models.Index(fields=["rank"]),
            models.Index(fields=["calculated_at"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Demand Score: {self.listing} - {self.score}"
    
    def calculate_score(self):
        """
        Calculate demand score with weighted signals and time decay.
        """
        from datetime import timedelta
        import math
        
        now = timezone.now()
        
        # Strong signals (higher weights)
        strong_signals = (
            self.qualified_inquiries_count * 10 +
            self.site_visit_bookings_count * 15 +
            self.reservation_holds_count * 20 +
            self.deposit_receipts_count * 25 +
            self.crm_stage_progression_count * 12
        )
        
        # Softer signals (lower weights)
        soft_signals = (
            self.saves_count * 2 +
            self.map_pin_clicks_count * 1 +
            self.phone_taps_count * 3 +
            self.whatsapp_starts_count * 4 +
            self.repeat_searches_count * 2
        )
        
        # Time decay (exponential decay)
        if self.last_signal_at:
            days_since_last_signal = (now - self.last_signal_at).days
            time_decay = math.exp(-days_since_last_signal / 30.0)  # 30-day half-life
        else:
            time_decay = 0
        
        # Apply time decay
        decayed_strong = strong_signals * time_decay
        decayed_soft = soft_signals * time_decay
        
        # Base score
        base_score = decayed_strong + decayed_soft
        
        # Normalize by inventory count (so smaller markets aren't disadvantaged)
        if self.inventory_count > 0:
            normalized = base_score / math.sqrt(self.inventory_count)
        else:
            normalized = base_score
        
        # Add exploration boost for new listings
        exploration = self.exploration_boost
        
        # Add manual boost (if approved)
        manual = self.manual_boost
        
        # Final score
        self.score = Decimal(str(base_score + exploration + manual))
        self.normalized_score = Decimal(str(normalized + exploration + manual))
        
        self.calculated_at = now
        self.save()
        
        # Cache the score
        cache_key = f"demand_score_{self.content_type_id}_{self.object_id}"
        cache.set(cache_key, float(self.normalized_score), timeout=300)  # 5 minutes
        self.cache_key = cache_key
        
        return self.normalized_score


class DemandSignal(models.Model):
    """
    Individual demand signal event.
    """
    
    SIGNAL_TYPES = [
        ("qualified_inquiry", "Qualified Inquiry"),
        ("site_visit_booking", "Site Visit Booking"),
        ("reservation_hold", "Reservation Hold"),
        ("deposit_receipt", "Deposit Receipt"),
        ("crm_stage_progression", "CRM Stage Progression"),
        ("save", "Save"),
        ("map_pin_click", "Map Pin Click"),
        ("phone_tap", "Phone Tap"),
        ("whatsapp_start", "WhatsApp Start"),
        ("repeat_search", "Repeat Search"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Target listing
    content_type = models.ForeignKey(
        "contenttypes.ContentType",
        on_delete=models.CASCADE
    )
    object_id = models.UUIDField()
    listing = GenericForeignKey("content_type", "object_id")
    
    # Signal details
    signal_type = models.CharField(max_length=50, choices=SIGNAL_TYPES, db_index=True)
    signal_value = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        default=Decimal("1")
    )
    
    # Attribution
    party = models.ForeignKey(
        Party,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="demand_signals"
    )
    session_id = models.CharField(max_length=255, blank=True, db_index=True)
    
    # Gaming resistance
    is_valid = models.BooleanField(default=True)
    is_duplicate = models.BooleanField(default=False)
    duplicate_check_hash = models.CharField(max_length=64, blank=True, db_index=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    class Meta:
        db_table = "demand_signals"
        indexes = [
            models.Index(fields=["content_type", "object_id", "-created_at"]),
            models.Index(fields=["signal_type", "-created_at"]),
            models.Index(fields=["duplicate_check_hash"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.get_signal_type_display()} - {self.listing}"


class DemandRankingAnalytics(models.Model):
    """
    Analytics showing ranking drivers per listing.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    demand_score = models.OneToOneField(
        DemandScore,
        on_delete=models.CASCADE,
        related_name="analytics"
    )
    
    # Ranking drivers breakdown
    strong_signals_contribution = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        default=Decimal("0")
    )
    soft_signals_contribution = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        default=Decimal("0")
    )
    time_decay_factor = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        default=Decimal("1")
    )
    normalization_factor = models.DecimalField(
        max_digits=10,
        decimal_places=4,
        default=Decimal("1")
    )
    exploration_boost_applied = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        default=Decimal("0")
    )
    manual_boost_applied = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        default=Decimal("0")
    )
    
    # Trend analysis
    score_7d_ago = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    score_30d_ago = models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)
    score_trend = models.CharField(
        max_length=20,
        choices=[
            ("rising", "Rising"),
            ("falling", "Falling"),
            ("stable", "Stable"),
        ],
        default="stable"
    )
    
    # Calculated at
    calculated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "demand_ranking_analytics"
        app_label = "core"
    
    def __str__(self):
        return f"Analytics for {self.demand_score.listing}"





