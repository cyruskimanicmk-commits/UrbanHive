"""
AdJob Model - Mirrors Meta/Google Ad Objects.

Treats AdJob as auditable jobs that execute only after approvals
and required step checks. Maps Meta Campaign, Ad Set, and Ad objects
to internal governed structures.
"""
import uuid
import hashlib
from decimal import Decimal
from datetime import datetime
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from core.models.user import User


class Platform(models.TextChoices):
    """Supported advertising platforms."""
    META = "meta", "Meta (Facebook/Instagram)"
    GOOGLE = "google", "Google Ads"
    LINKEDIN = "linkedin", "LinkedIn Ads"
    TIKTOK = "tiktok", "TikTok Ads"
    X = "x", "X (Twitter) Ads"


class AdJobType(models.TextChoices):
    """Type of ad job mapping to platform objects."""
    CAMPAIGN = "campaign", "Campaign"
    AD_SET = "adset", "Ad Set / Ad Group"
    AD = "ad", "Ad / Creative"


class AdJobState(models.TextChoices):
    """
    State machine for ad job governance.
    
    Requires approvals and step checks before execution.
    """
    DRAFT = "draft", "Draft"
    CONTENT_REVIEW = "content_review", "Content Review"
    BUDGET_REVIEW = "budget_review", "Budget Review"
    COMPLIANCE_REVIEW = "compliance_review", "Compliance Review"
    APPROVED = "approved", "Approved"
    STEPUP_VERIFIED = "stepup_verified", "Step-up Verified"
    SCHEDULED = "scheduled", "Scheduled"
    PUBLISHING = "publishing", "Publishing"
    LIVE = "live", "Live"
    PAUSED = "paused", "Paused"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"
    ROLLED_BACK = "rolled_back", "Rolled Back"


class CampaignObjective(models.TextChoices):
    """Standard campaign objectives across platforms."""
    AWARENESS = "awareness", "Brand Awareness"
    REACH = "reach", "Reach"
    TRAFFIC = "traffic", "Traffic"
    ENGAGEMENT = "engagement", "Engagement"
    LEAD_GEN = "lead_gen", "Lead Generation"
    CONVERSIONS = "conversions", "Conversions"
    SALES = "sales", "Sales / Catalog"
    APP_INSTALL = "app_install", "App Install"
    VIDEO_VIEWS = "video_views", "Video Views"


class AdJob(models.Model):
    """
    Unified Ad Job model representing Meta/Google ad objects.
    
    Every job is an auditable unit that must pass governance checks
    before execution. Maps platform-specific objects to internal structure.
    
    Hierarchy:
    - Campaign (AdJobType.CAMPAIGN)
      - Ad Set (AdJobType.AD_SET) 
        - Ad (AdJobType.AD)
    """
    
    # Primary identifiers
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    idempotency_key = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text="Prevents duplicate job creation"
    )
    
    # Platform and type
    platform = models.CharField(max_length=20, choices=Platform.choices)
    job_type = models.CharField(max_length=20, choices=AdJobType.choices)
    
    # Hierarchy (parent references)
    parent_campaign = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='ad_sets',
        limit_choices_to={'job_type': AdJobType.CAMPAIGN},
        help_text="Parent campaign for ad sets"
    )
    parent_ad_set = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='ads',
        limit_choices_to={'job_type': AdJobType.AD_SET},
        help_text="Parent ad set for ads"
    )
    
    # Platform account
    account_id = models.CharField(
        max_length=255,
        help_text="Platform ad account ID"
    )
    
    # Campaign-level fields
    name = models.CharField(max_length=255)
    objective = models.CharField(
        max_length=50,
        choices=CampaignObjective.choices,
        blank=True
    )
    
    # Budget (for campaigns and ad sets)
    daily_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))]
    )
    lifetime_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    
    # Scheduling
    scheduled_start = models.DateTimeField(null=True, blank=True)
    scheduled_end = models.DateTimeField(null=True, blank=True)
    
    # Targeting (ad set level)
    targeting = models.JSONField(
        default=dict,
        blank=True,
        help_text="Targeting criteria (location, demographics, interests)"
    )
    
    # Creative (ad level)
    creative = models.JSONField(
        default=dict,
        blank=True,
        help_text="Creative content (headlines, body, media, CTA)"
    )
    
    # Business anchoring
    listing_id = models.UUIDField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Associated listing for attribution"
    )
    location_id = models.UUIDField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Target location for the ad"
    )
    landing_page_variant_id = models.UUIDField(
        null=True,
        blank=True,
        help_text="Landing page variant with tracking"
    )
    
    # State machine
    state = models.CharField(
        max_length=20,
        choices=AdJobState.choices,
        default=AdJobState.DRAFT,
        db_index=True
    )
    
    # Risk scoring
    risk_score = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Calculated risk score (0-100)"
    )
    
    # Step-up verification
    stepup_token = models.CharField(max_length=255, blank=True)
    stepup_expires_at = models.DateTimeField(null=True, blank=True)
    
    # Platform response data
    platform_id = models.CharField(
        max_length=255,
        blank=True,
        db_index=True,
        help_text="ID returned by platform API (campaign/adset/ad ID)"
    )
    platform_status = models.CharField(
        max_length=50,
        blank=True,
        help_text="Platform-reported status"
    )
    platform_response = models.JSONField(
        default=dict,
        blank=True,
        help_text="Full response from platform API"
    )
    
    # Performance metrics (synced from platform)
    impressions = models.BigIntegerField(default=0)
    clicks = models.BigIntegerField(default=0)
    spend = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0")
    )
    conversions = models.IntegerField(default=0)
    conversion_value = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0")
    )
    last_metrics_sync = models.DateTimeField(null=True, blank=True)
    
    # Drift detection
    platform_checksum = models.CharField(
        max_length=64,
        blank=True,
        help_text="Checksum of platform state for drift detection"
    )
    has_drift = models.BooleanField(default=False)
    drift_details = models.JSONField(default=dict, blank=True)
    drift_detected_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_ad_jobs'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Publishing metadata
    published_at = models.DateTimeField(null=True, blank=True)
    published_by = models.ForeignKey(
        User,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='published_ad_jobs'
    )
    
    # Failure handling
    failure_reason = models.TextField(blank=True)
    retry_count = models.IntegerField(default=0)
    
    class Meta:
        db_table = "ad_jobs"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['platform', 'job_type', 'state']),
            models.Index(fields=['account_id', 'platform_id']),
            models.Index(fields=['listing_id', 'state']),
            models.Index(fields=['created_by', 'state']),
            models.Index(fields=['has_drift', 'state']),
        ]
    
    def __str__(self):
        return f"{self.platform} {self.job_type} - {self.name} ({self.state})"
    
    # Valid state transitions
    VALID_TRANSITIONS = {
        AdJobState.DRAFT: [AdJobState.CONTENT_REVIEW, AdJobState.BUDGET_REVIEW],
        AdJobState.CONTENT_REVIEW: [AdJobState.DRAFT, AdJobState.BUDGET_REVIEW, AdJobState.COMPLIANCE_REVIEW],
        AdJobState.BUDGET_REVIEW: [AdJobState.DRAFT, AdJobState.COMPLIANCE_REVIEW, AdJobState.APPROVED],
        AdJobState.COMPLIANCE_REVIEW: [AdJobState.DRAFT, AdJobState.APPROVED, AdJobState.FAILED],
        AdJobState.APPROVED: [AdJobState.STEPUP_VERIFIED, AdJobState.FAILED],
        AdJobState.STEPUP_VERIFIED: [AdJobState.SCHEDULED, AdJobState.PUBLISHING, AdJobState.FAILED],
        AdJobState.SCHEDULED: [AdJobState.PUBLISHING, AdJobState.FAILED],
        AdJobState.PUBLISHING: [AdJobState.LIVE, AdJobState.FAILED],
        AdJobState.LIVE: [AdJobState.PAUSED, AdJobState.COMPLETED, AdJobState.ROLLED_BACK],
        AdJobState.PAUSED: [AdJobState.LIVE, AdJobState.COMPLETED, AdJobState.ROLLED_BACK],
        AdJobState.COMPLETED: [],
        AdJobState.FAILED: [AdJobState.DRAFT, AdJobState.SCHEDULED],
        AdJobState.ROLLED_BACK: [],
    }
    
    def can_transition_to(self, new_state: str) -> bool:
        """Check if state transition is valid."""
        return new_state in self.VALID_TRANSITIONS.get(self.state, [])
    
    def calculate_risk_score(self) -> int:
        """Calculate risk score based on budget, targeting, and creative."""
        score = 0
        
        # Budget risk
        if self.daily_budget:
            if self.daily_budget > 10000:
                score += 30
            elif self.daily_budget > 5000:
                score += 20
            elif self.daily_budget > 1000:
                score += 10
        
        if self.lifetime_budget:
            if self.lifetime_budget > 100000:
                score += 25
            elif self.lifetime_budget > 50000:
                score += 15
            elif self.lifetime_budget > 10000:
                score += 5
        
        # Platform risk multiplier
        platform_multipliers = {
            Platform.META: 1.2,
            Platform.GOOGLE: 1.0,
            Platform.TIKTOK: 1.5,
            Platform.LINKEDIN: 0.8,
            Platform.X: 1.3,
        }
        score = int(score * platform_multipliers.get(self.platform, 1.0))
        
        # Targeting risk (broad targeting = higher risk)
        if self.targeting:
            if not self.targeting.get('geo_targeting'):
                score += 15  # No geo targeting
            if not self.targeting.get('age_min'):
                score += 10  # No age restriction
        
        # Creative risk
        if self.creative:
            if self.creative.get('external_url'):
                score += 10
            if len(self.creative.get('body', '')) > 500:
                score += 5
        
        # Job type risk
        if self.job_type == AdJobType.CAMPAIGN:
            score += 10  # Campaign-level changes are higher risk
        
        return min(score, 100)
    
    def save(self, *args, **kwargs):
        """Override save to calculate risk score and validate transitions."""
        # Calculate risk score
        self.risk_score = self.calculate_risk_score()
        
        # Validate state transition
        if self.pk:
            original = AdJob.objects.get(pk=self.pk)
            if original.state != self.state and not self.can_transition_to(self.state):
                raise ValueError(
                    f"Invalid state transition from {original.state} to {self.state}"
                )
        
        super().save(*args, **kwargs)
    
    def compute_platform_checksum(self) -> str:
        """Compute checksum of current state for drift detection."""
        import json
        state_data = {
            'name': self.name,
            'objective': self.objective,
            'daily_budget': str(self.daily_budget) if self.daily_budget else None,
            'lifetime_budget': str(self.lifetime_budget) if self.lifetime_budget else None,
            'targeting': self.targeting,
            'creative': self.creative,
            'scheduled_start': self.scheduled_start.isoformat() if self.scheduled_start else None,
            'scheduled_end': self.scheduled_end.isoformat() if self.scheduled_end else None,
        }
        payload = json.dumps(state_data, sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()
    
    def detect_drift(self, platform_state: dict) -> bool:
        """
        Detect drift between local state and platform state.
        
        Called during reconciliation sync.
        """
        import json
        
        platform_checksum = hashlib.sha256(
            json.dumps(platform_state, sort_keys=True).encode()
        ).hexdigest()
        
        local_checksum = self.compute_platform_checksum()
        
        if platform_checksum != local_checksum:
            self.has_drift = True
            self.drift_detected_at = timezone.now()
            self.drift_details = {
                'local_checksum': local_checksum,
                'platform_checksum': platform_checksum,
                'platform_state': platform_state,
            }
            self.save(update_fields=[
                'has_drift', 'drift_detected_at', 'drift_details', 'updated_at'
            ])
            return True
        
        return False


class AdJobReview(models.Model):
    """Review records for ad jobs - content, budget, compliance."""
    
    REVIEW_TYPE_CHOICES = [
        ('content', 'Content Review'),
        ('budget', 'Budget Review'),
        ('compliance', 'Compliance Review'),
        ('final', 'Final Approval'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('escalated', 'Escalated'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ad_job = models.ForeignKey(AdJob, on_delete=models.CASCADE, related_name='reviews')
    review_type = models.CharField(max_length=20, choices=REVIEW_TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ad_job_reviews')
    comments = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    
    # For budget reviews
    budget_approved = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    
    # Compliance flags
    compliance_flags = models.JSONField(default=list, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "ad_job_reviews"
        unique_together = ['ad_job', 'review_type', 'reviewer']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.review_type} - {self.status} by {self.reviewer.email}"


class AdSpendChange(models.Model):
    """
    Audit log for spend changes requiring dual control approval.
    
    Requires Admin 1 and Admin 2 approval for high-risk changes.
    """
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('executed', 'Executed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ad_job = models.ForeignKey(AdJob, on_delete=models.CASCADE, related_name='spend_changes')
    
    # Change details
    previous_daily_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    new_daily_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    previous_lifetime_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    new_lifetime_budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True
    )
    
    change_reason = models.TextField()
    
    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    
    # Dual control approvals
    requested_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='requested_spend_changes'
    )
    admin1_approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='admin1_approved_spend_changes'
    )
    admin1_approved_at = models.DateTimeField(null=True, blank=True)
    admin2_approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='admin2_approved_spend_changes'
    )
    admin2_approved_at = models.DateTimeField(null=True, blank=True)
    
    # Execution
    executed_at = models.DateTimeField(null=True, blank=True)
    execution_result = models.JSONField(default=dict, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "ad_spend_changes"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Spend change for {self.ad_job.name} ({self.status})"
    
    def requires_dual_approval(self) -> bool:
        """Determine if change requires dual control."""
        # Calculate change magnitude
        daily_change = 0
        if self.previous_daily_budget and self.new_daily_budget:
            daily_change = abs(float(self.new_daily_budget) - float(self.previous_daily_budget))
        
        lifetime_change = 0
        if self.previous_lifetime_budget and self.new_lifetime_budget:
            lifetime_change = abs(float(self.new_lifetime_budget) - float(self.previous_lifetime_budget))
        
        # Threshold for dual approval (configure in settings)
        return daily_change > 5000 or lifetime_change > 50000
    
    def is_fully_approved(self) -> bool:
        """Check if change has all required approvals."""
        if self.requires_dual_approval():
            return self.admin1_approved_by and self.admin2_approved_by
        return self.admin1_approved_by is not None









