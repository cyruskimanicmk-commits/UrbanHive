"""
Models for AI integration system.
"""
import uuid
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator
from encrypted_model_fields.fields import EncryptedCharField

User = get_user_model()


class AIProvider(models.TextChoices):
    """Supported AI providers."""
    OPENAI = "openai", "OpenAI (ChatGPT)"
    ANTHROPIC = "anthropic", "Anthropic (Claude)"
    GOOGLE = "google", "Google (Gemini)"
    MICROSOFT = "microsoft", "Microsoft (Copilot)"
    MATLAB = "matlab", "MathWorks (MATLAB Copilot)"
    ALBERT = "albert", "Albert AI"


class AIOperationType(models.TextChoices):
    """Types of AI operations."""
    CHAT = "chat", "Chat/Conversation"
    WORKFLOW = "workflow", "Workflow Execution"
    EMBEDDING = "embedding", "Embedding Generation"
    ANALYSIS = "analysis", "Data Analysis"
    GENERATION = "generation", "Content Generation"
    TRANSLATION = "translation", "Translation"
    SUMMARIZATION = "summarization", "Summarization"


class AIConsentType(models.TextChoices):
    """Types of AI consent."""
    AI_PROCESSING = "ai_processing", "General AI Processing"
    AI_LEAD_ANALYSIS = "ai_lead_analysis", "AI Lead Analysis"
    AI_PROPERTY_MATCHING = "ai_property_matching", "AI Property Matching"
    AI_EMAIL_AUTOMATION = "ai_email_automation", "AI Email Automation"
    AI_DOCUMENT_GENERATION = "ai_document_generation", "AI Document Generation"
    AI_DATA_EXPORT = "ai_data_export", "AI Data Export"


class AIConfiguration(models.Model):
    """Configuration for AI providers."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.CharField(max_length=50, choices=AIProvider.choices, unique=True)
    enabled = models.BooleanField(default=True)
    api_key = EncryptedCharField(max_length=500, blank=True)
    api_endpoint = models.URLField(blank=True, null=True)
    default_model = models.CharField(max_length=100, blank=True)
    max_tokens = models.IntegerField(default=2000, validators=[MinValueValidator(1), MaxValueValidator(100000)])
    temperature = models.FloatField(default=0.7, validators=[MinValueValidator(0.0), MaxValueValidator(2.0)])
    rate_limit_per_minute = models.IntegerField(default=60)
    rate_limit_per_day = models.IntegerField(default=10000)
    cost_per_1k_tokens = models.DecimalField(max_digits=10, decimal_places=6, default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "AI Configuration"
        verbose_name_plural = "AI Configurations"
        ordering = ['provider']

    def __str__(self):
        return f"{self.get_provider_display()} Configuration"


class AIConsent(models.Model):
    """User consent for AI operations."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='ai_consents')
    consent_type = models.CharField(max_length=50, choices=AIConsentType.choices)
    status = models.CharField(
        max_length=20,
        choices=[
            ("granted", "Granted"),
            ("revoked", "Revoked"),
            ("pending", "Pending"),
            ("expired", "Expired"),
        ],
        default="pending"
    )
    granted_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "AI Consent"
        verbose_name_plural = "AI Consents"
        unique_together = [['user', 'consent_type']]
        indexes = [
            models.Index(fields=['user', 'consent_type', 'status']),
            models.Index(fields=['expires_at']),
        ]

    def is_active(self):
        """Check if consent is currently active."""
        if self.status != "granted":
            return False
        if self.expires_at and self.expires_at < timezone.now():
            return False
        return True

    def __str__(self):
        return f"{self.user.email} - {self.get_consent_type_display()} ({self.status})"


class AIAuditLog(models.Model):
    """Audit log for all AI operations."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='ai_audit_logs')
    provider = models.CharField(max_length=50, choices=AIProvider.choices)
    operation_type = models.CharField(max_length=50, choices=AIOperationType.choices)
    workflow_id = models.UUIDField(null=True, blank=True)
    
    # Request data (hashed for privacy)
    request_hash = models.CharField(max_length=64)  # SHA256 hash
    request_tokens = models.IntegerField(default=0)
    
    # Response data (hashed for privacy)
    response_hash = models.CharField(max_length=64, blank=True)  # SHA256 hash
    response_tokens = models.IntegerField(default=0)
    total_tokens = models.IntegerField(default=0)
    
    # Cost tracking
    cost = models.DecimalField(max_digits=10, decimal_places=6, default=0.0)
    
    # Metadata
    duration_ms = models.IntegerField(default=0)  # Duration in milliseconds
    success = models.BooleanField(default=True)
    error_message = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    # Consent tracking
    consent_checked = models.BooleanField(default=False)
    consent_types = models.JSONField(default=list, blank=True)
    data_minimized = models.BooleanField(default=False)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "AI Audit Log"
        verbose_name_plural = "AI Audit Logs"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['provider', 'created_at']),
            models.Index(fields=['operation_type', 'created_at']),
            models.Index(fields=['success', 'created_at']),
        ]

    def __str__(self):
        return f"{self.get_provider_display()} - {self.get_operation_type_display()} - {self.created_at}"


class AIWorkflow(models.Model):
    """Pre-defined AI workflows."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    provider = models.CharField(max_length=50, choices=AIProvider.choices)
    model = models.CharField(max_length=100, blank=True)
    
    # Workflow definition
    prompt_template = models.TextField()
    system_prompt = models.TextField(blank=True)
    parameters = models.JSONField(default=dict, blank=True)
    
    # Required consents
    required_consents = models.JSONField(default=list, blank=True)
    
    # Permissions
    required_permissions = models.JSONField(default=list, blank=True)
    
    # Status
    enabled = models.BooleanField(default=True)
    is_public = models.BooleanField(default=False)  # Available to all users
    
    # Metadata
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_workflows')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    execution_count = models.IntegerField(default=0)
    last_executed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "AI Workflow"
        verbose_name_plural = "AI Workflows"
        ordering = ['name']
        indexes = [
            models.Index(fields=['enabled', 'is_public']),
        ]

    def __str__(self):
        return self.name


class AIWorkflowExecution(models.Model):
    """Execution log for AI workflows."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workflow = models.ForeignKey(AIWorkflow, on_delete=models.CASCADE, related_name='executions')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='workflow_executions')
    
    # Input/Output
    input_data = models.JSONField(default=dict)
    output_data = models.JSONField(default=dict, blank=True)
    
    # Execution details
    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("running", "Running"),
            ("completed", "Completed"),
            ("failed", "Failed"),
            ("cancelled", "Cancelled"),
        ],
        default="pending"
    )
    error_message = models.TextField(blank=True)
    duration_ms = models.IntegerField(default=0)
    
    # Audit reference
    audit_log = models.OneToOneField(AIAuditLog, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Timestamps
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "AI Workflow Execution"
        verbose_name_plural = "AI Workflow Executions"
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['workflow', 'status', 'started_at']),
            models.Index(fields=['user', 'started_at']),
        ]

    def __str__(self):
        return f"{self.workflow.name} - {self.status} - {self.started_at}"


class OfflineAIRequest(models.Model):
    """Queue for offline AI requests from desktop app."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    device_id = models.CharField(max_length=200)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='offline_ai_requests')
    
    # Request data
    provider = models.CharField(max_length=50, choices=AIProvider.choices)
    operation_type = models.CharField(max_length=50, choices=AIOperationType.choices)
    request_data = models.JSONField()
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ("queued", "Queued"),
            ("processing", "Processing"),
            ("completed", "Completed"),
            ("failed", "Failed"),
        ],
        default="queued"
    )
    
    # Response
    response_data = models.JSONField(null=True, blank=True)
    error_message = models.TextField(blank=True)
    
    # Audit reference
    audit_log = models.OneToOneField(AIAuditLog, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Offline AI Request"
        verbose_name_plural = "Offline AI Requests"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['device_id', 'status']),
            models.Index(fields=['user', 'status', 'created_at']),
        ]

    def __str__(self):
        return f"{self.device_id} - {self.get_provider_display()} - {self.status}"


