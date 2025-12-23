import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from openpyxl import Workbook
try:
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import padding
    from cryptography.hazmat.primitives import serialization
    CRYPTOGRAPHY_AVAILABLE = True
except ImportError:
    CRYPTOGRAPHY_AVAILABLE = False
    hashes = None
    padding = None
    serialization = None
import json


def generate_signed_pdf(report_run):
    """
    Generate a signed PDF report.
    """
    buffer = io.BytesIO()
    c = canvas.Canvas(buffer, pagesizes=letter)
    c.drawString(100, 750, f"Report: {report_run.report_type}")
    c.drawString(100, 730, f"Date: {report_run.run_date}")
    # Add report data
    data = json.dumps(report_run.data, indent=2)
    c.drawString(100, 700, data[:500])  # Truncate for demo
    c.save()
    
    pdf_content = buffer.getvalue()
    
    # Sign the PDF
    signature = sign_content(pdf_content)
    
    # Append signature or embed
    signed_pdf = pdf_content + b"\nSignature: " + signature.encode()
    
    return signed_pdf


def generate_excel_export(report_run):
    """
    Generate an Excel export.
    """
    wb = Workbook()
    ws = wb.active
    ws.title = report_run.report_type
    
    # Add headers
    ws['A1'] = 'Metric'
    ws['B1'] = 'Value'
    
    # Add data
    row = 2
    for key, value in report_run.data.items():
        ws[f'A{row}'] = key
        ws[f'B{row}'] = str(value)
        row += 1
    
    buffer = io.BytesIO()
    wb.save(buffer)
    excel_content = buffer.getvalue()
    
    return excel_content


def sign_content(content):
    """
    Sign content using private key.
    Skeleton: In production, load from secure storage.
    """
    # Load private key (skeleton)
    private_key = None  # Load from env or file
    
    if private_key:
        signature = private_key.sign(
            content,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
        return signature.hex()
    else:
        return "unsigned"  # For demo


def get_drill_down_data(report_run, metric):
    """
    Get detailed data for drill-down.
    """
    # Query TelemetryEvent for backing data
    events = TelemetryEvent.objects.filter(
        created_at__date=report_run.run_date
    ).values('event_type', 'payload', 'user__username')
    
    return {
        'events': list(events),
        'summary': report_run.data
    }
