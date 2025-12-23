"""
Serializers for AI integration API.
"""
from rest_framework import serializers
from django.contrib.auth import get_user_model

from .models import (
    AIConfiguration, AIConsent, AIAuditLog, AIWorkflow,
    AIWorkflowExecution, OfflineAIRequest, AIProvider, AIOperationType, AIConsentType
)

User = get_user_model()


class AIChatRequestSerializer(serializers.Serializer):
    """Serializer for AI chat requests."""
    provider = serializers.ChoiceField(choices=AIProvider.choices)
    model = serializers.CharField(required=False, allow_blank=True)
    messages = serializers.ListField(
        child=serializers.DictField(),
        min_length=1
    )
    temperature = serializers.FloatField(required=False, min_value=0.0, max_value=2.0)
    max_tokens = serializers.IntegerField(required=False, min_value=1, max_value=100000)
    workflow_id = serializers.UUIDField(required=False)
    required_consents = serializers.ListField(
        child=serializers.ChoiceField(choices=AIConsentType.choices),
        required=False
    )
    data_minimization = serializers.BooleanField(default=True)


class AIChatResponseSerializer(serializers.Serializer):
    """Serializer for AI chat responses."""
    id = serializers.UUIDField()
    provider = serializers.CharField()
    model = serializers.CharField()
    response = serializers.DictField()
    audit_log_id = serializers.UUIDField()
    timestamp = serializers.DateTimeField()


class AIConsentSerializer(serializers.ModelSerializer):
    """Serializer for AI consent."""
    is_active = serializers.SerializerMethodField()
    
    class Meta:
        model = AIConsent
        fields = [
            'id', 'consent_type', 'status', 'granted_at',
            'expires_at', 'revoked_at', 'is_active', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_is_active(self, obj):
        """Get active status."""
        return obj.is_active()


class AIConsentCreateSerializer(serializers.Serializer):
    """Serializer for creating AI consent."""
    consent_type = serializers.ChoiceField(choices=AIConsentType.choices)
    status = serializers.ChoiceField(choices=['granted', 'revoked'])
    expires_in_days = serializers.IntegerField(default=365, min_value=1, max_value=3650)


class AIAuditLogSerializer(serializers.ModelSerializer):
    """Serializer for AI audit logs."""
    provider_display = serializers.CharField(source='get_provider_display', read_only=True)
    operation_type_display = serializers.CharField(source='get_operation_type_display', read_only=True)
    
    class Meta:
        model = AIAuditLog
        fields = [
            'id', 'provider', 'provider_display', 'operation_type', 'operation_type_display',
            'workflow_id', 'workflow_name', 'purpose', 'audience', 'model_version',
            'request_tokens', 'response_tokens', 'total_tokens',
            'cost', 'duration_ms', 'success', 'error_message',
            'consent_checked', 'consent_types', 'data_minimized',
            'request_prompt_version', 'citations', 'policy_tags', 'decision',
            'created_at'
        ]
        read_only_fields = '__all__'


class AIWorkflowSerializer(serializers.ModelSerializer):
    """Serializer for AI workflows."""
    created_by_email = serializers.EmailField(source='created_by.email', read_only=True)
    execution_count_display = serializers.SerializerMethodField()
    
    class Meta:
        model = AIWorkflow
        fields = [
            'id', 'name', 'description', 'provider', 'model',
            'task_type', 'data_classification', 'approval_required',
            'prompt_template', 'system_prompt', 'parameters', 'prompt_version',
            'required_consents', 'required_permissions',
            'enabled', 'is_public', 'created_by', 'created_by_email',
            'created_at', 'updated_at', 'execution_count', 'execution_count_display',
            'last_executed_at'
        ]
        read_only_fields = ['id', 'created_by', 'created_at', 'updated_at', 'execution_count', 'last_executed_at']
    
    def get_execution_count_display(self, obj):
        """Get formatted execution count."""
        return f"{obj.execution_count:,}"


class AIWorkflowExecutionSerializer(serializers.ModelSerializer):
    """Serializer for AI workflow executions."""
    workflow_name = serializers.CharField(source='workflow.name', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    
    class Meta:
        model = AIWorkflowExecution
        fields = [
            'id', 'workflow', 'workflow_name', 'user', 'user_email',
            'input_data', 'output_data', 'citations', 'routing_decision',
            'status', 'error_message',
            'duration_ms', 'started_at', 'completed_at'
        ]
        read_only_fields = ['id', 'user', 'status', 'error_message', 'duration_ms', 'started_at', 'completed_at']


class AIWorkflowExecuteSerializer(serializers.Serializer):
    """Serializer for executing workflows."""
    input_data = serializers.DictField()
    parameters = serializers.DictField(required=False, default=dict)


class OfflineAIRequestSerializer(serializers.ModelSerializer):
    """Serializer for offline AI requests."""
    class Meta:
        model = OfflineAIRequest
        fields = [
            'id', 'device_id', 'provider', 'operation_type',
            'request_data', 'status', 'response_data', 'error_message',
            'created_at', 'processed_at'
        ]
        read_only_fields = ['id', 'status', 'response_data', 'error_message', 'created_at', 'processed_at']


class OfflineAIRequestCreateSerializer(serializers.Serializer):
    """Serializer for creating offline AI requests."""
    device_id = serializers.CharField(max_length=200)
    queued_requests = serializers.ListField(
        child=serializers.DictField(),
        min_length=1
    )


class AIConfigurationSerializer(serializers.ModelSerializer):
    """Serializer for AI configuration (admin only)."""
    class Meta:
        model = AIConfiguration
        fields = [
            'id', 'provider', 'enabled', 'api_endpoint', 'default_model',
            'max_tokens', 'temperature', 'rate_limit_per_minute',
            'rate_limit_per_day', 'cost_per_1k_tokens', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
        # Note: api_key is excluded for security





