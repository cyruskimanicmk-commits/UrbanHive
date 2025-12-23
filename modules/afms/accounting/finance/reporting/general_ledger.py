"""General ledger report."""

from decimal import Decimal
from finance.models import Account, JournalLine
from finance.constants import JournalStatus


class GeneralLedgerReport:
    """Generate general ledger report."""
    
    def __init__(self, account_id, start_date, end_date):
        """
        Initialize GL report.
        
        Args:
            account_id: Account ID
            start_date: Start date
            end_date: End date
        """
        self.account = Account.objects.get(id=account_id)
        self.start_date = start_date
        self.end_date = end_date
    
    def generate(self):
        """Generate GL report."""
        lines = JournalLine.objects.filter(
            account=self.account,
            journal__journal_date__gte=self.start_date,
            journal__journal_date__lte=self.end_date,
            journal__status=JournalStatus.POSTED
        ).select_related('journal').order_by('journal__journal_date', 'journal__journal_number')
        
        running_balance = self.account.opening_balance
        gl_lines = []
        
        for line in lines:
            if self.account.normal_balance == 'DEBIT':
                running_balance += line.debit_amount - line.credit_amount
            else:
                running_balance += line.credit_amount - line.debit_amount
            
            gl_lines.append({
                'date': line.journal.journal_date,
                'journal_number': line.journal.journal_number,
                'description': line.description,
                'debit': line.debit_amount,
                'credit': line.credit_amount,
                'balance': running_balance,
            })
        
        return {
            'account_code': self.account.code,
            'account_name': self.account.name,
            'start_date': self.start_date,
            'end_date': self.end_date,
            'opening_balance': self.account.opening_balance,
            'closing_balance': running_balance,
            'lines': gl_lines,
        }





