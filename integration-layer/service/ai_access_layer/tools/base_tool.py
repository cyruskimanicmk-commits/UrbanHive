import logging
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
from django.contrib.auth import get_user_model

User = get_user_model()
logger = logging.getLogger(__name__)


class BaseTool(ABC):
    """
    Base class for all AI Access Layer tools.
    Provides common functionality for parameter validation, audit logging, and response formatting.
    """

    # Tool metadata
    name: str = ""
    description: str = ""
    parameter_schema: Dict[str, Any] = {}
    return_schema: Dict[str, Any] = {}
    requires_offline_support: bool = False

    def __init__(self):
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")

    @abstractmethod
    def execute(
        self,
        parameters: Dict[str, Any],
        user: User,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute the tool with given parameters.

        Args:
            parameters: Tool parameters
            user: User executing the tool
            context: Execution context

        Returns:
            Dict with tool execution results
        """
        pass

    def validate_parameters(self, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate tool parameters.

        Args:
            parameters: Parameters to validate

        Returns:
            Dict with validation result
        """
        errors = []

        # Check required parameters
        required_params = self.parameter_schema.get('required', [])
        for param in required_params:
            if param not in parameters:
                errors.append(f"Missing required parameter: {param}")

        # Validate parameter types
        properties = self.parameter_schema.get('properties', {})
        for param_name, param_value in parameters.items():
            if param_name in properties:
                param_def = properties[param_name]
                expected_type = param_def.get('type')

                if expected_type and not self._validate_type(param_value, expected_type):
                    errors.append(
                        f"Parameter {param_name} has invalid type. Expected {expected_type}"
                    )

        return {
            'valid': len(errors) == 0,
            'errors': errors,
        }

    def _validate_type(self, value: Any, expected_type: str) -> bool:
        """
        Validate parameter type.

        Args:
            value: Parameter value
            expected_type: Expected JSON schema type

        Returns:
            True if type is valid
        """
        type_mapping = {
            'string': str,
            'integer': int,
            'number': (int, float),
            'boolean': bool,
            'array': list,
            'object': dict,
        }

        expected_python_type = type_mapping.get(expected_type)
        if not expected_python_type:
            return True  # Unknown type, assume valid

        if isinstance(expected_python_type, tuple):
            return isinstance(value, expected_python_type)
        else:
            return isinstance(value, expected_python_type)

    def format_response(
        self,
        data: List[Dict[str, Any]],
        user: User,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Format tool response with audit links and metadata.

        Args:
            data: Raw data from tool execution
            user: User who executed the tool
            context: Execution context

        Returns:
            Formatted response dict
        """
        # Generate audit links
        audit_links = self._generate_audit_links(data, user, context)

        # Generate data links
        data_links = self._generate_data_links(data)

        # Apply minimum field policy
        minimal_data = self._apply_minimum_fields_policy(data)

        return {
            'data': minimal_data,
            'metadata': {
                'record_count': len(minimal_data),
                'tool_name': self.name,
                'audit_links': audit_links,
                'data_links': data_links,
                'timestamp': self._get_current_timestamp(),
            },
        }

    def _generate_audit_links(
        self,
        data: List[Dict[str, Any]],
        user: User,
        context: Optional[Dict[str, Any]]
    ) -> List[Dict[str, str]]:
        """
        Generate links to audit records for this tool execution.

        Args:
            data: Tool execution data
            user: User who executed the tool
            context: Execution context

        Returns:
            List of audit links
        """
        links = []

        # This would generate actual URLs to audit records
        # For now, return placeholder links
        if data:
            links.append({
                'type': 'tool_execution_audit',
                'url': f'/api/v1/ai/audit/tool/{self.name}',
                'description': f'Audit log for {self.name} execution',
            })

        return links

    def _generate_data_links(self, data: List[Dict[str, Any]]) -> List[Dict[str, str]]:
        """
        Generate links to the underlying data records.

        Args:
            data: Tool execution data

        Returns:
            List of data links
        """
        links = []

        # Extract record IDs and generate links
        for item in data:
            record_id = item.get('id')
            if record_id:
                # This would generate actual URLs based on record type
                links.append({
                    'type': 'data_record',
                    'url': f'/api/v1/data/{self._get_record_type()}/{record_id}',
                    'description': f'Record {record_id}',
                })

        return links

    def _apply_minimum_fields_policy(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Apply minimum fields policy - return only necessary fields for AI answers.

        Args:
            data: Raw data

        Returns:
            Data with only minimum required fields
        """
        if not data:
            return data

        # Get minimum fields for this tool
        min_fields = self._get_minimum_fields()

        if not min_fields:
            return data  # Return all fields if no minimum specified

        # Filter to minimum fields
        filtered_data = []
        for item in data:
            filtered_item = {k: v for k, v in item.items() if k in min_fields}
            # Always include ID for traceability
            if 'id' in item:
                filtered_item['id'] = item['id']
            filtered_data.append(filtered_item)

        return filtered_data

    def _get_minimum_fields(self) -> List[str]:
        """
        Get the minimum fields required for this tool's responses.

        Returns:
            List of field names
        """
        # Override in subclasses
        return_schema = self.return_schema.get('properties', {})
        return list(return_schema.keys())[:5]  # First 5 fields as default

    def _get_record_type(self) -> str:
        """
        Get the record type for this tool (for URL generation).

        Returns:
            String record type
        """
        # Override in subclasses
        return self.name.replace('get_', '').replace('_', '')

    def _get_current_timestamp(self) -> str:
        """
        Get current timestamp in ISO format.

        Returns:
            ISO timestamp string
        """
        from django.utils import timezone
        return timezone.now().isoformat()

    def handle_offline_mode(
        self,
        parameters: Dict[str, Any],
        user: User,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Handle tool execution in offline mode.

        Args:
            parameters: Tool parameters
            user: User executing the tool
            context: Execution context

        Returns:
            Response indicating offline handling
        """
        if not self.requires_offline_support:
            return {
                'error': f'Tool {self.name} does not support offline execution',
                'offline_mode': True,
            }

        # Try to get cached data
        from ..models import OfflineCache
        cache_key = self._generate_cache_key(parameters, user)

        try:
            cache_entry = OfflineCache.objects.get(
                user=user,
                cache_key=cache_key,
                cache_type=self._get_cache_type()
            )

            if cache_entry.is_fresh():
                # Return cached data with offline indicators
                return {
                    'data': cache_entry.encrypted_data,  # Would be decrypted
                    'from_cache': True,
                    'offline_mode': True,
                    'staleness_info': {
                        'last_updated': cache_entry.created_at.isoformat(),
                        'staleness_minutes': cache_entry.age_seconds // 60,
                        'is_stale': False,
                    },
                }
            else:
                return {
                    'error': 'Cached data is stale and offline mode is active',
                    'offline_mode': True,
                    'staleness_info': {
                        'last_updated': cache_entry.created_at.isoformat(),
                        'staleness_minutes': cache_entry.age_seconds // 60,
                        'is_stale': True,
                    },
                }

        except OfflineCache.DoesNotExist:
            return {
                'error': 'No cached data available for offline mode',
                'offline_mode': True,
            }

    def _generate_cache_key(self, parameters: Dict[str, Any], user: User) -> str:
        """
        Generate cache key for offline storage.

        Args:
            parameters: Tool parameters
            user: User executing the tool

        Returns:
            Cache key string
        """
        import hashlib
        import json

        # Create deterministic key from parameters
        key_data = {
            'tool': self.name,
            'user_id': user.id,
            'parameters': parameters,
        }
        key_string = json.dumps(key_data, sort_keys=True)
        return hashlib.sha256(key_string.encode()).hexdigest()

    def _get_cache_type(self) -> str:
        """
        Get cache type for this tool.

        Returns:
            Cache type string
        """
        return 'tool_result'
