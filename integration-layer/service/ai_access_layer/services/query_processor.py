import logging
from typing import Dict, List, Any, Optional
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.exceptions import ValidationError
from ..models import AIActionLedger, QueryPlan, PlanStep
from .rbac_validator import RBACValidator
from .tool_executor import ToolExecutor
from .response_formatter import ResponseFormatter

User = get_user_model()
logger = logging.getLogger(__name__)


class QueryProcessor:
    """
    Core service for processing AI queries through constrained plans.
    Validates, executes, and audits all AI interactions.
    """

    def __init__(self):
        self.rbac_validator = RBACValidator()
        self.tool_executor = ToolExecutor()
        self.response_formatter = ResponseFormatter()

    def process_query(
        self,
        user: User,
        query_text: str,
        session_id: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process an AI query through the constrained execution pipeline.

        Args:
            user: The authenticated user making the query
            query_text: The natural language query from the AI assistant
            session_id: Optional session identifier for grouping related queries
            context: Additional context (offline status, delegation policy, etc.)

        Returns:
            Dict containing the response, audit info, and execution metadata
        """
        if not session_id:
            import uuid
            session_id = str(uuid.uuid4())

        # Start audit logging
        ledger_entry = self._create_ledger_entry(user, query_text, session_id, context)

        try:
            # Parse and validate query
            query_plan = self._parse_query(user, query_text, context)

            # Validate against policy
            validation_result = self._validate_plan(query_plan, user)
            if not validation_result['valid']:
                query_plan.reject_plan(validation_result['violations'])
                ledger_entry.errors_encountered = validation_result['violations']
                return self._format_rejection_response(
                    validation_result, ledger_entry, context
                )

            # Execute plan
            execution_result = self._execute_plan(query_plan, user, context)

            # Format response
            response = self._format_success_response(
                execution_result, query_plan, ledger_entry, context
            )

            # Complete audit logging
            ledger_entry.end_session(response)

            return response

        except Exception as e:
            logger.error(f"Query processing failed: {e}", exc_info=True)
            ledger_entry.end_session(errors=[str(e)])
            return self._format_error_response(e, ledger_entry, context)

    def _create_ledger_entry(
        self, user: User, query_text: str, session_id: str, context: Dict
    ) -> AIActionLedger:
        """Create audit ledger entry for the session"""
        context = context or {}

        return AIActionLedger.objects.create(
            session_id=session_id,
            user=user,
            session_type=context.get('session_type', 'query'),
            delegation_policy=context.get('delegation_policy', ''),
            user_token_hash=self._hash_token(context.get('token_hash', '')),
            prompt_text=self._sanitize_prompt(query_text),
            prompt_metadata={
                'length': len(query_text),
                'language': self._detect_language(query_text),
                'contains_pii': self._check_pii_indicators(query_text),
            },
            is_offline_session=context.get('is_offline', False),
        )

    def _parse_query(self, user: User, query_text: str, context: Dict) -> QueryPlan:
        """Parse natural language query into a structured execution plan"""
        # This is a simplified parser - in practice, this would use NLP/ML
        plan_steps = self._extract_tool_calls(query_text, context)

        return QueryPlan.objects.create(
            user=user,
            session_id=context.get('session_id'),
            original_query=query_text,
            plan_steps=plan_steps,
            estimated_complexity=self._estimate_complexity(plan_steps),
        )

    def _extract_tool_calls(self, query_text: str, context: Dict) -> List[Dict]:
        """Extract intended tool calls from natural language query"""
        # Simplified extraction logic - would be replaced with proper NLP
        query_lower = query_text.lower()

        steps = []

        # Check for listing queries
        if any(word in query_lower for word in ['listing', 'property', 'land', 'plot']):
            steps.append({
                'tool_name': 'get_listings',
                'parameters': self._extract_listing_params(query_text),
                'step_type': 'tool_call',
            })

        # Check for lead queries
        if any(word in query_lower for word in ['lead', 'contact', 'customer']):
            steps.append({
                'tool_name': 'get_leads',
                'parameters': self._extract_lead_params(query_text),
                'step_type': 'tool_call',
            })

        # Check for deal pipeline queries
        if any(word in query_lower for word in ['deal', 'pipeline', 'sales', 'reservation']):
            steps.append({
                'tool_name': 'get_deal_pipeline',
                'parameters': self._extract_deal_params(query_text),
                'step_type': 'tool_call',
            })

        # Check for metrics queries
        if any(word in query_lower for word in ['metric', 'analytics', 'kpi', 'performance']):
            steps.append({
                'tool_name': 'metrics_query',
                'parameters': self._extract_metrics_params(query_text),
                'step_type': 'tool_call',
            })

        # Check for task coaching
        if any(word in query_lower for word in ['task', 'next', 'recommend', 'help']):
            steps.append({
                'tool_name': 'task_coach',
                'parameters': self._extract_task_params(query_text, context),
                'step_type': 'tool_call',
            })

        return steps

    def _validate_plan(self, query_plan: QueryPlan, user: User) -> Dict[str, Any]:
        """Validate query plan against RBAC and security policies"""
        violations = []

        # RBAC validation
        rbac_result = self.rbac_validator.validate_plan(query_plan, user)
        if not rbac_result['valid']:
            violations.extend(rbac_result['violations'])

        # Scope validation
        scope_result = self.rbac_validator.validate_scopes(query_plan, user)
        if not scope_result['valid']:
            violations.extend(scope_result['violations'])

        # Policy validation
        policy_result = self._check_additional_policies(query_plan, user)
        if not policy_result['valid']:
            violations.extend(policy_result['violations'])

        query_plan.validate_plan(
            rbac_checks=rbac_result,
            scope_filters=scope_result.get('filters', {}),
            masking_rules=self.rbac_validator.get_masking_rules(query_plan, user)
        )

        return {
            'valid': len(violations) == 0,
            'violations': violations,
            'rbac_checks': rbac_result,
            'scope_filters': scope_result.get('filters', {}),
            'masking_rules': self.rbac_validator.get_masking_rules(query_plan, user),
        }

    def _execute_plan(
        self, query_plan: QueryPlan, user: User, context: Dict
    ) -> Dict[str, Any]:
        """Execute the validated query plan"""
        query_plan.start_execution()

        results = {}
        total_time = 0
        tools_executed = 0

        for step_data in query_plan.plan_steps:
            step = PlanStep.objects.create(
                query_plan=query_plan,
                step_number=len(results) + 1,
                **step_data
            )

            try:
                step.execute_step()

                # Execute tool
                tool_result = self.tool_executor.execute_tool(
                    tool_name=step.tool_name,
                    parameters=step.parameters,
                    user=user,
                    context=context
                )

                step.complete_step(
                    result_data=tool_result['data'],
                    metadata=tool_result.get('metadata', {})
                )

                results[step.step_number] = tool_result
                total_time += tool_result.get('execution_time_ms', 0)
                tools_executed += 1

            except Exception as e:
                logger.error(f"Step {step.step_number} failed: {e}")
                step.fail_step(str(e))
                raise

        query_plan.complete_execution(results, total_time, tools_executed)
        return results

    def _format_success_response(
        self, execution_result: Dict, query_plan: QueryPlan,
        ledger_entry: AIActionLedger, context: Dict
    ) -> Dict[str, Any]:
        """Format successful execution response"""
        formatted_response = self.response_formatter.format_response(
            execution_result, query_plan, context
        )

        return {
            'status': 'success',
            'response': formatted_response,
            'audit': {
                'session_id': str(ledger_entry.session_id),
                'execution_time_ms': query_plan.total_execution_time_ms,
                'tools_executed': query_plan.tools_executed_count,
                'records_accessed': ledger_entry.records_accessed,
            },
            'permissions': {
                'can_access': formatted_response.get('accessible_data', []),
                'cannot_access': formatted_response.get('restricted_data', []),
                'limitations': formatted_response.get('access_limitations', []),
            },
        }

    def _format_rejection_response(
        self, validation_result: Dict, ledger_entry: AIActionLedger, context: Dict
    ) -> Dict[str, Any]:
        """Format rejection response for policy violations"""
        return {
            'status': 'rejected',
            'reason': 'Policy violation',
            'violations': validation_result['violations'],
            'permissions': {
                'can_access': [],
                'cannot_access': ['Requested data due to policy violations'],
                'limitations': validation_result['violations'],
            },
            'audit': {
                'session_id': str(ledger_entry.session_id),
                'rejected_at': timezone.now().isoformat(),
            },
        }

    def _format_error_response(
        self, error: Exception, ledger_entry: AIActionLedger, context: Dict
    ) -> Dict[str, Any]:
        """Format error response"""
        return {
            'status': 'error',
            'error': str(error),
            'error_type': type(error).__name__,
            'permissions': {
                'can_access': [],
                'cannot_access': ['All data due to system error'],
                'limitations': ['System temporarily unavailable'],
            },
            'audit': {
                'session_id': str(ledger_entry.session_id),
                'error_at': timezone.now().isoformat(),
            },
        }

    # Helper methods
    def _hash_token(self, token: str) -> str:
        """Hash token for audit logging"""
        import hashlib
        return hashlib.sha256(token.encode()).hexdigest()

    def _sanitize_prompt(self, prompt: str) -> str:
        """Sanitize prompt for audit logging"""
        # Remove or mask sensitive information
        return prompt  # In practice, would sanitize PII

    def _detect_language(self, text: str) -> str:
        """Detect language of query text"""
        return 'en'  # Simplified

    def _check_pii_indicators(self, text: str) -> bool:
        """Check if text contains PII indicators"""
        pii_indicators = ['email', 'phone', 'name', 'address']
        text_lower = text.lower()
        return any(indicator in text_lower for indicator in pii_indicators)

    def _estimate_complexity(self, plan_steps: List[Dict]) -> int:
        """Estimate plan complexity (1-10 scale)"""
        return min(10, len(plan_steps) * 2)

    def _extract_listing_params(self, query: str) -> Dict[str, Any]:
        """Extract parameters for listing queries"""
        return {'limit': 50, 'filters': {}}  # Simplified

    def _extract_lead_params(self, query: str) -> Dict[str, Any]:
        """Extract parameters for lead queries"""
        return {'limit': 50, 'filters': {}}  # Simplified

    def _extract_deal_params(self, query: str) -> Dict[str, Any]:
        """Extract parameters for deal queries"""
        return {'limit': 50, 'filters': {}}  # Simplified

    def _extract_metrics_params(self, query: str) -> Dict[str, Any]:
        """Extract parameters for metrics queries"""
        return {'metric_names': [], 'dimensions': {}}  # Simplified

    def _extract_task_params(self, query: str, context: Dict) -> Dict[str, Any]:
        """Extract parameters for task coaching"""
        return {'user_role': context.get('user_role')}  # Simplified

    def _check_additional_policies(self, query_plan: QueryPlan, user: User) -> Dict[str, Any]:
        """Check additional policies beyond RBAC"""
        violations = []

        # Rate limiting checks
        if self._check_rate_limits(user):
            violations.append("Rate limit exceeded")

        # Data sensitivity checks
        if self._check_data_sensitivity(query_plan):
            violations.append("Query involves sensitive data")

        return {
            'valid': len(violations) == 0,
            'violations': violations,
        }

    def _check_rate_limits(self, user: User) -> bool:
        """Check if user has exceeded rate limits"""
        # Simplified - would check recent query counts
        return False

    def _check_data_sensitivity(self, query_plan: QueryPlan) -> bool:
        """Check if plan involves sensitive data"""
        sensitive_tools = ['get_receipts', 'get_reconciliation_status']
        for step in query_plan.plan_steps:
            if step.get('tool_name') in sensitive_tools:
                return True
        return False
