"""
JSON Schema validator for API responses.
"""
import json
import logging
from typing import Dict, Any, List, Tuple, Optional
import jsonschema
from jsonschema import validate, ValidationError
from jsonschema.exceptions import SchemaError

logger = logging.getLogger(__name__)


class SchemaValidator:
    """
    Validates JSON data against JSON Schema.
    """
    
    def __init__(self):
        """Initialize schema validator."""
        self._validators_cache = {}
    
    def validate_schema(
        self, 
        data: Any, 
        schema: Dict[str, Any], 
        schema_name: str = "unknown"
    ) -> Tuple[bool, Optional[List[str]]]:
        """
        Validate data against JSON schema.
        
        Args:
            data: Data to validate (dict, list, or primitive)
            schema: JSON Schema dictionary
            schema_name: Name of schema for error reporting
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        if not schema:
            return True, None
        
        try:
            # Validate schema itself first
            jsonschema.Draft7Validator.check_schema(schema)
        except SchemaError as e:
            error_msg = f"Invalid JSON schema '{schema_name}': {str(e)}"
            logger.error(error_msg)
            return False, [error_msg]
        
        try:
            # Validate data against schema
            validator = jsonschema.Draft7Validator(schema)
            errors = []
            
            for error in validator.iter_errors(data):
                error_path = ".".join(str(x) for x in error.path) if error.path else "root"
                error_msg = f"{error_path}: {error.message}"
                errors.append(error_msg)
            
            if errors:
                return False, errors
            
            return True, None
        
        except ValidationError as e:
            error_path = ".".join(str(x) for x in e.path) if e.path else "root"
            error_msg = f"{error_path}: {e.message}"
            return False, [error_msg]
        
        except Exception as e:
            error_msg = f"Schema validation error: {str(e)}"
            logger.error(error_msg, exc_info=True)
            return False, [error_msg]
    
    def validate_response(
        self,
        response_data: Any,
        contract: Dict[str, Any],
        response_status_code: int
    ) -> Tuple[bool, List[str]]:
        """
        Validate API response against contract.
        
        Args:
            response_data: Response data (dict or list)
            contract: Contract dictionary from Excel
            response_status_code: Actual HTTP status code
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        errors = []
        
        # Check status code
        expected_status = contract.get("status_code")
        if expected_status:
            expected_status = int(expected_status) if isinstance(expected_status, (int, str)) else None
            if expected_status and expected_status != response_status_code:
                errors.append(
                    f"Status code mismatch: expected {expected_status}, got {response_status_code}"
                )
        
        # Validate against response schema
        response_schema = contract.get("response_schema") or contract.get("schema")
        if response_schema:
            is_valid, schema_errors = self.validate_schema(
                response_data,
                response_schema,
                schema_name=f"{contract.get('endpoint')} response"
            )
            
            if not is_valid and schema_errors:
                errors.extend(schema_errors)
        
        return len(errors) == 0, errors
    
    def validate_request_body(
        self,
        request_body: Dict[str, Any],
        contract: Dict[str, Any]
    ) -> Tuple[bool, List[str]]:
        """
        Validate request body against contract (optional validation).
        
        Args:
            request_body: Request body dictionary
            contract: Contract dictionary
            
        Returns:
            Tuple of (is_valid, list_of_errors)
        """
        request_schema = contract.get("request_body") or contract.get("body")
        if not request_schema:
            return True, []
        
        return self.validate_schema(
            request_body,
            request_schema,
            schema_name=f"{contract.get('endpoint')} request"
        )

