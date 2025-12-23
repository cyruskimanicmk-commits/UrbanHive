"""VAT reporting for Kenya (16% standard rate)."""

from decimal import Decimal
from django.db.models import Sum
from finance.models import TaxInvoice, JournalLine, Account
from finance.constants import TAX_RATES


class VATReport:
    """Generate VAT return report."""
    
    def __init__(self, period_id):
        """
        Initialize VAT report.
        
        Args:
            period_id: AccountingPeriod ID
        """
        self.period_id = period_id
    
    def generate(self):
        """Generate VAT return."""
        # Output VAT (sales)
        output_vat = TaxInvoice.objects.filter(
            invoice_date__gte=self.period.start_date,
            invoice_date__lte=self.period.end_date,
            vat_applicable=True,
            status__in=['ISSUED', 'PARTIALLY_PAID', 'FULLY_PAID']
        ).aggregate(
            total_sales=Sum('subtotal'),
            total_vat=Sum('vat_amount')
        )
        
        # Input VAT (purchases) - from AP invoices
        input_vat = self._calculate_input_vat()
        
        vat_payable = (output_vat['total_vat'] or Decimal('0')) - input_vat
        
        return {
            'period': self.period.period_name,
            'output_vat': {
                'total_sales': output_vat['total_sales'] or Decimal('0'),
                'vat_amount': output_vat['total_vat'] or Decimal('0'),
            },
            'input_vat': input_vat,
            'net_vat_payable': vat_payable,
            'vat_rate': TAX_RATES['VAT_STANDARD'],
        }
    
    def _calculate_input_vat(self):
        """Calculate input VAT from purchases."""
        # Get VAT receivable account
        vat_receivable = Account.objects.filter(code='2320').first()
        
        if not vat_receivable:
            return Decimal('0')
        
        lines = JournalLine.objects.filter(
            account=vat_receivable,
            journal__journal_date__gte=self.period.start_date,
            journal__journal_date__lte=self.period.end_date,
            journal__status='POSTED'
        ).aggregate(
            total_debit=Sum('debit_amount'),
            total_credit=Sum('credit_amount')
        )
        
        # Input VAT increases with debit
        return (lines['total_debit'] or Decimal('0')) - (lines['total_credit'] or Decimal('0'))





