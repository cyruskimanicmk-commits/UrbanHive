import logging
from typing import Dict, List, Any, Optional
from django.urls import reverse
from ..models import QueryPlan

logger = logging.getLogger(__name__)


class ResponseFormatter:
    """
    Formats AI tool execution results into structured responses.
    Applies final field masking, adds audit links, and explains limitations.
    """

    def format_response(
        self,
        execution_results: Dict[str, Any],
        query_plan: QueryPlan,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Format execution results into a final AI response.

        Args:
            execution_results: Results from tool executions
            query_plan: The executed query plan
            context: Additional formatting context

        Returns:
            Formatted response dict
        """
        context = context or {}

        # Aggregate data from all steps
        aggregated_data = self._aggregate_results(execution_results)

        # Add audit and data links
        audit_links = self._generate_audit_links(query_plan, execution_results)
        data_links = self._generate_data_links(execution_results)

        # Determine what user can and cannot access
        access_summary = self._summarize_access_permissions(
            execution_results, query_plan, context
        )

        # Add offline indicators if applicable
        offline_indicators = self._add_offline_indicators(context)

        return {
            'data': aggregated_data,
            'summary': {
                'total_records': self._count_total_records(execution_results),
                'tools_executed': len(execution_results),
                'execution_time_ms': query_plan.total_execution_time_ms,
            },
            'links': {
                'audit': audit_links,
                'data': data_links,
            },
            'permissions': access_summary,
            'metadata': {
                'query_complexity': query_plan.estimated_complexity,
                'cached_results': context.get('from_cache', False),
                'offline_mode': context.get('is_offline', False),
            },
            **offline_indicators,
        }

    def _aggregate_results(self, execution_results: Dict[str, Any]) -> Dict[str, Any]:
        """
        Aggregate results from multiple tool executions.

        Args:
            execution_results: Raw execution results by step

        Returns:
            Aggregated data structure
        """
        aggregated = {}

        for step_num, result in execution_results.items():
            metadata = result.get('metadata', {})
            data = result.get('data', [])

            # Group by tool type
            tool_name = metadata.get('tool_name', f'step_{step_num}')

            if tool_name not in aggregated:
                aggregated[tool_name] = {
                    'data': [],
                    'count': 0,
                    'masked_fields': [],
                    'audit_links': [],
                }

            # Add data with step context
            for item in data:
                item_with_context = item.copy()
                item_with_context['_step'] = step_num
                item_with_context['_tool'] = tool_name
                aggregated[tool_name]['data'].append(item_with_context)

            # Aggregate metadata
            aggregated[tool_name]['count'] += metadata.get('records_returned', 0)
            aggregated[tool_name]['masked_fields'].extend(
                metadata.get('fields_masked', [])
            )
            aggregated[tool_name]['audit_links'].extend(
                metadata.get('audit_links', [])
            )

        # Remove duplicates in masked fields and audit links
        for tool_data in aggregated.values():
            tool_data['masked_fields'] = list(set(tool_data['masked_fields']))
            tool_data['audit_links'] = list(set(tool_data['audit_links']))

        return aggregated

    def _generate_audit_links(
        self, query_plan: QueryPlan, execution_results: Dict[str, Any]
    ) -> List[Dict[str, str]]:
        """
        Generate links to audit records for transparency.

        Args:
            query_plan: The executed query plan
            execution_results: Tool execution results

        Returns:
            List of audit links
        """
        links = []

        # Link to the query plan
        try:
            plan_url = reverse('ai_access_layer:query_plan_detail',
                              kwargs={'pk': query_plan.pk})
            links.append({
                'type': 'query_plan',
                'url': plan_url,
                'description': f'Query plan {query_plan.pk}',
            })
        except Exception:
            logger.warning("Could not generate query plan URL")

        # Link to AI action ledger entry
        if hasattr(query_plan, 'ledger_entry'):
            try:
                ledger_url = reverse('ai_access_layer:ledger_detail',
                                   kwargs={'pk': query_plan.ledger_entry.pk})
                links.append({
                    'type': 'ai_action_ledger',
                    'url': ledger_url,
                    'description': f'AI Action Ledger {query_plan.ledger_entry.session_id}',
                })
            except Exception:
                logger.warning("Could not generate ledger URL")

        # Links to individual tool executions
        for step in query_plan.steps.all():
            try:
                step_url = reverse('ai_access_layer:plan_step_detail',
                                 kwargs={'plan_pk': query_plan.pk, 'pk': step.pk})
                links.append({
                    'type': 'tool_execution',
                    'url': step_url,
                    'description': f'{step.tool_name} execution in step {step.step_number}',
                })
            except Exception:
                logger.warning(f"Could not generate step URL for {step}")

        return links

    def _generate_data_links(self, execution_results: Dict[str, Any]) -> List[Dict[str, str]]:
        """
        Generate links to the underlying data records.

        Args:
            execution_results: Tool execution results

        Returns:
            List of data links
        """
        links = []

        for step_result in execution_results.values():
            metadata = step_result.get('metadata', {})
            data_links = metadata.get('data_links', [])

            for link in data_links:
                if isinstance(link, dict) and 'url' in link:
                    links.append(link)

        # Remove duplicates
        seen_urls = set()
        unique_links = []
        for link in links:
            if link.get('url') not in seen_urls:
                unique_links.append(link)
                seen_urls.add(link.get('url'))

        return unique_links

    def _summarize_access_permissions(
        self,
        execution_results: Dict[str, Any],
        query_plan: QueryPlan,
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, List[str]]:
        """
        Summarize what data the user can and cannot access.

        Args:
            execution_results: Tool execution results
            query_plan: The executed query plan
            context: Execution context

        Returns:
            Dict with access summaries
        """
        can_access = []
        cannot_access = []
        limitations = []

        # Analyze each tool's results
        for step_result in execution_results.values():
            metadata = step_result.get('metadata', {})
            masked_fields = metadata.get('fields_masked', [])

            if masked_fields:
                limitations.append(
                    f"Some fields were masked for privacy: {', '.join(masked_fields)}"
                )

        # Add general access information
        context = context or {}
        scope_filters = context.get('scope_filters', {})

        if scope_filters:
            for tool_name, filters in scope_filters.items():
                if filters:
                    limitations.append(
                        f"Data for {tool_name} was filtered by assigned scopes"
                    )

        # Check for denied tools
        rbac_checks = context.get('rbac_checks', {})
        violations = rbac_checks.get('violations', [])

        if violations:
            cannot_access.extend(violations)

        # Add positive access information
        if execution_results:
            tool_names = [result.get('metadata', {}).get('tool_name', 'unknown')
                         for result in execution_results.values()]
            can_access.append(f"Successfully accessed data via: {', '.join(set(tool_names))}")

        return {
            'can_access': can_access,
            'cannot_access': cannot_access,
            'limitations': limitations,
        }

    def _add_offline_indicators(self, context: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Add indicators for offline mode responses.

        Args:
            context: Execution context

        Returns:
            Dict with offline indicators
        """
        if not context or not context.get('is_offline', False):
            return {}

        from_cache = context.get('from_cache', False)
        staleness_info = context.get('staleness_info', {})

        indicators = {
            'offline_mode': True,
            'data_source': 'local_cache' if from_cache else 'unknown',
        }

        if staleness_info:
            indicators['data_freshness'] = {
                'last_updated': staleness_info.get('last_updated'),
                'staleness_minutes': staleness_info.get('staleness_minutes'),
                'is_stale': staleness_info.get('is_stale', False),
            }

        if from_cache:
            indicators['cache_notice'] = (
                "This response is from cached data and may not reflect "
                "the most recent changes. Sync will occur when online."
            )

        return indicators

    def _count_total_records(self, execution_results: Dict[str, Any]) -> int:
        """
        Count total records returned across all tools.

        Args:
            execution_results: Tool execution results

        Returns:
            Total record count
        """
        total = 0
        for result in execution_results.values():
            metadata = result.get('metadata', {})
            total += metadata.get('records_returned', 0)
        return total

    def format_error_response(
        self,
        error: Exception,
        query_plan: Optional[QueryPlan] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Format an error response.

        Args:
            error: The exception that occurred
            query_plan: The query plan being executed (if any)
            context: Execution context

        Returns:
            Formatted error response
        """
        context = context or {}

        response = {
            'status': 'error',
            'error': str(error),
            'error_type': type(error).__name__,
            'permissions': {
                'can_access': [],
                'cannot_access': ['All requested data due to error'],
                'limitations': ['System error occurred during processing'],
            },
        }

        if query_plan:
            response['query_plan_id'] = query_plan.pk
            response['execution_time_ms'] = query_plan.total_execution_time_ms

        if context.get('is_offline'):
            response['offline_mode'] = True
            response['error'] += ' (Operating in offline mode)'

        return response

    def format_policy_violation_response(
        self,
        violations: List[str],
        query_plan: Optional[QueryPlan] = None,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Format a policy violation response.

        Args:
            violations: List of policy violations
            query_plan: The query plan that was rejected
            context: Execution context

        Returns:
            Formatted policy violation response
        """
        context = context or {}

        response = {
            'status': 'policy_violation',
            'violations': violations,
            'permissions': {
                'can_access': [],
                'cannot_access': ['Requested data due to policy violations'],
                'limitations': violations,
            },
        }

        if query_plan:
            response['query_plan_id'] = query_plan.pk

        return response
