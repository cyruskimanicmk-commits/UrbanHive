"""Tests for posting service."""

import pytest
from decimal import Decimal
from django.utils import timezone

from finance.models import (
    TaxInvoice,
    Receipt,
    Account,
    AccountType,
    Cashbook,
    AccountingPeriod,
)
from finance.services import PostingService


@pytest.mark.django_db
class TestPostingService:
    """Test cases for posting service."""
    
    def test_post_invoice(self, user, sample_accounts, sample_period):
        """Test posting an invoice."""
        invoice = TaxInvoice.objects.create(
            invoice_date=timezone.now().date(),
            customer_id='customer-123',
            customer_name='Test Customer',
            property_description='Test Property',
            subtotal=Decimal('100000'),
            vat_applicable=False,
            total_amount=Decimal('100000'),
            status='ISSUED',
            created_by=user,
        )
        
        journal = PostingService.post_invoice(invoice.id, user)
        
        assert journal is not None
        assert journal.status == 'POSTED'
        assert invoice.journal == journal
    
    def test_post_receipt(self, user, sample_accounts, sample_period, sample_cashbook):
        """Test posting a receipt."""
        receipt = Receipt.objects.create(
            receipt_date=timezone.now().date(),
            customer_id='customer-123',
            customer_name='Test Customer',
            payment_method='CASH',
            amount=Decimal('50000'),
            cashbook=sample_cashbook,
            created_by=user,
        )
        
        journal = PostingService.post_receipt(receipt.id, user)
        
        assert journal is not None
        assert journal.status == 'POSTED'
        assert receipt.journal == journal
        assert receipt.status == 'POSTED'


@pytest.fixture
def sample_cashbook(db, sample_accounts, user):
    """Create sample cashbook."""
    cash_account = Account.objects.get(code='1110')
    
    return Cashbook.objects.create(
        cashbook_code='CB-001',
        name='Test Cashbook',
        account=cash_account,
        responsible_user=user,
        status='ACTIVE',
    )





