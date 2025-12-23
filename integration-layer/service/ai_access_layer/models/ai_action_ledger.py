from django.db import models
from django.contrib.auth import get_user_model
from django.contrib.postgres.fields import JSONField
from django.utils import timezone
import uuid

User = get_user_model()


class AIActionLedger(models.Model):
    """
    Immutable audit ledger for all AI interactions.
    Tracks sessions, prompts, tool calls, and responses.
    """

    SESSION_TYPES = [
        ('query', 'Query Session'),
        ('task_coach', 'Task Coach Session'),
        ('analytics', 'Analytics Session'),
        ('write_proposal', 'Write Proposal Session'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Session context
    session_id = models.UUIDField(default=uuid.uuid4, db_index=True)
    session_type = models.CharField(max_length=20, choices=SESSION_TYPES)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ai_sessions')
    delegation_policy = models.CharField(max_length=100, blank=True)  # e.g., 'sales_manager', 'finance_officer'
    user_token_hash = models.CharField(max_length=128)  # SHA256 hash of JWT token

    # Session metadata
    started_at = models.DateTimeField(default=timezone.now)
    ended_at = models.DateTimeField(null=True, blank=True)
    duration_ms = models.PositiveIntegerField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)

    # Query and response data
    prompt_text = models.TextField()  # Sanitized prompt text
    prompt_metadata = JSONField(default=dict)  # Token count, language, etc.

    # Tool execution data
    tool_calls = JSONField(default=list)  # Array of tool call records
    response_data = JSONField(default=dict)  # Masked response content
    response_metadata = JSONField(default=dict)  # Field counts, links, etc.

    # Audit references
    records_accessed = JSONField(default=list)  # List of {table: str, id: uuid, action: str}
    audit_event_ids = JSONField(default=list)  # Linked audit events

    # Policy and security
    rbac_scopes_applied = JSONField(default=dict)  # Applied scopes and filters
    field_masking_applied = JSONField(default=dict)  # Masked fields and reasons
    permission_checks = JSONField(default=list)  # Permission validation results

    # Offline context
    is_offline_session = models.BooleanField(default=False)
    cache_version_used = models.CharField(max_length=50, blank=True)

    # Error tracking
    errors_encountered = JSONField(default=list)  # Array of error records
    policy_violations = JSONField(default=list)  # Policy violations detected

    class Meta:
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['user', '-started_at']),
            models.Index(fields=['session_id']),
            models.Index(fields=['session_type', '-started_at']),
        ]

    def __str__(self):
        return f"AI Session {self.session_id} by {self.user} at {self.started_at}"

    def end_session(self, response_data=None, errors=None):
        """Mark session as ended and calculate duration"""
        self.ended_at = timezone.now()
        if self.started_at:
            self.duration_ms = int((self.ended_at - self.started_at).total_seconds() * 1000)

        if response_data:
            self.response_data = response_data
        if errors:
            self.errors_encountered = errors

        self.save(update_fields=['ended_at', 'duration_ms', 'response_data', 'errors_encountered'])


class AIToolCall(models.Model):
    """
    Detailed record of individual tool executions within a session.
    """

    TOOL_NAMES = [
        ('get_listings', 'GetListings'),
        ('get_leads', 'GetLeads'),
        ('get_deal_pipeline', 'GetDealPipeline'),
        ('get_receipts', 'GetReceipts'),
        ('get_reconciliation_status', 'GetReconciliationStatus'),
        ('get_project_profitability', 'GetProjectProfitability'),
        ('get_marketing_insights', 'GetMarketingInsights'),
        ('metrics_query', 'MetricsQuery'),
        ('task_coach', 'TaskCoach'),
        ('write_proposal', 'WriteProposal'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ledger_entry = models.ForeignKey(AIActionLedger, on_delete=models.CASCADE, related_name='tool_calls')

    tool_name = models.CharField(max_length=50, choices=TOOL_NAMES)
    parameters = JSONField(default=dict)  # Input parameters (sanitized)
    result = JSONField(default=dict)  # Tool execution result (masked)
    execution_time_ms = models.PositiveIntegerField(null=True)

    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)

    # Security and policy
    rbac_check_passed = models.BooleanField(default=True)
    scope_filters_applied = JSONField(default=dict)
    field_masking_applied = JSONField(default=dict)

    # Error details
    error_message = models.TextField(blank=True)
    error_type = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ['started_at']
        indexes = [
            models.Index(fields=['ledger_entry', 'started_at']),
            models.Index(fields=['tool_name', 'started_at']),
        ]

    def __str__(self):
        return f"{self.tool_name} call in session {self.ledger_entry.session_id}"

    def complete_call(self, result=None, error=None):
        """Mark tool call as completed"""
        self.completed_at = timezone.now()
        if self.started_at:
            self.execution_time_ms = int((self.completed_at - self.started_at).total_seconds() * 1000)

        if result:
            self.result = result
        if error:
            self.error_message = str(error)
            self.error_type = type(error).__name__

        self.save(update_fields=[
            'completed_at', 'execution_time_ms', 'result',
            'error_message', 'error_type'
        ])
