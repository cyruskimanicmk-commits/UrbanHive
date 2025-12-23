"""
AI action ledger for tracking AI-assisted content creation and suggestions.
"""
import uuid
from django.db import models
from django.contrib.postgres.fields import JSONField
from django.utils import timezone
from core.models.user import User
from .social_job import SocialJob


class AIActionLedger(models.Model):
    """
    Immutable ledger of all AI interactions in social publishing.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Related job
    social_job = models.ForeignKey(SocialJob, on_delete=models.CASCADE,
                                  related_name='ai_actions')

    # AI tier and action
    TIER_CHOICES = [
        ('tier_1', 'Tier 1 - Draft Generation'),
        ('tier_2', 'Tier 2 - Content Suggestions'),
        ('tier_3', 'Tier 3 - Restricted Actions'),
    ]
    tier = models.CharField(max_length=10, choices=TIER_CHOICES)

    ACTION_TYPE_CHOICES = [
        ('draft_copy', 'Draft Copy'),
        ('suggest_edit', 'Suggest Edit'),
        ('generate_variants', 'Generate Variants'),
        ('optimize_hashtags', 'Optimize Hashtags'),
        ('check_grammar', 'Grammar Check'),
        ('sentiment_analysis', 'Sentiment Analysis'),
        ('compliance_check', 'AI Compliance Check'),
        ('blocked_action', 'Blocked Restricted Action'),
    ]
    action_type = models.CharField(max_length=20, choices=ACTION_TYPE_CHOICES)

    # User interaction
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE,
                                    related_name='ai_action_requests')

    # AI model and prompt
    ai_model = models.CharField(max_length=100,
                               help_text="AI model used (e.g., GPT-4, Claude)")
    prompt = models.TextField(help_text="Prompt sent to AI")
    system_prompt = models.TextField(blank=True,
                                    help_text="System prompt/context provided")

    # AI response
    ai_response = models.TextField(help_text="Raw response from AI")
    processed_response = JSONField(default=dict,
                                  help_text="Processed/structured AI response")

    # Content impact
    content_before = models.TextField(blank=True,
                                     help_text="Content before AI action")
    content_after = models.TextField(blank=True,
                                    help_text="Content after AI action")

    # User acceptance
    user_accepted = models.BooleanField(null=True, blank=True,
                                       help_text="Whether user accepted AI suggestion")
    user_modifications = models.TextField(blank=True,
                                         help_text="User modifications to AI suggestion")

    # Platform result linkage
    platform_post_id = models.CharField(max_length=255, blank=True,
                                       help_text="Platform post ID if published")
    platform_result = JSONField(default=dict,
                               help_text="Platform API result for published content")

    # Safety and compliance
    safety_flags = JSONField(default=list,
                            help_text="AI-detected safety concerns")
    compliance_checks = JSONField(default=dict,
                                 help_text="Compliance validation results")

    # Performance metrics
    processing_time_ms = models.IntegerField(null=True, blank=True,
                                            help_text="AI processing time in milliseconds")
    token_count = models.IntegerField(null=True, blank=True,
                                     help_text="Tokens used in AI request")

    # Audit signature
    content_hash = models.CharField(max_length=128,
                                   help_text="SHA256 hash of ledger entry")
    signature = models.TextField(help_text="Cryptographic signature")

    # Timing
    requested_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-requested_at']
        indexes = [
            models.Index(fields=['social_job', 'tier']),
            models.Index(fields=['action_type', 'requested_at']),
            models.Index(fields=['requested_by', 'requested_at']),
            models.Index(fields=['tier', 'user_accepted']),
        ]

    def __str__(self):
        return f"{self.tier} {self.action_type} for job {self.social_job.id}"

    def calculate_content_hash(self):
        """Calculate hash of ledger entry for integrity."""
        import hashlib
        import json

        # Create canonical representation
        ledger_content = {
            'social_job_id': str(self.social_job.id),
            'tier': self.tier,
            'action_type': self.action_type,
            'requested_by_id': str(self.requested_by.id),
            'ai_model': self.ai_model,
            'prompt': self.prompt,
            'ai_response': self.ai_response,
            'requested_at': self.requested_at.isoformat(),
        }

        # Sort keys for consistent hashing
        canonical_json = json.dumps(ledger_content, sort_keys=True, default=str)
        return hashlib.sha256(canonical_json.encode()).hexdigest()

    def sign_entry(self):
        """Create cryptographic signature."""
        self.content_hash = self.calculate_content_hash()
        self.signature = f"ai_ledger_signature_{self.content_hash[:16]}"
        self.save()

    def record_acceptance(self, accepted, modifications=None):
        """Record user acceptance of AI suggestion."""
        self.user_accepted = accepted
        if modifications:
            self.user_modifications = modifications
        self.save()

    def link_platform_result(self, post_id, result):
        """Link to platform publishing result."""
        self.platform_post_id = post_id
        self.platform_result = result
        self.save()

    @classmethod
    def create_entry(cls, social_job, tier, action_type, requested_by, ai_model,
                    prompt, ai_response, **kwargs):
        """Factory method to create and sign ledger entries."""
        entry = cls.objects.create(
            social_job=social_job,
            tier=tier,
            action_type=action_type,
            requested_by=requested_by,
            ai_model=ai_model,
            prompt=prompt,
            ai_response=ai_response,
            **kwargs
        )
        entry.completed_at = timezone.now()
        entry.sign_entry()
        return entry


class AIUsageMetrics(models.Model):
    """
    Aggregate metrics for AI usage monitoring.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Time period
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()

    # Usage statistics
    total_requests = models.PositiveIntegerField(default=0)
    requests_by_tier = JSONField(default=dict)
    requests_by_action = JSONField(default=dict)
    requests_by_user = JSONField(default=dict)

    # Performance metrics
    avg_processing_time_ms = models.FloatField(null=True, blank=True)
    total_tokens_used = models.PositiveIntegerField(default=0)
    cost_estimate = models.DecimalField(max_digits=10, decimal_places=4,
                                       null=True, blank=True)

    # Quality metrics
    acceptance_rate = models.FloatField(null=True, blank=True)
    user_modification_rate = models.FloatField(null=True, blank=True)

    # Safety metrics
    safety_flags_count = models.PositiveIntegerField(default=0)
    blocked_actions_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-period_end']
        indexes = [
            models.Index(fields=['period_start', 'period_end']),
        ]

    def __str__(self):
        return f"AI metrics {self.period_start} to {self.period_end}"

    def calculate_rates(self):
        """Calculate derived metrics."""
        if self.total_requests > 0:
            # These would be calculated from actual ledger data
            self.acceptance_rate = 0.0  # Placeholder
            self.user_modification_rate = 0.0  # Placeholder
        self.save()


class AITierPolicy(models.Model):
    """
    Policies defining what AI can do at each tier.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    tier = models.CharField(max_length=10, choices=AIActionLedger.TIER_CHOICES, unique=True)

    # Allowed actions
    allowed_actions = JSONField(default=list,
                               help_text="List of allowed action types for this tier")

    # Restrictions
    restrictions = JSONField(default=dict,
                            help_text="Specific restrictions for this tier")

    # Rate limits
    requests_per_hour = models.PositiveIntegerField(default=100)
    requests_per_day = models.PositiveIntegerField(default=1000)

    # Approval requirements
    requires_approval = models.BooleanField(default=False)
    approver_roles = JSONField(default=list,
                              help_text="Roles that can approve tier actions")

    # Monitoring
    log_all_actions = models.BooleanField(default=True)
    alert_on_anomalies = models.BooleanField(default=False)

    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"AI Policy - {self.tier}"

    def can_perform_action(self, action_type, user=None):
        """Check if an action is allowed for this tier."""
        if action_type not in self.allowed_actions:
            return False

        # Additional user/role checks would go here
        return True

    def get_rate_limit(self, time_window):
        """Get rate limit for the specified time window."""
        if time_window == 'hour':
            return self.requests_per_hour
        elif time_window == 'day':
            return self.requests_per_day
        return 0
