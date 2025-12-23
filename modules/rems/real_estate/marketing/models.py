"""
Marketing Orchestration Models.

Unified marketing module that mirrors Meta Business Suite workflows with:
- Content briefs, creative templates, asset library
- Brand rules, approvals, schedules, takedown workflows
- Drift control and reconciliation
"""
import uuid
from datetime import datetime
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


class AssetType(models.TextChoices):
    """Types of marketing assets."""
    IMAGE = "image", "Image"
    VIDEO = "video", "Video"
    DOCUMENT = "document", "Document"
    TEMPLATE = "template", "Template"
    LOGO = "logo", "Logo"
    BRAND_GUIDE = "brand_guide", "Brand Guide"


class ContentStatus(models.TextChoices):
    """Content workflow status."""
    DRAFT = "draft", "Draft"
    BRIEF_REVIEW = "brief_review", "Brief Review"
    CREATIVE_REVIEW = "creative_review", "Creative Review"
    BRAND_REVIEW = "brand_review", "Brand Review"
    COMPLIANCE_REVIEW = "compliance_review", "Compliance Review"
    APPROVED = "approved", "Approved"
    SCHEDULED = "scheduled", "Scheduled"
    PUBLISHED = "published", "Published"
    PAUSED = "paused", "Paused"
    ARCHIVED = "archived", "Archived"


class ScheduleType(models.TextChoices):
    """Types of content schedules."""
    IMMEDIATE = "immediate", "Immediate"
    SCHEDULED = "scheduled", "Scheduled"
    RECURRING = "recurring", "Recurring"
    TRIGGERED = "triggered", "Event Triggered"


class AssetLibrary(models.Model):
    """
    Centralized asset library with brand governance.
    
    All marketing assets stored with approval status and usage rules.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Asset details
    name = models.CharField(max_length=255)
    asset_type = models.CharField(max_length=20, choices=AssetType.choices)
    file_url = models.URLField(max_length=500)
    thumbnail_url = models.URLField(max_length=500, blank=True)
    
    # Metadata
    file_size_bytes = models.BigIntegerField(null=True, blank=True)
    dimensions = models.JSONField(default=dict, blank=True)  # width, height
    duration_seconds = models.IntegerField(null=True, blank=True)  # for video
    format = models.CharField(max_length=50, blank=True)
    
    # Organization
    folder = models.CharField(max_length=255, blank=True, db_index=True)
    tags = models.JSONField(default=list, blank=True)
    
    # Brand rules
    is_brand_approved = models.BooleanField(default=False)
    brand_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_assets'
    )
    brand_approved_at = models.DateTimeField(null=True, blank=True)
    usage_restrictions = models.JSONField(
        default=dict,
        blank=True,
        help_text="Channels, dates, campaigns where asset can be used"
    )
    
    # Expiry
    expires_at = models.DateTimeField(null=True, blank=True)
    
    # Audit
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='uploaded_assets'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "marketing_asset_library"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['asset_type', 'is_brand_approved']),
            models.Index(fields=['folder', 'asset_type']),
        ]
        verbose_name = "Marketing Asset"
        verbose_name_plural = "Marketing Assets"
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.name} ({self.get_asset_type_display()})"


class BrandRule(models.Model):
    """
    Brand governance rules for content approval.
    
    Defines required elements, forbidden elements, and style guidelines.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    # Rule type
    RULE_TYPE_CHOICES = [
        ('required', 'Required Element'),
        ('forbidden', 'Forbidden Element'),
        ('style', 'Style Guideline'),
        ('legal', 'Legal Requirement'),
        ('platform', 'Platform Specific'),
    ]
    rule_type = models.CharField(max_length=20, choices=RULE_TYPE_CHOICES)
    
    # Applicability
    applies_to_channels = models.JSONField(
        default=list,
        help_text="List of channels: facebook, instagram, google, etc."
    )
    applies_to_content_types = models.JSONField(
        default=list,
        help_text="List of content types: post, ad, email, etc."
    )
    
    # Rule definition
    rule_definition = models.JSONField(
        default=dict,
        help_text="JSON definition of the rule conditions and requirements"
    )
    
    # Enforcement
    severity = models.CharField(
        max_length=20,
        choices=[
            ('warning', 'Warning'),
            ('soft_block', 'Soft Block'),
            ('hard_block', 'Hard Block'),
        ],
        default='warning'
    )
    auto_check = models.BooleanField(
        default=True,
        help_text="Whether to automatically check this rule"
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "marketing_brand_rules"
        ordering = ['rule_type', 'name']
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.name} ({self.get_rule_type_display()})"


class ContentBrief(models.Model):
    """
    Content brief for marketing content creation.
    
    Initiates the content workflow with objectives, target audience,
    and key messages.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Brief details
    title = models.CharField(max_length=255)
    objective = models.TextField()
    target_audience = models.JSONField(default=dict)
    key_messages = models.JSONField(default=list)
    
    # Business anchoring
    listing_id = models.UUIDField(null=True, blank=True, db_index=True)
    location_id = models.UUIDField(null=True, blank=True, db_index=True)
    campaign_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Channels
    target_channels = models.JSONField(default=list)
    
    # Timeline
    requested_publish_date = models.DateTimeField(null=True, blank=True)
    deadline = models.DateTimeField(null=True, blank=True)
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('draft', 'Draft'),
            ('submitted', 'Submitted'),
            ('approved', 'Approved'),
            ('in_progress', 'In Progress'),
            ('completed', 'Completed'),
            ('cancelled', 'Cancelled'),
        ],
        default='draft'
    )
    
    # Approval
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_briefs'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_briefs'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "marketing_content_briefs"
        ordering = ['-created_at']
        app_label = "marketing"
    
    def __str__(self):
        return self.title


class CreativeTemplate(models.Model):
    """
    Reusable creative templates for different channels and formats.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    
    # Template type
    channel = models.CharField(max_length=50)
    format = models.CharField(
        max_length=50,
        choices=[
            ('single_image', 'Single Image'),
            ('carousel', 'Carousel'),
            ('video', 'Video'),
            ('story', 'Story'),
            ('reel', 'Reel'),
            ('email', 'Email'),
            ('sms', 'SMS'),
        ]
    )
    
    # Template structure
    template_structure = models.JSONField(
        default=dict,
        help_text="Template with placeholders for dynamic content"
    )
    
    # Associated assets
    default_assets = models.ManyToManyField(
        AssetLibrary,
        blank=True,
        related_name='templates'
    )
    
    # Dimensions and specs
    specifications = models.JSONField(
        default=dict,
        help_text="Platform-specific specifications"
    )
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "marketing_creative_templates"
        ordering = ['channel', 'format', 'name']
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.name} ({self.channel}/{self.format})"


class MarketingSchedule(models.Model):
    """
    Content publication schedule with approval workflow.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Content reference
    content_type = models.CharField(
        max_length=50,
        choices=[
            ('social_job', 'Social Post'),
            ('ad_job', 'Ad Campaign'),
            ('email_campaign', 'Email Campaign'),
            ('sms_campaign', 'SMS Campaign'),
        ]
    )
    content_id = models.UUIDField(db_index=True)
    
    # Schedule details
    schedule_type = models.CharField(max_length=20, choices=ScheduleType.choices)
    scheduled_at = models.DateTimeField(db_index=True)
    timezone = models.CharField(max_length=50, default='Africa/Nairobi')
    
    # Recurrence (for recurring schedules)
    recurrence_rule = models.JSONField(
        default=dict,
        blank=True,
        help_text="iCal-style recurrence rule"
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('executing', 'Executing'),
            ('completed', 'Completed'),
            ('failed', 'Failed'),
            ('cancelled', 'Cancelled'),
        ],
        default='pending',
        db_index=True
    )
    
    # Execution
    executed_at = models.DateTimeField(null=True, blank=True)
    execution_result = models.JSONField(default=dict, blank=True)
    
    # Approval
    requires_approval = models.BooleanField(default=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_schedules'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_schedules'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "marketing_schedules"
        ordering = ['scheduled_at']
        indexes = [
            models.Index(fields=['scheduled_at', 'status']),
            models.Index(fields=['content_type', 'content_id']),
        ]
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.content_type}:{self.content_id} at {self.scheduled_at}"


class TakedownRequest(models.Model):
    """
    Content takedown request with approval workflow.
    
    Emergency takedowns bypass normal approval for urgent situations.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Content reference
    content_type = models.CharField(max_length=50)
    content_id = models.UUIDField(db_index=True)
    platform = models.CharField(max_length=50)
    platform_content_id = models.CharField(max_length=255, blank=True)
    
    # Takedown details
    reason = models.TextField()
    reason_category = models.CharField(
        max_length=50,
        choices=[
            ('brand', 'Brand Violation'),
            ('legal', 'Legal Issue'),
            ('compliance', 'Compliance Issue'),
            ('error', 'Content Error'),
            ('policy', 'Platform Policy'),
            ('other', 'Other'),
        ]
    )
    is_emergency = models.BooleanField(default=False)
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('executing', 'Executing'),
            ('completed', 'Completed'),
            ('failed', 'Failed'),
            ('rejected', 'Rejected'),
        ],
        default='pending'
    )
    
    # Execution
    executed_at = models.DateTimeField(null=True, blank=True)
    platform_response = models.JSONField(default=dict, blank=True)
    
    # Approval
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='takedown_requests'
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_takedowns'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "marketing_takedown_requests"
        ordering = ['-created_at']
        app_label = "marketing"
    
    def __str__(self):
        return f"Takedown: {self.content_type}:{self.content_id}"


class DriftReport(models.Model):
    """
    Drift detection and reconciliation reports.
    
    Surfaces differences between internal state and platform state
    for review and resolution.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Content reference
    content_type = models.CharField(max_length=50)
    content_id = models.UUIDField(db_index=True)
    platform = models.CharField(max_length=50)
    platform_id = models.CharField(max_length=255)
    
    # Drift details
    drift_type = models.CharField(
        max_length=50,
        choices=[
            ('status', 'Status Mismatch'),
            ('budget', 'Budget Mismatch'),
            ('targeting', 'Targeting Mismatch'),
            ('creative', 'Creative Mismatch'),
            ('schedule', 'Schedule Mismatch'),
            ('metrics', 'Metrics Discrepancy'),
            ('missing', 'Missing on Platform'),
            ('orphan', 'Orphan on Platform'),
        ]
    )
    
    # State comparison
    internal_state = models.JSONField(default=dict)
    platform_state = models.JSONField(default=dict)
    differences = models.JSONField(default=list)
    
    # Resolution
    status = models.CharField(
        max_length=20,
        choices=[
            ('detected', 'Detected'),
            ('reviewing', 'Under Review'),
            ('accepted', 'Accepted (Keep Internal)'),
            ('synced', 'Synced from Platform'),
            ('ignored', 'Ignored'),
            ('resolved', 'Manually Resolved'),
        ],
        default='detected',
        db_index=True
    )
    
    resolution_notes = models.TextField(blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_drifts'
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    # Detection metadata
    detected_at = models.DateTimeField(auto_now_add=True)
    detection_source = models.CharField(
        max_length=50,
        choices=[
            ('webhook', 'Platform Webhook'),
            ('scheduled_sync', 'Scheduled Sync'),
            ('manual_check', 'Manual Check'),
        ],
        default='scheduled_sync'
    )
    
    class Meta:
        db_table = "marketing_drift_reports"
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['status', 'detected_at']),
            models.Index(fields=['platform', 'drift_type']),
            models.Index(fields=['content_type', 'content_id']),
        ]
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.get_drift_type_display()}: {self.content_type}:{self.content_id}"


class PlatformConnection(models.Model):
    """
    Platform connections with token management.
    
    Stores Admin-managed system user tokens in vault reference.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    platform = models.CharField(max_length=50, unique=True)
    display_name = models.CharField(max_length=255)
    
    # Account details
    account_id = models.CharField(max_length=255)
    account_name = models.CharField(max_length=255, blank=True)
    
    # Token management (reference to vault)
    token_vault_key = models.CharField(
        max_length=255,
        help_text="Reference to token in secure vault"
    )
    token_expires_at = models.DateTimeField(null=True, blank=True)
    token_scopes = models.JSONField(default=list)
    
    # Health status
    is_connected = models.BooleanField(default=False)
    last_health_check = models.DateTimeField(null=True, blank=True)
    health_status = models.CharField(
        max_length=20,
        choices=[
            ('healthy', 'Healthy'),
            ('degraded', 'Degraded'),
            ('unhealthy', 'Unhealthy'),
            ('disconnected', 'Disconnected'),
        ],
        default='disconnected'
    )
    
    # Governance
    connected_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='connected_platforms'
    )
    connected_at = models.DateTimeField(null=True, blank=True)
    
    # Dual control for connection changes
    requires_dual_approval = models.BooleanField(default=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "marketing_platform_connections"
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.display_name} ({self.platform})"


class TokenRotationLog(models.Model):
    """
    Audit log for token rotations.
    
    Immutable record of all token operations.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    connection = models.ForeignKey(
        PlatformConnection,
        on_delete=models.CASCADE,
        related_name='rotation_logs'
    )
    
    operation = models.CharField(
        max_length=50,
        choices=[
            ('connect', 'Initial Connection'),
            ('refresh', 'Token Refresh'),
            ('rotate', 'Manual Rotation'),
            ('scope_change', 'Scope Change'),
            ('disconnect', 'Disconnect'),
            ('revoke', 'Token Revoked'),
        ]
    )
    
    # Change details
    previous_scopes = models.JSONField(default=list)
    new_scopes = models.JSONField(default=list)
    previous_expires_at = models.DateTimeField(null=True, blank=True)
    new_expires_at = models.DateTimeField(null=True, blank=True)
    
    # Approval
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='token_rotation_requests'
    )
    admin1_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='admin1_token_approvals'
    )
    admin2_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='admin2_token_approvals'
    )
    
    # Audit
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "marketing_token_rotation_logs"
        ordering = ['-created_at']
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.connection.platform} - {self.operation} at {self.created_at}"
