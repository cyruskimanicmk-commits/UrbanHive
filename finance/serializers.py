"""Serializers for Finance API."""

from rest_framework import serializers
from decimal import Decimal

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
    ApprovalStage,
)


class LocationSegmentSerializer(serializers.ModelSerializer):
    """Serializer for LocationSegment."""
    
    class Meta:
        model = LocationSegment
        fields = ['id', 'code', 'name', 'region', 'is_active', 'created_at']


class AccountSerializer(serializers.ModelSerializer):
    """Serializer for Account."""
    
    account_type_name = serializers.CharField(source='account_type.name', read_only=True)
    location_name = serializers.CharField(source='location_segment.name', read_only=True)
    normal_balance = serializers.CharField(read_only=True)
    
    class Meta:
        model = Account
        fields = [
            'id', 'code', 'name', 'account_type', 'account_type_name',
            'parent_account', 'location_segment', 'location_name',
            'is_active', 'is_control_account', 'requires_dimension',
            'current_balance', 'normal_balance', 'description',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['current_balance']


class JournalLineSerializer(serializers.ModelSerializer):
    """Serializer for JournalLine."""
    
    account_code = serializers.CharField(source='account.code', read_only=True)
    account_name = serializers.CharField(source='account.name', read_only=True)
    
    class Meta:
        model = JournalLine
        fields = [
            'id', 'line_number', 'account', 'account_code', 'account_name',
            'debit_amount', 'credit_amount', 'currency', 'exchange_rate',
            'dimension_parcel', 'dimension_plot', 'dimension_staff',
            'dimension_channel', 'description', 'metadata'
        ]


class JournalSerializer(serializers.ModelSerializer):
    """Serializer for Journal."""
    
    lines = JournalLineSerializer(many=True, read_only=True)
    journal_type_name = serializers.CharField(source='journal_type.name', read_only=True)
    period_name = serializers.CharField(source='period.period_name', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    posted_by_name = serializers.CharField(source='posted_by.get_full_name', read_only=True)
    
    class Meta:
        model = Journal
        fields = [
            'id', 'journal_number', 'journal_date', 'journal_type',
            'journal_type_name', 'posting_profile', 'source_module',
            'source_document_id', 'source_document_type', 'description',
            'reason_code', 'status', 'posted_at', 'posted_by',
            'posted_by_name', 'period', 'period_name', 'reversal_of',
            'idempotency_key', 'lines', 'created_at', 'created_by_name'
        ]
        read_only_fields = ['journal_number', 'status', 'posted_at', 'posted_by']


class QuotationSerializer(serializers.ModelSerializer):
    """Serializer for Quotation."""
    
    class Meta:
        model = Quotation
        fields = [
            'id', 'quotation_number', 'quotation_date', 'customer_id',
            'customer_name', 'parcel_id', 'plot_id', 'property_description',
            'list_price', 'discount_percentage', 'discount_amount',
            'final_amount', 'valid_until', 'sales_agent_id',
            'sales_agent_name', 'channel', 'status', 'terms_and_conditions',
            'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['quotation_number', 'discount_amount', 'final_amount']


class TaxInvoiceSerializer(serializers.ModelSerializer):
    """Serializer for TaxInvoice."""
    
    journal_number = serializers.CharField(source='journal.journal_number', read_only=True)
    
    class Meta:
        model = TaxInvoice
        fields = [
            'id', 'invoice_number', 'invoice_date', 'quotation',
            'customer_id', 'customer_name', 'customer_pin', 'parcel_id',
            'plot_id', 'property_description', 'subtotal', 'vat_applicable',
            'vat_rate', 'vat_amount', 'stamp_duty', 'total_amount',
            'amount_paid', 'balance_due', 'payment_terms', 'due_date',
            'status', 'journal', 'journal_number', 'sales_agent_id',
            'sales_agent_name', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'invoice_number', 'vat_amount', 'total_amount',
            'amount_paid', 'balance_due', 'journal'
        ]


class ReceiptSerializer(serializers.ModelSerializer):
    """Serializer for Receipt."""
    
    invoice_number = serializers.CharField(source='invoice.invoice_number', read_only=True)
    journal_number = serializers.CharField(source='journal.journal_number', read_only=True)
    
    class Meta:
        model = Receipt
        fields = [
            'id', 'receipt_number', 'receipt_date', 'customer_id',
            'customer_name', 'invoice', 'invoice_number', 'payment_method',
            'payment_reference', 'amount', 'cashbook', 'bank_account',
            'mpesa_transaction', 'journal', 'journal_number', 'status',
            'notes', 'created_at', 'updated_at'
        ]
        read_only_fields = ['receipt_number', 'journal', 'status']


class CreditNoteSerializer(serializers.ModelSerializer):
    """Serializer for CreditNote."""
    
    original_invoice_number = serializers.CharField(
        source='original_invoice.invoice_number', read_only=True
    )
    reason_description = serializers.CharField(
        source='reason_code.description', read_only=True
    )
    
    class Meta:
        model = CreditNote
        fields = [
            'id', 'credit_note_number', 'credit_note_date',
            'original_invoice', 'original_invoice_number', 'reason_code',
            'reason_description', 'amount', 'status', 'journal',
            'notes', 'approval_status', 'approved_by', 'approved_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'credit_note_number', 'status', 'journal',
            'approval_status', 'approved_by', 'approved_at'
        ]


class RefundSerializer(serializers.ModelSerializer):
    """Serializer for Refund."""
    
    class Meta:
        model = Refund
        fields = [
            'id', 'refund_number', 'refund_date', 'customer_id',
            'customer_name', 'credit_note', 'refund_amount',
            'refund_method', 'refund_reference', 'status', 'journal',
            'notes', 'approval_status', 'approved_by', 'approved_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'refund_number', 'status', 'journal',
            'approval_status', 'approved_by', 'approved_at'
        ]


class MPesaTransactionSerializer(serializers.ModelSerializer):
    """Serializer for MPesaTransaction."""
    
    account_shortcode = serializers.CharField(source='account.shortcode', read_only=True)
    matched_receipt_number = serializers.CharField(
        source='matched_receipt.receipt_number', read_only=True
    )
    
    class Meta:
        model = MPesaTransaction
        fields = [
            'id', 'mpesa_receipt', 'transaction_date', 'sender_phone',
            'sender_name', 'amount', 'account', 'account_shortcode',
            'reference', 'transaction_type', 'status', 'matched_receipt',
            'matched_receipt_number', 'match_confidence', 'match_method',
            'notes', 'created_at'
        ]
        read_only_fields = [
            'status', 'matched_receipt', 'match_confidence', 'match_method'
        ]


class BankReconciliationSerializer(serializers.ModelSerializer):
    """Serializer for BankReconciliation."""
    
    bank_account_number = serializers.CharField(
        source='bank_account.account_number', read_only=True
    )
    
    class Meta:
        model = BankReconciliation
        fields = [
            'id', 'reconciliation_number', 'bank_account',
            'bank_account_number', 'statement_date',
            'statement_opening_balance', 'statement_closing_balance',
            'book_balance', 'reconciled_balance', 'variance', 'status',
            'reconciled_by', 'reconciled_at', 'approved_by',
            'approved_at', 'notes', 'created_at'
        ]
        read_only_fields = [
            'reconciliation_number', 'reconciled_balance', 'variance'
        ]


class AccountingPeriodSerializer(serializers.ModelSerializer):
    """Serializer for AccountingPeriod."""
    
    class Meta:
        model = AccountingPeriod
        fields = [
            'id', 'year', 'period_number', 'period_name', 'start_date',
            'end_date', 'status', 'closed_by', 'closed_at', 'notes',
            'created_at'
        ]
        read_only_fields = ['status', 'closed_by', 'closed_at']


class ApprovalStageSerializer(serializers.ModelSerializer):
    """Serializer for ApprovalStage."""
    
    approver_name = serializers.CharField(
        source='approver.get_full_name', read_only=True
    )
    
    class Meta:
        model = ApprovalStage
        fields = [
            'id', 'stage_number', 'approver_role_name', 'approver',
            'approver_name', 'required_count', 'approval_count', 'status',
            'approved_at', 'comments', 'description'
        ]
        read_only_fields = [
            'approval_count', 'status', 'approved_at', 'approver', 'approver_name'
        ]


class ApprovalWorkflowSerializer(serializers.ModelSerializer):
    """Serializer for ApprovalWorkflow."""
    
    stages = ApprovalStageSerializer(many=True, read_only=True)
    requested_by_name = serializers.CharField(
        source='requested_by.get_full_name', read_only=True
    )
    
    class Meta:
        model = ApprovalWorkflow
        fields = [
            'id', 'workflow_number', 'workflow_type', 'workflow_rule',
            'entity_type', 'entity_id', 'entity_description',
            'transaction_amount', 'requested_by', 'requested_by_name',
            'requested_at', 'current_stage', 'total_stages', 'status',
            'completed_at', 'notes', 'expires_at', 'stages'
        ]
        read_only_fields = [
            'workflow_number', 'current_stage', 'total_stages', 'status',
            'completed_at', 'stages'
        ]


# Create/Update Serializers

class JournalCreateSerializer(serializers.Serializer):
    """Serializer for creating journals."""
    
    journal_date = serializers.DateField()
    journal_type = serializers.CharField(max_length=50)
    description = serializers.CharField()
    reason_code_id = serializers.UUIDField(required=False, allow_null=True)
    lines = serializers.ListField(child=serializers.DictField())
    
    def validate_lines(self, value):
        """Validate journal lines."""
        if not value:
            raise serializers.ValidationError("At least one line required")
        
        total_debit = sum(Decimal(str(line.get('debit_amount', 0))) for line in value)
        total_credit = sum(Decimal(str(line.get('credit_amount', 0))) for line in value)
        
        if abs(total_debit - total_credit) > Decimal('0.01'):
            raise serializers.ValidationError("Journal not balanced")
        
        return value


class QuotationCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating quotations."""
    
    class Meta:
        model = Quotation
        fields = [
            'quotation_date', 'customer_id', 'customer_name', 'parcel_id',
            'plot_id', 'property_description', 'list_price',
            'discount_percentage', 'valid_until', 'sales_agent_id',
            'sales_agent_name', 'channel', 'terms_and_conditions', 'notes'
        ]


class ReceiptCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating receipts."""
    
    class Meta:
        model = Receipt
        fields = [
            'receipt_date', 'customer_id', 'customer_name', 'invoice',
            'payment_method', 'payment_reference', 'amount', 'cashbook',
            'bank_account', 'mpesa_transaction', 'notes'
        ]


