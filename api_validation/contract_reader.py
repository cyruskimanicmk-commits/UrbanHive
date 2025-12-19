"""
Excel contract reader for API validation.
Reads API contracts from API_Contracts.xlsx file.
"""
import os
from pathlib import Path
from typing import List, Dict, Any, Optional
import openpyxl
import json
import logging

logger = logging.getLogger(__name__)


class ContractReader:
    """
    Reads API contract definitions from Excel file.
    
    Expected Excel format:
    - Sheet: API_Contracts
    - Columns: Endpoint, Method, Status Code, Schema (JSON), Headers (JSON), Body (JSON), Description
    """
    
    def __init__(self, excel_file_path: str = None):
        """
        Initialize contract reader.
        
        Args:
            excel_file_path: Path to API_Contracts.xlsx file
        """
        if excel_file_path is None:
            # Default to project root
            base_dir = Path(__file__).resolve().parent.parent.parent
            excel_file_path = base_dir / "API_Contracts.xlsx"
        
        self.excel_file_path = Path(excel_file_path)
        
        if not self.excel_file_path.exists():
            raise FileNotFoundError(
                f"API contracts file not found: {self.excel_file_path}. "
                f"Please create API_Contracts.xlsx in the project root."
            )
    
    def read_contracts(self) -> List[Dict[str, Any]]:
        """
        Read all API contracts from Excel file.
        
        Returns:
            List of contract dictionaries
        """
        try:
            workbook = openpyxl.load_workbook(self.excel_file_path)
            
            # Try to get API_Contracts sheet, or use first sheet
            if "API_Contracts" in workbook.sheetnames:
                sheet = workbook["API_Contracts"]
            else:
                sheet = workbook.active
                logger.warning(f"Sheet 'API_Contracts' not found, using '{sheet.title}' instead")
            
            contracts = []
            headers = None
            
            for row_idx, row in enumerate(sheet.iter_rows(values_only=True), start=1):
                # Skip empty rows
                if not any(row):
                    continue
                
                # First non-empty row is headers
                if headers is None:
                    headers = [str(cell).strip() if cell else "" for cell in row]
                    # Normalize header names (case-insensitive)
                    headers = [h.lower().replace(" ", "_") for h in headers]
                    continue
                
                # Create contract dictionary
                contract = {}
                for col_idx, cell_value in enumerate(row):
                    if col_idx < len(headers):
                        header = headers[col_idx]
                        contract[header] = cell_value
                
                # Only process rows with endpoint and method
                if contract.get("endpoint") and contract.get("method"):
                    # Parse JSON fields
                    contract = self._parse_json_fields(contract)
                    contracts.append(contract)
            
            logger.info(f"Loaded {len(contracts)} API contracts from {self.excel_file_path}")
            return contracts
        
        except Exception as e:
            logger.error(f"Error reading API contracts: {str(e)}", exc_info=True)
            raise
    
    def _parse_json_fields(self, contract: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parse JSON fields in contract (schema, headers, body).
        
        Args:
            contract: Contract dictionary with raw values
            
        Returns:
            Contract dictionary with parsed JSON fields
        """
        json_fields = ["schema", "headers", "body", "request_body", "response_schema"]
        
        for field in json_fields:
            if field in contract and contract[field]:
                try:
                    value = contract[field]
                    if isinstance(value, str):
                        contract[field] = json.loads(value)
                except (json.JSONDecodeError, TypeError) as e:
                    logger.warning(
                        f"Failed to parse JSON for field '{field}' in contract "
                        f"{contract.get('endpoint', 'unknown')}: {str(e)}"
                    )
                    contract[field] = None
        
        return contract
    
    def get_contracts_by_endpoint(self, endpoint: str, method: str = None) -> List[Dict[str, Any]]:
        """
        Get contracts for a specific endpoint.
        
        Args:
            endpoint: API endpoint path
            method: HTTP method (optional filter)
            
        Returns:
            List of matching contracts
        """
        all_contracts = self.read_contracts()
        matching = []
        
        for contract in all_contracts:
            contract_endpoint = contract.get("endpoint", "").strip()
            contract_method = contract.get("method", "").strip().upper()
            
            if contract_endpoint == endpoint or endpoint in contract_endpoint:
                if method is None or contract_method == method.upper():
                    matching.append(contract)
        
        return matching
    
    def get_contract(self, endpoint: str, method: str, status_code: int = None) -> Optional[Dict[str, Any]]:
        """
        Get a specific contract by endpoint, method, and optional status code.
        
        Args:
            endpoint: API endpoint path
            method: HTTP method
            status_code: Expected status code (optional)
            
        Returns:
            Matching contract or None
        """
        contracts = self.get_contracts_by_endpoint(endpoint, method)
        
        if status_code:
            for contract in contracts:
                contract_status = contract.get("status_code")
                if contract_status:
                    # Handle both string and int status codes
                    if str(contract_status) == str(status_code):
                        return contract
        elif contracts:
            # Return first match if no status code specified
            return contracts[0]
        
        return None

