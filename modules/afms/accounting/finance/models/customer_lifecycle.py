"""Customer lifecycle models (quotations, invoices, receipts, etc.)."""

from decimal import Decimal
from django.db import models, transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from .base import BaseModel, SyncableModel, ApprovalRequiredMixin, DocumentAttachmentMixin
from .chart_of_accounts import Account
from .journal import Journal
from finance.constants import (
    InvoiceStatus,
    ReceiptStatus,
    PaymentMethod,
    DocumentType,
    TAX_RATES,
    RECONCILIATION_TOLERANCES,
)


class Quotation(BaseModel, SyncableModel):
    """Quotation for land purchase."""
    
    quotation_number = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Quotation number (auto-generated)"
    )
    quotation_date = models.DateField(
        help_text="Quotation date"
    )
    
    # Customer and property
    customer_id = models.UUIDField(
        db_index=True,
        help_text="Customer ID from CRM"
    )
    customer_name = models.CharField(
        max_length=200,
        help_text="Customer name"
    )
    parcel_id = models.UUIDField(
        null=True,
        blank=True,
        help_text="Parcel ID from inventory"
    )
    plot_id = models.UUIDField(
        null=True,
        blank=True,
        help_text="Plot ID from inventory"
    )
    property_description = models.TextField(
        help_text="Property description"
    )
    
    # Pricing
    list_price = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Original list price"
    )
    discount_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Discount percentage"
    )
    discount_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Discount amount"
    )
    final_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Final quoted amount"
    )
    
    # Validity and sales info
    valid_until = models.DateField(
        help_text="Quotation valid until"
    )
    sales_agent_id = models.UUIDField(
        null=True,
        blank=True,
        help_text="Sales agent ID"
    )
    sales_agent_name = models.CharField(
        max_length=200,
        blank=True,
        help_text="Sales agent name"
    )
    channel = models.CharField(
        max_length=50,
        blank=True,
        help_text="Sales channel"
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('DRAFT', 'Draft'),
            ('SENT', 'Sent'),
            ('ACCEPTED', 'Accepted'),
            ('EXPIRED', 'Expired'),
            ('CONVERTED', 'Converted to Invoice'),
            ('CANCELLED', 'Cancelled'),
        ],
        default='DRAFT',
        db_index=True,
        help_text="Quotation status"
    )
    
    # Notes
    terms_and_conditions = models.TextField(
        blank=True,
        help_text="Terms and conditions"
    )
    notes = models.TextField(
        blank=True,
        help_text="Additional notes"
    )
    
    class Meta:
        db_table = 'finance_quotation'
        verbose_name = 'Quotation'
        verbose_name_plural = 'Quotations'
        ordering = ['-quotation_date', '-quotation_number']
        indexes = [
            models.Index(fields=['quotation_date', 'status']),
            models.Index(fields=['customer_id', 'status']),
        ]
    
    def __str__(self):
        return f"{self.quotation_number} - {self.customer_name}"
    
    def save(self, *args, **kwargs):
        """Generate quotation number if not set."""
        if not self.quotation_number:
            self.quotation_number = self._generate_number()
        
        # Calculate final amount
        if self.discount_percentage > 0:
            self.discount_amount = self.list_price * (self.discount_percentage / 100)
        self.final_amount = self.list_price - self.discount_amount
        
        super().save(*args, **kwargs)
    
    def _generate_number(self):
        """Generate unique quotation number."""
        from django.db.models import Max
        year = timezone.now().year
        prefix = f"QTN-{year}-"
        last = Quotation.objects.filter(
            quotation_number__startswith=prefix
        ).aggregate(max_num=Max('quotation_number'))
        
        if last['max_num']:
            last_num = int(last['max_num'].split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        return f"{prefix}{new_num:05d}"


class ProFormaInvoice(BaseModel, SyncableModel):
    """Pro forma invoice (non-statutory)."""
    
    proforma_number = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Pro forma invoice number"
    )
    proforma_date = models.DateField(
        help_text="Pro forma date"
    )
    
    # Links
    quotation = models.ForeignKey(
        Quotation,
        on_delete=models.PROTECT,
        related_name='proforma_invoices',
        null=True,
        blank=True,
        help_text="Related quotation"
    )
    customer_id = models.UUIDField(
        db_index=True,
        help_text="Customer ID"
    )
    customer_name = models.CharField(
        max_length=200,
        help_text="Customer name"
    )
    parcel_id = models.UUIDField(
        null=True,
        blank=True,
        help_text="Parcel ID"
    )
    plot_id = models.UUIDField(
        null=True,
        blank=True,
        help_text="Plot ID"
    )
    
    # Amounts
    amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Pro forma amount"
    )
    valid_until = models.DateField(
        help_text="Valid until date"
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            ('DRAFT', 'Draft'),
            ('SENT', 'Sent'),
            ('ACCEPTED', 'Accepted'),
            ('EXPIRED', 'Expired'),
            ('CONVERTED', 'Converted'),
            ('CANCELLED', 'Cancelled'),
        ],
        default='DRAFT',
        help_text="Pro forma status"
    )
    
    class Meta:
        db_table = 'finance_proforma_invoice'
        verbose_name = 'Pro Forma Invoice'
        verbose_name_plural = 'Pro Forma Invoices'
        ordering = ['-proforma_date']
    
    def __str__(self):
        return f"{self.proforma_number} - {self.customer_name}"


class TaxInvoice(BaseModel, SyncableModel, DocumentAttachmentMixin):
    """Tax invoice (statutory document)."""
    
    invoice_number = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Tax invoice number (statutory format)"
    )
    invoice_date = models.DateField(
        db_index=True,
        help_text="Invoice date"
    )
    
    # Links
    quotation = models.ForeignKey(
        Quotation,
        on_delete=models.PROTECT,
        related_name='tax_invoices',
        null=True,
        blank=True,
        help_text="Related quotation"
    )
    proforma = models.ForeignKey(
        ProFormaInvoice,
        on_delete=models.PROTECT,
        related_name='tax_invoices',
        null=True,
        blank=True,
        help_text="Related pro forma"
    )
    
    # Customer and property
    customer_id = models.UUIDField(
        db_index=True,
        help_text="Customer ID"
    )
    customer_name = models.CharField(
        max_length=200,
        help_text="Customer name"
    )
    customer_pin = models.CharField(
        max_length=20,
        blank=True,
        help_text="Customer KRA PIN"
    )
    parcel_id = models.UUIDField(
        db_index=True,
        null=True,
        blank=True,
        help_text="Parcel ID"
    )
    plot_id = models.UUIDField(
        db_index=True,
        null=True,
        blank=True,
        help_text="Plot ID"
    )
    property_description = models.TextField(
        help_text="Property description"
    )
    
    # Amounts
    subtotal = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Subtotal before tax"
    )
    vat_applicable = models.BooleanField(
        default=False,
        help_text="Whether VAT is applicable"
    )
    vat_rate = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        default=Decimal(str(TAX_RATES['VAT_STANDARD'])),
        help_text="VAT rate (e.g., 0.16 for 16%)"
    )
    vat_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="VAT amount"
    )
    stamp_duty = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Stamp duty amount"
    )
    total_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Total invoice amount"
    )
    amount_paid = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Amount paid so far"
    )
    balance_due = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Balance due"
    )
    
    # Payment terms
    payment_terms = models.CharField(
        max_length=50,
        choices=[
            ('FULL', 'Full Payment'),
            ('INSTALLMENT', 'Installment'),
            ('DEPOSIT_BALANCE', 'Deposit + Balance'),
        ],
        default='FULL',
        help_text="Payment terms"
    )
    due_date = models.DateField(
        null=True,
        blank=True,
        help_text="Due date for full payment"
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            (InvoiceStatus.DRAFT, 'Draft'),
            (InvoiceStatus.ISSUED, 'Issued'),
            (InvoiceStatus.PARTIALLY_PAID, 'Partially Paid'),
            (InvoiceStatus.FULLY_PAID, 'Fully Paid'),
            (InvoiceStatus.OVERDUE, 'Overdue'),
            (InvoiceStatus.CANCELLED, 'Cancelled'),
            (InvoiceStatus.CREDITED, 'Credited'),
        ],
        default=InvoiceStatus.DRAFT,
        db_index=True,
        help_text="Invoice status"
    )
    
    # Journal link
    journal = models.ForeignKey(
        Journal,
        on_delete=models.PROTECT,
        related_name='tax_invoices',
        null=True,
        blank=True,
        help_text="Posted journal"
    )
    
    # Sales agent
    sales_agent_id = models.UUIDField(
        null=True,
        blank=True,
        help_text="Sales agent ID"
    )
    sales_agent_name = models.CharField(
        max_length=200,
        blank=True,
        help_text="Sales agent name"
    )
    
    class Meta:
        db_table = 'finance_tax_invoice'
        verbose_name = 'Tax Invoice'
        verbose_name_plural = 'Tax Invoices'
        ordering = ['-invoice_date', '-invoice_number']
        indexes = [
            models.Index(fields=['invoice_date', 'status']),
            models.Index(fields=['customer_id', 'status']),
            models.Index(fields=['due_date', 'status']),
        ]
    
    def __str__(self):
        return f"{self.invoice_number} - {self.customer_name}"
    
    def save(self, *args, **kwargs):
        """Calculate amounts and generate invoice number."""
        if not self.invoice_number:
            self.invoice_number = self._generate_number()
        
        # Calculate VAT
        if self.vat_applicable:
            self.vat_amount = self.subtotal * self.vat_rate
        else:
            self.vat_amount = 0
        
        # Calculate total
        self.total_amount = self.subtotal + self.vat_amount + self.stamp_duty
        
        # Calculate balance
        self.balance_due = self.total_amount - self.amount_paid
        
        # Update status based on payment
        if self.amount_paid == 0 and self.status == InvoiceStatus.ISSUED:
            if self.due_date and self.due_date < timezone.now().date():
                self.status = InvoiceStatus.OVERDUE
        elif self.amount_paid > 0 and self.amount_paid < self.total_amount:
            self.status = InvoiceStatus.PARTIALLY_PAID
        elif self.amount_paid >= self.total_amount:
            self.status = InvoiceStatus.FULLY_PAID
        
        super().save(*args, **kwargs)
    
    def _generate_number(self):
        """Generate unique invoice number."""
        from django.db.models import Max
        year = timezone.now().year
        prefix = f"INV-{year}-"
        last = TaxInvoice.objects.filter(
            invoice_number__startswith=prefix
        ).aggregate(max_num=Max('invoice_number'))
        
        if last['max_num']:
            last_num = int(last['max_num'].split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        return f"{prefix}{new_num:05d}"
    
    def get_required_document_types(self):
        """Get required document types for tax invoice."""
        return {
            DocumentType.CONTRACT,
            DocumentType.INVOICE,
        }
    
    @transaction.atomic
    def apply_payment(self, amount):
        """
        Apply payment to this invoice.
        
        Args:
            amount: Payment amount to apply
        """
        if amount <= 0:
            raise ValidationError("Payment amount must be positive")
        
        if self.amount_paid + amount > self.total_amount:
            raise ValidationError("Payment exceeds invoice balance")
        
        self.amount_paid += amount
        self.save()


class Receipt(BaseModel, SyncableModel, DocumentAttachmentMixin):
    """Payment receipt."""
    
    receipt_number = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Receipt number"
    )
    receipt_date = models.DateField(
        db_index=True,
        help_text="Receipt date"
    )
    
    # Customer and invoice
    customer_id = models.UUIDField(
        db_index=True,
        help_text="Customer ID"
    )
    customer_name = models.CharField(
        max_length=200,
        help_text="Customer name"
    )
    invoice = models.ForeignKey(
        TaxInvoice,
        on_delete=models.PROTECT,
        related_name='receipts',
        null=True,
        blank=True,
        help_text="Related invoice"
    )
    
    # Payment details
    payment_method = models.CharField(
        max_length=20,
        choices=[
            (PaymentMethod.CASH, 'Cash'),
            (PaymentMethod.BANK_TRANSFER, 'Bank Transfer'),
            (PaymentMethod.CHEQUE, 'Cheque'),
            (PaymentMethod.MPESA, 'M-Pesa'),
            (PaymentMethod.MPESA_PAYBILL, 'M-Pesa Paybill'),
            (PaymentMethod.MPESA_TILL, 'M-Pesa Till'),
            (PaymentMethod.CARD, 'Card'),
            (PaymentMethod.OTHER, 'Other'),
        ],
        help_text="Payment method"
    )
    payment_reference = models.CharField(
        max_length=100,
        blank=True,
        help_text="Payment reference (transaction ID, cheque number, etc.)"
    )
    amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Receipt amount"
    )
    
    # Cash/Bank tracking
    cashbook = models.ForeignKey(
        'Cashbook',
        on_delete=models.PROTECT,
        related_name='receipts',
        null=True,
        blank=True,
        help_text="Cashbook (for cash payments)"
    )
    bank_account = models.ForeignKey(
        'BankAccount',
        on_delete=models.PROTECT,
        related_name='receipts',
        null=True,
        blank=True,
        help_text="Bank account (for bank transfers)"
    )
    mpesa_transaction = models.ForeignKey(
        'MPesaTransaction',
        on_delete=models.PROTECT,
        related_name='receipts',
        null=True,
        blank=True,
        help_text="M-Pesa transaction"
    )
    
    # Journal link
    journal = models.ForeignKey(
        Journal,
        on_delete=models.PROTECT,
        related_name='receipts',
        null=True,
        blank=True,
        help_text="Posted journal"
    )
    
    # Status
    status = models.CharField(
        max_length=20,
        choices=[
            (ReceiptStatus.DRAFT, 'Draft'),
            (ReceiptStatus.POSTED, 'Posted'),
            (ReceiptStatus.RECONCILED, 'Reconciled'),
            (ReceiptStatus.REVERSED, 'Reversed'),
        ],
        default=ReceiptStatus.DRAFT,
        db_index=True,
        help_text="Receipt status"
    )
    
    # Notes
    notes = models.TextField(
        blank=True,
        help_text="Receipt notes"
    )
    
    class Meta:
        db_table = 'finance_receipt'
        verbose_name = 'Receipt'
        verbose_name_plural = 'Receipts'
        ordering = ['-receipt_date', '-receipt_number']
        indexes = [
            models.Index(fields=['receipt_date', 'status']),
            models.Index(fields=['customer_id', 'status']),
            models.Index(fields=['payment_reference']),
        ]
    
    def __str__(self):
        return f"{self.receipt_number} - {self.customer_name} - {self.amount}"
    
    def save(self, *args, **kwargs):
        """Generate receipt number if not set."""
        if not self.receipt_number:
            self.receipt_number = self._generate_number()
        super().save(*args, **kwargs)
    
    def _generate_number(self):
        """Generate unique receipt number."""
        from django.db.models import Max
        year = timezone.now().year
        prefix = f"RCT-{year}-"
        last = Receipt.objects.filter(
            receipt_number__startswith=prefix
        ).aggregate(max_num=Max('receipt_number'))
        
        if last['max_num']:
            last_num = int(last['max_num'].split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        return f"{prefix}{new_num:05d}"
    
    def get_required_document_types(self):
        """Get required document types for receipt."""
        if self.payment_method == PaymentMethod.BANK_TRANSFER:
            return {DocumentType.BANK_SLIP, DocumentType.RECEIPT}
        elif self.payment_method in [PaymentMethod.MPESA, PaymentMethod.MPESA_PAYBILL, PaymentMethod.MPESA_TILL]:
            return {DocumentType.MPESA_STATEMENT, DocumentType.RECEIPT}
        else:
            return {DocumentType.RECEIPT}


class ReceiptApplication(BaseModel):
    """Application of a receipt to a specific schedule line."""

    receipt = models.ForeignKey(
        Receipt,
        on_delete=models.CASCADE,
        related_name="applications",
        help_text="Receipt being applied",
    )
    schedule_line = models.ForeignKey(
        "payment_plans.DealPaymentScheduleLine",
        on_delete=models.PROTECT,
        related_name="receipt_applications",
        help_text="Schedule line receiving the payment",
    )
    applied_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Amount applied to this line",
    )
    applied_by = models.ForeignKey(
        "auth.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="applied_receipts",
        help_text="User who applied the receipt",
    )

    class Meta:
        db_table = "finance_receipt_application"
        indexes = [
            models.Index(fields=["schedule_line"]),
        ]
        unique_together = [["receipt", "schedule_line"]]

    def __str__(self):
        return f"{self.receipt.receipt_number} -> {self.schedule_line.line_ref} ({self.applied_amount})"


class InstallmentSchedule(BaseModel):
    """Installment payment schedule."""
    
    invoice = models.ForeignKey(
        TaxInvoice,
        on_delete=models.CASCADE,
        related_name='installments',
        help_text="Related invoice"
    )
    installment_number = models.IntegerField(
        help_text="Installment number"
    )
    due_date = models.DateField(
        db_index=True,
        help_text="Due date"
    )
    principal_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Principal amount"
    )
    interest_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Interest amount"
    )
    total_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Total installment amount"
    )
    paid_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Amount paid"
    )
    balance = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Balance remaining"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'Pending'),
            ('PAID', 'Paid'),
            ('OVERDUE', 'Overdue'),
            ('WAIVED', 'Waived'),
        ],
        default='PENDING',
        db_index=True,
        help_text="Installment status"
    )
    paid_date = models.DateField(
        null=True,
        blank=True,
        help_text="Date paid"
    )
    
    class Meta:
        db_table = 'finance_installment_schedule'
        verbose_name = 'Installment Schedule'
        verbose_name_plural = 'Installment Schedules'
        ordering = ['invoice', 'installment_number']
        unique_together = [['invoice', 'installment_number']]
    
    def __str__(self):
        return f"{self.invoice.invoice_number} - Installment {self.installment_number}"
    
    def save(self, *args, **kwargs):
        """Calculate totals and update status."""
        self.total_amount = self.principal_amount + self.interest_amount
        self.balance = self.total_amount - self.paid_amount
        
        if self.paid_amount >= self.total_amount:
            self.status = 'PAID'
            if not self.paid_date:
                self.paid_date = timezone.now().date()
        elif self.due_date < timezone.now().date() and self.status == 'PENDING':
            self.status = 'OVERDUE'
        
        super().save(*args, **kwargs)


class Arrears(BaseModel, ApprovalRequiredMixin):
    """Arrears and penalties for overdue installments."""
    
    installment = models.ForeignKey(
        InstallmentSchedule,
        on_delete=models.CASCADE,
        related_name='arrears',
        help_text="Related installment"
    )
    days_overdue = models.IntegerField(
        help_text="Number of days overdue"
    )
    penalty_rate = models.DecimalField(
        max_digits=5,
        decimal_places=4,
        help_text="Penalty rate per day/month"
    )
    penalty_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Calculated penalty amount"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('ACTIVE', 'Active'),
            ('WAIVED', 'Waived'),
            ('PAID', 'Paid'),
        ],
        default='ACTIVE',
        help_text="Arrears status"
    )
    waiver_reason_code = models.ForeignKey(
        'ReasonCode',
        on_delete=models.PROTECT,
        related_name='arrears_waivers',
        null=True,
        blank=True,
        help_text="Reason code for waiver"
    )
    
    class Meta:
        db_table = 'finance_arrears'
        verbose_name = 'Arrears'
        verbose_name_plural = 'Arrears'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Arrears for {self.installment} - {self.penalty_amount}"


class CreditNote(BaseModel, SyncableModel, ApprovalRequiredMixin, DocumentAttachmentMixin):
    """Credit note against tax invoice."""
    
    credit_note_number = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Credit note number"
    )
    credit_note_date = models.DateField(
        help_text="Credit note date"
    )
    original_invoice = models.ForeignKey(
        TaxInvoice,
        on_delete=models.PROTECT,
        related_name='credit_notes',
        help_text="Original invoice being credited"
    )
    reason_code = models.ForeignKey(
        'ReasonCode',
        on_delete=models.PROTECT,
        related_name='credit_notes',
        help_text="Reason for credit note"
    )
    amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Credit note amount"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('DRAFT', 'Draft'),
            ('PENDING_APPROVAL', 'Pending Approval'),
            ('APPROVED', 'Approved'),
            ('POSTED', 'Posted'),
            ('APPLIED', 'Applied'),
            ('REJECTED', 'Rejected'),
        ],
        default='DRAFT',
        help_text="Credit note status"
    )
    journal = models.ForeignKey(
        Journal,
        on_delete=models.PROTECT,
        related_name='credit_notes',
        null=True,
        blank=True,
        help_text="Posted journal"
    )
    notes = models.TextField(
        blank=True,
        help_text="Credit note notes"
    )
    
    class Meta:
        db_table = 'finance_credit_note'
        verbose_name = 'Credit Note'
        verbose_name_plural = 'Credit Notes'
        ordering = ['-credit_note_date']
    
    def __str__(self):
        return f"{self.credit_note_number} - {self.amount}"
    
    def save(self, *args, **kwargs):
        """Generate credit note number."""
        if not self.credit_note_number:
            self.credit_note_number = self._generate_number()
        super().save(*args, **kwargs)
    
    def _generate_number(self):
        """Generate unique credit note number."""
        from django.db.models import Max
        year = timezone.now().year
        prefix = f"CN-{year}-"
        last = CreditNote.objects.filter(
            credit_note_number__startswith=prefix
        ).aggregate(max_num=Max('credit_note_number'))
        
        if last['max_num']:
            last_num = int(last['max_num'].split('-')[-1])
            new_num = last_num + 1
        else:
            new_num = 1
        
        return f"{prefix}{new_num:05d}"


class Refund(BaseModel, SyncableModel, ApprovalRequiredMixin):
    """Customer refund."""
    
    refund_number = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,
        help_text="Refund number"
    )
    refund_date = models.DateField(
        help_text="Refund date"
    )
    customer_id = models.UUIDField(
        db_index=True,
        help_text="Customer ID"
    )
    customer_name = models.CharField(
        max_length=200,
        help_text="Customer name"
    )
    credit_note = models.ForeignKey(
        CreditNote,
        on_delete=models.PROTECT,
        related_name='refunds',
        null=True,
        blank=True,
        help_text="Related credit note"
    )
    refund_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Refund amount"
    )
    refund_method = models.CharField(
        max_length=20,
        choices=[
            ('BANK_TRANSFER', 'Bank Transfer'),
            ('CHEQUE', 'Cheque'),
            ('MPESA', 'M-Pesa'),
            ('CASH', 'Cash'),
        ],
        help_text="Refund method"
    )
    refund_reference = models.CharField(
        max_length=100,
        blank=True,
        help_text="Refund reference"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('REQUESTED', 'Requested'),
            ('PENDING_APPROVAL', 'Pending Approval'),
            ('APPROVED', 'Approved'),
            ('PROCESSED', 'Processed'),
            ('REJECTED', 'Rejected'),
        ],
        default='REQUESTED',
        help_text="Refund status"
    )
    journal = models.ForeignKey(
        Journal,
        on_delete=models.PROTECT,
        related_name='refunds',
        null=True,
        blank=True,
        help_text="Posted journal"
    )
    notes = models.TextField(
        blank=True,
        help_text="Refund notes"
    )
    
    class Meta:
        db_table = 'finance_refund'
        verbose_name = 'Refund'
        verbose_name_plural = 'Refunds'
        ordering = ['-refund_date']
    
    def __str__(self):
        return f"{self.refund_number} - {self.customer_name} - {self.refund_amount}"


class ContractMilestone(BaseModel):
    """Contract milestones for payment tracking."""
    
    invoice = models.ForeignKey(
        TaxInvoice,
        on_delete=models.CASCADE,
        related_name='milestones',
        help_text="Related invoice"
    )
    milestone_name = models.CharField(
        max_length=200,
        help_text="Milestone name (e.g., Deposit, Site Visit Fee, Final Payment)"
    )
    milestone_order = models.IntegerField(
        help_text="Order of milestone"
    )
    required_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text="Required percentage of total"
    )
    required_amount = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        help_text="Required amount"
    )
    actual_amount_paid = models.DecimalField(
        max_digits=19,
        decimal_places=4,
        default=0,
        help_text="Actual amount paid"
    )
    completion_date = models.DateField(
        null=True,
        blank=True,
        help_text="Date milestone was completed"
    )
    status = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'Pending'),
            ('IN_PROGRESS', 'In Progress'),
            ('COMPLETED', 'Completed'),
            ('BLOCKED', 'Blocked'),
        ],
        default='PENDING',
        help_text="Milestone status"
    )
    locks_inventory = models.BooleanField(
        default=False,
        help_text="Whether completion locks inventory"
    )
    triggers_title_transfer = models.BooleanField(
        default=False,
        help_text="Whether completion triggers title transfer"
    )
    notes = models.TextField(
        blank=True,
        help_text="Milestone notes"
    )
    
    class Meta:
        db_table = 'finance_contract_milestone'
        verbose_name = 'Contract Milestone'
        verbose_name_plural = 'Contract Milestones'
        ordering = ['invoice', 'milestone_order']
        unique_together = [['invoice', 'milestone_order']]
    
    def __str__(self):
        return f"{self.invoice.invoice_number} - {self.milestone_name}"
    
    def check_completion(self):
        """Check if milestone is completed."""
        if self.actual_amount_paid >= self.required_amount:
            self.status = 'COMPLETED'
            if not self.completion_date:
                self.completion_date = timezone.now().date()
            self.save()
            return True
        return False





