"""
SocialJob model and related models for governed social publishing.
"""
import uuid
from django.db import models
from django.contrib.postgres.fields import JSONField
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from core.models.user import User


class SocialJob(models.Model):
    """
    Unified SocialJob model supporting multiple social platforms.
    Every job is an auditable unit that must pass governance checks.
    """

    # Primary identifiers
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    idempotency_key = models.CharField(max_length=255, unique=True, db_index=True,
                                      help_text="Prevents duplicate job creation")

    # Platform and targeting
    CHANNEL_CHOICES = [
        ('x', 'X (Twitter)'),
        ('facebook', 'Facebook'),
        ('instagram', 'Instagram'),
        ('tiktok', 'TikTok'),
        ('linkedin', 'LinkedIn'),
    ]
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES)

    target_account = models.CharField(max_length=255,
                                     help_text="Platform account handle or page ID")

    POST_TYPE_CHOICES = [
        ('text', 'Text Post'),
        ('image', 'Single Image'),
        ('video', 'Video'),
        ('carousel', 'Image Carousel'),
        ('story', 'Story'),
        ('reel', 'Reel/Short Video'),
        ('ad', 'Advertisement'),
        ('boost', 'Post Boost'),
    ]
    post_type = models.CharField(max_length=20, choices=POST_TYPE_CHOICES)

    # Content
    content = models.TextField(help_text="Main post content")
    hashtags = models.TextField(blank=True, help_text="Comma-separated hashtags")
    mentions = models.TextField(blank=True, help_text="Comma-separated user mentions")

    # Media attachments
    media_attachments = JSONField(default=list,
                                 help_text="List of media objects with URLs, types, metadata")

    # Links and URLs
    links = JSONField(default=list,
                     help_text="List of links with display text and target URLs")

    # Scheduling
    scheduled_at = models.DateTimeField(null=True, blank=True)
    timezone = models.CharField(max_length=50, default='UTC')

    # Business anchoring
    BUSINESS_ANCHOR_TYPES = [
        ('listing', 'Property Listing'),
        ('project', 'Real Estate Project'),
        ('event', 'Marketing Event'),
        ('campaign', 'Marketing Campaign'),
    ]
    business_anchor_type = models.CharField(max_length=20, choices=BUSINESS_ANCHOR_TYPES)
    business_anchor_id = models.UUIDField(help_text="ID of the anchored business object")

    # Correlation IDs for attribution
    crm_correlation_id = models.CharField(max_length=255, blank=True,
                                         help_text="CRM system correlation ID")
    analytics_correlation_id = models.CharField(max_length=255, blank=True,
                                               help_text="Analytics system correlation ID")

    # State machine
    STATE_CHOICES = [
        ('draft', 'Draft'),
        ('brand_review', 'Brand Review'),
        ('compliance_review', 'Compliance Review'),
        ('approved', 'Approved'),
        ('stepup_verified', 'Step-up Verified'),
        ('scheduled', 'Scheduled'),
        ('published', 'Published'),
        ('failed', 'Failed'),
        ('rolled_back', 'Rolled Back'),
    ]
    state = models.CharField(max_length=20, choices=STATE_CHOICES, default='draft')

    # Risk scoring (calculated field)
    risk_score = models.IntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(100)],
                                    help_text="Calculated risk score (0-100)")

    # Step-up verification
    stepup_token = models.CharField(max_length=255, blank=True,
                                   help_text="Token for step-up verification window")
    stepup_expires_at = models.DateTimeField(null=True, blank=True)

    # Platform response data
    platform_post_id = models.CharField(max_length=255, blank=True,
                                       help_text="ID returned by platform API")
    platform_response = JSONField(default=dict,
                                 help_text="Full response from platform API")

    # Metadata
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_social_jobs')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Publishing metadata
    published_at = models.DateTimeField(null=True, blank=True)
    published_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL,
                                    related_name='published_social_jobs')

    # Failure handling
    failure_reason = models.TextField(blank=True)
    retry_count = models.IntegerField(default=0)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['channel', 'state']),
            models.Index(fields=['business_anchor_type', 'business_anchor_id']),
            models.Index(fields=['scheduled_at']),
            models.Index(fields=['created_by', 'state']),
        ]

    def __str__(self):
        return f"{self.channel} {self.post_type} - {self.state}"

    def can_transition_to(self, new_state):
        """Check if state transition is valid."""
        valid_transitions = {
            'draft': ['brand_review', 'compliance_review'],
            'brand_review': ['draft', 'compliance_review', 'approved'],
            'compliance_review': ['draft', 'brand_review', 'approved'],
            'approved': ['stepup_verified', 'failed'],
            'stepup_verified': ['scheduled', 'published', 'failed'],
            'scheduled': ['published', 'failed'],
            'published': ['rolled_back'],
            'failed': ['draft', 'scheduled'],  # Allow retry or reschedule
            'rolled_back': [],  # Terminal state
        }
        return new_state in valid_transitions.get(self.state, [])

    def calculate_risk_score(self):
        """Calculate risk score based on content, targeting, and platform."""
        score = 0

        # Platform reach factors
        platform_multipliers = {
            'x': 1.0,
            'facebook': 1.2,
            'instagram': 1.1,
            'tiktok': 1.5,  # Higher reach potential
            'linkedin': 0.8,  # More professional
        }
        score += 20 * platform_multipliers.get(self.channel, 1.0)

        # Content factors
        if len(self.content) > 280:  # Long content
            score += 10

        if self.hashtags.count('#') > 5:  # Many hashtags
            score += 5

        # Link factors
        if self.links:
            score += 15  # External links increase risk
            for link in self.links:
                if 'http' in link.get('url', ''):
                    score += 5  # External HTTP links

        # Media factors
        if self.media_attachments:
            score += 10
            if len(self.media_attachments) > 1:
                score += 5  # Multiple media

        # Post type factors
        if self.post_type in ['ad', 'boost']:
            score += 25  # Ads have higher compliance risk

        # Business anchor validation
        if not self.business_anchor_id:
            score += 20  # Unanchored content is higher risk

        return min(int(score), 100)

    def save(self, *args, **kwargs):
        """Override save to calculate risk score and validate state transitions."""
        # Calculate risk score on save
        self.risk_score = self.calculate_risk_score()

        # Validate state transition if updating existing instance
        if self.pk:
            original = SocialJob.objects.get(pk=self.pk)
            if original.state != self.state and not self.can_transition_to(self.state):
                raise ValueError(f"Invalid state transition from {original.state} to {self.state}")

        super().save(*args, **kwargs)


class SocialJobReview(models.Model):
    """
    Review records for social jobs - brand, compliance, etc.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    social_job = models.ForeignKey(SocialJob, on_delete=models.CASCADE, related_name='reviews')

    REVIEW_TYPE_CHOICES = [
        ('brand', 'Brand Review'),
        ('compliance', 'Compliance Review'),
        ('final', 'Final Approval'),
    ]
    review_type = models.CharField(max_length=20, choices=REVIEW_TYPE_CHOICES)

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('escalated', 'Escalated'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='social_job_reviews')
    comments = models.TextField(blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    # Risk assessment
    risk_assessment = models.TextField(blank=True,
                                      help_text="Reviewer's risk assessment notes")
    compliance_flags = JSONField(default=list,
                                help_text="List of compliance flags identified")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['social_job', 'review_type', 'reviewer']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.review_type} - {self.status} by {self.reviewer.email}"


class StepUpVerification(models.Model):
    """
    Records of step-up verification events for publishing.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    social_job = models.ForeignKey(SocialJob, on_delete=models.CASCADE,
                                  related_name='stepup_verifications')

    METHOD_CHOICES = [
        ('webauthn', 'WebAuthn'),
        ('totp', 'TOTP'),
        ('push', 'Push Notification'),
    ]
    method = models.CharField(max_length=20, choices=METHOD_CHOICES)

    user = models.ForeignKey(User, on_delete=models.CASCADE,
                            related_name='stepup_verifications')

    # Verification details
    challenge = models.CharField(max_length=255, help_text="Cryptographic challenge")
    response = models.TextField(help_text="Verification response data")

    # Device and identity
    device_fingerprint = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(blank=True, null=True)
    user_agent = models.TextField(blank=True)

    # Content integrity
    content_hash = models.CharField(max_length=128,
                                   help_text="SHA256 hash of job content at verification time")

    # Audit signature
    signature = models.TextField(help_text="Cryptographic signature of verification event")

    verified_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()

    # Validity
    is_valid = models.BooleanField(default=True)
    invalidation_reason = models.TextField(blank=True)

    class Meta:
        ordering = ['-verified_at']
        indexes = [
            models.Index(fields=['social_job', 'is_valid']),
            models.Index(fields=['expires_at']),
        ]

    def __str__(self):
        return f"{self.method} verification for job {self.social_job.id}"

    def is_expired(self):
        return timezone.now() > self.expires_at

    def invalidate(self, reason):
        """Mark verification as invalid."""
        self.is_valid = False
        self.invalidation_reason = reason
        self.save()
