"""
Event tracking models.
"""
import uuid
from django.db import models
from core.models.user import User
from core.models.lead import Lead
from django.utils import timezone


class Event(models.Model):
    """Event tracking for analytics."""
    
    EVENT_TYPE_CHOICES = [
        ("page_view", "Page View"),
        ("click", "Click"),
        ("conversion", "Conversion"),
        ("form_submit", "Form Submit"),
        ("form_started", "Form Started"),
        ("form_completed", "Form Completed"),
        ("download", "Download"),
        ("video_play", "Video Play"),
        ("scroll", "Scroll"),
        ("exit", "Exit"),
        ("error", "Error"),
        ("lead_submitted", "Lead Submitted"),
        ("lead_contacted", "Lead Contacted"),
        ("lead_converted", "Lead Converted"),
        ("social_post_drafted", "Social Post Drafted"),
        ("social_post_approved", "Social Post Approved"),
        ("social_post_published", "Social Post Published"),
        ("custom", "Custom"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_name = models.CharField(max_length=100, db_index=True)
    event_type = models.CharField(max_length=50, choices=EVENT_TYPE_CHOICES, db_index=True)
    event_time = models.DateTimeField(db_index=True)
    
    # Context
    user_id = models.UUIDField(null=True, blank=True, db_index=True)
    session_id = models.CharField(max_length=255, db_index=True, blank=True)
    lead = models.ForeignKey(Lead, on_delete=models.SET_NULL, null=True, blank=True, related_name="events")
    
    # Properties
    properties = models.JSONField(default=dict, blank=True)
    
    # Attribution
    utm_source = models.CharField(max_length=255, blank=True)
    utm_medium = models.CharField(max_length=255, blank=True)
    utm_campaign = models.CharField(max_length=255, blank=True)
    gclid = models.CharField(max_length=255, blank=True)
    fbclid = models.CharField(max_length=255, blank=True)
    
    # Metadata
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        app_label = "core"
        db_table = "events"
        indexes = [
            models.Index(fields=["event_name", "event_time"]),
            models.Index(fields=["event_type", "event_time"]),
            models.Index(fields=["user_id", "event_time"]),
            models.Index(fields=["session_id", "event_time"]),
            models.Index(fields=["lead", "event_time"]),
        ]
    
    def __str__(self):
        return f"{self.event_name} - {self.event_time}"


class EventGatewayEvent(models.Model):
    """Server-side event gateway ingest records with idempotent deduplication."""

    STATUS_CHOICES = [
        ("accepted", "Accepted"),
        ("fanned_out", "Fanned Out"),
        ("failed", "Failed"),
        ("dlq", "Dead Lettered"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, db_index=True)
    source = models.CharField(max_length=50, db_index=True)
    listing_id = models.UUIDField(null=True, blank=True, db_index=True)
    lead_id = models.UUIDField(null=True, blank=True, db_index=True)
    deal_id = models.UUIDField(null=True, blank=True, db_index=True)
    location_id = models.UUIDField(null=True, blank=True, db_index=True)
    session_id = models.CharField(max_length=255, blank=True, db_index=True)
    payload = models.JSONField(default=dict, blank=True)
    dedup_key = models.CharField(max_length=255, unique=True, db_index=True)
    signature = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default="accepted", db_index=True)
    meta_receipt = models.JSONField(default=dict, blank=True)
    google_receipt = models.JSONField(default=dict, blank=True)
    dlq_ref = models.CharField(max_length=255, blank=True)
    retries = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True, db_index=True)

    class Meta:
        app_label = "core"
        db_table = "event_gateway_events"
        indexes = [
            models.Index(fields=["name", "created_at"]),
            models.Index(fields=["source", "created_at"]),
            models.Index(fields=["status", "created_at"]),
        ]

    def mark_failed(self, reason: str) -> None:
        self.status = "failed"
        self.dlq_ref = reason
        self.updated_at = timezone.now()
        self.save(update_fields=["status", "dlq_ref", "updated_at"])

    def __str__(self):
        return f"{self.name} ({self.dedup_key})"


class EventLog(models.Model):
    """Log of event processing and forwarding."""
    
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("processed", "Processed"),
        ("forwarded", "Forwarded"),
        ("failed", "Failed"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name="logs")
    destination = models.CharField(max_length=100)  # meta_capi, google_ads, etc.
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default="pending")
    response_data = models.JSONField(default=dict, blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = "core"
        db_table = "event_logs"
        indexes = [
            models.Index(fields=["event", "destination"]),
            models.Index(fields=["status"]),
        ]
    
    def __str__(self):
        return f"{self.event.event_name} -> {self.destination} ({self.status})"





