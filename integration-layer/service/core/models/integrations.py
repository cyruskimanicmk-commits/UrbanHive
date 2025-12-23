"""
Database models for third-party integrations.
"""
import uuid
from django.db import models
from django.utils import timezone
from django.contrib.postgres.fields import ArrayField


class ConnectorConfig(models.Model):
    """Configuration for external connector integrations."""

    ZONE_CHOICES = [
        ("zone1_productivity", "Zone 1: Productivity Automation"),
        ("zone2_enterprise", "Zone 2: Enterprise Integration"),
        ("zone3_governance", "Zone 3: SaaS Management Governance"),
    ]

    AUTH_TYPE_CHOICES = [
        ("service_account", "Service Account"),
        ("user_delegated", "User Delegated"),
    ]

    STATUS_CHOICES = [
        ("active", "Active"),
        ("inactive", "Inactive"),
        ("suspended", "Suspended"),
        ("pending_approval", "Pending Approval"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    zone = models.CharField(max_length=50, choices=ZONE_CHOICES)
    auth_type = models.CharField(max_length=20, choices=AUTH_TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending_approval")

    # Service account fields
    service_account_id = models.CharField(max_length=255, blank=True)
    api_key_reference = models.CharField(max_length=255, blank=True)  # Vault reference

    # User delegated fields
    user_id = models.CharField(max_length=255, blank=True)
    oauth_client_id = models.CharField(max_length=255, blank=True)

    # Permissions and scopes
    roles = ArrayField(models.CharField(max_length=100), default=list)
    scopes = ArrayField(models.CharField(max_length=100), default=list)

    # Metadata
    created_by = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    approved_by = models.CharField(max_length=255, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)

    # Security
    last_token_rotation = models.DateTimeField(null=True, blank=True)
    kill_switch_activated = models.BooleanField(default=False)
    kill_switch_reason = models.TextField(blank=True)

    class Meta:
        app_label = "core"
        db_table = "connector_configs"
        indexes = [
            models.Index(fields=["zone", "status"]),
            models.Index(fields=["auth_type", "status"]),
            models.Index(fields=["created_by"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.zone})"


class ConnectorSecret(models.Model):
    """Encrypted secrets storage references."""

    SECRET_TYPE_CHOICES = [
        ("api_key", "API Key"),
        ("oauth_token", "OAuth Token"),
        ("webhook_secret", "Webhook Secret"),
        ("signature_key", "Signature Key"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    connector = models.ForeignKey(ConnectorConfig, on_delete=models.CASCADE, related_name="secrets")
    secret_type = models.CharField(max_length=50, choices=SECRET_TYPE_CHOICES)
    vault_reference = models.CharField(max_length=255, unique=True)  # Path in secret vault
    description = models.TextField(blank=True)

    # Rotation
    rotation_required = models.BooleanField(default=False)
    last_rotated_at = models.DateTimeField(null=True, blank=True)
    rotation_schedule_days = models.IntegerField(default=90)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "core"
        db_table = "connector_secrets"
        indexes = [
            models.Index(fields=["connector", "secret_type"]),
            models.Index(fields=["vault_reference"]),
        ]
        unique_together = ["connector", "secret_type"]

    def __str__(self):
        return f"{self.connector.name} - {self.secret_type}"


class WebhookSubscription(models.Model):
    """Webhook subscriptions for event delivery."""

    STATUS_CHOICES = [
        ("active", "Active"),
        ("inactive", "Inactive"),
        ("suspended", "Suspended"),
        ("failed", "Failed"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    connector = models.ForeignKey(ConnectorConfig, on_delete=models.CASCADE, related_name="subscriptions")

    # Subscription details
    webhook_url = models.URLField()
    event_types = ArrayField(models.CharField(max_length=100), default=list)
    secret_reference = models.CharField(max_length=255)  # Vault reference for webhook secret

    # Filters
    filters = models.JSONField(default=dict, blank=True)  # Event filtering rules

    # Status and health
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    last_successful_delivery = models.DateTimeField(null=True, blank=True)
    last_failure_at = models.DateTimeField(null=True, blank=True)
    consecutive_failures = models.IntegerField(default=0)
    last_error_message = models.TextField(blank=True)

    # Delivery settings
    max_retries = models.IntegerField(default=3)
    retry_backoff_seconds = models.IntegerField(default=60)
    timeout_seconds = models.IntegerField(default=30)

    # Replay protection
    last_event_id = models.UUIDField(null=True, blank=True)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "core"
        db_table = "webhook_subscriptions"
        indexes = [
            models.Index(fields=["connector", "status"]),
            models.Index(fields=["status", "last_failure_at"]),
        ]

    def __str__(self):
        return f"{self.connector.name} -> {self.webhook_url}"


class IdempotencyKey(models.Model):
    """Idempotency keys to prevent duplicate requests."""

    STATUS_CHOICES = [
        ("active", "Active"),
        ("expired", "Expired"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = models.CharField(max_length=255, unique=True, db_index=True)
    connector = models.ForeignKey(ConnectorConfig, on_delete=models.CASCADE, related_name="idempotency_keys")

    # Request details
    endpoint = models.CharField(max_length=255)
    method = models.CharField(max_length=10)
    request_hash = models.CharField(max_length=128)  # Hash of request body

    # Response
    correlation_id = models.UUIDField(null=True, blank=True)
    response_status = models.IntegerField(null=True, blank=True)
    response_body = models.JSONField(null=True, blank=True)

    # Lifecycle
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    used_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        app_label = "core"
        db_table = "idempotency_keys"
        indexes = [
            models.Index(fields=["key", "status"]),
            models.Index(fields=["connector", "expires_at"]),
            models.Index(fields=["expires_at"]),
        ]

    def __str__(self):
        return f"{self.key} ({self.status})"


class IntegrationAuditEvent(models.Model):
    """Immutable audit trail for all integration activities."""

    EVENT_TYPE_CHOICES = [
        ("api_request", "API Request"),
        ("webhook_delivery", "Webhook Delivery"),
        ("auth_attempt", "Authentication Attempt"),
        ("permission_check", "Permission Check"),
        ("approval_request", "Approval Request"),
        ("job_execution", "Job Execution"),
        ("secret_access", "Secret Access"),
    ]

    SEVERITY_CHOICES = [
        ("info", "Info"),
        ("warning", "Warning"),
        ("error", "Error"),
        ("critical", "Critical"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    connector = models.ForeignKey(ConnectorConfig, on_delete=models.CASCADE, related_name="audit_events", null=True, blank=True)

    # Event details
    event_type = models.CharField(max_length=50, choices=EVENT_TYPE_CHOICES)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default="info")
    correlation_id = models.UUIDField(null=True, blank=True)

    # Context
    user_id = models.CharField(max_length=255, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)

    # Event data
    message = models.TextField()
    details = models.JSONField(default=dict, blank=True)

    # Security flags
    rbac_violation = models.BooleanField(default=False)
    signature_invalid = models.BooleanField(default=False)
    rate_limit_exceeded = models.BooleanField(default=False)

    # Timestamps
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        app_label = "core"
        db_table = "integration_audit_events"
        indexes = [
            models.Index(fields=["event_type", "timestamp"]),
            models.Index(fields=["connector", "timestamp"]),
            models.Index(fields=["correlation_id"]),
            models.Index(fields=["severity", "timestamp"]),
            models.Index(fields=["rbac_violation", "timestamp"]),
        ]
        ordering = ["-timestamp"]

    def __str__(self):
        return f"{self.event_type} - {self.severity} ({self.timestamp})"


class ApprovalJob(models.Model):
    """Job queue for approval workflows."""

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("in_review", "In Review"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("expired", "Expired"),
        ("executed", "Executed"),
    ]

    APPROVAL_TYPE_CHOICES = [
        ("lead_creation", "Lead Creation"),
        ("marketing_job", "Marketing Job"),
        ("reconciliation", "Reconciliation Request"),
        ("bulk_operation", "Bulk Operation"),
        ("identity_change", "Identity Change"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    connector = models.ForeignKey(ConnectorConfig, on_delete=models.CASCADE, related_name="approval_jobs")

    # Job details
    approval_type = models.CharField(max_length=50, choices=APPROVAL_TYPE_CHOICES)
    title = models.CharField(max_length=255)
    description = models.TextField()

    # Request data
    request_data = models.JSONField()
    idempotency_key = models.CharField(max_length=255, unique=True)

    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending", db_index=True)
    priority = models.IntegerField(default=1)  # 1=low, 5=high

    # Approval workflow
    required_approvers = ArrayField(models.CharField(max_length=255), default=list)
    approved_by = ArrayField(models.CharField(max_length=255), default=list)
    rejected_by = ArrayField(models.CharField(max_length=255), default=list)
    rejection_reason = models.TextField(blank=True)

    # Execution
    executed_at = models.DateTimeField(null=True, blank=True)
    executed_by = models.CharField(max_length=255, blank=True)
    execution_result = models.JSONField(null=True, blank=True)

    # Lifecycle
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        app_label = "core"
        db_table = "approval_jobs"
        indexes = [
            models.Index(fields=["status", "priority", "created_at"]),
            models.Index(fields=["connector", "status"]),
            models.Index(fields=["approval_type", "status"]),
            models.Index(fields=["expires_at"]),
        ]
        ordering = ["-priority", "created_at"]

    def __str__(self):
        return f"{self.approval_type} - {self.title} ({self.status})"


class WebhookDeliveryAttempt(models.Model):
    """Track webhook delivery attempts for reliability."""

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("success", "Success"),
        ("failed", "Failed"),
        ("retry", "Retry"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    subscription = models.ForeignKey(WebhookSubscription, on_delete=models.CASCADE, related_name="delivery_attempts")

    # Delivery details
    event_type = models.CharField(max_length=100)
    event_id = models.UUIDField()
    payload = models.JSONField()
    attempt_number = models.IntegerField(default=1)

    # Response
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    http_status_code = models.IntegerField(null=True, blank=True)
    response_body = models.TextField(blank=True)
    error_message = models.TextField(blank=True)

    # Timing
    delivered_at = models.DateTimeField(null=True, blank=True)
    next_retry_at = models.DateTimeField(null=True, blank=True)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        app_label = "core"
        db_table = "webhook_delivery_attempts"
        indexes = [
            models.Index(fields=["subscription", "status"]),
            models.Index(fields=["event_id", "attempt_number"]),
            models.Index(fields=["next_retry_at"]),
        ]
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.subscription.webhook_url} - {self.event_type} (attempt {self.attempt_number})"
