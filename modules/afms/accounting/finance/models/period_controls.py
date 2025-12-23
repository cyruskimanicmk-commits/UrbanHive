"""Period controls models."""

from django.db import models, transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from .base import BaseModel
from .chart_of_accounts import Account
from .journal import Journal
from finance.constants import PeriodStatus, PERIOD_CLOSE_CHECKLIST


class AccountingPeriod(BaseModel):
    """Accounting period for financial reporting."""
    
    year = models.IntegerField(
        db_index=True,
        help_text="Fiscal year"
    )
    period_number = models.IntegerField(
        help_text="Period number (1-12 for monthly)"
    )
    period_name = models.CharField(
        max_length=50,
        help_text="Period name (e.g., January 2025)"
    )
    start_date = models.DateField(
        db_index=True,
        help_text="Period start date"
    )
    end_date = models.DateField(
        db_index=True,
        help_text="Period end date"
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            (PeriodStatus.OPEN, 'Open'),
            (PeriodStatus.SOFT_CLOSED, 'Soft Closed'),
            (PeriodStatus.HARD_CLOSED, 'Hard Closed'),
            (PeriodStatus.LOCKED, 'Locked'),
        ],
        default=PeriodStatus.OPEN,
        db_index=True,
        help_text="Period status"
    )
    
    # Closing info
    closed_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='closed_periods',
        null=True,
        blank=True,
        help_text="User who closed this period"
    )
    closed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of closure"
    )
    
    # Notes
    notes = models.TextField(
        blank=True,
        help_text="Period notes"
    )
    
    class Meta:
        db_table = 'finance_accounting_period'
        verbose_name = 'Accounting Period'
        verbose_name_plural = 'Accounting Periods'
        unique_together = [['year', 'period_number']]
        ordering = ['-year', '-period_number']
        indexes = [
            models.Index(fields=['year', 'period_number']),
            models.Index(fields=['start_date', 'end_date']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"{self.period_name} ({self.year})"
    
    @classmethod
    def get_period_for_date(cls, date):
        """
        Get accounting period for a given date.
        
        Args:
            date: Date to find period for
        
        Returns:
            AccountingPeriod
        
        Raises:
            ValidationError: If no period found
        """
        period = cls.objects.filter(
            start_date__lte=date,
            end_date__gte=date
        ).first()
        
        if not period:
            raise ValidationError(f"No accounting period defined for date {date}")
        
        return period
    
    @classmethod
    def get_current_period(cls):
        """Get current accounting period."""
        return cls.get_period_for_date(timezone.now().date())
    
    @transaction.atomic
    def soft_close(self, user):
        """
        Soft close this period.
        
        Soft close prevents new transactions but allows adjustments.
        
        Args:
            user: User performing closure
        """
        if self.status != PeriodStatus.OPEN:
            raise ValidationError("Only open periods can be soft closed")
        
        # Run pre-close checks
        checklist_results = self.run_close_checklist(check_type='WARNING')
        
        # Update status
        self.status = PeriodStatus.SOFT_CLOSED
        self.closed_by = user
        self.closed_at = timezone.now()
        self.save()
        
        return checklist_results
    
    @transaction.atomic
    def hard_close(self, user):
        """
        Hard close this period.
        
        Hard close prevents all transactions including adjustments.
        
        Args:
            user: User performing closure
        """
        if self.status not in [PeriodStatus.OPEN, PeriodStatus.SOFT_CLOSED]:
            raise ValidationError("Period must be open or soft closed")
        
        # Run pre-close checks (all checks including blocking)
        checklist_results = self.run_close_checklist(check_type='BLOCKING')
        
        # Check for blocking failures
        blocking_failures = [
            r for r in checklist_results 
            if r['type'] == 'BLOCKING' and r['status'] == 'FAILED'
        ]
        
        if blocking_failures:
            raise ValidationError(
                f"Cannot close period due to blocking check failures: "
                f"{[r['name'] for r in blocking_failures]}"
            )
        
        # Generate retained earnings entry if needed
        self.generate_retained_earnings(user)
        
        # Update status
        self.status = PeriodStatus.HARD_CLOSED
        self.closed_by = user
        self.closed_at = timezone.now()
        self.save()
        
        return checklist_results
    
    @transaction.atomic
    def lock(self, user):
        """
        Lock this period permanently.
        
        Args:
            user: User performing lock
        """
        if self.status != PeriodStatus.HARD_CLOSED:
            raise ValidationError("Only hard closed periods can be locked")
        
        self.status = PeriodStatus.LOCKED
        self.save(update_fields=['status'])
    
    def run_close_checklist(self, check_type=None):
        """
        Run period close checklist.
        
        Args:
            check_type: Filter by check type (BLOCKING, WARNING, INFO)
        
        Returns:
            List of check results
        """
        results = []
        
        for check_config in PERIOD_CLOSE_CHECKLIST:
            if check_type and check_config['type'] != check_type:
                continue
            
            # Get or create checklist item
            checklist_item, created = PeriodCloseChecklist.objects.get_or_create(
                period=self,
                check_code=check_config['code'],
                defaults={
                    'check_name': check_config['name'],
                    'check_description': check_config['description'],
                    'check_type': check_config['type'],
                    'status': 'PENDING',
                }
            )
            
            # Run check function
            check_function_name = check_config['check_function']
            check_function = getattr(self, check_function_name, None)
            
            if check_function:
                try:
                    check_result = check_function()
                    checklist_item.status = 'PASSED' if check_result else 'FAILED'
                except Exception as e:
                    checklist_item.status = 'FAILED'
                    checklist_item.notes = str(e)
            else:
                checklist_item.status = 'FAILED'
                checklist_item.notes = f"Check function not implemented: {check_function_name}"
            
            checklist_item.checked_at = timezone.now()
            checklist_item.save()
            
            results.append({
                'code': checklist_item.check_code,
                'name': checklist_item.check_name,
                'type': checklist_item.check_type,
                'status': checklist_item.status,
                'notes': checklist_item.notes,
            })
        
        return results
    
    # Check functions
    def check_all_journals_posted(self):
        """Check if all journals in period are posted."""
        from finance.constants import JournalStatus
        unposted = Journal.objects.filter(
            period=self,
            status__in=[JournalStatus.DRAFT, JournalStatus.PENDING_APPROVAL]
        ).count()
        return unposted == 0
    
    def check_all_receipts_reconciled(self):
        """Check if all receipts are reconciled."""
        from .customer_lifecycle import Receipt
        from finance.constants import ReceiptStatus
        unreconciled = Receipt.objects.filter(
            receipt_date__gte=self.start_date,
            receipt_date__lte=self.end_date,
            status=ReceiptStatus.POSTED
        ).count()
        return unreconciled == 0
    
    def check_bank_recs_complete(self):
        """Check if bank reconciliations are complete."""
        from .cash_management import BankReconciliation
        incomplete = BankReconciliation.objects.filter(
            statement_date__gte=self.start_date,
            statement_date__lte=self.end_date,
            status__in=['IN_PROGRESS']
        ).count()
        return incomplete == 0
    
    def check_mpesa_recs_complete(self):
        """Check if M-Pesa reconciliations are complete."""
        from .cash_management import MPesaReconciliation
        incomplete = MPesaReconciliation.objects.filter(
            statement_period_end__gte=self.start_date,
            statement_period_end__lte=self.end_date,
            status__in=['IN_PROGRESS']
        ).count()
        return incomplete == 0
    
    def check_trial_balance(self):
        """Check if trial balance is balanced."""
        from decimal import Decimal
        from django.db.models import Sum
        from .journal import JournalLine
        from finance.constants import JournalStatus, POSTING_TOLERANCE
        
        lines = JournalLine.objects.filter(
            journal__period=self,
            journal__status=JournalStatus.POSTED
        )
        
        total_debit = lines.aggregate(Sum('debit_amount'))['debit_amount__sum'] or Decimal('0')
        total_credit = lines.aggregate(Sum('credit_amount'))['credit_amount__sum'] or Decimal('0')
        
        diff = abs(total_debit - total_credit)
        return diff <= Decimal(str(POSTING_TOLERANCE))
    
    def check_no_pending_approvals(self):
        """Check for pending approval workflows."""
        from .workflows import ApprovalWorkflow
        pending = ApprovalWorkflow.objects.filter(
            requested_at__gte=self.start_date,
            requested_at__lte=self.end_date,
            status='PENDING'
        ).count()
        return pending == 0
    
    def check_intercompany_balanced(self):
        """Check if intercompany accounts are balanced."""
        # Placeholder - implement based on intercompany account setup
        return True
    
    def generate_retained_earnings(self, user):
        """
        Generate retained earnings journal entry.
        
        Args:
            user: User generating entry
        
        Returns:
            Journal for retained earnings
        """
        from decimal import Decimal
        from django.db.models import Sum
        from .journal import Journal, JournalLine, JournalType
        from finance.constants import AccountType, JournalStatus, JournalType as JournalTypeEnum
        
        # Calculate net income for period
        # Net Income = Revenue - Expenses
        
        revenue_accounts = Account.objects.filter(
            account_type__code=AccountType.REVENUE,
            is_active=True
        )
        expense_accounts = Account.objects.filter(
            account_type__code=AccountType.EXPENSE,
            is_active=True
        )
        
        revenue_lines = JournalLine.objects.filter(
            journal__period=self,
            journal__status=JournalStatus.POSTED,
            account__in=revenue_accounts
        )
        expense_lines = JournalLine.objects.filter(
            journal__period=self,
            journal__status=JournalStatus.POSTED,
            account__in=expense_accounts
        )
        
        # Revenue increases with credit, so net revenue = credits - debits
        revenue_credits = revenue_lines.aggregate(Sum('credit_amount'))['credit_amount__sum'] or Decimal('0')
        revenue_debits = revenue_lines.aggregate(Sum('debit_amount'))['debit_amount__sum'] or Decimal('0')
        net_revenue = revenue_credits - revenue_debits
        
        # Expenses increase with debit, so net expense = debits - credits
        expense_debits = expense_lines.aggregate(Sum('debit_amount'))['debit_amount__sum'] or Decimal('0')
        expense_credits = expense_lines.aggregate(Sum('credit_amount'))['credit_amount__sum'] or Decimal('0')
        net_expense = expense_debits - expense_credits
        
        net_income = net_revenue - net_expense
        
        if net_income == 0:
            return None
        
        # Get retained earnings account
        retained_earnings_account = Account.objects.filter(
            code__istartswith='3',  # Equity accounts typically start with 3
            name__icontains='retained earnings',
            is_active=True
        ).first()
        
        if not retained_earnings_account:
            raise ValidationError("Retained earnings account not found")
        
        # Create closing journal
        journal_type = JournalType.objects.get_or_create(
            code=JournalTypeEnum.CLOSING,
            defaults={'name': 'Closing Entry'}
        )[0]
        
        journal = Journal.objects.create(
            journal_date=self.end_date,
            journal_type=journal_type,
            source_module='FINANCE',
            description=f"Period closing - Retained earnings for {self.period_name}",
            status=JournalStatus.DRAFT,
            period=self,
            created_by=user,
        )
        
        line_num = 1
        
        # Close revenue accounts (debit to reduce balance)
        for account in revenue_accounts:
            balance = account.get_balance(as_of_date=self.end_date)
            if balance != 0:
                JournalLine.objects.create(
                    journal=journal,
                    line_number=line_num,
                    account=account,
                    debit_amount=balance if balance > 0 else 0,
                    credit_amount=abs(balance) if balance < 0 else 0,
                    description=f"Close revenue account {account.code}",
                )
                line_num += 1
        
        # Close expense accounts (credit to reduce balance)
        for account in expense_accounts:
            balance = account.get_balance(as_of_date=self.end_date)
            if balance != 0:
                JournalLine.objects.create(
                    journal=journal,
                    line_number=line_num,
                    account=account,
                    debit_amount=abs(balance) if balance < 0 else 0,
                    credit_amount=balance if balance > 0 else 0,
                    description=f"Close expense account {account.code}",
                )
                line_num += 1
        
        # Post to retained earnings (balancing entry)
        JournalLine.objects.create(
            journal=journal,
            line_number=line_num,
            account=retained_earnings_account,
            debit_amount=0 if net_income > 0 else abs(net_income),
            credit_amount=net_income if net_income > 0 else 0,
            description=f"Net income for {self.period_name}",
        )
        
        # Post the journal
        journal.post(user)
        
        # Record in RetainedEarnings
        RetainedEarnings.objects.create(
            period=self,
            net_income=net_income,
            retained_earnings_account=retained_earnings_account,
            journal=journal,
        )
        
        return journal


class PeriodCloseChecklist(BaseModel):
    """Period close checklist item."""
    
    period = models.ForeignKey(
        AccountingPeriod,
        on_delete=models.CASCADE,
        related_name='checklist_items',
        help_text="Accounting period"
    )
    check_code = models.CharField(
        max_length=50,
        help_text="Check code"
    )
    check_name = models.CharField(
        max_length=200,
        help_text="Check name"
    )
    check_description = models.TextField(
        help_text="Check description"
    )
    check_type = models.CharField(
        max_length=20,
        choices=[
            ('BLOCKING', 'Blocking'),
            ('WARNING', 'Warning'),
            ('INFO', 'Information'),
        ],
        help_text="Check type"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'Pending'),
            ('PASSED', 'Passed'),
            ('FAILED', 'Failed'),
            ('WAIVED', 'Waived'),
        ],
        default='PENDING',
        help_text="Check status"
    )
    checked_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='period_checks_performed',
        null=True,
        blank=True,
        help_text="User who performed check"
    )
    checked_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of check"
    )
    waiver_reason = models.TextField(
        blank=True,
        help_text="Reason for waiving check"
    )
    waived_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='period_checks_waived',
        null=True,
        blank=True,
        help_text="User who waived check"
    )
    notes = models.TextField(
        blank=True,
        help_text="Check notes"
    )
    
    class Meta:
        db_table = 'finance_period_close_checklist'
        verbose_name = 'Period Close Checklist'
        verbose_name_plural = 'Period Close Checklists'
        unique_together = [['period', 'check_code']]
        ordering = ['period', 'check_code']
    
    def __str__(self):
        return f"{self.period} - {self.check_name}"


class RetainedEarnings(BaseModel):
    """Retained earnings entry for period closing."""
    
    period = models.ForeignKey(
        AccountingPeriod,
        on_delete=models.PROTECT,
        related_name='retained_earnings',
        help_text="Accounting period"
    )
    net_income = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Net income for period"
    )
    retained_earnings_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name='retained_earnings_entries',
        help_text="Retained earnings account"
    )
    journal = models.ForeignKey(
        Journal,
        on_delete=models.PROTECT,
        related_name='retained_earnings_entries',
        help_text="Closing journal"
    )
    posted_at = models.DateTimeField(
        auto_now_add=True,
        help_text="Timestamp of posting"
    )
    
    class Meta:
        db_table = 'finance_retained_earnings'
        verbose_name = 'Retained Earnings'
        verbose_name_plural = 'Retained Earnings'
        ordering = ['-period__year', '-period__period_number']
    
    def __str__(self):
        return f"{self.period} - Net Income: {self.net_income}"





