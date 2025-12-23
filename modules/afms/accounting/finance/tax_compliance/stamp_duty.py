"""Stamp duty register for Kenya (4% on land transfers)."""

from decimal import Decimal
from django.db.models import Sum
from finance.models import TaxInvoice
from finance.constants import TAX_RATES


class StampDutyRegister:
    """Generate stamp duty register."""
    
    def __init__(self, start_date, end_date):
        """
        Initialize stamp duty register.
        
        Args:
            start_date: Start date
            end_date: End date
        """
        self.start_date = start_date
        self.end_date = end_date
    
    def generate(self):
        """Generate stamp duty register."""
        invoices = TaxInvoice.objects.filter(
            invoice_date__gte=self.start_date,
            invoice_date__lte=self.end_date,
            stamp_duty__gt=0
        ).order_by('invoice_date')
        
        register_lines = []
        total_stamp_duty = Decimal('0')
        
        for invoice in invoices:
            register_lines.append({
                'invoice_number': invoice.invoice_number,
                'invoice_date': invoice.invoice_date,
                'customer_name': invoice.customer_name,
                'property_description': invoice.property_description,
                'property_value': invoice.subtotal,
                'stamp_duty_rate': TAX_RATES['STAMP_DUTY_LAND'],
                'stamp_duty_amount': invoice.stamp_duty,
            })
            
            total_stamp_duty += invoice.stamp_duty
        
        return {
            'period': f"{self.start_date} to {self.end_date}",
            'register_lines': register_lines,
            'total_stamp_duty': total_stamp_duty,
            'count': len(register_lines),
        }





