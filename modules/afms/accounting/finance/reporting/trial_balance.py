"""Trial balance report."""

from decimal import Decimal
from django.db.models import Sum
from finance.models import Account, JournalLine, AccountingPeriod
from finance.constants import JournalStatus, AccountType


class TrialBalanceReport:
    """Generate trial balance report."""
    
    def __init__(self, period_id=None, as_of_date=None):
        """
        Initialize trial balance report.
        
        Args:
            period_id: AccountingPeriod ID (optional)
            as_of_date: Date to calculate balance (optional)
        """
        self.period = None
        if period_id:
            self.period = AccountingPeriod.objects.get(id=period_id)
        self.as_of_date = as_of_date
    
    def generate(self):
        """
        Generate trial balance.
        
        Returns:
            Dictionary with trial balance data
        """
        accounts = Account.objects.filter(is_active=True).select_related('account_type')
        
        trial_balance = []
        total_debits = Decimal('0')
        total_credits = Decimal('0')
        
        for account in accounts:
            balance = self._calculate_account_balance(account)
            
            if balance != 0:
                debit_balance = balance if account.normal_balance == 'DEBIT' else Decimal('0')
                credit_balance = abs(balance) if account.normal_balance == 'CREDIT' else Decimal('0')
                
                trial_balance.append({
                    'account_code': account.code,
                    'account_name': account.name,
                    'account_type': account.account_type.name,
                    'debit_balance': debit_balance,
                    'credit_balance': credit_balance,
                })
                
                total_debits += debit_balance
                total_credits += credit_balance
        
        return {
            'period': self.period.period_name if self.period else 'All Time',
            'as_of_date': self.as_of_date or 'Current',
            'accounts': trial_balance,
            'total_debits': total_debits,
            'total_credits': total_credits,
            'balanced': abs(total_debits - total_credits) < Decimal('0.01'),
        }
    
    def _calculate_account_balance(self, account):
        """Calculate account balance."""
        query = JournalLine.objects.filter(
            account=account,
            journal__status=JournalStatus.POSTED
        )
        
        if self.period:
            query = query.filter(journal__period=self.period)
        elif self.as_of_date:
            query = query.filter(journal__journal_date__lte=self.as_of_date)
        
        aggregates = query.aggregate(
            total_debit=Sum('debit_amount'),
            total_credit=Sum('credit_amount')
        )
        
        debit_total = aggregates['total_debit'] or Decimal('0')
        credit_total = aggregates['total_credit'] or Decimal('0')
        
        if account.normal_balance == 'DEBIT':
            return account.opening_balance + debit_total - credit_total
        else:
            return account.opening_balance + credit_total - debit_total
    
    def export_to_excel(self, filename):
        """Export trial balance to Excel."""
        import openpyxl
        from openpyxl.styles import Font, Alignment
        
        data = self.generate()
        
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Trial Balance"
        
        # Header
        ws['A1'] = 'TRIAL BALANCE'
        ws['A1'].font = Font(bold=True, size=14)
        ws['A2'] = f"Period: {data['period']}"
        
        # Column headers
        headers = ['Account Code', 'Account Name', 'Account Type', 'Debit', 'Credit']
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col)
            cell.value = header
            cell.font = Font(bold=True)
        
        # Data rows
        row = 5
        for account in data['accounts']:
            ws.cell(row=row, column=1).value = account['account_code']
            ws.cell(row=row, column=2).value = account['account_name']
            ws.cell(row=row, column=3).value = account['account_type']
            ws.cell(row=row, column=4).value = float(account['debit_balance'])
            ws.cell(row=row, column=5).value = float(account['credit_balance'])
            row += 1
        
        # Totals
        ws.cell(row=row, column=3).value = 'TOTAL'
        ws.cell(row=row, column=3).font = Font(bold=True)
        ws.cell(row=row, column=4).value = float(data['total_debits'])
        ws.cell(row=row, column=4).font = Font(bold=True)
        ws.cell(row=row, column=5).value = float(data['total_credits'])
        ws.cell(row=row, column=5).font = Font(bold=True)
        
        wb.save(filename)





