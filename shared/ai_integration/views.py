"""
API views for AI integration.
"""
import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import PermissionDenied
from django.utils import timezone
from django.db.models import Q

from .gateway import AIGateway
from .workflows import WorkflowEngine
from .permissions import (
    AIPermission, AIProviderPermission, AIWorkflowPermission,
    AIAuditPermission, AIConfigPermission
)
from .models import (
    AIConsent, AIAuditLog, AIWorkflow, AIWorkflowExecution,
    OfflineAIRequest, AIConfiguration, AIProvider, AIConsentType
)
from .serializers import (
    AIChatRequestSerializer, AIChatResponseSerializer,
    AIConsentSerializer, AIConsentCreateSerializer,
    AIAuditLogSerializer, AIWorkflowSerializer, AIWorkflowExecutionSerializer,
    AIWorkflowExecuteSerializer, OfflineAIRequestSerializer, OfflineAIRequestCreateSerializer,
    AIConfigurationSerializer
)

logger = logging.getLogger(__name__)


class AIChatViewSet(viewsets.ViewSet):
    """ViewSet for AI chat operations."""
    permission_classes = [IsAuthenticated, AIPermission, AIProviderPermission]
    
    @action(detail=False, methods=['post'], url_path='chat')
    def chat(self, request):
        """Send chat request to AI."""
        serializer = AIChatRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            gateway = AIGateway(request.user)
            
            # Get IP and user agent for audit
            ip_address = request.META.get('REMOTE_ADDR')
            user_agent = request.META.get('HTTP_USER_AGENT', '')
            
            result = gateway.chat(
                provider=serializer.validated_data['provider'],
                messages=serializer.validated_data['messages'],
                model=serializer.validated_data.get('model'),
                temperature=serializer.validated_data.get('temperature'),
                max_tokens=serializer.validated_data.get('max_tokens'),
                workflow_id=str(serializer.validated_data['workflow_id']) if serializer.validated_data.get('workflow_id') else None,
                required_consents=serializer.validated_data.get('required_consents'),
                data_minimization=serializer.validated_data.get('data_minimization', True),
            )
            
            response_serializer = AIChatResponseSerializer(result)
            return Response(response_serializer.data, status=status.HTTP_200_OK)
            
        except PermissionDenied as e:
            return Response({'error': str(e)}, status=status.HTTP_403_FORBIDDEN)
        except Exception as e:
            logger.error(f"AI chat error: {str(e)}", exc_info=True)
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class AIConsentViewSet(viewsets.ModelViewSet):
    """ViewSet for AI consent management."""
    permission_classes = [IsAuthenticated]
    serializer_class = AIConsentSerializer
    queryset = AIConsent.objects.all()
    
    def get_queryset(self):
        """Get consents for current user."""
        return AIConsent.objects.filter(user=self.request.user)
    
    @action(detail=False, methods=['get'], url_path='status')
    def status(self, request):
        """Get all consent statuses for current user."""
        from .security import ConsentValidator
        
        validator = ConsentValidator()
        consents = validator.get_user_consents(request.user)
        
        return Response(consents, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['post'], url_path='grant')
    def grant(self, request):
        """Grant consent."""
        serializer = AIConsentCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        consent_type = serializer.validated_data['consent_type']
        status_value = serializer.validated_data['status']
        expires_in_days = serializer.validated_data['expires_in_days']
        
        # Get or create consent
        consent, created = AIConsent.objects.get_or_create(
            user=request.user,
            consent_type=consent_type,
            defaults={
                'status': status_value,
                'granted_at': timezone.now() if status_value == 'granted' else None,
                'expires_at': timezone.now() + timezone.timedelta(days=expires_in_days) if status_value == 'granted' else None,
                'ip_address': request.META.get('REMOTE_ADDR'),
                'user_agent': request.META.get('HTTP_USER_AGENT', ''),
            }
        )
        
        if not created:
            # Update existing consent
            consent.status = status_value
            if status_value == 'granted':
                consent.granted_at = timezone.now()
                consent.expires_at = timezone.now() + timezone.timedelta(days=expires_in_days)
                consent.revoked_at = None
            elif status_value == 'revoked':
                consent.revoked_at = timezone.now()
            consent.save()
        
        response_serializer = AIConsentSerializer(consent)
        return Response(response_serializer.data, status=status.HTTP_200_OK)


class AIAuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing AI audit logs."""
    permission_classes = [IsAuthenticated, AIAuditPermission]
    serializer_class = AIAuditLogSerializer
    
    def get_queryset(self):
        """Get audit logs for current user (or all if admin)."""
        queryset = AIAuditLog.objects.all()
        
        # Non-admins can only see their own logs
        if not self.request.user.has_perm('ai_integration.view_audit_all'):
            queryset = queryset.filter(user=self.request.user)
        
        # Apply filters
        provider = self.request.query_params.get('provider')
        if provider:
            queryset = queryset.filter(provider=provider)
        
        operation_type = self.request.query_params.get('operation_type')
        if operation_type:
            queryset = queryset.filter(operation_type=operation_type)
        
        start_date = self.request.query_params.get('start_date')
        if start_date:
            queryset = queryset.filter(created_at__gte=start_date)
        
        end_date = self.request.query_params.get('end_date')
        if end_date:
            queryset = queryset.filter(created_at__lte=end_date)
        
        return queryset.order_by('-created_at')
    
    @action(detail=False, methods=['get'], url_path='cost-summary')
    def cost_summary(self, request):
        """Get cost summary for audit logs."""
        from .audit import AIAuditLogger
        
        logger = AIAuditLogger()
        
        provider = request.query_params.get('provider')
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        # Convert dates if provided
        if start_date:
            start_date = timezone.datetime.fromisoformat(start_date.replace('Z', '+00:00'))
        if end_date:
            end_date = timezone.datetime.fromisoformat(end_date.replace('Z', '+00:00'))
        
        summary = logger.get_cost_summary(
            user=request.user if not request.user.has_perm('ai_integration.view_audit_all') else None,
            provider=provider,
            start_date=start_date,
            end_date=end_date
        )
        
        return Response(summary, status=status.HTTP_200_OK)


class AIWorkflowViewSet(viewsets.ModelViewSet):
    """ViewSet for AI workflows."""
    permission_classes = [IsAuthenticated, AIWorkflowPermission]
    serializer_class = AIWorkflowSerializer
    
    def get_queryset(self):
        """Get available workflows."""
        queryset = AIWorkflow.objects.filter(enabled=True)
        
        # Show public workflows or user's own workflows
        if not self.request.user.has_perm('ai_integration.view_workflow_all'):
            queryset = queryset.filter(
                Q(is_public=True) | Q(created_by=self.request.user)
            )
        
        return queryset
    
    @action(detail=True, methods=['post'], url_path='execute')
    def execute(self, request, pk=None):
        """Execute a workflow."""
        workflow = self.get_object()
        serializer = AIWorkflowExecuteSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            engine = WorkflowEngine(request.user)
            result = engine.gateway.execute_workflow(
                workflow_id=str(workflow.id),
                input_data=serializer.validated_data['input_data'],
                parameters=serializer.validated_data.get('parameters')
            )
            
            # Get execution record
            execution = AIWorkflowExecution.objects.filter(
                workflow=workflow,
                user=request.user
            ).order_by('-started_at').first()
            
            if execution:
                execution_serializer = AIWorkflowExecutionSerializer(execution)
                return Response(execution_serializer.data, status=status.HTTP_200_OK)
            
            return Response(result, status=status.HTTP_200_OK)
            
        except Exception as e:
            logger.error(f"Workflow execution error: {str(e)}", exc_info=True)
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class OfflineAIRequestViewSet(viewsets.ModelViewSet):
    """ViewSet for offline AI requests (desktop app sync)."""
    permission_classes = [IsAuthenticated]
    serializer_class = OfflineAIRequestSerializer
    
    def get_queryset(self):
        """Get offline requests for current user."""
        device_id = self.request.query_params.get('device_id')
        queryset = OfflineAIRequest.objects.filter(user=self.request.user)
        
        if device_id:
            queryset = queryset.filter(device_id=device_id)
        
        return queryset.order_by('-created_at')
    
    @action(detail=False, methods=['post'], url_path='push')
    def push(self, request):
        """Push queued offline requests."""
        serializer = OfflineAIRequestCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        device_id = serializer.validated_data['device_id']
        queued_requests = serializer.validated_data['queued_requests']
        
        processed = []
        gateway = AIGateway(request.user)
        
        for req in queued_requests:
            try:
                # Create offline request record
                offline_req = OfflineAIRequest.objects.create(
                    device_id=device_id,
                    user=request.user,
                    provider=req['provider'],
                    operation_type=req.get('operation_type', 'chat'),
                    request_data=req,
                    status='processing'
                )
                
                # Execute request
                result = gateway.chat(
                    provider=req['provider'],
                    messages=req['messages'],
                    model=req.get('model'),
                    temperature=req.get('temperature'),
                    max_tokens=req.get('max_tokens'),
                    data_minimization=req.get('data_minimization', True),
                )
                
                # Update offline request
                offline_req.status = 'completed'
                offline_req.response_data = result
                offline_req.processed_at = timezone.now()
                offline_req.save()
                
                processed.append({
                    'request_id': req.get('request_id'),
                    'status': 'completed',
                    'result': result
                })
                
            except Exception as e:
                logger.error(f"Offline request processing error: {str(e)}", exc_info=True)
                processed.append({
                    'request_id': req.get('request_id'),
                    'status': 'failed',
                    'error': str(e)
                })
        
        return Response({
            'processed_requests': processed
        }, status=status.HTTP_200_OK)
    
    @action(detail=False, methods=['get'], url_path='pull')
    def pull(self, request):
        """Pull completed offline requests."""
        device_id = request.query_params.get('device_id')
        last_sync_at = request.query_params.get('last_sync_at')
        
        if not device_id:
            return Response({'error': 'device_id required'}, status=status.HTTP_400_BAD_REQUEST)
        
        queryset = OfflineAIRequest.objects.filter(
            device_id=device_id,
            user=request.user,
            status='completed'
        )
        
        if last_sync_at:
            queryset = queryset.filter(processed_at__gt=last_sync_at)
        
        requests = queryset.order_by('processed_at')[:100]  # Limit to 100
        
        serializer = OfflineAIRequestSerializer(requests, many=True)
        return Response({
            'requests': serializer.data,
            'sync_timestamp': timezone.now().isoformat()
        }, status=status.HTTP_200_OK)


class AIConfigurationViewSet(viewsets.ModelViewSet):
    """ViewSet for AI configuration (admin only)."""
    permission_classes = [IsAuthenticated, AIConfigPermission]
    serializer_class = AIConfigurationSerializer
    queryset = AIConfiguration.objects.all()

