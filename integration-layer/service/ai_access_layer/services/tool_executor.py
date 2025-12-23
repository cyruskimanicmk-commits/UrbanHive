import logging
import time
from typing import Dict, List, Any, Optional
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from ..tools import (
    GetListingsTool, GetLeadsTool, GetDealPipelineTool,
    GetReceiptsTool, GetReconciliationStatusTool,
    GetProjectProfitabilityTool, GetMarketingInsightsTool,
    MetricsQueryTool, TaskCoachTool, WriteProposalTool
)

User = get_user_model()
logger = logging.getLogger(__name__)


class ToolExecutor:
    """
    Executes validated tool calls with proper error handling and auditing.
    Routes tool calls to appropriate tool implementations.
    """

    def __init__(self):
        self.tools = {
            'get_listings': GetListingsTool(),
            'get_leads': GetLeadsTool(),
            'get_deal_pipeline': GetDealPipelineTool(),
            'get_receipts': GetReceiptsTool(),
            'get_reconciliation_status': GetReconciliationStatusTool(),
            'get_project_profitability': GetProjectProfitabilityTool(),
            'get_marketing_insights': GetMarketingInsightsTool(),
            'metrics_query': MetricsQueryTool(),
            'task_coach': TaskCoachTool(),
            'write_proposal': WriteProposalTool(),
        }

    def execute_tool(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        user: User,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute a specific tool with given parameters.

        Args:
            tool_name: Name of the tool to execute
            parameters: Parameters for the tool
            user: The user executing the tool
            context: Additional execution context

        Returns:
            Dict with execution results and metadata
        """
        start_time = time.time()

        try:
            if tool_name not in self.tools:
                raise ValidationError(f"Unknown tool: {tool_name}")

            tool = self.tools[tool_name]

            # Apply scope filters from context
            scoped_parameters = self._apply_scope_filters(
                parameters, tool_name, context
            )

            # Execute the tool
            result = tool.execute(scoped_parameters, user, context)

            # Apply field masking
            masked_result = self._apply_field_masking(
                result, tool_name, context
            )

            execution_time = int((time.time() - start_time) * 1000)

            return {
                'data': masked_result['data'],
                'metadata': {
                    'execution_time_ms': execution_time,
                    'records_returned': masked_result.get('record_count', 0),
                    'fields_masked': masked_result.get('masked_fields', []),
                    'audit_links': masked_result.get('audit_links', []),
                    'data_links': masked_result.get('data_links', []),
                },
                'execution_time_ms': execution_time,
            }

        except Exception as e:
            execution_time = int((time.time() - start_time) * 1000)
            logger.error(f"Tool execution failed: {tool_name} - {e}", exc_info=True)

            return {
                'error': str(e),
                'error_type': type(e).__name__,
                'execution_time_ms': execution_time,
                'data': None,
                'metadata': {},
            }

    def _apply_scope_filters(
        self,
        parameters: Dict[str, Any],
        tool_name: str,
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Apply row-level security scope filters to parameters.

        Args:
            parameters: Original tool parameters
            tool_name: Name of the tool being executed
            context: Execution context with scope filters

        Returns:
            Parameters with scope filters applied
        """
        if not context or 'scope_filters' not in context:
            return parameters

        scope_filters = context['scope_filters'].get(tool_name, {})
        if not scope_filters:
            return parameters

        # Merge scope filters with existing parameters
        filtered_params = parameters.copy()
        filters = filtered_params.get('filters', {})
        filters.update(scope_filters)
        filtered_params['filters'] = filters

        return filtered_params

    def _apply_field_masking(
        self,
        result: Dict[str, Any],
        tool_name: str,
        context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Apply field masking rules to the result data.

        Args:
            result: Raw tool execution result
            tool_name: Name of the tool executed
            context: Execution context with masking rules

        Returns:
            Result with fields masked according to rules
        """
        if not context or 'masking_rules' not in context:
            return result

        masking_rules = context['masking_rules']
        data = result.get('data', [])

        masked_fields = []
        masked_data = []

        for item in data:
            masked_item = item.copy()

            # Apply masking rules
            for category, fields_to_mask in masking_rules.items():
                if fields_to_mask == ['all']:
                    # Mask all fields in this category
                    masked_item = self._mask_all_fields(masked_item, category)
                    masked_fields.extend(list(masked_item.keys()))
                elif fields_to_mask:
                    # Mask specific fields
                    for field in fields_to_mask:
                        if field in masked_item:
                            masked_item[field] = self._mask_field_value(masked_item[field])
                            masked_fields.append(field)

            masked_data.append(masked_item)

        return {
            'data': masked_data,
            'record_count': len(masked_data),
            'masked_fields': list(set(masked_fields)),
            'audit_links': result.get('audit_links', []),
            'data_links': result.get('data_links', []),
        }

    def _mask_all_fields(self, item: Dict[str, Any], category: str) -> Dict[str, Any]:
        """
        Mask all fields for a given category.

        Args:
            item: Data item to mask
            category: Category of fields to mask

        Returns:
            Item with all fields in category masked
        """
        masked_item = {}
        for key, value in item.items():
            if self._field_belongs_to_category(key, category):
                masked_item[key] = self._mask_field_value(value)
            else:
                masked_item[key] = value
        return masked_item

    def _mask_field_value(self, value: Any) -> str:
        """
        Mask a field value based on its type.

        Args:
            value: The value to mask

        Returns:
            Masked representation of the value
        """
        if isinstance(value, str):
            if '@' in value:
                # Email masking
                return "****@****.***"
            elif len(value) > 4:
                # General string masking
                return "*" * len(value)
            else:
                return "***"
        elif isinstance(value, (int, float)):
            # Numeric masking
            return "***"
        else:
            return "***"

    def _field_belongs_to_category(self, field_name: str, category: str) -> bool:
        """
        Check if a field belongs to a given category.

        Args:
            field_name: Name of the field
            category: Category to check

        Returns:
            True if field belongs to category
        """
        # Simplified category mapping
        category_mappings = {
            'leads': ['phone', 'email', 'address', 'name', 'contact'],
            'finance': ['amount', 'balance', 'cost', 'price', 'payment'],
            'marketing': ['campaign_cost', 'budget', 'spend'],
        }

        fields_in_category = category_mappings.get(category, [])
        return field_name in fields_in_category

    def validate_tool_parameters(
        self,
        tool_name: str,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Validate tool parameters before execution.

        Args:
            tool_name: Name of the tool
            parameters: Parameters to validate

        Returns:
            Dict with validation result
        """
        if tool_name not in self.tools:
            return {
                'valid': False,
                'errors': [f"Unknown tool: {tool_name}"],
            }

        tool = self.tools[tool_name]

        try:
            # Call tool's parameter validation
            if hasattr(tool, 'validate_parameters'):
                return tool.validate_parameters(parameters)
            else:
                # Basic validation
                return {
                    'valid': True,
                    'errors': [],
                }
        except Exception as e:
            return {
                'valid': False,
                'errors': [str(e)],
            }

    def get_tool_metadata(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """
        Get metadata about a tool.

        Args:
            tool_name: Name of the tool

        Returns:
            Tool metadata or None if tool doesn't exist
        """
        if tool_name not in self.tools:
            return None

        tool = self.tools[tool_name]

        return {
            'name': tool_name,
            'description': getattr(tool, 'description', ''),
            'parameters': getattr(tool, 'parameter_schema', {}),
            'returns': getattr(tool, 'return_schema', {}),
            'requires_offline_support': getattr(tool, 'requires_offline_support', False),
        }
