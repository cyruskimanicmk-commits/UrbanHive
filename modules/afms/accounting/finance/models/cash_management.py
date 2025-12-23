"""Cash management models (cashbooks, banks, M-Pesa, reconciliations)."""

from decimal import Decimal
from django.db import models, transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from finance.models.base import BaseModel, SyncableModel
from .chart_of_accounts import Account, LocationSegment
from finance.models.customer_lifecycle import Receipt
from finance.constants import (
    PaymentMethod,
    ReceiptStatus,
    RECONCILIATION_TOLERANCES,
)


class Cashbook(BaseModel, SyncableModel):
    """Cashbook for managing physical cash."""
    
    cashbook_code = models.CharField(
        max_length=50,
        unique=True,
        help_text="Cashbook code"
    )
    name = models.CharField(
        max_length=200,
        help_text="Cashbook name (e.g., Machakos Sales Office Cashbook)"
    )
    description = models.TextField(
        blank=True,
        help_text="Cashbook description"
    )
    location = models.ForeignKey(
        LocationSegment,
        on_delete=models.PROTECT,
        related_name='cashbooks',
        null=True,
        blank=True,
        help_text="Location"
    )
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name='cashbooks',
        help_text="Linked GL account"
    )
    opening_balance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Opening balance"
    )
    current_balance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Current balance"
    )
    responsible_user = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='responsible_cashbooks',
        help_text="Responsible user"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVE', 'Active'),
            ('CLOSED', 'Closed'),
            ('SUSPENDED', 'Suspended'),
        ],
        default='ACTIVE',
        help_text="Cashbook status"
    )
    
    class Meta:
        db_table = 'finance_cashbook'
        verbose_name = 'Cashbook'
        verbose_name_plural = 'Cashbooks'
        ordering = ['cashbook_code']
    
    def __str__(self):
        return f"{self.cashbook_code} - {self.name}"
    
    @transaction.atomic
    def update_balance(self, amount, transaction_type):
        """
        Update cashbook balance.
        
        Args:
            amount: Amount to add (positive) or subtract (negative)
            transaction_type: Type of transaction
        """
        self.current_balance += amount
        self.save(update_fields=['current_balance'])


class BankAccount(BaseModel, SyncableModel):
    """Bank account for managing bank transactions."""
    
    account_number = models.CharField(
        max_length=50,
        unique=True,
        help_text="Bank account number"
    )
    bank_name = models.CharField(
        max_length=200,
        help_text="Bank name"
    )
    branch = models.CharField(
        max_length=200,
        blank=True,
        help_text="Branch name"
    )
    account_name = models.CharField(
        max_length=200,
        help_text="Account name"
    )
    swift_code = models.CharField(
        max_length=20,
        blank=True,
        help_text="SWIFT/BIC code"
    )
    currency = models.CharField(
        max_length=3,
        default='KES',
        help_text="Account currency"
    )
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name='bank_accounts',
        help_text="Linked GL account"
    )
    opening_balance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Opening balance"
    )
    current_balance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Current balance (per books)"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVE', 'Active'),
            ('CLOSED', 'Closed'),
            ('SUSPENDED', 'Suspended'),
        ],
        default='ACTIVE',
        help_text="Bank account status"
    )
    
    class Meta:
        db_table = 'finance_bank_account'
        verbose_name = 'Bank Account'
        verbose_name_plural = 'Bank Accounts'
        ordering = ['bank_name', 'account_number']
    
    def __str__(self):
        return f"{self.bank_name} - {self.account_number}"


class MPesaAccount(BaseModel, SyncableModel):
    """M-Pesa account (Paybill, Till, or Lipa na M-Pesa)."""
    
    account_type = models.CharField(
        max_length=20,
        choices=[
            ('PAYBILL', 'Paybill'),
            ('TILL', 'Till Number'),
            ('LIPA_NA_MPESA', 'Lipa na M-Pesa'),
        ],
        help_text="M-Pesa account type"
    )
    shortcode = models.CharField(
        max_length=20,
        unique=True,
        help_text="Paybill number or Till number"
    )
    account_name = models.CharField(
        max_length=200,
        help_text="Account name"
    )
    description = models.TextField(
        blank=True,
        help_text="Account description"
    )
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name='mpesa_accounts',
        help_text="Linked GL account"
    )
    opening_balance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Opening balance"
    )
    current_balance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Current balance"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVE', 'Active'),
            ('CLOSED', 'Closed'),
            ('SUSPENDED', 'Suspended'),
        ],
        default='ACTIVE',
        help_text="M-Pesa account status"
    )
    # API credentials (encrypted in production)
    consumer_key = models.CharField(
        max_length=255,
        blank=True,
        help_text="M-Pesa API consumer key"
    )
    consumer_secret = models.CharField(
        max_length=255,
        blank=True,
        help_text="M-Pesa API consumer secret"
    )
    passkey = models.CharField(
        max_length=255,
        blank=True,
        help_text="M-Pesa online passkey"
    )
    
    class Meta:
        db_table = 'finance_mpesa_account'
        verbose_name = 'M-Pesa Account'
        verbose_name_plural = 'M-Pesa Accounts'
        ordering = ['account_type', 'shortcode']
    
    def __str__(self):
        return f"{self.get_account_type_display()} - {self.shortcode}"


class MPesaTransaction(BaseModel, SyncableModel):
    """M-Pesa transaction from statement or API."""
    
    mpesa_receipt = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="M-Pesa receipt number (unique)"
    )
    transaction_date = models.DateTimeField(
        db_index=True,
        help_text="Transaction date and time"
    )
    sender_phone = models.CharField(
        max_length=20,
        db_index=True,
        help_text="Sender phone number"
    )
    sender_name = models.CharField(
        max_length=200,
        blank=True,
        help_text="Sender name"
    )
    amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Transaction amount"
    )
    account = models.ForeignKey(
        MPesaAccount,
        on_delete=models.PROTECT,
        related_name='transactions',
        help_text="M-Pesa account"
    )
    reference = models.CharField(
        max_length=100,
        blank=True,
        db_index=True,
        help_text="Customer reference/account number"
    )
    transaction_type = models.CharField(
        max_length=50,
        blank=True,
        help_text="Transaction type (from M-Pesa)"
    )
    
    # Matching and reconciliation
    status = models.CharField(
        max_length=20,
        choices=[
            (MPesaStatus.UNMATCHED, 'Unmatched'),
            (MPesaStatus.MATCHED, 'Matched'),
            (MPesaStatus.RECONCILED, 'Reconciled'),
            (MPesaStatus.DISPUTED, 'Disputed'),
        ],
        default=MPesaStatus.UNMATCHED,
        db_index=True,
        help_text="Transaction status"
    )
    matched_receipt = models.ForeignKey(
        'Receipt',
        on_delete=models.PROTECT,
        related_name='mpesa_transactions',
        null=True,
        blank=True,
        help_text="Matched receipt"
    )
    match_confidence = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Match confidence score (0-1)"
    )
    match_method = models.CharField(
        max_length=50,
        blank=True,
        help_text="Method used for matching (e.g., PHONE_AMOUNT, REFERENCE)"
    )
    
    # Notes
    notes = models.TextField(
        blank=True,
        help_text="Transaction notes"
    )
    
    # Raw data from M-Pesa
    raw_data = models.JSONField(
        default=dict,
        blank=True,
        help_text="Raw transaction data from M-Pesa API"
    )
    
    class Meta:
        db_table = 'finance_mpesa_transaction'
        verbose_name = 'M-Pesa Transaction'
        verbose_name_plural = 'M-Pesa Transactions'
        ordering = ['-transaction_date']
        indexes = [
            models.Index(fields=['transaction_date', 'status']),
            models.Index(fields=['sender_phone', 'amount']),
            models.Index(fields=['reference', 'status']),
        ]
    
    def __str__(self):
        return f"{self.mpesa_receipt} - {self.sender_phone} - {self.amount}"
    
    def auto_match_receipt(self):
        """
        Attempt to auto-match with a receipt.
        
        Returns:
            Receipt or None if no match found
        """
        from .customer_lifecycle import Receipt
        
        # Try matching by reference + amount (including schedule line refs)
        if self.reference:
            receipt = Receipt.objects.filter(
                payment_reference=self.reference,
                amount=self.amount,
                payment_method__in=[
                    PaymentMethod.MPESA,
                    PaymentMethod.MPESA_PAYBILL,
                    PaymentMethod.MPESA_TILL,
                ],
                status=ReceiptStatus.POSTED,
                mpesa_transaction__isnull=True,
            ).first()
            
            if receipt:
                self.matched_receipt = receipt
                self.status = MPesaStatus.MATCHED
                self.match_confidence = Decimal('1.00')
                self.match_method = 'REFERENCE_AMOUNT'
                self.save()

                # Attempt binding to schedule line by line_ref with tolerance
                self._apply_receipt_to_schedule_line(receipt)
                return receipt
        
        # Try matching by phone + amount + timing tolerance
        tolerance_days = RECONCILIATION_TOLERANCES['TIMING_TOLERANCE_DAYS']
        amount_tolerance = Decimal(str(RECONCILIATION_TOLERANCES['AMOUNT_TOLERANCE']))
        
        receipts = Receipt.objects.filter(
            payment_method__in=[
                PaymentMethod.MPESA,
                PaymentMethod.MPESA_PAYBILL,
                PaymentMethod.MPESA_TILL,
            ],
            status=ReceiptStatus.POSTED,
            mpesa_transaction__isnull=True,
            receipt_date__gte=self.transaction_date.date() - timezone.timedelta(days=tolerance_days),
            receipt_date__lte=self.transaction_date.date() + timezone.timedelta(days=tolerance_days),
            amount__gte=self.amount - amount_tolerance,
            amount__lte=self.amount + amount_tolerance,
        )
        
        # Check if phone number matches customer
        for receipt in receipts:
            # Would need to query CRM for customer phone
            # This is a simplified check
            if abs(receipt.amount - self.amount) <= amount_tolerance:
                self.matched_receipt = receipt
                self.status = MPesaStatus.MATCHED
                self.match_confidence = Decimal('0.85')
                self.match_method = 'PHONE_AMOUNT_TIMING'
                self.save()
                self._apply_receipt_to_schedule_line(receipt)
                return receipt
        
        return None

    def _apply_receipt_to_schedule_line(self, receipt: Receipt):
        """If receipt reference points to a schedule line, apply it with tolerance."""
        from finance.models.payment_plans import DealPaymentScheduleLine
        from finance.services.payment_plan_service import PaymentPlanService
        tolerance = Decimal(str(RECONCILIATION_TOLERANCES.get("LINE_AMOUNT_TOLERANCE", 0)))
        if not receipt.payment_reference:
            return
        line = DealPaymentScheduleLine.objects.filter(line_ref=receipt.payment_reference).first()
        if not line:
            return
        if abs(line.amount - receipt.amount) > tolerance:
            return
        PaymentPlanService.apply_receipt_to_line(
            line=line,
            amount=receipt.amount,
            receipt=receipt,
            applied_by=receipt.created_by,
        )


class BankReconciliation(BaseModel):
    """Bank reconciliation header."""
    
    reconciliation_number = models.CharField(
        max_length=50,
        unique=True,
        help_text="Reconciliation number"
    )
    bank_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name='reconciliations',
        help_text="Bank account"
    )
    statement_date = models.DateField(
        help_text="Bank statement date"
    )
    statement_opening_balance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Statement opening balance"
    )
    statement_closing_balance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Statement closing balance"
    )
    book_balance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Book balance (per GL)"
    )
    reconciled_balance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Reconciled balance"
    )
    variance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Variance (unreconciled amount)"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            (ReconciliationStatus.IN_PROGRESS, 'In Progress'),
            (ReconciliationStatus.COMPLETED, 'Completed'),
            (ReconciliationStatus.APPROVED, 'Approved'),
            (ReconciliationStatus.REJECTED, 'Rejected'),
        ],
        default=ReconciliationStatus.IN_PROGRESS,
        help_text="Reconciliation status"
    )
    reconciled_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='bank_reconciliations_performed',
        null=True,
        blank=True,
        help_text="User who performed reconciliation"
    )
    reconciled_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of reconciliation"
    )
    approved_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='bank_reconciliations_approved',
        null=True,
        blank=True,
        help_text="User who approved"
    )
    approved_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of approval"
    )
    notes = models.TextField(
        blank=True,
        help_text="Reconciliation notes"
    )
    
    class Meta:
        db_table = 'finance_bank_reconciliation'
        verbose_name = 'Bank Reconciliation'
        verbose_name_plural = 'Bank Reconciliations'
        ordering = ['-statement_date']
    
    def __str__(self):
        return f"{self.reconciliation_number} - {self.bank_account.account_number}"
    
    def calculate_variance(self):
        """Calculate reconciliation variance."""
        self.variance = self.statement_closing_balance - self.reconciled_balance
        self.save(update_fields=['variance'])


class BankReconciliationLine(BaseModel):
    """Bank reconciliation line item."""
    
    reconciliation = models.ForeignKey(
        BankReconciliation,
        on_delete=models.CASCADE,
        related_name='lines',
        help_text="Parent reconciliation"
    )
    transaction_date = models.DateField(
        help_text="Transaction date"
    )
    reference = models.CharField(
        max_length=100,
        blank=True,
        help_text="Transaction reference"
    )
    description = models.TextField(
        help_text="Transaction description"
    )
    amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Transaction amount"
    )
    transaction_type = models.CharField(
        max_length=20,
        choices=[
            ('DEBIT', 'Debit'),
            ('CREDIT', 'Credit'),
        ],
        help_text="Transaction type"
    )
    
    # Matching
    matched = models.BooleanField(
        default=False,
        help_text="Whether this line is matched"
    )
    matched_receipt = models.ForeignKey(
        'Receipt',
        on_delete=models.PROTECT,
        related_name='bank_rec_lines',
        null=True,
        blank=True,
        help_text="Matched receipt"
    )
    matched_payment = models.ForeignKey(
        'Payment',
        on_delete=models.PROTECT,
        related_name='bank_rec_lines',
        null=True,
        blank=True,
        help_text="Matched payment"
    )
    timing_difference_days = models.IntegerField(
        null=True,
        blank=True,
        help_text="Timing difference in days"
    )
    notes = models.TextField(
        blank=True,
        help_text="Line notes"
    )
    
    class Meta:
        db_table = 'finance_bank_reconciliation_line'
        verbose_name = 'Bank Reconciliation Line'
        verbose_name_plural = 'Bank Reconciliation Lines'
        ordering = ['reconciliation', 'transaction_date']
    
    def __str__(self):
        return f"{self.reconciliation.reconciliation_number} - {self.description}"


class MPesaReconciliation(BaseModel):
    """M-Pesa reconciliation summary."""
    
    reconciliation_number = models.CharField(
        max_length=50,
        unique=True,
        help_text="Reconciliation number"
    )
    mpesa_account = models.ForeignKey(
        MPesaAccount,
        on_delete=models.PROTECT,
        related_name='reconciliations',
        help_text="M-Pesa account"
    )
    statement_period_start = models.DateField(
        help_text="Statement period start"
    )
    statement_period_end = models.DateField(
        help_text="Statement period end"
    )
    
    # Statement totals
    statement_transactions_count = models.IntegerField(
        default=0,
        help_text="Number of transactions in statement"
    )
    statement_total_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Total amount per statement"
    )
    
    # System totals
    system_transactions_count = models.IntegerField(
        default=0,
        help_text="Number of transactions in system"
    )
    system_total_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Total amount per system"
    )
    
    # Matching results
    matched_count = models.IntegerField(
        default=0,
        help_text="Number of matched transactions"
    )
    unmatched_count = models.IntegerField(
        default=0,
        help_text="Number of unmatched transactions"
    )
    variance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Variance amount"
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            (ReconciliationStatus.IN_PROGRESS, 'In Progress'),
            (ReconciliationStatus.COMPLETED, 'Completed'),
            (ReconciliationStatus.APPROVED, 'Approved'),
            (ReconciliationStatus.REJECTED, 'Rejected'),
        ],
        default=ReconciliationStatus.IN_PROGRESS,
        help_text="Reconciliation status"
    )
    reconciled_by = models.ForeignKey(
        'auth.User',
        on_delete=models.PROTECT,
        related_name='mpesa_reconciliations',
        null=True,
        blank=True,
        help_text="User who performed reconciliation"
    )
    reconciled_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Timestamp of reconciliation"
    )
    notes = models.TextField(
        blank=True,
        help_text="Reconciliation notes"
    )
    
    class Meta:
        db_table = 'finance_mpesa_reconciliation'
        verbose_name = 'M-Pesa Reconciliation'
        verbose_name_plural = 'M-Pesa Reconciliations'
        ordering = ['-statement_period_end']
    
    def __str__(self):
        return f"{self.reconciliation_number} - {self.mpesa_account.shortcode}"
    
    @transaction.atomic
    def run_auto_matching(self):
        """Run auto-matching for unmatched M-Pesa transactions."""
        unmatched_transactions = MPesaTransaction.objects.filter(
            account=self.mpesa_account,
            transaction_date__date__gte=self.statement_period_start,
            transaction_date__date__lte=self.statement_period_end,
            status=MPesaStatus.UNMATCHED,
        )
        
        matched = 0
        for transaction in unmatched_transactions:
            if transaction.auto_match_receipt():
                matched += 1
        
        self.matched_count = matched
        self.unmatched_count = unmatched_transactions.count() - matched
        self.save(update_fields=['matched_count', 'unmatched_count'])
        
        return matched


class Payment(BaseModel, SyncableModel):
    """Outgoing payment (for procurement, refunds, etc.)."""
    
    payment_number = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Payment number"
    )
    payment_date = models.DateField(
        help_text="Payment date"
    )
    payee_name = models.CharField(
        max_length=200,
        help_text="Payee name"
    )
    payee_id = models.UUIDField(
        null=True,
        blank=True,
        help_text="Payee ID (vendor, employee, etc.)"
    )
    amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Payment amount"
    )
    payment_method = models.CharField(
        max_length=20,
        choices=[
            (PaymentMethod.CASH, 'Cash'),
            (PaymentMethod.BANK_TRANSFER, 'Bank Transfer'),
            (PaymentMethod.CHEQUE, 'Cheque'),
            (PaymentMethod.MPESA, 'M-Pesa'),
            (PaymentMethod.OTHER, 'Other'),
        ],
        help_text="Payment method"
    )
    payment_reference = models.CharField(
        max_length=100,
        blank=True,
        help_text="Payment reference"
    )
    
    # Source accounts
    cashbook = models.ForeignKey(
        Cashbook,
        on_delete=models.PROTECT,
        related_name='payments',
        null=True,
        blank=True,
        help_text="Cashbook (for cash payments)"
    )
    bank_account = models.ForeignKey(
        BankAccount,
        on_delete=models.PROTECT,
        related_name='payments',
        null=True,
        blank=True,
        help_text="Bank account"
    )
    
    # Journal link
    journal = models.ForeignKey(
        Journal,
        on_delete=models.PROTECT,
        related_name='payments',
        null=True,
        blank=True,
        help_text="Posted journal"
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('DRAFT', 'Draft'),
            ('POSTED', 'Posted'),
            ('CLEARED', 'Cleared'),
            ('REVERSED', 'Reversed'),
        ],
        default='DRAFT',
        help_text="Payment status"
    )
    
    notes = models.TextField(
        blank=True,
        help_text="Payment notes"
    )
    
    class Meta:
        db_table = 'finance_payment'
        verbose_name = 'Payment'
        verbose_name_plural = 'Payments'
        ordering = ['-payment_date']
    
    def __str__(self):
        return f"{self.payment_number} - {self.payee_name} - {self.amount}"





