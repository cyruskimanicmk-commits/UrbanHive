"""
Standalone script to create API_Contracts.xlsx template.
Can be run without Django: python create_api_contracts_template.py
"""
import sys

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill
except ImportError:
    print("Error: openpyxl not installed. Install with: pip install openpyxl")
    sys.exit(1)


def create_template(file_path: str = "API_Contracts_Template.xlsx"):
    """Create API_Contracts.xlsx template."""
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
    
    # Example rows with realistic API contracts
    examples = [
        [
            "/api/leads/",
            "GET",
            200,
            '{"type": "object", "properties": {"results": {"type": "array", "items": {"type": "object", "properties": {"id": {"type": "integer"}, "name": {"type": "string"}, "email": {"type": "string", "format": "email"}, "status": {"type": "string"}}, "required": ["id", "name", "email"]}}}}',
            '{"Authorization": "Bearer {token}"}',
            "",
            "List all leads",
        ],
        [
            "/api/leads/",
            "POST",
            201,
            '{"type": "object", "properties": {"message": {"type": "string"}, "lead": {"type": "object", "properties": {"id": {"type": "integer"}, "name": {"type": "string"}, "email": {"type": "string", "format": "email"}}, "required": ["id", "name", "email"]}}, "required": ["message", "lead"]}',
            '{"Authorization": "Bearer {token}", "Content-Type": "application/json"}',
            '{"name": "Test Lead", "email": "test@example.com", "phone": "+1234567890"}',
            "Create a new lead",
        ],
        [
            "/api/consent/",
            "GET",
            200,
            '{"type": "object", "properties": {"user_email": {"type": "string"}, "user_id": {"type": "integer"}, "consents": {"type": "array", "items": {"type": "object", "properties": {"consent_type": {"type": "string"}, "status": {"type": "string", "enum": ["granted", "revoked", "pending", "expired"]}, "timestamp": {"type": "string", "format": "date-time"}}, "required": ["consent_type", "status"]}}}, "required": ["user_email", "user_id"]}',
            '{"Authorization": "Bearer {token}"}',
            "",
            "Get user consent status",
        ],
        [
            "/api/dashboard/metrics/",
            "GET",
            200,
            '{"type": "object", "properties": {"date_range": {"type": "object"}, "summary": {"type": "object", "properties": {"total_leads": {"type": "integer"}, "conversions": {"type": "integer"}, "conversion_rate": {"type": "number"}}}, "daily_metrics": {"type": "array"}}, "required": ["date_range", "summary", "daily_metrics"]}',
            '{"Authorization": "Bearer {token}"}',
            "",
            "Get dashboard metrics",
        ],
    ]
    
    for row_idx, example in enumerate(examples, start=2):
        for col_idx, value in enumerate(example, start=1):
            sheet.cell(row=row_idx, column=col_idx, value=value)
    
    # Adjust column widths
    sheet.column_dimensions["A"].width = 25
    sheet.column_dimensions["B"].width = 10
    sheet.column_dimensions["C"].width = 12
    sheet.column_dimensions["D"].width = 80
    sheet.column_dimensions["E"].width = 40
    sheet.column_dimensions["F"].width = 60
    sheet.column_dimensions["G"].width = 40
    
    # Save
    workbook.save(file_path)
    print(f"✓ Created template file: {file_path}")
    print("\nFill in the template with your API contracts and save as API_Contracts.xlsx")
    return file_path


if __name__ == "__main__":
    output_file = sys.argv[1] if len(sys.argv) > 1 else "API_Contracts_Template.xlsx"
    create_template(output_file)

