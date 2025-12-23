"""
Performance-Optimized Ledger Models

Implements high-performance ledger design for AFMS:
- Partitioned journal tables
- Pre-aggregated period balances
- Optimized indexing
- Caching support
"""

import uuid
from decimal import Decimal
from datetime import datetime, date
from typing import Optional, Dict, Any, List

from django.db import models
from django.db.models import Sum, F, Q, Index
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.core.cache import cache


class JournalHeader(models.Model):
    """
    Journal entry header - immutable after posting.
    
    Optimized for:
    - High write throughput
    - Fast period-based queries
    - Efficient reporting
    """
    
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        PENDING_APPROVAL = 'pending_approval', 'Pending Approval'
        POSTED = 'posted', 'Posted'
        REVERSED = 'reversed', 'Reversed'
    
    class JournalType(models.TextChoices):
        GENERAL = 'general', 'General Journal'
        SALES = 'sales', 'Sales Journal'
        RECEIPT = 'receipt', 'Cash Receipts'
        PURCHASE = 'purchase', 'Purchase Journal'
        PAYMENT = 'payment', 'Cash Payments'
        ADJUSTMENT = 'adjustment', 'Adjusting Entry'
        REVERSAL = 'reversal', 'Reversal Entry'
        CLOSING = 'closing', 'Closing Entry'
        OPENING = 'opening', 'Opening Entry'
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Entry identification
    entry_number = models.CharField(max_length=50, unique=True, db_index=True)
    journal_type = models.CharField(max_length=20, choices=JournalType.choices)
    
    # Posting date and period (key for partitioning)
    posting_date = models.DateField(db_index=True)
    accounting_period = models.CharField(max_length=7, db_index=True)  # YYYY-MM
    fiscal_year = models.IntegerField(db_index=True)
    
    # Company and organizational dimensions
    company_id = models.UUIDField(db_index=True)
    project_id = models.UUIDField(null=True, blank=True, db_index=True)
    county_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Entry details
    description = models.TextField()
    reference = models.CharField(max_length=100, blank=True)
    
    # Totals (denormalized for performance)
    total_debit = models.DecimalField(max_digits=18, decimal_places=2)
    total_credit = models.DecimalField(max_digits=18, decimal_places=2)
    line_count = models.IntegerField(default=0)
    
    # Status and workflow
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True
    )
    
    # Source document linkage
    source_document_type = models.CharField(max_length=50, blank=True, db_index=True)
    source_document_id = models.CharField(max_length=100, blank=True, db_index=True)
    
    # Reversal tracking
    reversal_of_id = models.UUIDField(null=True, blank=True, db_index=True)
    is_reversed = models.BooleanField(default=False, db_index=True)
    reversed_by_id = models.UUIDField(null=True, blank=True)
    reversal_reason = models.CharField(max_length=100, blank=True)
    
    # Correlation IDs for tracing
    correlation_data = models.JSONField(default=dict)
    
    # Idempotency
    idempotency_key = models.CharField(max_length=100, blank=True, db_index=True, unique=True, null=True)
    
    # Audit fields
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.UUIDField(db_index=True)
    posted_at = models.DateTimeField(null=True, blank=True, db_index=True)
    posted_by = models.UUIDField(null=True, blank=True)
    
    # Immutability lock
    is_locked = models.BooleanField(default=False)
    locked_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'afms_journal_headers'
        ordering = ['-posting_date', '-entry_number']
        indexes = [
            # Composite indexes for common query patterns
            Index(
                fields=['accounting_period', 'status'],
                name='idx_journal_period_status'
            ),
            Index(
                fields=['company_id', 'posting_date'],
                name='idx_journal_company_date'
            ),
            Index(
                fields=['source_document_type', 'source_document_id'],
                name='idx_journal_source_doc'
            ),
            Index(
                fields=['posting_date', 'journal_type'],
                name='idx_journal_date_type'
            ),
            # Partial index for unposted entries (PostgreSQL)
            Index(
                fields=['status', 'created_at'],
                name='idx_journal_unposted',
                condition=Q(status__in=['draft', 'pending_approval'])
            ),
        ]
        constraints = [
            models.CheckConstraint(
                check=Q(total_debit=F('total_credit')),
                name='journal_must_balance'
            ),
        ]
    
    def save(self, *args, **kwargs):
        # Enforce immutability after posting
        if self.pk and self.is_locked:
            raise ValueError("Cannot modify a locked journal entry")
        
        # Set fiscal year from posting date
        if self.posting_date:
            self.fiscal_year = self.posting_date.year
            self.accounting_period = self.posting_date.strftime('%Y-%m')
        
        super().save(*args, **kwargs)


class JournalLine(models.Model):
    """
    Journal entry line - immutable after posting.
    
    Each line represents one side of a double-entry posting.
    """
    
    # Primary key
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Parent journal
    journal = models.ForeignKey(
        JournalHeader,
        on_delete=models.PROTECT,
        related_name='lines',
        db_index=True
    )
    line_number = models.IntegerField()
    
    # Account - denormalized fields for query performance
    account_id = models.UUIDField(db_index=True)
    account_code = models.CharField(max_length=20, db_index=True)
    account_name = models.CharField(max_length=200)
    
    # Amounts (one must be zero)
    debit_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    credit_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    
    # Description
    description = models.CharField(max_length=500, blank=True)
    reference = models.CharField(max_length=100, blank=True)
    
    # Party (for subledger accounts)
    party_type = models.CharField(max_length=20, blank=True, db_index=True)  # customer, vendor, employee
    party_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Dimensions for analysis
    project_id = models.UUIDField(null=True, blank=True, db_index=True)
    county_id = models.UUIDField(null=True, blank=True, db_index=True)
    locality_id = models.UUIDField(null=True, blank=True)
    cost_center_id = models.UUIDField(null=True, blank=True)
    
    # Additional dimensions as JSON
    dimension_values = models.JSONField(default=dict)
    
    # Denormalized from parent for query efficiency
    posting_date = models.DateField(db_index=True)
    accounting_period = models.CharField(max_length=7, db_index=True)
    company_id = models.UUIDField(db_index=True)
    
    class Meta:
        db_table = 'afms_journal_lines'
        ordering = ['journal', 'line_number']
        indexes = [
            # Account-based queries
            Index(
                fields=['account_id', 'posting_date'],
                name='idx_jline_account_date'
            ),
            # Party-based queries (subledger)
            Index(
                fields=['party_type', 'party_id', 'posting_date'],
                name='idx_jline_party_date'
            ),
            # Period reporting
            Index(
                fields=['accounting_period', 'account_id'],
                name='idx_jline_period_account'
            ),
            # Project reporting
            Index(
                fields=['project_id', 'account_id', 'posting_date'],
                name='idx_jline_project_account'
            ),
        ]
        constraints = [
            # Ensure only debit or credit, not both
            models.CheckConstraint(
                check=(
                    Q(debit_amount=0, credit_amount__gt=0) |
                    Q(debit_amount__gt=0, credit_amount=0)
                ),
                name='jline_single_sided'
            ),
        ]


class PeriodBalance(models.Model):
    """
    Pre-aggregated account balances by period.
    
    Provides fast trial balance and reporting without
    aggregating journal lines every time.
    
    Updated incrementally when journals are posted.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Period and account
    accounting_period = models.CharField(max_length=7, db_index=True)  # YYYY-MM
    fiscal_year = models.IntegerField(db_index=True)
    account_id = models.UUIDField(db_index=True)
    account_code = models.CharField(max_length=20, db_index=True)
    
    # Organizational dimensions
    company_id = models.UUIDField(db_index=True)
    project_id = models.UUIDField(null=True, blank=True, db_index=True)
    county_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Balances
    opening_debit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    opening_credit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    period_debit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    period_credit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    closing_debit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    closing_credit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    
    # Transaction counts
    debit_count = models.IntegerField(default=0)
    credit_count = models.IntegerField(default=0)
    
    # Last update tracking
    last_journal_id = models.UUIDField(null=True, blank=True)
    last_updated = models.DateTimeField(auto_now=True)
    is_recalculated = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'afms_period_balances'
        unique_together = [
            ['accounting_period', 'account_id', 'company_id', 'project_id', 'county_id']
        ]
        indexes = [
            Index(
                fields=['accounting_period', 'company_id'],
                name='idx_period_bal_period_company'
            ),
            Index(
                fields=['fiscal_year', 'account_id'],
                name='idx_period_bal_year_account'
            ),
        ]
    
    @property
    def net_movement(self) -> Decimal:
        """Net movement for the period (debit - credit)."""
        return self.period_debit - self.period_credit
    
    @property
    def closing_balance(self) -> Decimal:
        """Net closing balance."""
        return self.closing_debit - self.closing_credit


class AccountBalance(models.Model):
    """
    Current account balance - real-time balance for each account.
    
    Updated atomically with journal postings.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    account_id = models.UUIDField(unique=True, db_index=True)
    account_code = models.CharField(max_length=20, db_index=True)
    company_id = models.UUIDField(db_index=True)
    
    # Current balance
    debit_balance = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    credit_balance = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    
    # Lifetime totals
    total_debit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    total_credit = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    transaction_count = models.IntegerField(default=0)
    
    # Last transaction
    last_transaction_date = models.DateField(null=True, blank=True)
    last_journal_id = models.UUIDField(null=True, blank=True)
    
    # Update tracking
    updated_at = models.DateTimeField(auto_now=True)
    version = models.IntegerField(default=1)  # For optimistic locking
    
    class Meta:
        db_table = 'afms_account_balances'
        indexes = [
            Index(fields=['company_id', 'account_code'], name='idx_acct_bal_company_code'),
        ]
    
    @property
    def net_balance(self) -> Decimal:
        """Net balance (debit - credit)."""
        return self.debit_balance - self.credit_balance


class PartyBalance(models.Model):
    """
    Current balance for parties (customers, vendors, employees).
    
    Used for fast AR/AP queries and subledger totals.
    """
    
    class PartyType(models.TextChoices):
        CUSTOMER = 'customer', 'Customer'
        VENDOR = 'vendor', 'Vendor'
        EMPLOYEE = 'employee', 'Employee'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    party_type = models.CharField(max_length=20, choices=PartyType.choices, db_index=True)
    party_id = models.UUIDField(db_index=True)
    company_id = models.UUIDField(db_index=True)
    
    # Current balance
    debit_balance = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    credit_balance = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    
    # Lifetime totals
    total_invoiced = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    total_received = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    total_credits = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    
    # Transaction counts
    invoice_count = models.IntegerField(default=0)
    receipt_count = models.IntegerField(default=0)
    credit_count = models.IntegerField(default=0)
    
    # Aging buckets (for AR)
    current_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    overdue_30_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    overdue_60_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    overdue_90_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    overdue_120_plus_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal('0'))
    
    # Last activity
    last_transaction_date = models.DateField(null=True, blank=True)
    last_journal_id = models.UUIDField(null=True, blank=True)
    
    # Update tracking
    aging_calculated_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'afms_party_balances'
        unique_together = ['party_type', 'party_id', 'company_id']
        indexes = [
            Index(
                fields=['party_type', 'company_id'],
                name='idx_party_bal_type_company'
            ),
            Index(
                fields=['overdue_90_amount'],
                name='idx_party_bal_overdue90',
                condition=Q(overdue_90_amount__gt=0)
            ),
        ]
    
    @property
    def total_outstanding(self) -> Decimal:
        """Total outstanding balance."""
        return self.debit_balance - self.credit_balance
    
    @property
    def total_overdue(self) -> Decimal:
        """Total overdue amount."""
        return (
            self.overdue_30_amount +
            self.overdue_60_amount +
            self.overdue_90_amount +
            self.overdue_120_plus_amount
        )


class BalanceCache:
    """
    Caching layer for balance queries.
    
    Provides fast access to frequently-accessed balances
    with automatic invalidation on posting.
    """
    
    CACHE_TTL = 3600  # 1 hour
    CACHE_PREFIX = 'afms_balance'
    
    @classmethod
    def get_trial_balance(cls, period: str, company_id: str, force_refresh: bool = False) -> Optional[Dict]:
        """Get cached trial balance."""
        cache_key = f"{cls.CACHE_PREFIX}:trial_balance:{period}:{company_id}"
        
        if not force_refresh:
            cached = cache.get(cache_key)
            if cached:
                return cached
        
        # Calculate from database
        result = cls._calculate_trial_balance(period, company_id)
        
        # Cache result
        cache.set(cache_key, result, cls.CACHE_TTL)
        
        return result
    
    @classmethod
    def get_account_balance(cls, account_id: str, company_id: str) -> Optional[Dict]:
        """Get cached current account balance."""
        cache_key = f"{cls.CACHE_PREFIX}:account:{account_id}:{company_id}"
        
        cached = cache.get(cache_key)
        if cached:
            return cached
        
        # Query from database
        try:
            balance = AccountBalance.objects.get(
                account_id=account_id,
                company_id=company_id
            )
            result = {
                'account_id': str(balance.account_id),
                'debit_balance': str(balance.debit_balance),
                'credit_balance': str(balance.credit_balance),
                'net_balance': str(balance.net_balance),
                'updated_at': balance.updated_at.isoformat(),
            }
            cache.set(cache_key, result, cls.CACHE_TTL)
            return result
        except AccountBalance.DoesNotExist:
            return None
    
    @classmethod
    def invalidate_for_journal(cls, journal: JournalHeader):
        """Invalidate cache entries affected by a journal posting."""
        # Invalidate trial balance for the period
        cache_key = f"{cls.CACHE_PREFIX}:trial_balance:{journal.accounting_period}:{journal.company_id}"
        cache.delete(cache_key)
        
        # Invalidate affected account balances
        for line in journal.lines.all():
            account_key = f"{cls.CACHE_PREFIX}:account:{line.account_id}:{journal.company_id}"
            cache.delete(account_key)
            
            # Invalidate party balances if applicable
            if line.party_id:
                party_key = f"{cls.CACHE_PREFIX}:party:{line.party_type}:{line.party_id}:{journal.company_id}"
                cache.delete(party_key)
    
    @classmethod
    def _calculate_trial_balance(cls, period: str, company_id: str) -> Dict:
        """Calculate trial balance from period balances."""
        balances = PeriodBalance.objects.filter(
            accounting_period=period,
            company_id=company_id
        ).values(
            'account_id',
            'account_code',
        ).annotate(
            total_debit=Sum('closing_debit'),
            total_credit=Sum('closing_credit'),
        )
        
        accounts = []
        total_debit = Decimal('0')
        total_credit = Decimal('0')
        
        for bal in balances:
            accounts.append({
                'account_id': str(bal['account_id']),
                'account_code': bal['account_code'],
                'debit': str(bal['total_debit']),
                'credit': str(bal['total_credit']),
            })
            total_debit += bal['total_debit']
            total_credit += bal['total_credit']
        
        return {
            'period': period,
            'company_id': company_id,
            'accounts': accounts,
            'total_debit': str(total_debit),
            'total_credit': str(total_credit),
            'is_balanced': abs(total_debit - total_credit) < Decimal('0.01'),
            'calculated_at': timezone.now().isoformat(),
        }


class BalanceUpdateQueue(models.Model):
    """
    Queue for asynchronous balance updates.
    
    When a journal is posted, balance updates are queued
    for async processing to maintain posting throughput.
    """
    
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PROCESSING = 'processing', 'Processing'
        COMPLETED = 'completed', 'Completed'
        FAILED = 'failed', 'Failed'
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    journal_id = models.UUIDField(db_index=True)
    accounting_period = models.CharField(max_length=7, db_index=True)
    company_id = models.UUIDField(db_index=True)
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True
    )
    
    # Processing metadata
    queued_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Retry handling
    attempt_count = models.IntegerField(default=0)
    last_error = models.TextField(blank=True)
    
    class Meta:
        db_table = 'afms_balance_update_queue'
        indexes = [
            Index(
                fields=['status', 'queued_at'],
                name='idx_bal_queue_status'
            ),
        ]


def update_balances_for_journal(journal_id: str):
    """
    Update all balance tables for a posted journal.
    
    Called asynchronously after journal posting.
    """
    try:
        journal = JournalHeader.objects.prefetch_related('lines').get(id=journal_id)
        
        if journal.status != JournalHeader.Status.POSTED:
            return
        
        # Update period balances
        for line in journal.lines.all():
            _update_period_balance(line, journal)
            _update_account_balance(line, journal)
            
            if line.party_id:
                _update_party_balance(line, journal)
        
        # Invalidate cache
        BalanceCache.invalidate_for_journal(journal)
        
    except JournalHeader.DoesNotExist:
        pass


def _update_period_balance(line: JournalLine, journal: JournalHeader):
    """Update period balance for a journal line."""
    period_bal, _ = PeriodBalance.objects.get_or_create(
        accounting_period=journal.accounting_period,
        account_id=line.account_id,
        company_id=journal.company_id,
        project_id=line.project_id,
        county_id=line.county_id,
        defaults={
            'fiscal_year': journal.fiscal_year,
            'account_code': line.account_code,
        }
    )
    
    # Atomic update
    PeriodBalance.objects.filter(id=period_bal.id).update(
        period_debit=F('period_debit') + line.debit_amount,
        period_credit=F('period_credit') + line.credit_amount,
        closing_debit=F('closing_debit') + line.debit_amount,
        closing_credit=F('closing_credit') + line.credit_amount,
        debit_count=F('debit_count') + (1 if line.debit_amount > 0 else 0),
        credit_count=F('credit_count') + (1 if line.credit_amount > 0 else 0),
        last_journal_id=journal.id,
        last_updated=timezone.now(),
    )


def _update_account_balance(line: JournalLine, journal: JournalHeader):
    """Update current account balance."""
    acct_bal, _ = AccountBalance.objects.get_or_create(
        account_id=line.account_id,
        company_id=journal.company_id,
        defaults={
            'account_code': line.account_code,
        }
    )
    
    AccountBalance.objects.filter(id=acct_bal.id).update(
        debit_balance=F('debit_balance') + line.debit_amount,
        credit_balance=F('credit_balance') + line.credit_amount,
        total_debit=F('total_debit') + line.debit_amount,
        total_credit=F('total_credit') + line.credit_amount,
        transaction_count=F('transaction_count') + 1,
        last_transaction_date=journal.posting_date,
        last_journal_id=journal.id,
        version=F('version') + 1,
    )


def _update_party_balance(line: JournalLine, journal: JournalHeader):
    """Update party balance."""
    party_bal, _ = PartyBalance.objects.get_or_create(
        party_type=line.party_type,
        party_id=line.party_id,
        company_id=journal.company_id,
    )
    
    PartyBalance.objects.filter(id=party_bal.id).update(
        debit_balance=F('debit_balance') + line.debit_amount,
        credit_balance=F('credit_balance') + line.credit_amount,
        last_transaction_date=journal.posting_date,
        last_journal_id=journal.id,
    )









