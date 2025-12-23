"""
AFMS Procurement and Payables Models

Implements procurement workflows with Purchase Requests, Purchase Orders,
Goods Received Notes, Supplier Invoices, and Payment Vouchers.
Enforces segregation of duties between request, approval, receipt, and payment.
"""

import uuid
from decimal import Decimal
from datetime import date
from django.db import models
from django.db.models import Sum
from django.core.validators import MinValueValidator
from django.utils import timezone
from django.core.exceptions import ValidationError


class ProcurementStatus(models.TextChoices):
    """Generic procurement document status."""
    DRAFT = "draft", "Draft"
    PENDING_APPROVAL = "pending_approval", "Pending Approval"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"
    CANCELLED = "cancelled", "Cancelled"
    COMPLETED = "completed", "Completed"


class PurchaseRequest(models.Model):
    """
    Purchase Request - initiates procurement.
    
    Segregation: Requester cannot approve their own request.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Identification
    request_number = models.CharField(max_length=50, unique=True, db_index=True)
    
    # Requester
    requester_id = models.UUIDField(db_index=True)
    requester_name = models.CharField(max_length=255)
    department = models.CharField(max_length=100)
    
    # Request details
    title = models.CharField(max_length=255)
    description = models.TextField()
    justification = models.TextField()
    
    # Budget
    estimated_amount = models.DecimalField(
        max_digits=18, decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))]
    )
    currency = models.CharField(max_length=3, default="KES")
    budget_code = models.CharField(max_length=50, blank=True)
    
    # Project/cost center link
    project_id = models.UUIDField(null=True, blank=True)
    cost_center_id = models.UUIDField(null=True, blank=True)
    
    # Dates
    required_by_date = models.DateField(null=True, blank=True)
    
    # Status
    status = models.CharField(
        max_length=20, choices=ProcurementStatus.choices, default=ProcurementStatus.DRAFT
    )
    
    # Approval
    approved_by_id = models.UUIDField(null=True, blank=True)
    approved_by_name = models.CharField(max_length=255, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    approval_notes = models.TextField(blank=True)
    
    # Rejection
    rejected_by_id = models.UUIDField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    
    # Attachments
    attachments = models.JSONField(default=list)
    
    # Period
    accounting_period = models.CharField(max_length=7, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_purchase_requests"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["requester_id"]),
            models.Index(fields=["department"]),
        ]
    
    def __str__(self):
        return f"{self.request_number} - {self.title}"
    
    def save(self, *args, **kwargs):
        if not self.request_number:
            self.request_number = f"PR-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)
    
    def submit_for_approval(self, user_id: str):
        """Submit request for approval."""
        if self.status != ProcurementStatus.DRAFT:
            raise ValidationError("Only draft requests can be submitted")
        self.status = ProcurementStatus.PENDING_APPROVAL
        self.save()
    
    def approve(self, approver_id: str, approver_name: str, notes: str = ""):
        """Approve the request."""
        if self.status != ProcurementStatus.PENDING_APPROVAL:
            raise ValidationError("Request is not pending approval")
        
        if str(approver_id) == str(self.requester_id):
            raise ValidationError("Requester cannot approve their own request (segregation of duties)")
        
        self.status = ProcurementStatus.APPROVED
        self.approved_by_id = approver_id
        self.approved_by_name = approver_name
        self.approved_at = timezone.now()
        self.approval_notes = notes
        self.save()
    
    def reject(self, rejector_id: str, reason: str):
        """Reject the request."""
        if self.status != ProcurementStatus.PENDING_APPROVAL:
            raise ValidationError("Request is not pending approval")
        
        self.status = ProcurementStatus.REJECTED
        self.rejected_by_id = rejector_id
        self.rejected_at = timezone.now()
        self.rejection_reason = reason
        self.save()


class PurchaseRequestLine(models.Model):
    """Line item in a purchase request."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    purchase_request = models.ForeignKey(
        PurchaseRequest,
        on_delete=models.CASCADE,
        related_name="lines"
    )
    
    line_number = models.PositiveIntegerField()
    description = models.CharField(max_length=500)
    quantity = models.DecimalField(max_digits=15, decimal_places=4)
    unit = models.CharField(max_length=20)
    estimated_unit_price = models.DecimalField(max_digits=18, decimal_places=2)
    estimated_total = models.DecimalField(max_digits=18, decimal_places=2)
    
    # Cost allocation
    cost_code_id = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_purchase_request_lines"
        ordering = ["line_number"]
        unique_together = ["purchase_request", "line_number"]


class PurchaseOrder(models.Model):
    """
    Purchase Order - commitment to vendor.
    
    Segregation: Procurement creates, Finance Manager approves.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Identification
    order_number = models.CharField(max_length=50, unique=True, db_index=True)
    
    # Link to request
    purchase_request = models.ForeignKey(
        PurchaseRequest,
        on_delete=models.PROTECT,
        related_name="purchase_orders",
        null=True,
        blank=True
    )
    
    # Vendor
    vendor_id = models.UUIDField(db_index=True)
    vendor_name = models.CharField(max_length=255)
    vendor_address = models.TextField(blank=True)
    vendor_contact = models.CharField(max_length=255, blank=True)
    vendor_kra_pin = models.CharField(max_length=20, blank=True)
    
    # Order details
    order_date = models.DateField()
    delivery_date = models.DateField(null=True, blank=True)
    delivery_address = models.TextField(blank=True)
    payment_terms = models.CharField(max_length=100, blank=True)
    
    # Amounts
    subtotal = models.DecimalField(max_digits=18, decimal_places=2)
    vat_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    withholding_tax = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    total_amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3, default="KES")
    
    # Project/cost center
    project_id = models.UUIDField(null=True, blank=True)
    cost_center_id = models.UUIDField(null=True, blank=True)
    
    # Status
    status = models.CharField(
        max_length=20, choices=ProcurementStatus.choices, default=ProcurementStatus.DRAFT
    )
    
    # Created by (Procurement)
    created_by_id = models.UUIDField()
    created_by_name = models.CharField(max_length=255)
    
    # Approval (Finance Manager)
    approved_by_id = models.UUIDField(null=True, blank=True)
    approved_by_name = models.CharField(max_length=255, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Rejection
    rejected_by_id = models.UUIDField(null=True, blank=True)
    rejected_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    
    # Receipt tracking
    fully_received = models.BooleanField(default=False)
    fully_invoiced = models.BooleanField(default=False)
    fully_paid = models.BooleanField(default=False)
    
    # Accrual journal (posted when PO approved)
    accrual_journal_id = models.UUIDField(null=True, blank=True)
    
    # Period
    accounting_period = models.CharField(max_length=7, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_purchase_orders"
        ordering = ["-order_date"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["vendor_id"]),
            models.Index(fields=["order_date"]),
        ]
    
    def __str__(self):
        return f"{self.order_number} - {self.vendor_name}"
    
    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f"PO-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)
    
    def approve(self, approver_id: str, approver_name: str):
        """Approve the purchase order."""
        if self.status != ProcurementStatus.PENDING_APPROVAL:
            raise ValidationError("PO is not pending approval")
        
        if str(approver_id) == str(self.created_by_id):
            raise ValidationError("Creator cannot approve their own PO (segregation of duties)")
        
        self.status = ProcurementStatus.APPROVED
        self.approved_by_id = approver_id
        self.approved_by_name = approver_name
        self.approved_at = timezone.now()
        self.save()


class PurchaseOrderLine(models.Model):
    """Line item in a purchase order."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.CASCADE,
        related_name="lines"
    )
    
    line_number = models.PositiveIntegerField()
    description = models.CharField(max_length=500)
    quantity = models.DecimalField(max_digits=15, decimal_places=4)
    unit = models.CharField(max_length=20)
    unit_price = models.DecimalField(max_digits=18, decimal_places=2)
    total_price = models.DecimalField(max_digits=18, decimal_places=2)
    
    # Tax
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0"))
    vat_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    
    # Receipt tracking
    quantity_received = models.DecimalField(max_digits=15, decimal_places=4, default=Decimal("0"))
    quantity_invoiced = models.DecimalField(max_digits=15, decimal_places=4, default=Decimal("0"))
    
    # Cost allocation
    cost_code_id = models.UUIDField(null=True, blank=True)
    gl_account_id = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_purchase_order_lines"
        ordering = ["line_number"]
        unique_together = ["purchase_order", "line_number"]


class GoodsReceivedNote(models.Model):
    """
    Goods Received Note - confirms receipt of goods.
    
    Segregation: Warehouse receives, Procurement cannot receive.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Identification
    grn_number = models.CharField(max_length=50, unique=True, db_index=True)
    
    # Link to PO
    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.PROTECT,
        related_name="goods_received_notes"
    )
    
    # Receipt details
    received_date = models.DateField()
    received_by_id = models.UUIDField()
    received_by_name = models.CharField(max_length=255)
    
    # Delivery info
    delivery_note_number = models.CharField(max_length=100, blank=True)
    carrier = models.CharField(max_length=100, blank=True)
    
    # Status
    status = models.CharField(
        max_length=20, choices=ProcurementStatus.choices, default=ProcurementStatus.DRAFT
    )
    
    # Notes
    notes = models.TextField(blank=True)
    condition_notes = models.TextField(blank=True)
    
    # Period
    accounting_period = models.CharField(max_length=7, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_goods_received_notes"
        ordering = ["-received_date"]
    
    def __str__(self):
        return f"{self.grn_number} for {self.purchase_order.order_number}"
    
    def save(self, *args, **kwargs):
        if not self.grn_number:
            self.grn_number = f"GRN-{uuid.uuid4().hex[:10].upper()}"
        super().save(*args, **kwargs)


class GoodsReceivedNoteLine(models.Model):
    """Line item in a goods received note."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    goods_received_note = models.ForeignKey(
        GoodsReceivedNote,
        on_delete=models.CASCADE,
        related_name="lines"
    )
    
    # Link to PO line
    purchase_order_line = models.ForeignKey(
        PurchaseOrderLine,
        on_delete=models.PROTECT,
        related_name="grn_lines"
    )
    
    quantity_received = models.DecimalField(max_digits=15, decimal_places=4)
    quantity_rejected = models.DecimalField(max_digits=15, decimal_places=4, default=Decimal("0"))
    rejection_reason = models.TextField(blank=True)
    
    class Meta:
        db_table = "afms_goods_received_note_lines"


class SupplierInvoice(models.Model):
    """
    Supplier Invoice - vendor billing document.
    
    Posted to vendor subledger upon approval.
    """
    
    class InvoiceStatus(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING_APPROVAL = "pending_approval", "Pending Approval"
        APPROVED = "approved", "Approved"
        POSTED = "posted", "Posted"
        PARTIALLY_PAID = "partially_paid", "Partially Paid"
        PAID = "paid", "Paid"
        CANCELLED = "cancelled", "Cancelled"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Identification
    invoice_number = models.CharField(max_length=50, unique=True, db_index=True)
    vendor_invoice_number = models.CharField(max_length=100, db_index=True)
    
    # Link to PO
    purchase_order = models.ForeignKey(
        PurchaseOrder,
        on_delete=models.PROTECT,
        related_name="supplier_invoices",
        null=True,
        blank=True
    )
    
    # Vendor
    vendor_id = models.UUIDField(db_index=True)
    vendor_name = models.CharField(max_length=255)
    vendor_kra_pin = models.CharField(max_length=20, blank=True)
    
    # Dates
    invoice_date = models.DateField()
    received_date = models.DateField()
    due_date = models.DateField()
    
    # Amounts
    subtotal = models.DecimalField(max_digits=18, decimal_places=2)
    vat_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    withholding_tax = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    total_amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3, default="KES")
    
    # Payment tracking
    amount_paid = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    amount_outstanding = models.DecimalField(max_digits=18, decimal_places=2)
    
    # Status
    status = models.CharField(max_length=20, choices=InvoiceStatus.choices, default=InvoiceStatus.DRAFT)
    
    # Created by
    created_by_id = models.UUIDField()
    
    # Approval
    approved_by_id = models.UUIDField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Posting
    posted_at = models.DateTimeField(null=True, blank=True)
    posted_by_id = models.UUIDField(null=True, blank=True)
    journal_entry_id = models.UUIDField(null=True, blank=True)
    subledger_entry_id = models.UUIDField(null=True, blank=True)
    
    # Attachments
    invoice_document_path = models.CharField(max_length=500, blank=True)
    attachments = models.JSONField(default=list)
    
    # Period
    accounting_period = models.CharField(max_length=7, db_index=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_supplier_invoices"
        ordering = ["-invoice_date"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["vendor_id"]),
            models.Index(fields=["due_date"]),
        ]
    
    def __str__(self):
        return f"{self.invoice_number} - {self.vendor_name}"
    
    def save(self, *args, **kwargs):
        if not self.invoice_number:
            self.invoice_number = f"SI-{uuid.uuid4().hex[:10].upper()}"
        self.amount_outstanding = self.total_amount - self.amount_paid
        super().save(*args, **kwargs)


class SupplierInvoiceLine(models.Model):
    """Line item in a supplier invoice."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    supplier_invoice = models.ForeignKey(
        SupplierInvoice,
        on_delete=models.CASCADE,
        related_name="lines"
    )
    
    # Link to PO line and GRN line
    purchase_order_line = models.ForeignKey(
        PurchaseOrderLine,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    line_number = models.PositiveIntegerField()
    description = models.CharField(max_length=500)
    quantity = models.DecimalField(max_digits=15, decimal_places=4)
    unit_price = models.DecimalField(max_digits=18, decimal_places=2)
    total_price = models.DecimalField(max_digits=18, decimal_places=2)
    
    # Tax
    vat_rate = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0"))
    vat_amount = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    
    # Cost allocation
    cost_code_id = models.UUIDField(null=True, blank=True)
    gl_account_id = models.UUIDField(null=True, blank=True)
    project_id = models.UUIDField(null=True, blank=True)
    
    class Meta:
        db_table = "afms_supplier_invoice_lines"
        ordering = ["line_number"]


class PaymentVoucher(models.Model):
    """
    Payment Voucher - authorizes payment to vendor.
    
    Segregation: Accounts Payable creates, Finance Manager approves.
    """
    
    class VoucherStatus(models.TextChoices):
        DRAFT = "draft", "Draft"
        PENDING_APPROVAL = "pending_approval", "Pending Approval"
        APPROVED = "approved", "Approved"
        PROCESSING = "processing", "Processing"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Identification
    voucher_number = models.CharField(max_length=50, unique=True, db_index=True)
    
    # Vendor
    vendor_id = models.UUIDField(db_index=True)
    vendor_name = models.CharField(max_length=255)
    
    # Invoices being paid
    supplier_invoices = models.ManyToManyField(
        SupplierInvoice,
        related_name="payment_vouchers"
    )
    
    # Payment details
    payment_amount = models.DecimalField(max_digits=18, decimal_places=2)
    currency = models.CharField(max_length=3, default="KES")
    
    # Deductions
    withholding_tax = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    other_deductions = models.DecimalField(max_digits=18, decimal_places=2, default=Decimal("0"))
    net_payment = models.DecimalField(max_digits=18, decimal_places=2)
    
    # Payment method
    payment_method = models.CharField(max_length=50)  # bank_transfer, cheque, mpesa
    bank_account_id = models.UUIDField(null=True, blank=True)  # Source bank
    payee_bank_name = models.CharField(max_length=100, blank=True)
    payee_account_number = models.CharField(max_length=50, blank=True)
    payee_account_name = models.CharField(max_length=255, blank=True)
    
    # Status
    status = models.CharField(max_length=20, choices=VoucherStatus.choices, default=VoucherStatus.DRAFT)
    
    # Created by (Accounts Payable)
    created_by_id = models.UUIDField()
    created_by_name = models.CharField(max_length=255)
    
    # Approval (Finance Manager)
    approved_by_id = models.UUIDField(null=True, blank=True)
    approved_by_name = models.CharField(max_length=255, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    
    # Payment execution
    payment_date = models.DateField(null=True, blank=True)
    payment_reference = models.CharField(max_length=100, blank=True)
    paid_by_id = models.UUIDField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    
    # Journal
    journal_entry_id = models.UUIDField(null=True, blank=True)
    
    # Period
    accounting_period = models.CharField(max_length=7, db_index=True)
    
    # Attachments
    attachments = models.JSONField(default=list)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "afms_payment_vouchers"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["vendor_id"]),
        ]
    
    def __str__(self):
        return f"{self.voucher_number} - {self.vendor_name}"
    
    def save(self, *args, **kwargs):
        if not self.voucher_number:
            self.voucher_number = f"PV-{uuid.uuid4().hex[:10].upper()}"
        self.net_payment = self.payment_amount - self.withholding_tax - self.other_deductions
        super().save(*args, **kwargs)
    
    def approve(self, approver_id: str, approver_name: str):
        """Approve the payment voucher."""
        if self.status != self.VoucherStatus.PENDING_APPROVAL:
            raise ValidationError("Voucher is not pending approval")
        
        if str(approver_id) == str(self.created_by_id):
            raise ValidationError("Creator cannot approve their own voucher (segregation of duties)")
        
        self.status = self.VoucherStatus.APPROVED
        self.approved_by_id = approver_id
        self.approved_by_name = approver_name
        self.approved_at = timezone.now()
        self.save()









