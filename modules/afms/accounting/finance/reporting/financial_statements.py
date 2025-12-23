"""Financial statements report."""

from decimal import Decimal
from django.db.models import Sum
from finance.models import Account, JournalLine, AccountingPeriod
from finance.constants import JournalStatus, AccountType


class FinancialStatementsReport:
    """Generate financial statements."""
    
    def __init__(self, period_id):
        """
        Initialize financial statements.
        
        Args:
            period_id: AccountingPeriod ID
        """
        self.period = AccountingPeriod.objects.get(id=period_id)
    
    def generate_balance_sheet(self):
        """Generate Statement of Financial Position (Balance Sheet)."""
        assets = self._get_account_type_total(AccountType.ASSET)
        liabilities = self._get_account_type_total(AccountType.LIABILITY)
        equity = self._get_account_type_total(AccountType.EQUITY)
        
        return {
            'period': self.period.period_name,
            'as_of_date': self.period.end_date,
            'assets': assets,
            'liabilities': liabilities,
            'equity': equity,
            'total_assets': sum(a['balance'] for a in assets),
            'total_liabilities_equity': sum(l['balance'] for l in liabilities) + sum(e['balance'] for e in equity),
        }
    
    def generate_income_statement(self):
        """Generate Statement of Profit or Loss (Income Statement)."""
        revenue = self._get_account_type_total(AccountType.REVENUE)
        expenses = self._get_account_type_total(AccountType.EXPENSE)
        
        total_revenue = sum(r['balance'] for r in revenue)
        total_expenses = sum(e['balance'] for e in expenses)
        net_income = total_revenue - total_expenses
        
        return {
            'period': self.period.period_name,
            'revenue': revenue,
            'expenses': expenses,
            'total_revenue': total_revenue,
            'total_expenses': total_expenses,
            'net_income': net_income,
        }
    
    def _get_account_type_total(self, account_type):
        """Get total for account type."""
        accounts = Account.objects.filter(
            account_type__code=account_type,
            is_active=True
        )
        
        results = []
        for account in accounts:
            lines = JournalLine.objects.filter(
                account=account,
                journal__period=self.period,
                journal__status=JournalStatus.POSTED
            ).aggregate(
                total_debit=Sum('debit_amount'),
                total_credit=Sum('credit_amount')
            )
            
            debit_total = lines['total_debit'] or Decimal('0')
            credit_total = lines['total_credit'] or Decimal('0')
            
            if account.normal_balance == 'DEBIT':
                balance = account.opening_balance + debit_total - credit_total
            else:
                balance = account.opening_balance + credit_total - debit_total
            
            if balance != 0:
                results.append({
                    'account_code': account.code,
                    'account_name': account.name,
                    'balance': balance,
                })
        
        return results





