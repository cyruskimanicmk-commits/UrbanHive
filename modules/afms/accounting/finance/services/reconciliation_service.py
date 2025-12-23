"""Reconciliation service for cash and M-Pesa reconciliation."""

from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone

from finance.models import (
    BankReconciliation,
    BankReconciliationLine,
    MPesaReconciliation,
    MPesaTransaction,
    Receipt,
)
from finance.constants import RECONCILIATION_TOLERANCES


class ReconciliationService:
    """Service for reconciliation operations."""
    
    @staticmethod
    @transaction.atomic
    def create_bank_reconciliation(bank_account_id, statement_date, 
                                   statement_opening_balance, statement_closing_balance,
                                   user):
        """
        Create a new bank reconciliation.
        
        Args:
            bank_account_id: Bank account ID
            statement_date: Statement date
            statement_opening_balance: Opening balance per statement
            statement_closing_balance: Closing balance per statement
            user: User creating reconciliation
        
        Returns:
            BankReconciliation instance
        """
        from finance.models import BankAccount
        bank_account = BankAccount.objects.get(id=bank_account_id)
        
        # Get book balance
        book_balance = bank_account.current_balance
        
        # Generate reconciliation number
        from django.db.models import Max
        year = statement_date.year
        prefix = f"BREC-{year}-"
        last = BankReconciliation.objects.filter(
            reconciliation_number__startswith=prefix
        ).aggregate(max_num=Max('reconciliation_number'))
        
        if last['max_num']:
            last_num = int(last['max_num'].split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        reconciliation_number = f"{prefix}{new_num:05d}"
        
        # Create reconciliation
        reconciliation = BankReconciliation.objects.create(
            reconciliation_number=reconciliation_number,
            bank_account=bank_account,
            statement_date=statement_date,
            statement_opening_balance=Decimal(str(statement_opening_balance)),
            statement_closing_balance=Decimal(str(statement_closing_balance)),
            book_balance=book_balance,
            status='IN_PROGRESS',
            reconciled_by=user,
            created_by=user,
        )
        
        return reconciliation
    
    @staticmethod
    @transaction.atomic
    def add_reconciliation_line(reconciliation_id, transaction_date, reference,
                               description, amount, transaction_type):
        """
        Add a line to bank reconciliation.
        
        Args:
            reconciliation_id: Reconciliation ID
            transaction_date: Transaction date
            reference: Transaction reference
            description: Description
            amount: Amount
            transaction_type: DEBIT or CREDIT
        
        Returns:
            BankReconciliationLine instance
        """
        reconciliation = BankReconciliation.objects.get(id=reconciliation_id)
        
        if reconciliation.status != 'IN_PROGRESS':
            raise ValidationError("Cannot add lines to completed reconciliation")
        
        line = BankReconciliationLine.objects.create(
            reconciliation=reconciliation,
            transaction_date=transaction_date,
            reference=reference,
            description=description,
            amount=Decimal(str(amount)),
            transaction_type=transaction_type,
            matched=False,
            created_by=reconciliation.reconciled_by,
        )
        
        return line
    
    @staticmethod
    @transaction.atomic
    def complete_bank_reconciliation(reconciliation_id, user):
        """
        Complete a bank reconciliation.
        
        Args:
            reconciliation_id: Reconciliation ID
            user: User completing reconciliation
        
        Returns:
            Completed BankReconciliation instance
        """
        reconciliation = BankReconciliation.objects.get(id=reconciliation_id)
        
        if reconciliation.status != 'IN_PROGRESS':
            raise ValidationError("Reconciliation already completed")
        
        # Calculate reconciled balance
        matched_lines = reconciliation.lines.filter(matched=True)
        reconciled_amount = sum(
            line.amount if line.transaction_type == 'CREDIT' else -line.amount
            for line in matched_lines
        )
        reconciliation.reconciled_balance = reconciliation.statement_opening_balance + reconciled_amount
        
        # Calculate variance
        reconciliation.calculate_variance()
        
        # Update status
        reconciliation.status = 'COMPLETED'
        reconciliation.reconciled_at = timezone.now()
        reconciliation.save()
        
        return reconciliation
    
    @staticmethod
    @transaction.atomic
    def create_mpesa_reconciliation(mpesa_account_id, period_start, period_end, user):
        """
        Create a new M-Pesa reconciliation.
        
        Args:
            mpesa_account_id: M-Pesa account ID
            period_start: Period start date
            period_end: Period end date
            user: User creating reconciliation
        
        Returns:
            MPesaReconciliation instance
        """
        from finance.models import MPesaAccount
        mpesa_account = MPesaAccount.objects.get(id=mpesa_account_id)
        
        # Generate reconciliation number
        from django.db.models import Max
        year = period_end.year
        prefix = f"MREC-{year}-"
        last = MPesaReconciliation.objects.filter(
            reconciliation_number__startswith=prefix
        ).aggregate(max_num=Max('reconciliation_number'))
        
        if last['max_num']:
            last_num = int(last['max_num'].split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        reconciliation_number = f"{prefix}{new_num:05d}"
        
        # Get transaction counts and totals
        transactions = MPesaTransaction.objects.filter(
            account=mpesa_account,
            transaction_date__date__gte=period_start,
            transaction_date__date__lte=period_end,
        )
        
        statement_count = transactions.count()
        statement_total = sum(t.amount for t in transactions)
        
        # Get system receipts
        receipts = Receipt.objects.filter(
            receipt_date__gte=period_start,
            receipt_date__lte=period_end,
            payment_method__in=['MPESA', 'MPESA_PAYBILL', 'MPESA_TILL'],
            mpesa_transaction__account=mpesa_account,
        )
        
        system_count = receipts.count()
        system_total = sum(r.amount for r in receipts)
        
        # Create reconciliation
        reconciliation = MPesaReconciliation.objects.create(
            reconciliation_number=reconciliation_number,
            mpesa_account=mpesa_account,
            statement_period_start=period_start,
            statement_period_end=period_end,
            statement_transactions_count=statement_count,
            statement_total_amount=statement_total,
            system_transactions_count=system_count,
            system_total_amount=system_total,
            variance=statement_total - system_total,
            status='IN_PROGRESS',
            reconciled_by=user,
            created_by=user,
        )
        
        # Run auto-matching
        matched = reconciliation.run_auto_matching()
        
        return reconciliation
    
    @staticmethod
    @transaction.atomic
    def match_mpesa_transaction(transaction_id, receipt_id):
        """
        Manually match an M-Pesa transaction to a receipt.
        
        Args:
            transaction_id: MPesaTransaction ID
            receipt_id: Receipt ID
        
        Returns:
            Updated MPesaTransaction
        """
        transaction = MPesaTransaction.objects.get(id=transaction_id)
        receipt = Receipt.objects.get(id=receipt_id)
        
        if transaction.status != 'UNMATCHED':
            raise ValidationError("Transaction already matched")
        
        if receipt.mpesa_transaction:
            raise ValidationError("Receipt already linked to another transaction")
        
        # Link transaction and receipt
        transaction.matched_receipt = receipt
        transaction.status = 'MATCHED'
        transaction.match_confidence = Decimal('1.00')
        transaction.match_method = 'MANUAL'
        transaction.save()
        
        receipt.mpesa_transaction = transaction
        receipt.save()

        # Bind to schedule line if reference matches
        transaction._apply_receipt_to_schedule_line(receipt)
        
        return transaction
    
    @staticmethod
    def get_unmatched_mpesa_transactions(mpesa_account_id, limit=100):
        """
        Get unmatched M-Pesa transactions for manual review.
        
        Args:
            mpesa_account_id: M-Pesa account ID
            limit: Maximum number of transactions to return
        
        Returns:
            QuerySet of unmatched transactions
        """
        return MPesaTransaction.objects.filter(
            account_id=mpesa_account_id,
            status='UNMATCHED'
        ).order_by('-transaction_date')[:limit]
    
    @staticmethod
    def suggest_receipt_matches(transaction_id):
        """
        Suggest possible receipt matches for an M-Pesa transaction.
        
        Args:
            transaction_id: MPesaTransaction ID
        
        Returns:
            List of potential receipt matches with confidence scores
        """
        transaction = MPesaTransaction.objects.get(id=transaction_id)
        
        tolerance_days = RECONCILIATION_TOLERANCES['TIMING_TOLERANCE_DAYS']
        amount_tolerance = Decimal(str(RECONCILIATION_TOLERANCES['AMOUNT_TOLERANCE']))
        
        # Find receipts with similar amount and timing
        receipts = Receipt.objects.filter(
            payment_method__in=['MPESA', 'MPESA_PAYBILL', 'MPESA_TILL'],
            mpesa_transaction__isnull=True,
            receipt_date__gte=transaction.transaction_date.date() - timezone.timedelta(days=tolerance_days),
            receipt_date__lte=transaction.transaction_date.date() + timezone.timedelta(days=tolerance_days),
            amount__gte=transaction.amount - amount_tolerance,
            amount__lte=transaction.amount + amount_tolerance,
        ).select_related('invoice')
        
        matches = []
        for receipt in receipts:
            confidence = 0.0
            
            # Exact amount match
            if receipt.amount == transaction.amount:
                confidence += 0.5
            else:
                # Partial credit for close amount
                diff_pct = abs(receipt.amount - transaction.amount) / transaction.amount
                confidence += 0.5 * (1 - diff_pct)
            
            # Reference match (including schedule line_ref)
            if transaction.reference and receipt.payment_reference:
                if transaction.reference in receipt.payment_reference:
                    confidence += 0.3
                # Hard bonus for exact line_ref match
                if transaction.reference == receipt.payment_reference:
                    confidence += 0.2
            
            # Timing proximity
            days_diff = abs((receipt.receipt_date - transaction.transaction_date.date()).days)
            if days_diff == 0:
                confidence += 0.2
            elif days_diff <= 1:
                confidence += 0.1
            
            matches.append({
                'receipt': receipt,
                'confidence': min(confidence, 1.0),
                'amount_difference': abs(receipt.amount - transaction.amount),
                'days_difference': days_diff,
            })
        
        # Sort by confidence descending
        matches.sort(key=lambda x: x['confidence'], reverse=True)
        
        return matches[:10]  # Top 10 matches





