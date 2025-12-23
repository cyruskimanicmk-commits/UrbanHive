"""Tests for reconciliation service."""

import pytest
from decimal import Decimal
from django.utils import timezone

from finance.models import (
    BankAccount,
    MPesaAccount,
    MPesaTransaction,
    Receipt,
    Account,
    AccountType,
)
from finance.services import ReconciliationService


@pytest.mark.django_db
class TestReconciliationService:
    """Test cases for reconciliation service."""
    
    def test_mpesa_auto_match(self, user, sample_mpesa_account):
        """Test M-Pesa auto-matching."""
        # Create M-Pesa transaction
        mpesa_tx = MPesaTransaction.objects.create(
            mpesa_receipt='ABC123456',
            transaction_date=timezone.now(),
            sender_phone='+254712345678',
            sender_name='John Doe',
            amount=Decimal('50000'),
            account=sample_mpesa_account,
            reference='INV-2025-00001',
            status='UNMATCHED',
        )
        
        # Create matching receipt
        receipt = Receipt.objects.create(
            receipt_date=timezone.now().date(),
            customer_id='customer-123',
            customer_name='John Doe',
            payment_method='MPESA',
            payment_reference='INV-2025-00001',
            amount=Decimal('50000'),
            status='POSTED',
            created_by=user,
        )
        
        # Attempt auto-match
        matched_receipt = mpesa_tx.auto_match_receipt()
        
        assert matched_receipt == receipt
        assert mpesa_tx.status == 'MATCHED'
        assert mpesa_tx.match_confidence == Decimal('1.00')


@pytest.fixture
def sample_mpesa_account(db, sample_accounts):
    """Create sample M-Pesa account."""
    mpesa_gl_account = Account.objects.get(code='1130')
    
    return MPesaAccount.objects.create(
        account_type='PAYBILL',
        shortcode='123456',
        account_name='Test Paybill',
        account=mpesa_gl_account,
        status='ACTIVE',
    )





