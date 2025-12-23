"""Tests for journal engine."""

import pytest
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.utils import timezone

from finance.models import (
    Journal,
    JournalLine,
    JournalType,
    Account,
    AccountType,
    AccountingPeriod,
)
from finance.services import JournalService
from finance.constants import JournalType as JournalTypeEnum


@pytest.mark.django_db
class TestJournalEngine:
    """Test cases for journal engine."""
    
    def test_create_journal_balanced(self, user, sample_accounts, sample_period):
        """Test creating a balanced journal."""
        journal_data = {
            'journal_date': timezone.now().date(),
            'journal_type': JournalTypeEnum.SALE,
            'description': 'Test journal',
            'source_module': 'MANUAL',
        }
        
        lines_data = [
            {
                'account_id': sample_accounts['ar'].id,
                'debit_amount': 100000,
                'credit_amount': 0,
                'description': 'AR debit',
            },
            {
                'account_id': sample_accounts['revenue'].id,
                'debit_amount': 0,
                'credit_amount': 100000,
                'description': 'Revenue credit',
            },
        ]
        
        journal = JournalService.create_journal(journal_data, lines_data, user)
        
        assert journal is not None
        assert journal.journal_number is not None
        assert journal.lines.count() == 2
        assert journal.status == 'DRAFT'
    
    def test_create_journal_unbalanced(self, user, sample_accounts):
        """Test that unbalanced journal raises error."""
        journal_data = {
            'journal_date': timezone.now().date(),
            'journal_type': JournalTypeEnum.SALE,
            'description': 'Test journal',
        }
        
        lines_data = [
            {
                'account_id': sample_accounts['ar'].id,
                'debit_amount': 100000,
                'credit_amount': 0,
                'description': 'AR debit',
            },
            {
                'account_id': sample_accounts['revenue'].id,
                'debit_amount': 0,
                'credit_amount': 50000,
                'description': 'Revenue credit',
            },
        ]
        
        with pytest.raises(ValidationError):
            JournalService.create_journal(journal_data, lines_data, user)
    
    def test_post_journal(self, user, sample_accounts, sample_period):
        """Test posting a journal."""
        journal_data = {
            'journal_date': timezone.now().date(),
            'journal_type': JournalTypeEnum.SALE,
            'description': 'Test journal',
        }
        
        lines_data = [
            {
                'account_id': sample_accounts['ar'].id,
                'debit_amount': 100000,
                'credit_amount': 0,
                'description': 'AR debit',
            },
            {
                'account_id': sample_accounts['revenue'].id,
                'debit_amount': 0,
                'credit_amount': 100000,
                'description': 'Revenue credit',
            },
        ]
        
        journal = JournalService.create_journal(journal_data, lines_data, user)
        posted_journal = JournalService.post_journal(journal.id, user)
        
        assert posted_journal.status == 'POSTED'
        assert posted_journal.posted_at is not None
        assert posted_journal.posted_by == user
        
        # Check account balances updated
        ar_account = Account.objects.get(id=sample_accounts['ar'].id)
        assert ar_account.current_balance == Decimal('100000')
    
    def test_reverse_journal(self, user, sample_accounts, sample_period):
        """Test reversing a posted journal."""
        # Create and post original journal
        journal_data = {
            'journal_date': timezone.now().date(),
            'journal_type': JournalTypeEnum.SALE,
            'description': 'Test journal',
        }
        
        lines_data = [
            {
                'account_id': sample_accounts['ar'].id,
                'debit_amount': 100000,
                'credit_amount': 0,
                'description': 'AR debit',
            },
            {
                'account_id': sample_accounts['revenue'].id,
                'debit_amount': 0,
                'credit_amount': 100000,
                'description': 'Revenue credit',
            },
        ]
        
        journal = JournalService.create_journal(journal_data, lines_data, user)
        JournalService.post_journal(journal.id, user)
        
        # Reverse it
        reversal = JournalService.reverse_journal(
            journal.id,
            user,
            timezone.now().date(),
            'Test reversal'
        )
        
        assert reversal.reversal_of == journal
        assert reversal.lines.count() == 2
        assert journal.status == 'REVERSED'


@pytest.fixture
def user(django_user_model):
    """Create test user."""
    return django_user_model.objects.create_user(
        username='testuser',
        email='test@example.com',
        password='testpass123'
    )


@pytest.fixture
def sample_accounts(db):
    """Create sample accounts."""
    asset_type = AccountType.objects.create(
        code='ASSET',
        name='Asset',
        normal_balance='DEBIT'
    )
    revenue_type = AccountType.objects.create(
        code='REVENUE',
        name='Revenue',
        normal_balance='CREDIT'
    )
    
    ar_account = Account.objects.create(
        code='1200',
        name='Accounts Receivable',
        account_type=asset_type,
        is_active=True,
    )
    
    revenue_account = Account.objects.create(
        code='4100',
        name='Sales Revenue',
        account_type=revenue_type,
        is_active=True,
    )
    
    return {
        'ar': ar_account,
        'revenue': revenue_account,
    }


@pytest.fixture
def sample_period(db):
    """Create sample accounting period."""
    return AccountingPeriod.objects.create(
        year=2025,
        period_number=12,
        period_name='December 2025',
        start_date=timezone.datetime(2025, 12, 1).date(),
        end_date=timezone.datetime(2025, 12, 31).date(),
        status='OPEN',
    )





