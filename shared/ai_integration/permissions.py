"""
Permissions for AI integration operations.
"""
from rest_framework import permissions


class AIPermission(permissions.BasePermission):
    """Base permission class for AI operations."""
    
    def has_permission(self, request, view):
        """Check if user has permission for AI operations."""
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Check if user has any AI permissions
        return request.user.has_perm('ai_integration.use_ai')


class AIProviderPermission(permissions.BasePermission):
    """Permission for specific AI provider access."""
    
    def has_permission(self, request, view):
        """Check if user has permission for specific provider."""
        if not request.user or not request.user.is_authenticated:
            return False
        
        provider = request.data.get('provider') or request.query_params.get('provider')
        if not provider:
            return False
        
        # Map provider to permission
        permission_map = {
            'openai': 'ai_integration.use_chatgpt',
            'anthropic': 'ai_integration.use_claude',
            'google': 'ai_integration.use_gemini',
            'microsoft': 'ai_integration.use_copilot',
            'matlab': 'ai_integration.use_matlab',
            'albert': 'ai_integration.use_albert',
        }
        
        permission = permission_map.get(provider.lower())
        if not permission:
            return False
        
        return request.user.has_perm(permission)


class AIWorkflowPermission(permissions.BasePermission):
    """Permission for AI workflow operations."""
    
    def has_permission(self, request, view):
        """Check if user has permission for workflows."""
        if not request.user or not request.user.is_authenticated:
            return False
        
        if request.method in permissions.SAFE_METHODS:
            # Read access
            return request.user.has_perm('ai_integration.view_workflow')
        else:
            # Write access
            return request.user.has_perm('ai_integration.execute_workflow')


class AIAuditPermission(permissions.BasePermission):
    """Permission for viewing audit logs."""
    
    def has_permission(self, request, view):
        """Check if user has permission to view audit logs."""
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Users can view their own audit logs
        if request.method in permissions.SAFE_METHODS:
            return request.user.has_perm('ai_integration.view_audit')
        
        # Only admins can modify audit logs
        return request.user.has_perm('ai_integration.manage_audit')


class AIConfigPermission(permissions.BasePermission):
    """Permission for managing AI configuration."""
    
    def has_permission(self, request, view):
        """Check if user has permission to manage AI config."""
        if not request.user or not request.user.is_authenticated:
            return False
        
        return request.user.has_perm('ai_integration.manage_config')





