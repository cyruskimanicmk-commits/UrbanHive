"""Django admin configuration for Finance subsystem."""

from django.contrib import admin
from django.utils.html import format_html

from .models import (
    Account,
    LocationSegment,
    Journal,
    JournalLine,
    TaxInvoice,
    Receipt,
    Quotation,
    CreditNote,
    Refund,
    MPesaTransaction,
    BankReconciliation,
    AccountingPeriod,
    ApprovalWorkflow,
    Document,
)


@admin.register(LocationSegment)
class LocationSegmentAdmin(admin.ModelAdmin):
    """Admin for location segments."""
    
    list_display = ['code', 'name', 'region', 'is_active']
    list_filter = ['is_active', 'region']
    search_fields = ['code', 'name']


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    """Admin for chart of accounts."""
    
    list_display = ['code', 'name', 'account_type', 'current_balance', 'is_active']
    list_filter = ['account_type', 'is_active', 'location_segment']
    search_fields = ['code', 'name', 'description']
    readonly_fields = ['current_balance']


class JournalLineInline(admin.TabularInline):
    """Inline for journal lines."""
    
    model = JournalLine
    extra = 0
    readonly_fields = ['line_number']


@admin.register(Journal)
class JournalAdmin(admin.ModelAdmin):
    """Admin for journals."""
    
    list_display = ['journal_number', 'journal_date', 'journal_type', 'status', 'created_by']
    list_filter = ['status', 'journal_type', 'journal_date']
    search_fields = ['journal_number', 'description']
    readonly_fields = ['journal_number', 'posted_at', 'posted_by']
    inlines = [JournalLineInline]
    
    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of posted journals."""
        if obj and obj.status == 'POSTED':
            return False
        return super().has_delete_permission(request, obj)


@admin.register(Quotation)
class QuotationAdmin(admin.ModelAdmin):
    """Admin for quotations."""
    
    list_display = ['quotation_number', 'customer_name', 'quotation_date', 'final_amount', 'status']
    list_filter = ['status', 'quotation_date']
    search_fields = ['quotation_number', 'customer_name']
    readonly_fields = ['quotation_number', 'final_amount']


@admin.register(TaxInvoice)
class TaxInvoiceAdmin(admin.ModelAdmin):
    """Admin for tax invoices."""
    
    list_display = ['invoice_number', 'customer_name', 'invoice_date', 'total_amount', 'balance_due', 'status']
    list_filter = ['status', 'invoice_date', 'vat_applicable']
    search_fields = ['invoice_number', 'customer_name']
    readonly_fields = ['invoice_number', 'total_amount', 'balance_due', 'journal']
    
    def get_status_display(self, obj):
        """Display status with color."""
        colors = {
            'DRAFT': 'gray',
            'ISSUED': 'blue',
            'PARTIALLY_PAID': 'orange',
            'FULLY_PAID': 'green',
            'OVERDUE': 'red',
        }
        color = colors.get(obj.status, 'black')
        return format_html(
            '<span style="color: {};">{}</span>',
            color,
            obj.get_status_display()
        )
    get_status_display.short_description = 'Status'


@admin.register(Receipt)
class ReceiptAdmin(admin.ModelAdmin):
    """Admin for receipts."""
    
    list_display = ['receipt_number', 'customer_name', 'receipt_date', 'amount', 'payment_method', 'status']
    list_filter = ['status', 'payment_method', 'receipt_date']
    search_fields = ['receipt_number', 'customer_name', 'payment_reference']
    readonly_fields = ['receipt_number', 'journal']


@admin.register(CreditNote)
class CreditNoteAdmin(admin.ModelAdmin):
    """Admin for credit notes."""
    
    list_display = ['credit_note_number', 'credit_note_date', 'amount', 'status', 'approval_status']
    list_filter = ['status', 'approval_status']
    search_fields = ['credit_note_number']
    readonly_fields = ['credit_note_number', 'journal']


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    """Admin for refunds."""
    
    list_display = ['refund_number', 'customer_name', 'refund_amount', 'status', 'approval_status']
    list_filter = ['status', 'approval_status']
    search_fields = ['refund_number', 'customer_name']
    readonly_fields = ['refund_number', 'journal']


@admin.register(MPesaTransaction)
class MPesaTransactionAdmin(admin.ModelAdmin):
    """Admin for M-Pesa transactions."""
    
    list_display = ['mpesa_receipt', 'sender_phone', 'amount', 'transaction_date', 'status']
    list_filter = ['status', 'account', 'transaction_date']
    search_fields = ['mpesa_receipt', 'sender_phone', 'sender_name', 'reference']
    readonly_fields = ['matched_receipt', 'match_confidence', 'match_method']


@admin.register(BankReconciliation)
class BankReconciliationAdmin(admin.ModelAdmin):
    """Admin for bank reconciliations."""
    
    list_display = ['reconciliation_number', 'bank_account', 'statement_date', 'variance', 'status']
    list_filter = ['status', 'statement_date']
    search_fields = ['reconciliation_number']
    readonly_fields = ['reconciliation_number', 'variance']


@admin.register(AccountingPeriod)
class AccountingPeriodAdmin(admin.ModelAdmin):
    """Admin for accounting periods."""
    
    list_display = ['period_name', 'year', 'period_number', 'start_date', 'end_date', 'status']
    list_filter = ['status', 'year']
    search_fields = ['period_name']
    readonly_fields = ['closed_by', 'closed_at']
    
    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of closed periods."""
        if obj and obj.status in ['HARD_CLOSED', 'LOCKED']:
            return False
        return super().has_delete_permission(request, obj)


@admin.register(ApprovalWorkflow)
class ApprovalWorkflowAdmin(admin.ModelAdmin):
    """Admin for approval workflows."""
    
    list_display = ['workflow_number', 'workflow_type', 'transaction_amount', 'status', 'requested_by']
    list_filter = ['workflow_type', 'status']
    search_fields = ['workflow_number', 'entity_description']
    readonly_fields = ['workflow_number', 'current_stage', 'total_stages']


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    """Admin for documents."""
    
    list_display = ['file_name', 'document_type', 'uploaded_by', 'uploaded_at', 'verified']
    list_filter = ['document_type', 'verified', 'uploaded_at']
    search_fields = ['file_name', 'description']
    readonly_fields = ['checksum', 'file_size', 'uploaded_at']





