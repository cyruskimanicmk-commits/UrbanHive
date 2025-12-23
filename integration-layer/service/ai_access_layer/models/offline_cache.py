from django.db import models
from django.contrib.auth import get_user_model
from django.contrib.postgres.fields import JSONField
from django.utils import timezone
from django.core.serializers.json import DjangoJSONEncoder
import uuid

User = get_user_model()


class OfflineCache(models.Model):
    """
    Encrypted cache for offline AI responses.
    Stores query results with staleness indicators and sync metadata.
    """

    CACHE_TYPES = [
        ('tool_result', 'Tool Execution Result'),
        ('metrics_data', 'Metrics Data'),
        ('history_snapshot', 'History Snapshot'),
        ('task_recommendations', 'Task Recommendations'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Ownership and context
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ai_cache')
    cache_key = models.CharField(max_length=255, db_index=True)  # Hash of query + parameters
    cache_type = models.CharField(max_length=20, choices=CACHE_TYPES)

    # Cache content
    encrypted_data = models.TextField()  # AES-256 encrypted JSON data
    data_hash = models.CharField(max_length=128)  # SHA256 of original data for integrity

    # Metadata
    created_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    last_accessed_at = models.DateTimeField(default=timezone.now)

    # Staleness tracking
    data_version = models.CharField(max_length=50)  # Version/timestamp of source data
    staleness_indicator = models.CharField(max_length=20, default='fresh')  # 'fresh', 'stale', 'expired'
    staleness_reason = models.TextField(blank=True)  # Why it's stale

    # Sync management
    sync_priority = models.PositiveIntegerField(default=1)  # 1=high, 5=low
    sync_status = models.CharField(max_length=20, default='synced')  # 'synced', 'pending', 'failed'
    last_sync_attempt = models.DateTimeField(null=True, blank=True)
    sync_errors = JSONField(default=list)

    # Query context (for reconciliation)
    original_query = JSONField(default=dict)  # Original query parameters
    tool_name = models.CharField(max_length=50)
    tool_parameters = JSONField(default=dict)

    # Security
    encryption_key_version = models.CharField(max_length=50)  # Version of encryption key used
    access_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-last_accessed_at']
        indexes = [
            models.Index(fields=['user', 'cache_key']),
            models.Index(fields=['user', '-last_accessed_at']),
            models.Index(fields=['expires_at']),
            models.Index(fields=['sync_status', 'sync_priority']),
            models.Index(fields=['cache_type']),
        ]
        unique_together = [['user', 'cache_key']]

    def __str__(self):
        return f"Cache {self.cache_key[:8]}... for {self.user} ({self.staleness_indicator})"

    def is_fresh(self):
        """Check if cache entry is still fresh"""
        now = timezone.now()
        return now < self.expires_at and self.staleness_indicator == 'fresh'

    def mark_stale(self, reason="Source data updated"):
        """Mark cache entry as stale"""
        self.staleness_indicator = 'stale'
        self.staleness_reason = reason
        self.save(update_fields=['staleness_indicator', 'staleness_reason'])

    def record_access(self):
        """Update access timestamp and count"""
        self.last_accessed_at = timezone.now()
        self.access_count += 1
        self.save(update_fields=['last_accessed_at', 'access_count'])

    @property
    def age_seconds(self):
        """Age of cache entry in seconds"""
        return (timezone.now() - self.created_at).total_seconds()

    @property
    def time_to_expiry_seconds(self):
        """Seconds until expiry"""
        return max(0, (self.expires_at - timezone.now()).total_seconds())


class SyncQueue(models.Model):
    """
    Queue for offline changes that need to be synced when online.
    """

    SYNC_TYPES = [
        ('cache_refresh', 'Cache Refresh'),
        ('write_proposal', 'Write Proposal Sync'),
        ('session_upload', 'Session Upload'),
        ('ledger_sync', 'Ledger Sync'),
    ]

    PRIORITY_LEVELS = [
        (1, 'Critical'),
        (2, 'High'),
        (3, 'Normal'),
        (4, 'Low'),
        (5, 'Background'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sync_queue')
    sync_type = models.CharField(max_length=20, choices=SYNC_TYPES)
    priority = models.PositiveIntegerField(choices=PRIORITY_LEVELS, default=3)

    # Sync payload
    payload = JSONField(default=dict)  # Data to be synced
    payload_hash = models.CharField(max_length=128)  # For integrity checking

    # Status tracking
    created_at = models.DateTimeField(default=timezone.now)
    queued_at = models.DateTimeField(default=timezone.now)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    status = models.CharField(max_length=20, default='queued')  # 'queued', 'processing', 'completed', 'failed'
    retry_count = models.PositiveIntegerField(default=0)
    max_retries = models.PositiveIntegerField(default=3)

    # Error handling
    last_error = models.TextField(blank=True)
    error_details = JSONField(default=dict)

    # Dependencies (for ordered sync)
    depends_on = models.ManyToManyField('self', symmetrical=False, blank=True, related_name='dependents')

    class Meta:
        ordering = ['priority', 'queued_at']
        indexes = [
            models.Index(fields=['user', 'status', 'priority']),
            models.Index(fields=['sync_type', 'status']),
            models.Index(fields=['queued_at']),
        ]

    def __str__(self):
        return f"Sync {self.sync_type} for {self.user} ({self.status})"

    def mark_processing(self):
        """Mark sync item as being processed"""
        self.started_at = timezone.now()
        self.status = 'processing'
        self.save(update_fields=['started_at', 'status'])

    def mark_completed(self):
        """Mark sync item as completed"""
        self.completed_at = timezone.now()
        self.status = 'completed'
        self.save(update_fields=['completed_at', 'status'])

    def mark_failed(self, error_message, error_details=None):
        """Mark sync item as failed"""
        self.last_error = error_message
        if error_details:
            self.error_details = error_details
        self.retry_count += 1

        if self.retry_count >= self.max_retries:
            self.status = 'permanently_failed'
        else:
            self.status = 'failed'

        self.save(update_fields=[
            'last_error', 'error_details', 'retry_count', 'status'
        ])

    def should_retry(self):
        """Check if sync item should be retried"""
        return self.status in ['failed', 'queued'] and self.retry_count < self.max_retries


class CacheConflict(models.Model):
    """
    Records conflicts detected during cache reconciliation.
    """

    CONFLICT_TYPES = [
        ('version_mismatch', 'Version Mismatch'),
        ('data_divergence', 'Data Divergence'),
        ('stale_override', 'Stale Override Attempt'),
    ]

    RESOLUTION_TYPES = [
        ('server_wins', 'Server Version Wins'),
        ('client_wins', 'Client Version Wins'),
        ('merge', 'Merged'),
        ('manual', 'Manual Resolution Required'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='cache_conflicts')
    cache_key = models.CharField(max_length=255)

    conflict_type = models.CharField(max_length=20, choices=CONFLICT_TYPES)
    detected_at = models.DateTimeField(default=timezone.now)

    # Conflicting data
    server_version = JSONField(default=dict)
    client_version = JSONField(default=dict)
    server_timestamp = models.DateTimeField()
    client_timestamp = models.DateTimeField()

    # Resolution
    resolution = models.CharField(max_length=20, choices=RESOLUTION_TYPES, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.CharField(max_length=100, blank=True)  # User or system
    final_version = JSONField(default=dict)

    # Metadata
    tool_name = models.CharField(max_length=50)
    conflict_details = JSONField(default=dict)  # Additional conflict context

    class Meta:
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['user', '-detected_at']),
            models.Index(fields=['resolution']),  # To find unresolved conflicts
        ]

    def __str__(self):
        return f"Conflict on {self.cache_key} for {self.user} ({self.conflict_type})"

    def resolve(self, resolution_type, final_version, resolved_by='system'):
        """Mark conflict as resolved"""
        self.resolution = resolution_type
        self.final_version = final_version
        self.resolved_at = timezone.now()
        self.resolved_by = resolved_by
        self.save(update_fields=[
            'resolution', 'final_version', 'resolved_at', 'resolved_by'
        ])
