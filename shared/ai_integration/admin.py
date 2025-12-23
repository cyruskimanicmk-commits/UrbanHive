"""
Admin configuration for AI integration.
"""
from django.contrib import admin
from django.utils.html import format_html

from .models import (
    AIConfiguration, AIConsent, AIAuditLog, AIWorkflow,
    AIWorkflowExecution, OfflineAIRequest
)


@admin.register(AIConfiguration)
class AIConfigurationAdmin(admin.ModelAdmin):
    """Admin for AI configuration."""
    list_display = ['provider', 'enabled', 'default_model', 'max_tokens', 'temperature', 'updated_at']
    list_filter = ['provider', 'enabled']
    search_fields = ['provider', 'default_model']
    readonly_fields = ['id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'provider', 'enabled')
        }),
        ('API Configuration', {
            'fields': ('api_key', 'api_endpoint', 'default_model')
        }),
        ('Model Parameters', {
            'fields': ('max_tokens', 'temperature')
        }),
        ('Rate Limiting', {
            'fields': ('rate_limit_per_minute', 'rate_limit_per_day')
        }),
        ('Cost Tracking', {
            'fields': ('cost_per_1k_tokens',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(AIConsent)
class AIConsentAdmin(admin.ModelAdmin):
    """Admin for AI consent."""
    list_display = ['user', 'consent_type', 'status', 'is_active_display', 'granted_at', 'expires_at']
    list_filter = ['consent_type', 'status', 'granted_at']
    search_fields = ['user__email', 'consent_type']
    readonly_fields = ['id', 'created_at', 'updated_at', 'is_active_display']
    
    def is_active_display(self, obj):
        """Display active status."""
        if obj.is_active():
            return format_html('<span style="color: green;">✓ Active</span>')
        return format_html('<span style="color: red;">✗ Inactive</span>')
    is_active_display.short_description = 'Active Status'


@admin.register(AIAuditLog)
class AIAuditLogAdmin(admin.ModelAdmin):
    """Admin for AI audit logs."""
    list_display = ['id', 'user', 'provider', 'operation_type', 'success', 'cost', 'total_tokens', 'created_at']
    list_filter = ['provider', 'operation_type', 'success', 'created_at']
    search_fields = ['user__email', 'provider', 'operation_type']
    readonly_fields = ['id', 'created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'user', 'provider', 'operation_type', 'workflow_id')
        }),
        ('Request Data', {
            'fields': ('request_hash', 'request_tokens')
        }),
        ('Response Data', {
            'fields': ('response_hash', 'response_tokens', 'total_tokens')
        }),
        ('Cost & Performance', {
            'fields': ('cost', 'duration_ms', 'success', 'error_message')
        }),
        ('Compliance', {
            'fields': ('consent_checked', 'consent_types', 'data_minimized')
        }),
        ('Metadata', {
            'fields': ('ip_address', 'user_agent', 'created_at')
        }),
    )


@admin.register(AIWorkflow)
class AIWorkflowAdmin(admin.ModelAdmin):
    """Admin for AI workflows."""
    list_display = ['name', 'provider', 'enabled', 'is_public', 'execution_count', 'last_executed_at']
    list_filter = ['provider', 'enabled', 'is_public', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['id', 'created_at', 'updated_at', 'execution_count', 'last_executed_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'name', 'description', 'enabled', 'is_public')
        }),
        ('AI Configuration', {
            'fields': ('provider', 'model')
        }),
        ('Workflow Definition', {
            'fields': ('prompt_template', 'system_prompt', 'parameters')
        }),
        ('Permissions & Consents', {
            'fields': ('required_consents', 'required_permissions')
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at', 'execution_count', 'last_executed_at')
        }),
    )


@admin.register(AIWorkflowExecution)
class AIWorkflowExecutionAdmin(admin.ModelAdmin):
    """Admin for AI workflow executions."""
    list_display = ['id', 'workflow', 'user', 'status', 'duration_ms', 'started_at', 'completed_at']
    list_filter = ['status', 'workflow', 'started_at']
    search_fields = ['workflow__name', 'user__email']
    readonly_fields = ['id', 'started_at', 'completed_at', 'duration_ms']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'workflow', 'user', 'status')
        }),
        ('Data', {
            'fields': ('input_data', 'output_data', 'error_message')
        }),
        ('Performance', {
            'fields': ('duration_ms', 'audit_log')
        }),
        ('Timestamps', {
            'fields': ('started_at', 'completed_at')
        }),
    )


@admin.register(OfflineAIRequest)
class OfflineAIRequestAdmin(admin.ModelAdmin):
    """Admin for offline AI requests."""
    list_display = ['id', 'device_id', 'user', 'provider', 'operation_type', 'status', 'created_at', 'processed_at']
    list_filter = ['status', 'provider', 'operation_type', 'created_at']
    search_fields = ['device_id', 'user__email']
    readonly_fields = ['id', 'created_at', 'processed_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('id', 'device_id', 'user', 'provider', 'operation_type', 'status')
        }),
        ('Request/Response', {
            'fields': ('request_data', 'response_data', 'error_message')
        }),
        ('Metadata', {
            'fields': ('audit_log', 'created_at', 'processed_at')
        }),
    )





