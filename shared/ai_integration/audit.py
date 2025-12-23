"""
Audit logging for AI operations.
"""
import logging
from typing import Dict, Any, List, Optional
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import AIAuditLog, AIProvider, AIOperationType

User = get_user_model()
logger = logging.getLogger(__name__)


class AIAuditLogger:
    """Audit logger for AI operations."""
    
    def create_log(
        self,
        user: User,
        provider: str,
        operation_type: str,
        workflow_id: Optional[str] = None,
        workflow_name: str = "",
        purpose: str = "",
        audience: str = "",
        model_version: str = "",
        request_hash: Optional[str] = None,
        request_tokens: int = 0,
        required_consents: Optional[List[str]] = None,
        data_minimized: bool = False,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        prompt_version: str = "",
        policy_tags: Optional[List[str]] = None,
        decision: str = "approved",
    ) -> AIAuditLog:
        """
        Create audit log entry.
        
        Args:
            user: User making the request
            provider: AI provider
            operation_type: Type of operation
            workflow_id: Optional workflow ID
            request_hash: Hash of request data
            request_tokens: Number of tokens in request
            required_consents: List of required consent types
            data_minimized: Whether data was minimized
            ip_address: User IP address
            user_agent: User agent string
        
        Returns:
            Created audit log entry
        """
        return AIAuditLog.objects.create(
            user=user,
            provider=provider,
            operation_type=operation_type,
            workflow_id=workflow_id,
            workflow_name=workflow_name,
            purpose=purpose,
            audience=audience,
            model_version=model_version,
            request_hash=request_hash or '',
            request_tokens=request_tokens,
            request_prompt_version=prompt_version,
            consent_checked=required_consents is not None,
            consent_types=required_consents or [],
            data_minimized=data_minimized,
            ip_address=ip_address,
            user_agent=user_agent or '',
            policy_tags=policy_tags or [],
            decision=decision,
        )
    
    def update_log(
        self,
        audit_log: AIAuditLog,
        response_hash: Optional[str] = None,
        response_tokens: int = 0,
        total_tokens: int = 0,
        cost: float = 0.0,
        duration_ms: int = 0,
        success: bool = True,
        error_message: Optional[str] = None,
        citations: Optional[List[Dict[str, Any]]] = None,
        decision: Optional[str] = None,
        policy_tags: Optional[List[str]] = None,
    ) -> AIAuditLog:
        """
        Update audit log entry with response data.
        
        Args:
            audit_log: Audit log entry to update
            response_hash: Hash of response data
            response_tokens: Number of tokens in response
            total_tokens: Total tokens used
            cost: Cost of the operation
            duration_ms: Duration in milliseconds
            success: Whether operation succeeded
            error_message: Error message if failed
        
        Returns:
            Updated audit log entry
        """
        audit_log.response_hash = response_hash or ''
        audit_log.response_tokens = response_tokens
        audit_log.total_tokens = total_tokens
        audit_log.cost = cost
        audit_log.duration_ms = duration_ms
        audit_log.success = success
        audit_log.error_message = error_message or ''
        if citations is not None:
            audit_log.citations = citations
        if decision:
            audit_log.decision = decision
        if policy_tags is not None:
            audit_log.policy_tags = policy_tags
        audit_log.save()
        
        return audit_log
    
    def get_user_logs(
        self,
        user: User,
        provider: Optional[str] = None,
        operation_type: Optional[str] = None,
        start_date: Optional[timezone.datetime] = None,
        end_date: Optional[timezone.datetime] = None,
        limit: int = 100
    ) -> List[AIAuditLog]:
        """
        Get audit logs for a user.
        
        Args:
            user: User to get logs for
            provider: Optional provider filter
            operation_type: Optional operation type filter
            start_date: Optional start date filter
            end_date: Optional end date filter
            limit: Maximum number of logs to return
        
        Returns:
            List of audit log entries
        """
        queryset = AIAuditLog.objects.filter(user=user)
        
        if provider:
            queryset = queryset.filter(provider=provider)
        
        if operation_type:
            queryset = queryset.filter(operation_type=operation_type)
        
        if start_date:
            queryset = queryset.filter(created_at__gte=start_date)
        
        if end_date:
            queryset = queryset.filter(created_at__lte=end_date)
        
        return list(queryset.order_by('-created_at')[:limit])
    
    def get_cost_summary(
        self,
        user: Optional[User] = None,
        provider: Optional[str] = None,
        start_date: Optional[timezone.datetime] = None,
        end_date: Optional[timezone.datetime] = None
    ) -> Dict[str, Any]:
        """
        Get cost summary for audit logs.
        
        Args:
            user: Optional user filter
            provider: Optional provider filter
            start_date: Optional start date filter
            end_date: Optional end date filter
        
        Returns:
            Dict with cost summary
        """
        from django.db.models import Sum, Count, Avg
        
        queryset = AIAuditLog.objects.filter(success=True)
        
        if user:
            queryset = queryset.filter(user=user)
        
        if provider:
            queryset = queryset.filter(provider=provider)
        
        if start_date:
            queryset = queryset.filter(created_at__gte=start_date)
        
        if end_date:
            queryset = queryset.filter(created_at__lte=end_date)
        
        summary = queryset.aggregate(
            total_cost=Sum('cost'),
            total_requests=Count('id'),
            total_tokens=Sum('total_tokens'),
            avg_cost=Avg('cost'),
            avg_tokens=Avg('total_tokens')
        )
        
        return {
            'total_cost': float(summary['total_cost'] or 0),
            'total_requests': summary['total_requests'] or 0,
            'total_tokens': summary['total_tokens'] or 0,
            'average_cost': float(summary['avg_cost'] or 0),
            'average_tokens': float(summary['avg_tokens'] or 0),
        }





