"""Aged receivables report."""

from decimal import Decimal
from django.utils import timezone
from finance.models import TaxInvoice
from finance.constants import InvoiceStatus


class AgedReceivablesReport:
    """Generate aged receivables report."""
    
    def __init__(self, as_of_date=None):
        """
        Initialize aged receivables report.
        
        Args:
            as_of_date: Date to age from (defaults to today)
        """
        self.as_of_date = as_of_date or timezone.now().date()
    
    def generate(self):
        """Generate aged receivables report."""
        invoices = TaxInvoice.objects.filter(
            status__in=[InvoiceStatus.ISSUED, InvoiceStatus.PARTIALLY_PAID, InvoiceStatus.OVERDUE],
            balance_due__gt=0
        ).select_related('quotation')
        
        aged_items = []
        totals = {
            'current': Decimal('0'),
            '1_30_days': Decimal('0'),
            '31_60_days': Decimal('0'),
            '61_90_days': Decimal('0'),
            'over_90_days': Decimal('0'),
        }
        
        for invoice in invoices:
            days_outstanding = (self.as_of_date - invoice.invoice_date).days
            
            aging_bucket = self._get_aging_bucket(days_outstanding)
            
            aged_items.append({
                'invoice_number': invoice.invoice_number,
                'customer_name': invoice.customer_name,
                'invoice_date': invoice.invoice_date,
                'due_date': invoice.due_date,
                'days_outstanding': days_outstanding,
                'total_amount': invoice.total_amount,
                'amount_paid': invoice.amount_paid,
                'balance_due': invoice.balance_due,
                'aging_bucket': aging_bucket,
            })
            
            totals[aging_bucket] += invoice.balance_due
        
        return {
            'as_of_date': self.as_of_date,
            'aged_items': aged_items,
            'totals': totals,
            'total_receivable': sum(totals.values()),
        }
    
    def _get_aging_bucket(self, days):
        """Determine aging bucket for days outstanding."""
        if days <= 0:
            return 'current'
        elif days <= 30:
            return '1_30_days'
        elif days <= 60:
            return '31_60_days'
        elif days <= 90:
            return '61_90_days'
        else:
            return 'over_90_days'





