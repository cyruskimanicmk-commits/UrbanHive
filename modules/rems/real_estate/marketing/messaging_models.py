"""
Omnichannel Messaging Models.

Supports Email, SMS, and WhatsApp with:
- Segmentation and preference management
- Suppression lists and template governance
- Reminders from AFMS schedule states
- Campaigns from REMS orchestration under approvals
- Deliverability monitoring and attribution feedback
"""
import uuid
from datetime import datetime
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone


class MessageChannel(models.TextChoices):
    """Messaging channels."""
    EMAIL = "email", "Email"
    SMS = "sms", "SMS"
    WHATSAPP = "whatsapp", "WhatsApp"
    PUSH = "push", "Push Notification"


class MessageType(models.TextChoices):
    """Types of messages."""
    MARKETING = "marketing", "Marketing Campaign"
    TRANSACTIONAL = "transactional", "Transactional"
    REMINDER = "reminder", "Payment Reminder"
    NOTIFICATION = "notification", "System Notification"
    NURTURE = "nurture", "Nurture Sequence"


class CampaignStatus(models.TextChoices):
    """Campaign workflow status."""
    DRAFT = "draft", "Draft"
    REVIEW = "review", "Under Review"
    APPROVED = "approved", "Approved"
    SCHEDULED = "scheduled", "Scheduled"
    SENDING = "sending", "Sending"
    PAUSED = "paused", "Paused"
    COMPLETED = "completed", "Completed"
    CANCELLED = "cancelled", "Cancelled"


class MessageTemplate(models.Model):
    """
    Reusable message templates with approval governance.
    
    Templates must be approved before use in campaigns.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=255)
    channel = models.CharField(max_length=20, choices=MessageChannel.choices)
    message_type = models.CharField(max_length=20, choices=MessageType.choices)
    
    # Template content
    subject = models.CharField(max_length=255, blank=True)  # For email
    body = models.TextField()
    html_body = models.TextField(blank=True)  # For email HTML
    
    # Placeholders
    placeholders = models.JSONField(
        default=list,
        help_text="List of placeholder variables: {{first_name}}, {{listing_name}}, etc."
    )
    
    # Sender details
    sender_name = models.CharField(max_length=255, blank=True)
    sender_id = models.CharField(max_length=255, blank=True)  # SMS sender ID
    
    # Approval
    is_approved = models.BooleanField(default=False)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_templates'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_templates'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "message_templates"
        ordering = ['channel', 'name']
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.name} ({self.channel})"


class Segment(models.Model):
    """
    Lead/Customer segmentation for targeted messaging.
    
    Segments by listing, county, budget band, engagement score.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    
    # Segment criteria
    criteria = models.JSONField(
        default=dict,
        help_text="""Segment criteria:
        {
            "listing_ids": ["uuid", ...],
            "location_ids": ["uuid", ...],
            "counties": ["Nairobi", "Kiambu", ...],
            "budget_min": 1000000,
            "budget_max": 5000000,
            "engagement_score_min": 0.5,
            "lead_status": ["qualified", "site_visit"],
            "consent_types": ["marketing"],
            "last_activity_days": 30
        }
        """
    )
    
    # Segment type
    segment_type = models.CharField(
        max_length=50,
        choices=[
            ('static', 'Static'),
            ('dynamic', 'Dynamic'),
            ('imported', 'Imported'),
        ],
        default='dynamic'
    )
    
    # Membership
    member_count = models.PositiveIntegerField(default=0)
    last_computed_at = models.DateTimeField(null=True, blank=True)
    
    # Suppression
    exclude_suppressed = models.BooleanField(default=True)
    exclude_opted_out = models.BooleanField(default=True)
    
    # Metadata
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_segments'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "messaging_segments"
        ordering = ['name']
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.name} ({self.member_count} members)"


class SuppressionList(models.Model):
    """
    Suppression lists for opt-outs and compliance.
    
    Prevents messaging to suppressed contacts.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    name = models.CharField(max_length=255)
    list_type = models.CharField(
        max_length=50,
        choices=[
            ('global', 'Global Suppression'),
            ('channel', 'Channel-Specific'),
            ('campaign', 'Campaign-Specific'),
            ('legal', 'Legal/Compliance'),
        ]
    )
    channel = models.CharField(
        max_length=20,
        choices=MessageChannel.choices,
        blank=True
    )
    
    # Entry count
    entry_count = models.PositiveIntegerField(default=0)
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "suppression_lists"
        ordering = ['name']
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.name} ({self.entry_count} entries)"


class SuppressionEntry(models.Model):
    """Individual suppression entry."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    suppression_list = models.ForeignKey(
        SuppressionList,
        on_delete=models.CASCADE,
        related_name='entries'
    )
    
    # Contact identifier
    email = models.EmailField(blank=True, db_index=True)
    phone = models.CharField(max_length=20, blank=True, db_index=True)
    lead_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Reason
    reason = models.CharField(
        max_length=50,
        choices=[
            ('opt_out', 'User Opted Out'),
            ('bounce', 'Hard Bounce'),
            ('complaint', 'Spam Complaint'),
            ('manual', 'Manually Added'),
            ('legal', 'Legal Requirement'),
        ]
    )
    
    source = models.CharField(max_length=255, blank=True)
    added_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = "suppression_entries"
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['phone']),
            models.Index(fields=['lead_id']),
        ]
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.email or self.phone} ({self.reason})"


class MessageCampaign(models.Model):
    """
    Omnichannel messaging campaign with approval workflow.
    
    Marketing campaigns execute from REMS under approvals.
    Reminders trigger from AFMS schedule states.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Campaign details
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    channel = models.CharField(max_length=20, choices=MessageChannel.choices)
    message_type = models.CharField(max_length=20, choices=MessageType.choices)
    
    # Template
    template = models.ForeignKey(
        MessageTemplate,
        on_delete=models.PROTECT,
        related_name='campaigns'
    )
    
    # Target segment
    segment = models.ForeignKey(
        Segment,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='campaigns'
    )
    
    # Or specific lead list
    lead_ids = models.JSONField(
        default=list,
        blank=True,
        help_text="Specific lead IDs for targeted campaigns"
    )
    
    # Business anchoring
    listing_id = models.UUIDField(null=True, blank=True, db_index=True)
    location_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # For payment reminders (linked to AFMS)
    payment_schedule_id = models.UUIDField(
        null=True,
        blank=True,
        help_text="AFMS payment schedule for reminder campaigns"
    )
    reminder_days_before = models.IntegerField(
        null=True,
        blank=True,
        help_text="Days before due date to send reminder"
    )
    
    # Scheduling
    status = models.CharField(
        max_length=20,
        choices=CampaignStatus.choices,
        default=CampaignStatus.DRAFT,
        db_index=True
    )
    scheduled_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Sending metrics
    target_count = models.PositiveIntegerField(default=0)
    sent_count = models.PositiveIntegerField(default=0)
    delivered_count = models.PositiveIntegerField(default=0)
    opened_count = models.PositiveIntegerField(default=0)
    clicked_count = models.PositiveIntegerField(default=0)
    bounced_count = models.PositiveIntegerField(default=0)
    unsubscribed_count = models.PositiveIntegerField(default=0)
    complained_count = models.PositiveIntegerField(default=0)
    
    # Approval workflow
    requires_approval = models.BooleanField(default=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='approved_campaigns'
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_campaigns'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "message_campaigns"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'scheduled_at']),
            models.Index(fields=['channel', 'message_type']),
        ]
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.name} ({self.channel})"
    
    @property
    def delivery_rate(self) -> float:
        """Calculate delivery rate."""
        if self.sent_count == 0:
            return 0.0
        return self.delivered_count / self.sent_count
    
    @property
    def open_rate(self) -> float:
        """Calculate open rate."""
        if self.delivered_count == 0:
            return 0.0
        return self.opened_count / self.delivered_count
    
    @property
    def click_rate(self) -> float:
        """Calculate click rate."""
        if self.delivered_count == 0:
            return 0.0
        return self.clicked_count / self.delivered_count


class MessageDelivery(models.Model):
    """
    Individual message delivery record.
    
    Tracks delivery status and events for each recipient.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    campaign = models.ForeignKey(
        MessageCampaign,
        on_delete=models.CASCADE,
        related_name='deliveries'
    )
    
    # Recipient
    lead_id = models.UUIDField(db_index=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('pending', 'Pending'),
            ('sent', 'Sent'),
            ('delivered', 'Delivered'),
            ('opened', 'Opened'),
            ('clicked', 'Clicked'),
            ('bounced', 'Bounced'),
            ('failed', 'Failed'),
            ('unsubscribed', 'Unsubscribed'),
            ('complained', 'Complained'),
        ],
        default='pending',
        db_index=True
    )
    
    # Tracking
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    clicked_at = models.DateTimeField(null=True, blank=True)
    
    # Provider response
    provider_message_id = models.CharField(max_length=255, blank=True, db_index=True)
    provider_response = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    
    # Attribution
    click_urls = models.JSONField(default=list, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "message_deliveries"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['campaign', 'status']),
            models.Index(fields=['lead_id', 'status']),
            models.Index(fields=['provider_message_id']),
        ]
        app_label = "marketing"
    
    def __str__(self):
        return f"{self.campaign.name} → {self.lead_id} ({self.status})"


class ContactPreference(models.Model):
    """
    Contact preferences and consent for messaging.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    lead_id = models.UUIDField(unique=True, db_index=True)
    
    # Channel preferences
    email_opted_in = models.BooleanField(default=False)
    email_opted_in_at = models.DateTimeField(null=True, blank=True)
    sms_opted_in = models.BooleanField(default=False)
    sms_opted_in_at = models.DateTimeField(null=True, blank=True)
    whatsapp_opted_in = models.BooleanField(default=False)
    whatsapp_opted_in_at = models.DateTimeField(null=True, blank=True)
    push_opted_in = models.BooleanField(default=False)
    push_opted_in_at = models.DateTimeField(null=True, blank=True)
    
    # Message type preferences
    marketing_opted_in = models.BooleanField(default=False)
    transactional_opted_in = models.BooleanField(default=True)
    
    # Frequency preferences
    max_emails_per_week = models.IntegerField(default=3)
    max_sms_per_week = models.IntegerField(default=2)
    
    # Quiet hours
    quiet_hours_start = models.TimeField(null=True, blank=True)
    quiet_hours_end = models.TimeField(null=True, blank=True)
    timezone = models.CharField(max_length=50, default='Africa/Nairobi')
    
    # Last activity
    last_email_sent = models.DateTimeField(null=True, blank=True)
    last_sms_sent = models.DateTimeField(null=True, blank=True)
    emails_this_week = models.IntegerField(default=0)
    sms_this_week = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "contact_preferences"
        app_label = "marketing"
    
    def __str__(self):
        return f"Preferences for {self.lead_id}"
    
    def can_send(self, channel: str, message_type: str) -> bool:
        """Check if we can send to this contact."""
        # Check channel opt-in
        channel_opted_in = getattr(self, f"{channel}_opted_in", False)
        if not channel_opted_in:
            return False
        
        # Check message type
        if message_type == 'marketing' and not self.marketing_opted_in:
            return False
        
        # Check frequency limits
        if channel == 'email' and self.emails_this_week >= self.max_emails_per_week:
            return False
        if channel == 'sms' and self.sms_this_week >= self.max_sms_per_week:
            return False
        
        return True









