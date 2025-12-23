"""
Audit trail models for social publishing governance.
"""
import uuid
from django.db import models
from django.contrib.postgres.fields import JSONField
from django.utils import timezone
from core.models.user import User
from .social_job import SocialJob


class AuditEvent(models.Model):
    """
    Immutable audit events for all social publishing actions.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Event metadata
    event_type = models.CharField(max_length=100,
                                 help_text="Type of event (create, update, approve, publish, etc.)")
    event_subtype = models.CharField(max_length=100, blank=True,
                                    help_text="More specific event classification")

    # Related objects
    social_job = models.ForeignKey(SocialJob, null=True, blank=True,
                                  on_delete=models.SET_NULL,
                                  related_name='audit_events')

    # Actor information
    actor = models.ForeignKey(User, on_delete=models.CASCADE,
                             related_name='audit_events')
    actor_ip = models.GenericIPAddressField(blank=True, null=True)
    actor_user_agent = models.TextField(blank=True)
    actor_session_id = models.CharField(max_length=255, blank=True)

    # Event data
    old_values = JSONField(default=dict,
                          help_text="Previous state/values before the action")
    new_values = JSONField(default=dict,
                          help_text="New state/values after the action")
    event_data = JSONField(default=dict,
                          help_text="Additional event-specific data")

    # Business context
    business_anchor_type = models.CharField(max_length=50, blank=True)
    business_anchor_id = models.UUIDField(null=True, blank=True)

    # Compliance and risk
    risk_score_at_event = models.IntegerField(null=True, blank=True)
    compliance_flags = JSONField(default=list,
                                help_text="Compliance flags at time of event")

    # Cryptographic integrity
    content_hash = models.CharField(max_length=128, blank=True,
                                   help_text="SHA256 hash of event data")
    signature = models.TextField(blank=True,
                                help_text="Cryptographic signature for tamper detection")

    # Timing
    occurred_at = models.DateTimeField(default=timezone.now)

    # Event classification for querying
    category = models.CharField(
        max_length=50,
        choices=[
            ('creation', 'Job Creation'),
            ('modification', 'Job Modification'),
            ('review', 'Review Action'),
            ('approval', 'Approval Action'),
            ('verification', 'Step-up Verification'),
            ('publishing', 'Publishing Action'),
            ('failure', 'Failure Event'),
            ('security', 'Security Event'),
            ('admin', 'Administrative Action'),
        ]
    )

    severity = models.CharField(
        max_length=20,
        choices=[
            ('low', 'Low'),
            ('medium', 'Medium'),
            ('high', 'High'),
            ('critical', 'Critical'),
        ],
        default='low'
    )

    class Meta:
        ordering = ['-occurred_at']
        indexes = [
            models.Index(fields=['event_type', 'occurred_at']),
            models.Index(fields=['actor', 'occurred_at']),
            models.Index(fields=['social_job', 'occurred_at']),
            models.Index(fields=['category', 'severity']),
            models.Index(fields=['business_anchor_type', 'business_anchor_id']),
        ]

    def __str__(self):
        return f"{self.event_type} by {self.actor.email} at {self.occurred_at}"

    def calculate_content_hash(self):
        """Calculate hash of event content for integrity."""
        import hashlib
        import json

        # Create a canonical representation of the event
        event_content = {
            'event_type': self.event_type,
            'event_subtype': self.event_subtype,
            'actor_id': str(self.actor.id),
            'social_job_id': str(self.social_job.id) if self.social_job else None,
            'old_values': self.old_values,
            'new_values': self.new_values,
            'event_data': self.event_data,
            'occurred_at': self.occurred_at.isoformat(),
        }

        # Sort keys for consistent hashing
        canonical_json = json.dumps(event_content, sort_keys=True, default=str)
        return hashlib.sha256(canonical_json.encode()).hexdigest()

    def sign_event(self):
        """Create cryptographic signature for the event."""
        # This would use a private key for signing
        # For now, create a mock signature
        self.content_hash = self.calculate_content_hash()
        self.signature = f"mock_signature_{self.content_hash[:16]}"
        self.save()

    @classmethod
    def create_event(cls, event_type, actor, social_job=None, **kwargs):
        """Factory method to create and sign audit events."""
        event = cls.objects.create(
            event_type=event_type,
            actor=actor,
            social_job=social_job,
            **kwargs
        )
        event.sign_event()
        return event


class AuditExport(models.Model):
    """
    Controlled exports of audit data for compliance and analysis.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Export metadata
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)

    EXPORT_TYPE_CHOICES = [
        ('scheduled', 'Scheduled Export'),
        ('ad_hoc', 'Ad Hoc Export'),
        ('compliance', 'Compliance Audit'),
        ('investigation', 'Security Investigation'),
    ]
    export_type = models.CharField(max_length=20, choices=EXPORT_TYPE_CHOICES)

    # Date range
    start_date = models.DateTimeField()
    end_date = models.DateTimeField()

    # Filters
    filters = JSONField(default=dict,
                       help_text="Filters applied to the export")

    # Export details
    record_count = models.PositiveIntegerField(default=0)
    file_path = models.CharField(max_length=500, blank=True)
    file_hash = models.CharField(max_length=128, blank=True)

    # Access control
    requested_by = models.ForeignKey(User, on_delete=models.CASCADE,
                                    related_name='audit_exports')
    approved_by = models.ForeignKey(User, null=True, blank=True,
                                   on_delete=models.SET_NULL,
                                   related_name='approved_audit_exports')

    STATUS_CHOICES = [
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('rejected', 'Rejected'),
        ('expired', 'Expired'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Approval workflow
    approval_required = models.BooleanField(default=True)
    approval_reason = models.TextField(blank=True)

    # Timing
    requested_at = models.DateTimeField(auto_now_add=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    # Security
    encryption_key = models.CharField(max_length=255, blank=True)
    access_log = JSONField(default=list,
                          help_text="Log of who accessed the export")

    class Meta:
        ordering = ['-requested_at']
        indexes = [
            models.Index(fields=['status', 'requested_at']),
            models.Index(fields=['export_type', 'status']),
        ]

    def __str__(self):
        return f"{self.export_type} export - {self.name}"

    def approve(self, approver):
        """Approve the export request."""
        self.status = 'approved'
        self.approved_by = approver
        self.approved_at = timezone.now()
        self.save()

    def reject(self, reason):
        """Reject the export request."""
        self.status = 'rejected'
        self.approval_reason = reason
        self.save()

    def log_access(self, user, action):
        """Log access to the export."""
        access_entry = {
            'user_id': str(user.id),
            'user_email': user.email,
            'action': action,
            'timestamp': timezone.now().isoformat(),
        }
        self.access_log.append(access_entry)
        self.save()


class AuditAlert(models.Model):
    """
    Automated alerts for suspicious or notable audit events.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    ALERT_TYPE_CHOICES = [
        ('anomaly', 'Anomaly Detected'),
        ('policy_violation', 'Policy Violation'),
        ('security_event', 'Security Event'),
        ('compliance_issue', 'Compliance Issue'),
        ('performance', 'Performance Issue'),
    ]
    alert_type = models.CharField(max_length=20, choices=ALERT_TYPE_CHOICES)

    # Alert details
    title = models.CharField(max_length=255)
    description = models.TextField()
    severity = models.CharField(max_length=20, choices=[
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ])

    # Related events/data
    related_events = JSONField(default=list,
                              help_text="List of related audit event IDs")
    alert_data = JSONField(default=dict,
                          help_text="Additional alert-specific data")

    # Response tracking
    STATUS_CHOICES = [
        ('new', 'New'),
        ('investigating', 'Investigating'),
        ('resolved', 'Resolved'),
        ('dismissed', 'Dismissed'),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')

    assigned_to = models.ForeignKey(User, null=True, blank=True,
                                   on_delete=models.SET_NULL,
                                   related_name='assigned_alerts')
    resolution_notes = models.TextField(blank=True)

    # Timing
    detected_at = models.DateTimeField(default=timezone.now)
    resolved_at = models.DateTimeField(null=True, blank=True)

    # Escalation
    escalated = models.BooleanField(default=False)
    escalation_reason = models.TextField(blank=True)

    class Meta:
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['alert_type', 'status']),
            models.Index(fields=['severity', 'status']),
        ]

    def __str__(self):
        return f"{self.alert_type} - {self.title}"

    def assign(self, user):
        """Assign alert to a user."""
        self.assigned_to = user
        self.status = 'investigating'
        self.save()

    def resolve(self, notes):
        """Resolve the alert."""
        self.status = 'resolved'
        self.resolution_notes = notes
        self.resolved_at = timezone.now()
        self.save()

    def escalate(self, reason):
        """Escalate the alert."""
        self.escalated = True
        self.escalation_reason = reason
        self.save()
