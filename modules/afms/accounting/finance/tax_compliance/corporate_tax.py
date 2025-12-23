"""Corporate tax reporting for Kenya (30% rate)."""

from decimal import Decimal
from finance.reporting import FinancialStatementsReport
from finance.constants import TAX_RATES


class CorporateTaxReport:
    """Generate corporate tax computation."""
    
    def __init__(self, fiscal_year):
        """
        Initialize corporate tax report.
        
        Args:
            fiscal_year: Fiscal year (e.g., 2025)
        """
        self.fiscal_year = fiscal_year
    
    def generate(self):
        """Generate corporate tax computation."""
        # Get net income from income statement
        # This is simplified - actual computation includes adjustments
        
        accounting_profit = self._get_accounting_profit()
        
        # Tax adjustments (simplified)
        adjustments = {
            'non_deductible_expenses': Decimal('0'),
            'capital_allowances': Decimal('0'),
            'exempt_income': Decimal('0'),
        }
        
        taxable_income = accounting_profit + adjustments['non_deductible_expenses'] - adjustments['exempt_income']
        
        corporate_tax = taxable_income * Decimal(str(TAX_RATES['CORPORATE_TAX']))
        
        return {
            'fiscal_year': self.fiscal_year,
            'accounting_profit': accounting_profit,
            'adjustments': adjustments,
            'taxable_income': taxable_income,
            'tax_rate': TAX_RATES['CORPORATE_TAX'],
            'corporate_tax': corporate_tax,
        }
    
    def _get_accounting_profit(self):
        """Get accounting profit from financial statements."""
        # Would aggregate all periods for the fiscal year
        # Simplified for demonstration
        return Decimal('1000000')  # Placeholder





