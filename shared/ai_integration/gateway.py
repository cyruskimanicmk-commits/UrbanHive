"""
AI Gateway - Central entry point for all AI operations.
"""
import hashlib
import logging
import time
from typing import Dict, Any, List, Optional, Tuple
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.exceptions import PermissionDenied
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.conf import settings

from .models import (
    AIProvider, AIOperationType, AIConfiguration, AIConsent,
    AIAuditLog, AIWorkflow, AIWorkflowExecution, RoutingPolicy
)
from .connectors import (
    OpenAIConnector, AnthropicConnector, GoogleGeminiConnector,
    MicrosoftCopilotConnector, MATLABCopilotConnector, AlbertAIConnector
)
from .security import DataMinimizer, ConsentValidator
from .audit import AIAuditLogger
from .models import PromptTemplate, DocumentSource

logger = logging.getLogger(__name__)


class AIGateway:
    """Central gateway for all AI operations."""
    
    def __init__(self, user: User):
        """
        Initialize AI Gateway for a user.
        
        Args:
            user: Django user instance
        """
        self.user = user
        self.audit_logger = AIAuditLogger()
        self.data_minimizer = DataMinimizer()
        self.consent_validator = ConsentValidator()
    
    def get_connector(self, provider: str) -> Any:
        """
        Get AI connector for specified provider.
        
        Args:
            provider: AI provider name
        
        Returns:
            AI connector instance
        """
        try:
            config_obj = AIConfiguration.objects.get(provider=provider, enabled=True)
        except AIConfiguration.DoesNotExist:
            raise ValueError(f"AI provider {provider} is not configured or enabled")
        
        config = {
            'api_key': config_obj.api_key,
            'api_endpoint': config_obj.api_endpoint,
            'default_model': config_obj.default_model,
            'temperature': float(config_obj.temperature),
            'max_tokens': config_obj.max_tokens,
        }
        
        connector_map = {
            AIProvider.OPENAI: OpenAIConnector,
            AIProvider.ANTHROPIC: AnthropicConnector,
            AIProvider.GOOGLE: GoogleGeminiConnector,
            AIProvider.MICROSOFT: MicrosoftCopilotConnector,
            AIProvider.MATLAB: MATLABCopilotConnector,
            AIProvider.ALBERT: AlbertAIConnector,
        }
        
        connector_class = connector_map.get(provider)
        if not connector_class:
            raise ValueError(f"Unsupported AI provider: {provider}")
        
        connector = connector_class(config, user_id=str(self.user.id))
        if not connector.validate_config():
            raise ValueError(f"Invalid configuration for {provider}")
        
        return connector
    
    def chat(
        self,
        provider: str,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        workflow_id: Optional[str] = None,
        workflow_name: str = "",
        workflow_task_type: str = "",
        data_classification: str = "internal",
        prompt_version: str = "",
        required_consents: Optional[List[str]] = None,
        data_minimization: bool = True,
        policy_tags: Optional[List[str]] = None,
        grounding_sources: Optional[List[str]] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Send chat request to AI with security and compliance checks.
        
        Args:
            provider: AI provider name
            messages: List of message dicts
            model: Model name (optional)
            temperature: Temperature parameter (optional)
            max_tokens: Max tokens (optional)
            workflow_id: Optional workflow ID
            required_consents: List of required consent types
            data_minimization: Whether to minimize data
            **kwargs: Additional parameters
        
        Returns:
            Dict with AI response and metadata
        """
        start_time = time.time()
        request_id = None
        audit_log = None
        
        try:
            # 1. Routing & permissions
            routed_provider, routed_model, routing_meta = self._select_route(
                provider=provider,
                model=model,
                task_type=workflow_task_type,
                data_classification=data_classification,
            )
            self._check_permissions(routed_provider, 'chat')
            
            # 2. Validate and minimize data
            if data_minimization:
                messages = self.data_minimizer.minimize_messages(messages, self.user)
            
            # 3. Check consent
            if required_consents:
                self.consent_validator.validate_consents(self.user, required_consents)
            
            # 4. Get connector
            connector = self.get_connector(routed_provider)
            if routing_meta.get("max_tokens") and max_tokens:
                max_tokens = min(max_tokens, routing_meta["max_tokens"])
            
            # 5. Hash request for audit (privacy-preserving)
            request_hash = self._hash_data(str(messages))
            
            # 6. Create audit log entry
            audit_log = self.audit_logger.create_log(
                user=self.user,
                provider=routed_provider,
                operation_type=AIOperationType.CHAT,
                workflow_id=workflow_id,
                workflow_name=workflow_name,
                purpose=kwargs.get("purpose", ""),
                audience=kwargs.get("audience", ""),
                model_version=routed_model or (model or ""),
                request_hash=request_hash,
                prompt_version=prompt_version,
                required_consents=required_consents or [],
                data_minimized=data_minimization,
                policy_tags=policy_tags or [],
                decision="approved",
            )
            request_id = str(audit_log.id)
            
            # 7. Send request to AI
            response = connector.chat(
                messages=messages,
                model=routed_model or model,
                temperature=temperature,
                max_tokens=max_tokens,
                grounding_sources=grounding_sources,
                **kwargs
            )
            
            # 8. Calculate cost
            cost = connector.calculate_cost(response['usage'], response['model'])
            
            # 9. Calculate duration
            duration_ms = int((time.time() - start_time) * 1000)
            
            # 10. Update audit log
            response_hash = self._hash_data(response['content'])
            self.audit_logger.update_log(
                audit_log=audit_log,
                response_hash=response_hash,
                response_tokens=response['usage'].get('completion_tokens', 0),
                total_tokens=response['usage'].get('total_tokens', 0),
                cost=cost,
                duration_ms=duration_ms,
                success=True,
                citations=response.get('citations', []),
                policy_tags=policy_tags or [],
            )
            
            return {
                'id': request_id,
                'provider': routed_provider,
                'model': response['model'],
                'response': {
                    'content': response['content'],
                    'usage': response['usage'],
                    'cost': float(cost),
                },
                'audit_log_id': str(audit_log.id),
                'timestamp': timezone.now().isoformat(),
                'routing_decision': routing_meta,
                'citations': response.get('citations', []),
            }
            
        except Exception as e:
            logger.error(f"AI Gateway error: {str(e)}", exc_info=True)
            
            # Update audit log with error
            if audit_log:
                duration_ms = int((time.time() - start_time) * 1000)
                self.audit_logger.update_log(
                    audit_log=audit_log,
                    duration_ms=duration_ms,
                    success=False,
                    error_message=str(e)
                )
            
            raise
    
    def execute_workflow(
        self,
        workflow_id: str,
        input_data: Dict[str, Any],
        parameters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute an AI workflow.
        
        Args:
            workflow_id: Workflow UUID
            input_data: Input data for workflow
            parameters: Optional parameters
        
        Returns:
            Workflow execution result
        """
        try:
            # 1. Get workflow
            workflow = AIWorkflow.objects.get(id=workflow_id, enabled=True)
            
            # 2. Check permissions
            self._check_workflow_permissions(workflow)
            
            # 3. Check required consents
            if workflow.required_consents:
                self.consent_validator.validate_consents(self.user, workflow.required_consents)
            
            # 3b. Enforce approval flag
            if workflow.approval_required:
                raise PermissionDenied("Workflow requires prior approval before execution")
            
            # 4. Create execution record
            execution = AIWorkflowExecution.objects.create(
                workflow=workflow,
                user=self.user,
                input_data=input_data,
                status='running'
            )
            
            # 5. Prepare messages from template
            messages = self._prepare_workflow_messages(workflow, input_data)
            
            # 6. Get parameters
            workflow_params = workflow.parameters.copy()
            if parameters:
                workflow_params.update(parameters)

            # 6b. Routing decision
            routed_provider, routed_model, routing_meta = self._select_route(
                provider=workflow.provider,
                model=workflow.model,
                task_type=workflow.task_type,
                data_classification=workflow.data_classification,
            )
            
            # 7. Execute chat request
            chat_result = self.chat(
                provider=routed_provider,
                messages=messages,
                model=routed_model or workflow.model,
                workflow_id=str(workflow.id),
                workflow_name=workflow.name,
                workflow_task_type=workflow.task_type,
                data_classification=workflow.data_classification,
                prompt_version=workflow.prompt_version,
                required_consents=workflow.required_consents,
                policy_tags=routing_meta.get("policy_tags", []),
                **workflow_params
            )
            
            # 8. Parse response
            output_data = self._parse_workflow_response(chat_result['response']['content'])
            
            # 9. Update execution
            execution.status = 'completed'
            execution.output_data = output_data
            execution.citations = chat_result.get('citations', [])
            execution.routing_decision = chat_result.get('routing_decision', routing_meta)
            execution.completed_at = timezone.now()
            execution.duration_ms = int((timezone.now() - execution.started_at).total_seconds() * 1000)
            if chat_result.get('audit_log_id'):
                try:
                    execution.audit_log = AIAuditLog.objects.get(id=chat_result['audit_log_id'])
                except AIAuditLog.DoesNotExist:
                    pass
            execution.save()
            
            # 10. Update workflow stats
            workflow.execution_count += 1
            workflow.last_executed_at = timezone.now()
            workflow.save(update_fields=['execution_count', 'last_executed_at'])
            
            return {
                'execution_id': str(execution.id),
                'workflow_id': str(workflow.id),
                'status': 'completed',
                'output': output_data,
                'audit_log_id': chat_result.get('audit_log_id'),
                'routing_decision': routing_meta,
                'citations': chat_result.get('citations', []),
            }
            
        except Exception as e:
            logger.error(f"Workflow execution error: {str(e)}", exc_info=True)
            
            # Update execution with error
            if 'execution' in locals():
                execution.status = 'failed'
                execution.error_message = str(e)
                execution.completed_at = timezone.now()
                execution.save()
            
            raise
    
    def _check_permissions(self, provider: str, operation: str):
        """Check if user has permission for AI operation."""
        permission_map = {
            AIProvider.OPENAI: 'ai_integration.use_chatgpt',
            AIProvider.ANTHROPIC: 'ai_integration.use_claude',
            AIProvider.GOOGLE: 'ai_integration.use_gemini',
            AIProvider.MICROSOFT: 'ai_integration.use_copilot',
            AIProvider.MATLAB: 'ai_integration.use_matlab',
            AIProvider.ALBERT: 'ai_integration.use_albert',
        }
        
        permission = permission_map.get(provider)
        if permission and not self.user.has_perm(permission):
            raise PermissionDenied(f"User does not have permission to use {provider}")
    
    def _check_workflow_permissions(self, workflow: AIWorkflow):
        """Check if user has permission to execute workflow."""
        if not workflow.is_public:
            # Check if user created the workflow or has execute permission
            if workflow.created_by != self.user:
                if not self.user.has_perm('ai_integration.execute_workflow'):
                    raise PermissionDenied("User does not have permission to execute this workflow")
    
    def _prepare_workflow_messages(self, workflow: AIWorkflow, input_data: Dict[str, Any]) -> List[Dict[str, str]]:
        """Prepare messages from workflow template."""
        messages = []
        
        if workflow.system_prompt:
            messages.append({
                'role': 'system',
                'content': workflow.system_prompt
            })
        
        # Format prompt template with input data
        prompt = workflow.prompt_template.format(**input_data)
        messages.append({
            'role': 'user',
            'content': prompt
        })
        
        return messages
    
    def _parse_workflow_response(self, content: str) -> Dict[str, Any]:
        """Parse workflow response (can be overridden for specific workflows)."""
        # Default: return as text
        # Advanced workflows can parse JSON, structured data, etc.
        return {'content': content}
    
    def _hash_data(self, data: str) -> str:
        """Hash data for audit logging (privacy-preserving)."""
        return hashlib.sha256(data.encode()).hexdigest()

    def _select_route(
        self,
        provider: str,
        model: Optional[str],
        task_type: str,
        data_classification: str,
    ) -> Tuple[str, Optional[str], Dict[str, Any]]:
        """
        Select provider/model based on routing policies.
        """
        routing_meta: Dict[str, Any] = {
            "provider": provider,
            "model": model,
            "policy": None,
            "policy_tags": [],
        }

        policy = RoutingPolicy.objects.filter(
            enabled=True
        ).filter(
            Q(task_type=task_type) | Q(task_type="") | Q(task_type__isnull=True)
        ).filter(
            data_classification=data_classification
        ).order_by('-updated_at').first()

        if policy:
            routing_meta["policy"] = policy.name
            routing_meta["policy_tags"] = policy.policy_tags
            routing_meta["provider"] = policy.primary_provider
            routing_meta["model"] = policy.primary_model or model
            # Enforce caps
            routing_meta["max_tokens"] = policy.max_tokens
            routing_meta["max_cost"] = float(policy.max_cost)
            routing_meta["max_latency_ms"] = policy.max_latency_ms
        else:
            # fallback caps from settings to avoid unbounded calls
            routing_meta["max_tokens"] = min(
                max_tokens or 4000,
                getattr(settings, "AI_MAX_TOKENS_DEFAULT", 4000)
            ) if 'max_tokens' in locals() else getattr(settings, "AI_MAX_TOKENS_DEFAULT", 4000)
            routing_meta["max_cost"] = getattr(settings, "AI_MAX_COST_DEFAULT", 5.0)
            routing_meta["max_latency_ms"] = getattr(settings, "AI_MAX_LATENCY_MS_DEFAULT", 15000)
        return routing_meta["provider"], routing_meta["model"], routing_meta

