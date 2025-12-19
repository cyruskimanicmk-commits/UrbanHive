"""
Utility functions for API validation.
"""
import json
from typing import Dict, Any, Optional
from pathlib import Path


def load_json_schema(schema_string: str) -> Optional[Dict[str, Any]]:
    """
    Load JSON schema from string.
    
    Args:
        schema_string: JSON schema as string
        
    Returns:
        Parsed schema dictionary or None
    """
    if not schema_string:
        return None
    
    try:
        if isinstance(schema_string, dict):
            return schema_string
        
        if isinstance(schema_string, str):
            return json.loads(schema_string)
        
        return None
    except json.JSONDecodeError:
        return None


def create_sample_excel_template(file_path: str = "API_Contracts_Template.xlsx"):
    """
    Create a sample Excel template for API contracts.
    
    Args:
        file_path: Path where to save the template
    """
    import openpyxl
    from openpyxl.styles import Font, PatternFill
    
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "API_Contracts"
    
    # Headers
    headers = [
        "Endpoint",
        "Method",
        "Status Code",
        "Response Schema (JSON)",
        "Request Headers (JSON)",
        "Request Body (JSON)",
        "Description",
    ]
    
    # Style for headers
    header_fill = PatternFill(start_color="366092", end_color="366092", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    
    for col_idx, header in enumerate(headers, start=1):
        cell = sheet.cell(row=1, column=col_idx, value=header)
        cell.fill = header_fill
        cell.font = header_font
    
    # Example rows
    examples = [
        [
            "/api/leads/",
            "GET",
            200,
            '{"type": "object", "properties": {"results": {"type": "array"}}}',
            '{"Authorization": "Bearer {token}"}',
            "",
            "List all leads",
        ],
        [
            "/api/consent/",
            "GET",
            200,
            '{"type": "object", "properties": {"user_email": {"type": "string"}}}',
            '{"Authorization": "Bearer {token}"}',
            "",
            "Get user consent status",
        ],
    ]
    
    for row_idx, example in enumerate(examples, start=2):
        for col_idx, value in enumerate(example, start=1):
            sheet.cell(row=row_idx, column=col_idx, value=value)
    
    # Adjust column widths
    sheet.column_dimensions["A"].width = 25
    sheet.column_dimensions["B"].width = 10
    sheet.column_dimensions["C"].width = 12
    sheet.column_dimensions["D"].width = 50
    sheet.column_dimensions["E"].width = 30
    sheet.column_dimensions["F"].width = 50
    sheet.column_dimensions["G"].width = 30
    
    # Save
    workbook.save(file_path)
    return file_path

