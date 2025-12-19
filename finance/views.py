"""API views for Finance subsystem."""

from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction

from .models import (
    Account,
    LocationSegment,
    Journal,
    TaxInvoice,
    Receipt,
    Quotation,
    CreditNote,
    Refund,
    MPesaTransaction,
    BankReconciliation,
    AccountingPeriod,
    ApprovalWorkflow,
)
from .serializers import (
    AccountSerializer,
    LocationSegmentSerializer,
    JournalSerializer,
    JournalCreateSerializer,
    TaxInvoiceSerializer,
    ReceiptSerializer,
    ReceiptCreateSerializer,
    QuotationSerializer,
    QuotationCreateSerializer,
    CreditNoteSerializer,
    RefundSerializer,
    MPesaTransactionSerializer,
    BankReconciliationSerializer,
    AccountingPeriodSerializer,
    ApprovalWorkflowSerializer,
)
from .services import (
    JournalService,
    PostingService,
    ReconciliationService,
    PeriodCloseService,
    ApprovalService,
    SyncService,
)


class AccountViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for Chart of Accounts."""
    
    queryset = Account.objects.filter(is_active=True).select_related(
        'account_type', 'location_segment'
    )
    serializer_class = AccountSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['account_type', 'location_segment', 'is_control_account']
    search_fields = ['code', 'name', 'description']
    ordering_fields = ['code', 'name', 'account_type']
    ordering = ['code']
    
    @action(detail=True, methods=['get'])
    def activity(self, request, pk=None):
        """Get account activity."""
        account = self.get_object()
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        activity = JournalService.get_account_activity(pk, start_date, end_date)
        
        return Response({
            'account': AccountSerializer(account).data,
            'activity': activity.count(),
            'start_date': start_date,
            'end_date': end_date,
        })


class JournalViewSet(viewsets.ModelViewSet):
    """ViewSet for Journals."""
    
    queryset = Journal.objects.all().select_related(
        'journal_type', 'period', 'created_by', 'posted_by'
    ).prefetch_related('lines__account')
    serializer_class = JournalSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['journal_type', 'status', 'source_module', 'period']
    search_fields = ['journal_number', 'description']
    ordering_fields = ['journal_date', 'journal_number', 'created_at']
    ordering = ['-journal_date', '-journal_number']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return JournalCreateSerializer
        return JournalSerializer
    
    def create(self, request):
        """Create a new journal with lines."""
        serializer = JournalCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        journal = JournalService.create_journal(
            journal_data=serializer.validated_data,
            lines_data=serializer.validated_data['lines'],
            user=request.user
        )
        
        return Response(
            JournalSerializer(journal).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['post'])
    def post(self, request, pk=None):
        """Post a journal."""
        journal = JournalService.post_journal(pk, request.user)
        return Response(JournalSerializer(journal).data)
    
    @action(detail=True, methods=['post'])
    def reverse(self, request, pk=None):
        """Reverse a journal."""
        reversal_date = request.data.get('reversal_date')
        reason = request.data.get('reason')
        
        reversal = JournalService.reverse_journal(pk, request.user, reversal_date, reason)
        return Response(JournalSerializer(reversal).data)
    
    @action(detail=True, methods=['get'])
    def balance_check(self, request, pk=None):
        """Check journal balance."""
        balance_check = JournalService.get_journal_balance_check(pk)
        return Response(balance_check)


class QuotationViewSet(viewsets.ModelViewSet):
    """ViewSet for Quotations."""
    
    queryset = Quotation.objects.all()
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'sales_agent_id']
    search_fields = ['quotation_number', 'customer_name', 'property_description']
    ordering_fields = ['quotation_date', 'quotation_number']
    ordering = ['-quotation_date']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return QuotationCreateSerializer
        return QuotationSerializer
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class TaxInvoiceViewSet(viewsets.ModelViewSet):
    """ViewSet for Tax Invoices."""
    
    queryset = TaxInvoice.objects.all().select_related('quotation', 'journal')
    serializer_class = TaxInvoiceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'customer_id', 'parcel_id', 'plot_id']
    search_fields = ['invoice_number', 'customer_name', 'property_description']
    ordering_fields = ['invoice_date', 'invoice_number', 'total_amount']
    ordering = ['-invoice_date']
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def post_invoice(self, request, pk=None):
        """Post invoice to GL."""
        journal = PostingService.post_invoice(pk, request.user)
        return Response({
            'journal_number': journal.journal_number,
            'message': 'Invoice posted successfully'
        })


class ReceiptViewSet(viewsets.ModelViewSet):
    """ViewSet for Receipts."""
    
    queryset = Receipt.objects.all().select_related(
        'invoice', 'cashbook', 'bank_account', 'journal'
    )
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'payment_method', 'customer_id']
    search_fields = ['receipt_number', 'customer_name', 'payment_reference']
    ordering_fields = ['receipt_date', 'receipt_number', 'amount']
    ordering = ['-receipt_date']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ReceiptCreateSerializer
        return ReceiptSerializer
    
    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
    
    @action(detail=True, methods=['post'])
    def post_receipt(self, request, pk=None):
        """Post receipt to GL."""
        journal = PostingService.post_receipt(pk, request.user)
        return Response({
            'journal_number': journal.journal_number,
            'message': 'Receipt posted successfully'
        })


class MPesaTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for M-Pesa Transactions."""
    
    queryset = MPesaTransaction.objects.all().select_related(
        'account', 'matched_receipt'
    )
    serializer_class = MPesaTransactionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['status', 'account']
    search_fields = ['mpesa_receipt', 'sender_phone', 'sender_name', 'reference']
    ordering_fields = ['transaction_date', 'amount']
    ordering = ['-transaction_date']
    
    @action(detail=True, methods=['post'])
    def match(self, request, pk=None):
        """Match M-Pesa transaction to receipt."""
        receipt_id = request.data.get('receipt_id')
        transaction = ReconciliationService.match_mpesa_transaction(pk, receipt_id)
        return Response(MPesaTransactionSerializer(transaction).data)
    
    @action(detail=True, methods=['get'])
    def suggest_matches(self, request, pk=None):
        """Get suggested receipt matches."""
        matches = ReconciliationService.suggest_receipt_matches(pk)
        return Response(matches)


class BankReconciliationViewSet(viewsets.ModelViewSet):
    """ViewSet for Bank Reconciliations."""
    
    queryset = BankReconciliation.objects.all().select_related(
        'bank_account', 'reconciled_by'
    )
    serializer_class = BankReconciliationSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['status', 'bank_account']
    ordering_fields = ['statement_date', 'created_at']
    ordering = ['-statement_date']
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Complete reconciliation."""
        reconciliation = ReconciliationService.complete_bank_reconciliation(pk, request.user)
        return Response(BankReconciliationSerializer(reconciliation).data)


class AccountingPeriodViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for Accounting Periods."""
    
    queryset = AccountingPeriod.objects.all()
    serializer_class = AccountingPeriodSerializer
    permission_classes = [IsAuthenticated]
    ordering = ['-year', '-period_number']
    
    @action(detail=True, methods=['post'])
    def soft_close(self, request, pk=None):
        """Soft close period."""
        period, checklist = PeriodCloseService.soft_close_period(pk, request.user)
        return Response({
            'period': AccountingPeriodSerializer(period).data,
            'checklist': checklist
        })
    
    @action(detail=True, methods=['post'])
    def hard_close(self, request, pk=None):
        """Hard close period."""
        period, checklist = PeriodCloseService.hard_close_period(pk, request.user)
        return Response({
            'period': AccountingPeriodSerializer(period).data,
            'checklist': checklist
        })
    
    @action(detail=True, methods=['post'])
    def lock(self, request, pk=None):
        """Lock period."""
        period = PeriodCloseService.lock_period(pk, request.user)
        return Response(AccountingPeriodSerializer(period).data)
    
    @action(detail=False, methods=['get'])
    def current(self, request):
        """Get current period."""
        period = AccountingPeriod.get_current_period()
        return Response(AccountingPeriodSerializer(period).data)


class ApprovalWorkflowViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for Approval Workflows."""
    
    queryset = ApprovalWorkflow.objects.all().prefetch_related('stages')
    serializer_class = ApprovalWorkflowSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['workflow_type', 'status', 'entity_type']
    ordering = ['-requested_at']
    
    @action(detail=False, methods=['get'])
    def pending(self, request):
        """Get pending approvals for user."""
        workflow_type = request.query_params.get('workflow_type')
        stages = ApprovalService.get_pending_approvals(request.user, workflow_type)
        return Response({
            'count': stages.count(),
            'stages': stages.values('id', 'workflow__workflow_number', 'stage_number')
        })
    
    @action(detail=True, methods=['post'])
    def approve_stage(self, request, pk=None):
        """Approve a workflow stage."""
        stage_id = request.data.get('stage_id')
        comments = request.data.get('comments', '')
        
        stage = ApprovalService.approve_stage(stage_id, request.user, comments)
        return Response({
            'message': 'Stage approved',
            'workflow_status': stage.workflow.status
        })
    
    @action(detail=True, methods=['post'])
    def reject_stage(self, request, pk=None):
        """Reject a workflow stage."""
        stage_id = request.data.get('stage_id')
        comments = request.data.get('comments')
        
        stage = ApprovalService.reject_stage(stage_id, request.user, comments)
        return Response({
            'message': 'Stage rejected',
            'workflow_status': stage.workflow.status
        })


class SyncViewSet(viewsets.ViewSet):
    """ViewSet for offline sync operations."""
    
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'])
    def status(self, request):
        """Get sync status."""
        status_info = SyncService.get_sync_status(request.user)
        return Response(status_info)
    
    @action(detail=False, methods=['post'])
    def pull(self, request):
        """Pull changes from server."""
        last_sync = request.data.get('last_sync_timestamp')
        changes = SyncService.get_changes_since(last_sync, request.user)
        return Response(changes)
    
    @action(detail=False, methods=['post'])
    def push(self, request):
        """Push changes to server."""
        changes = request.data.get('changes', [])
        results = SyncService.apply_client_changes(changes, request.user)
        return Response(results)


