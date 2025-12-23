"""Audit trail and event sourcing models."""

from django.db import models
from django.contrib.postgres.fields import JSONField as PostgresJSONField
from .base import ImmutableModel
from finance.constants import SourceModule


# Use appropriate JSONField based on database
try:
    JSONField = PostgresJSONField
except ImportError:
    JSONField = models.JSONField


class AuditEvent(ImmutableModel):
    """Audit event for tracking all user actions."""
    
    event_type = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Event type (e.g., JOURNAL_POSTED, INVOICE_CREATED)"
    )
    event_timestamp = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text="Event timestamp"
    )
    
    # User info
    user = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='audit_events',
        null=True,
        blank=True,
        help_text="User who performed action"
    )
    user_email = models.EmailField(
        blank=True,
        help_text="User email (cached for reporting)"
    )
    
    # Entity info
    entity_type = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Type of entity affected"
    )
    entity_id = models.UUIDField(
        db_index=True,
        help_text="ID of entity affected"
    )
    
    # Action details
    action = models.CharField(
        max_length=50,
        choices=[
            ('CREATE', 'Create'),
            ('UPDATE', 'Update'),
            ('DELETE', 'Delete'),
            ('POST', 'Post'),
            ('REVERSE', 'Reverse'),
            ('APPROVE', 'Approve'),
            ('REJECT', 'Reject'),
            ('RECONCILE', 'Reconcile'),
            ('CLOSE', 'Close'),
            ('LOCK', 'Lock'),
        ],
        db_index=True,
        help_text="Action performed"
    )
    
    # Change tracking
    old_values = models.JSONField(
        default=dict,
        blank=True,
        help_text="Previous values (for updates)"
    )
    new_values = models.JSONField(
        default=dict,
        blank=True,
        help_text="New values"
    )
    
    # Request context
    ip_address = models.GenericIPAddressField(
        null=True,
        blank=True,
        help_text="IP address of request"
    )
    user_agent = models.TextField(
        blank=True,
        help_text="User agent string"
    )
    session_id = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
        help_text="Session ID"
    )
    request_id = models.UUIDField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Request ID for correlation"
    )
    
    # Additional context
    description = models.TextField(
        blank=True,
        help_text="Human-readable description"
    )
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional metadata"
    )
    
    class Meta:
        db_table = 'finance_audit_event'
        verbose_name = 'Audit Event'
        verbose_name_plural = 'Audit Events'
        ordering = ['-event_timestamp']
        indexes = [
            models.Index(fields=['event_timestamp', 'event_type']),
            models.Index(fields=['entity_type', 'entity_id']),
            models.Index(fields=['user', 'event_timestamp']),
            models.Index(fields=['action', 'event_timestamp']),
        ]
    
    def __str__(self):
        return f"{self.event_type} - {self.entity_type} - {self.event_timestamp}"
    
    @classmethod
    def log_event(cls, event_type, user, entity_type, entity_id, action, 
                  old_values=None, new_values=None, description='', 
                  request=None, **metadata):
        """
        Convenience method to log an audit event.
        
        Args:
            event_type: Type of event
            user: User performing action
            entity_type: Type of entity
            entity_id: ID of entity
            action: Action performed
            old_values: Previous values (optional)
            new_values: New values (optional)
            description: Description (optional)
            request: Django request object (optional)
            **metadata: Additional metadata
        
        Returns:
            AuditEvent instance
        """
        event_data = {
            'event_type': event_type,
            'user': user,
            'user_email': user.email if user else '',
            'entity_type': entity_type,
            'entity_id': str(entity_id),
            'action': action,
            'old_values': old_values or {},
            'new_values': new_values or {},
            'description': description,
            'metadata': metadata,
        }
        
        if request:
            event_data['ip_address'] = cls._get_client_ip(request)
            event_data['user_agent'] = request.META.get('HTTP_USER_AGENT', '')
            event_data['session_id'] = request.session.session_key if hasattr(request, 'session') else ''
            event_data['request_id'] = getattr(request, 'request_id', None)
        
        return cls.objects.create(**event_data)
    
    @staticmethod
    def _get_client_ip(request):
        """Extract client IP from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


class IntegrationEvent(ImmutableModel):
    """Integration event from other modules."""
    
    idempotency_key = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text="Unique key for idempotent processing"
    )
    
    # Source info
    source_module = models.CharField(
        max_length=50,
        choices=[
            (SourceModule.SALES, 'Sales'),
            (SourceModule.CRM, 'CRM'),
            (SourceModule.INVENTORY, 'Inventory'),
            (SourceModule.PROCUREMENT, 'Procurement'),
            (SourceModule.PAYROLL, 'Payroll'),
        ],
        db_index=True,
        help_text="Source module"
    )
    event_type = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Event type"
    )
    
    # Payload
    payload = models.JSONField(
        help_text="Event payload"
    )
    
    # Processing
    received_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text="Timestamp when received"
    )
    processed_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Timestamp when processed"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'Pending'),
            ('PROCESSING', 'Processing'),
            ('PROCESSED', 'Processed'),
            ('FAILED', 'Failed'),
            ('DUPLICATE', 'Duplicate'),
        ],
        default='PENDING',
        db_index=True,
        help_text="Processing status"
    )
    
    # Error handling
    error_message = models.TextField(
        blank=True,
        help_text="Error message if failed"
    )
    error_details = models.JSONField(
        default=dict,
        blank=True,
        help_text="Detailed error information"
    )
    retry_count = models.IntegerField(
        default=0,
        help_text="Number of retry attempts"
    )
    max_retries = models.IntegerField(
        default=3,
        help_text="Maximum retry attempts"
    )
    
    # Result
    result = models.JSONField(
        default=dict,
        blank=True,
        help_text="Processing result"
    )
    
    class Meta:
        db_table = 'finance_integration_event'
        verbose_name = 'Integration Event'
        verbose_name_plural = 'Integration Events'
        ordering = ['-received_at']
        indexes = [
            models.Index(fields=['source_module', 'event_type']),
            models.Index(fields=['status', 'received_at']),
            models.Index(fields=['idempotency_key']),
        ]
    
    def __str__(self):
        return f"{self.source_module}.{self.event_type} - {self.status}"
    
    def mark_processing(self):
        """Mark event as being processed."""
        self.status = 'PROCESSING'
        self.save(update_fields=['status'], force_update=True)
    
    def mark_processed(self, result=None):
        """Mark event as successfully processed."""
        from django.utils import timezone
        self.status = 'PROCESSED'
        self.processed_at = timezone.now()
        if result:
            self.result = result
        self.save(update_fields=['status', 'processed_at', 'result'], force_update=True)
    
    def mark_failed(self, error_message, error_details=None):
        """Mark event as failed."""
        from django.utils import timezone
        self.status = 'FAILED'
        self.processed_at = timezone.now()
        self.error_message = error_message
        if error_details:
            self.error_details = error_details
        self.retry_count += 1
        self.save(
            update_fields=['status', 'processed_at', 'error_message', 'error_details', 'retry_count'],
            force_update=True
        )
    
    def can_retry(self):
        """Check if event can be retried."""
        return self.status == 'FAILED' and self.retry_count < self.max_retries


class OutboxMessage(ImmutableModel):
    """Outbox pattern for reliable event publishing."""
    
    # Aggregate info
    aggregate_type = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Type of aggregate (Journal, Invoice, etc.)"
    )
    aggregate_id = models.UUIDField(
        db_index=True,
        help_text="ID of aggregate"
    )
    
    # Event info
    event_type = models.CharField(
        max_length=100,
        db_index=True,
        help_text="Event type"
    )
    event_timestamp = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text="Event timestamp"
    )
    
    # Payload
    payload = models.JSONField(
        help_text="Event payload"
    )
    
    # Publishing
    published_at = models.DateTimeField(
        null=True,
        blank=True,
        db_index=True,
        help_text="Timestamp when published"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'Pending'),
            ('PUBLISHING', 'Publishing'),
            ('PUBLISHED', 'Published'),
            ('FAILED', 'Failed'),
        ],
        default='PENDING',
        db_index=True,
        help_text="Publishing status"
    )
    
    # Error handling
    error_message = models.TextField(
        blank=True,
        help_text="Error message if failed"
    )
    retry_count = models.IntegerField(
        default=0,
        help_text="Number of retry attempts"
    )
    max_retries = models.IntegerField(
        default=5,
        help_text="Maximum retry attempts"
    )
    
    # Idempotency
    idempotency_key = models.CharField(
        max_length=255,
        unique=True,
        db_index=True,
        help_text="Idempotency key for consumers"
    )
    
    class Meta:
        db_table = 'finance_outbox_message'
        verbose_name = 'Outbox Message'
        verbose_name_plural = 'Outbox Messages'
        ordering = ['event_timestamp']
        indexes = [
            models.Index(fields=['status', 'event_timestamp']),
            models.Index(fields=['aggregate_type', 'aggregate_id']),
            models.Index(fields=['event_type', 'published_at']),
        ]
    
    def __str__(self):
        return f"{self.event_type} - {self.aggregate_type} - {self.status}"
    
    def mark_publishing(self):
        """Mark message as being published."""
        self.status = 'PUBLISHING'
        self.save(update_fields=['status'], force_update=True)
    
    def mark_published(self):
        """Mark message as successfully published."""
        from django.utils import timezone
        self.status = 'PUBLISHED'
        self.published_at = timezone.now()
        self.save(update_fields=['status', 'published_at'], force_update=True)
    
    def mark_failed(self, error_message):
        """Mark message as failed."""
        self.status = 'FAILED'
        self.error_message = error_message
        self.retry_count += 1
        self.save(
            update_fields=['status', 'error_message', 'retry_count'],
            force_update=True
        )
    
    def can_retry(self):
        """Check if message can be retried."""
        return self.status == 'FAILED' and self.retry_count < self.max_retries
    
    @classmethod
    def publish_event(cls, aggregate_type, aggregate_id, event_type, payload):
        """
        Create an outbox message for publishing.
        
        Args:
            aggregate_type: Type of aggregate
            aggregate_id: ID of aggregate
            event_type: Event type
            payload: Event payload
        
        Returns:
            OutboxMessage instance
        """
        import uuid
        idempotency_key = f"{aggregate_type}.{aggregate_id}.{event_type}.{uuid.uuid4()}"
        
        return cls.objects.create(
            aggregate_type=aggregate_type,
            aggregate_id=str(aggregate_id),
            event_type=event_type,
            payload=payload,
            idempotency_key=idempotency_key,
        )





