"""API views for Finance subsystem."""

from rest_framework import viewsets, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from django.db import transaction
from decimal import Decimal
from django.utils import timezone
from shared_rbac.decorators import require_permission
from core.rbac.role_definitions import PermissionRegistry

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
    BankAccount,
    AccountingPeriod,
    ApprovalWorkflow,
    ProjectPaymentPolicy,
    PaymentPlanTemplate,
    Deal,
    DealPaymentSchedule,
    DealPaymentScheduleLine,
    DealProposal,
    ArrearsStatus,
    PaymentReminder,
    InboundTransaction,
    PaymentClaim,
    MatchingRuleSet,
    ReconciliationRun,
    ReconciliationMatch,
    PaymentIntent,
    ExternalTransaction,
    StatementLine,
    SettlementBatch,
    ConnectorConfig,
    PostingProfile,
)
from finance.services import payments_service
from finance.services.gateway_ingestion_service import GatewayIngestionService
from shared_rbac.decorators import step_up_required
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
    ProjectPaymentPolicySerializer,
    PaymentPlanTemplateSerializer,
    DealSerializer,
    DealPaymentScheduleSerializer,
    DealPaymentScheduleLineSerializer,
    DealProposalSerializer,
    ArrearsStatusSerializer,
    PaymentReminderSerializer,
    InboundTransactionSerializer,
    PaymentClaimSerializer,
    MatchingRuleSetSerializer,
    ReconciliationRunSerializer,
    ReconciliationMatchSerializer,
    PaymentIntentSerializer,
    ExternalTransactionSerializer,
    StatementLineSerializer,
    SettlementBatchSerializer,
    ConnectorConfigSerializer,
)
from .services import (
    JournalService,
    PostingService,
    ReconciliationService,
    PeriodCloseService,
    ApprovalService,
    SyncService,
    PaymentPlanService,
    # Extended services
    # Imported lazily inside view methods to avoid circulars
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

    def create(self, request, *args, **kwargs):
        require_permission(PermissionRegistry.FINANCE_CREATE_RECEIPT)(lambda r: None)(request)
        response = super().create(request, *args, **kwargs)
        # Apply to schedule line if provided
        line_ref = request.data.get("line_ref")
        if line_ref:
            from finance.models import DealPaymentScheduleLine
            from finance.services.payment_plan_service import PaymentPlanService

            try:
                line = DealPaymentScheduleLine.objects.get(line_ref=line_ref)
                PaymentPlanService.apply_receipt_to_line(
                    line=line,
                    amount=Decimal(str(response.data.get("amount"))),
                    receipt=Receipt.objects.get(id=response.data.get("id")),
                    applied_by=request.user,
                )
            except DealPaymentScheduleLine.DoesNotExist:
                pass
        return response

    def update(self, request, *args, **kwargs):
        require_permission(PermissionRegistry.FINANCE_EDIT_RECEIPT)(lambda r: None)(request)
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        require_permission(PermissionRegistry.FINANCE_DELETE_RECEIPT)(lambda r: None)(request)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def mark_cleared(self, request, pk=None):
        require_permission(PermissionRegistry.FINANCE_MARK_CLEARED)(lambda r: None)(request)
        receipt = self.get_object()
        receipt.status = 'RECONCILED'
        receipt.save(update_fields=['status'])
        return Response({"detail": "Receipt marked cleared"})


class InboundTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only viewset for inbound transactions vault."""

    queryset = InboundTransaction.objects.all().select_related("matched_receipt", "matched_line")
    serializer_class = InboundTransactionSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["source_type", "status", "payer_phone", "reference", "project"]
    search_fields = ["source_id", "reference", "payer_phone", "narrative"]
    ordering_fields = ["transaction_date", "amount", "created_at"]
    ordering = ["-transaction_date"]

    @action(detail=False, methods=["post"])
    def ingest_webhook(self, request):
        """
        Idempotent gateway ingestion (signature validated at Integration Layer).
        Stores in InboundTransactionVault and returns normalized payload.
        """
        payload = request.data or {}
        tx = GatewayIngestionService.ingest_webhook_payload(payload)
        # Optionally propose match immediately
        try:
            GatewayIngestionService.propose_match(tx)
        except Exception:
            pass
        data = {
            "id": tx.id,
            "provider_code": tx.provider_code,
            "provider_tx_id": tx.provider_tx_id,
            "amount": tx.amount,
            "currency": tx.currency,
            "status": tx.status,
            "reference": tx.reference,
            "payer_phone": tx.payer_phone,
            "idempotency_key": tx.idempotency_key,
        }
        return Response(data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["post"])
    def ingest_statement(self, request):
        """Bulk/statement ingestion."""
        from finance.services.reconciliation_ext_service import IngestionService
        require_permission(PermissionRegistry.FINANCE_VIEW_RECORDS)(lambda r: None)(request)

        payload = request.data
        tx = IngestionService.ingest(
            source_type=payload.get("source_type", "BANK_STATEMENT"),
            source_id=payload["source_id"],
            payload=payload,
            connector_version=payload.get("connector_version", "v1"),
            processor_version=payload.get("processor_version", "v1"),
            idempotency_key=payload["idempotency_key"],
            ingestion_method="STATEMENT_IMPORT",
        )
        return Response(self.get_serializer(tx).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="decide-match")
    def decide_match(self, request, pk=None):
        """
        Accept a match and post receipt using a posting profile.
        Requires finance permission and step-up can be enforced via middleware.
        """
        require_permission(PermissionRegistry.FINANCE_CREATE_RECEIPT)(lambda r: None)(request)
        tx = self.get_object()
        posting_profile_id = request.data.get("posting_profile_id")
        profile = PostingProfile.objects.get(id=posting_profile_id)
        # Propose with optional override schedule_line_id
        schedule_line_id = request.data.get("schedule_line_id")
        if schedule_line_id:
            from finance.models.payment_plans import DealPaymentScheduleLine
            schedule_line = DealPaymentScheduleLine.objects.get(id=schedule_line_id)
            match = GatewayIngestionService.propose_match(tx, rule_set=None)
            match.schedule_line = schedule_line
            match.save(update_fields=["schedule_line"])
        else:
            match = GatewayIngestionService.propose_match(tx, rule_set=None)
        receipt = GatewayIngestionService.post_receipt_from_match(match, posting_profile=profile)
        return Response(
            {
                "inbound_transaction_id": str(tx.id),
                "receipt_id": str(receipt.id),
                "journal_id": str(receipt.journal_id),
                "status": "posted",
            },
            status=status.HTTP_201_CREATED,
        )


class PaymentClaimViewSet(viewsets.ModelViewSet):
    """Payment claims workflow; Finance-only state changes."""

    queryset = PaymentClaim.objects.all().select_related("deal", "schedule_line")
    serializer_class = PaymentClaimSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["status", "deal", "schedule_line"]
    ordering = ["-created_at"]

    def create(self, request, *args, **kwargs):
        from finance.services.reconciliation_ext_service import PaymentClaimService
        require_permission(PermissionRegistry.FINANCE_CREATE_RECEIPT)(lambda r: None)(request)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        deal = data["deal"]
        schedule_line = data.get("schedule_line")
        amount = data["claimed_amount"]
        claim = PaymentClaimService.submit(
            deal=deal,
            schedule_line=schedule_line,
            amount=amount,
            payer_phone=data.get("payer_phone"),
            reference=data.get("claimed_reference"),
            evidence_links=data.get("evidence_links"),
            notes=data.get("notes"),
            user=self.request.user,
        )
        output = self.get_serializer(claim)
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=["post"])
    def request_info(self, request, pk=None):
        from finance.services.reconciliation_ext_service import PaymentClaimService
        claim = self.get_object()
        require_permission(PermissionRegistry.FINANCE_VIEW_RECORDS)(lambda r: None)(request)
        updated = PaymentClaimService.request_more_info(claim, notes=request.data.get("notes", ""), user=request.user)
        return Response(self.get_serializer(updated).data)

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        from finance.services.reconciliation_ext_service import PaymentClaimService
        claim = self.get_object()
        require_permission(PermissionRegistry.FINANCE_APPROVE_REFUND)(lambda r: None)(request)
        updated = PaymentClaimService.reject(
            claim,
            reason_code=request.data.get("reason_code", ""),
            notes=request.data.get("notes", ""),
            user=request.user,
        )
        return Response(self.get_serializer(updated).data)

    @action(detail=True, methods=["post"])
    def match(self, request, pk=None):
        from finance.services.reconciliation_ext_service import PaymentClaimService
        claim = self.get_object()
        require_permission(PermissionRegistry.FINANCE_VIEW_RECORDS)(lambda r: None)(request)
        inbound_id = request.data.get("inbound_id")
        receipt_id = request.data.get("receipt_id")
        inbound = InboundTransaction.objects.get(id=inbound_id) if inbound_id else None
        receipt = Receipt.objects.get(id=receipt_id) if receipt_id else None
        updated = PaymentClaimService.match_claim(claim, inbound=inbound, receipt=receipt, user=request.user)
        return Response(self.get_serializer(updated).data)


class MatchingRuleSetViewSet(viewsets.ModelViewSet):
    """CRUD for project-level matching rules."""

    queryset = MatchingRuleSet.objects.all().select_related("project")
    serializer_class = MatchingRuleSetSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["project"]


class ReconciliationRunViewSet(viewsets.ModelViewSet):
    """Recon run lifecycle with dual control."""

    queryset = ReconciliationRun.objects.all().select_related("project", "mpesa_account", "bank_account")
    serializer_class = ReconciliationRunSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["project", "status"]
    ordering = ["-created_at"]

    @action(detail=False, methods=["post"])
    @step_up_required  # enforce step-up for starting runs
    def start(self, request):
        require_permission(PermissionRegistry.FINANCE_VIEW_RECORDS)(lambda r: None)(request)
        serializer = ReconciliationRunSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        run = serializer.save(started_by=request.user)
        return Response(ReconciliationRunSerializer(run).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], url_path="proposals")
    def proposals(self, request, pk=None):
        """List proposed matches for a run."""
        run = self.get_object()
        matches = ReconciliationMatch.objects.filter(run_id=run.id)
        return Response(ReconciliationMatchSerializer(matches, many=True).data)

    @action(detail=True, methods=["post"], url_path="decide")
    @step_up_required  # step-up for match decisions
    def decide(self, request, pk=None):
        """Accept/Reject a match; optional schedule_line override."""
        run = self.get_object()
        match_id = request.data.get("match_id")
        decision = request.data.get("decision")
        schedule_line_id = request.data.get("schedule_line_id")
        match = ReconciliationMatch.objects.get(id=match_id, run_id=run.id)
        if schedule_line_id:
            from finance.models.payment_plans import DealPaymentScheduleLine
            match.schedule_line = DealPaymentScheduleLine.objects.get(id=schedule_line_id)
        match.status = "ACCEPTED" if decision == "ACCEPT" else "REJECTED"
        match.decided_at = timezone.now()
        match.decided_by = request.user
        match.save(update_fields=["status", "schedule_line", "decided_at", "decided_by"])
        return Response(ReconciliationMatchSerializer(match).data)

    def create(self, request, *args, **kwargs):
        from finance.services.reconciliation_ext_service import ReconciliationRunService
        require_permission(PermissionRegistry.FINANCE_VIEW_RECORDS)(lambda r: None)(request)

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        project = data["project"]
        mpesa_account = data.get("mpesa_account")
        bank_account = data.get("bank_account")
        run = ReconciliationRunService.start(project, mpesa_account, bank_account, user=self.request.user)
        output = self.get_serializer(run)
        headers = self.get_success_headers(output.data)
        return Response(output.data, status=status.HTTP_201_CREATED, headers=headers)

    @action(detail=True, methods=["post"])
    def review(self, request, pk=None):
        from finance.services.reconciliation_ext_service import ReconciliationRunService

        run = self.get_object()
        require_permission(PermissionRegistry.FINANCE_VIEW_RECORDS)(lambda r: None)(request)
        updated = ReconciliationRunService.submit_for_review(run, notes=request.data.get("notes", ""), user=request.user)
        return Response(self.get_serializer(updated).data)

    @action(detail=True, methods=["post"])
    def approve(self, request, pk=None):
        from finance.services.reconciliation_ext_service import ReconciliationRunService

        run = self.get_object()
        require_permission(PermissionRegistry.SYSTEM_MANAGE_INTEGRATIONS)(lambda r: None)(request)
        updated = ReconciliationRunService.approve(run, user=request.user)
        return Response(self.get_serializer(updated).data)

    @action(detail=True, methods=["post"])
    def manual_match(self, request, pk=None):
        from finance.services.reconciliation_ext_service import ReconciliationRunService

        run = self.get_object()
        require_permission(PermissionRegistry.FINANCE_VIEW_RECORDS)(lambda r: None)(request)
        inbound = InboundTransaction.objects.get(id=request.data["inbound_id"])
        receipt = Receipt.objects.get(id=request.data["receipt_id"])
        schedule_line = None
        if request.data.get("schedule_line_id"):
            schedule_line = DealPaymentScheduleLine.objects.get(id=request.data["schedule_line_id"])
        allocated_amount = Decimal(str(request.data.get("allocated_amount", receipt.amount)))
        allocation_detail = request.data.get("allocation_detail", {})
        match = ReconciliationRunService.record_manual_match(
            run=run,
            inbound=inbound,
            receipt=receipt,
            schedule_line=schedule_line,
            allocated_amount=allocated_amount,
            allocation_detail=allocation_detail,
            user=request.user,
        )
        return Response(ReconciliationMatchSerializer(match).data, status=status.HTTP_201_CREATED)


class RescheduleEventViewSet(viewsets.ModelViewSet):
    """Reschedule events with approval."""

    queryset = RescheduleEvent.objects.select_related("deal", "old_schedule", "new_schedule")
    serializer_class = RescheduleEventSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        require_permission(PermissionRegistry.FINANCE_ADJUST_PAYMENT)(lambda r: None)(request)
        
        # Check inventory status and pipeline stage gates
        deal_id = request.data.get("deal")
        if deal_id:
            from core.models.inventory_pricing import PlotInventory, InventoryStatus
            from core.models.pipeline import PipelineInstance, PipelineStage
            
            # Check inventory status
            try:
                deal = Deal.objects.get(id=deal_id)
                plot_inventory = PlotInventory.objects.get(plot_id=deal.reservation_id)  # Assuming reservation_id links to plot
                if plot_inventory.status in [InventoryStatus.SOLD_COMPLETE, InventoryStatus.BLOCKED]:
                    return Response(
                        {"detail": "Cannot reschedule: inventory status does not allow modifications"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            except (Deal.DoesNotExist, PlotInventory.DoesNotExist):
                return Response(
                    {"detail": "Deal or plot inventory not found"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check pipeline stage gates
            try:
                pipeline = PipelineInstance.objects.get(
                    content_type__model="deal",
                    object_id=deal_id
                )
                payment_collection_stage = PipelineStage.objects.get(stage_type="payment_collection")
                if pipeline.current_stage.order >= payment_collection_stage.order:
                    return Response(
                        {"detail": "Cannot reschedule: pipeline stage does not allow modifications"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            except PipelineInstance.DoesNotExist:
                # No pipeline found - allow if inventory check passes
                pass
        
        res = super().create(request, *args, **kwargs)
        event_id = res.data.get("id")
        event = RescheduleEvent.objects.get(id=event_id)
        # Trigger approval
        ApprovalService.create_approval_workflow(
            workflow_type="RESCHEDULE",
            entity_type="RescheduleEvent",
            entity_id=event.id,
            entity_description=f"Reschedule deal {event.deal_id}",
            transaction_amount=Decimal("0.00"),
            user=request.user,
        )
        return res


class TerminationEventViewSet(viewsets.ModelViewSet):
    """Termination events with approval."""

    queryset = TerminationEvent.objects.select_related("deal")
    serializer_class = TerminationEventSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        require_permission(PermissionRegistry.FINANCE_APPROVE_REFUND)(lambda r: None)(request)
        
        # Check inventory status and pipeline stage gates
        deal_id = request.data.get("deal")
        if deal_id:
            from core.models.inventory_pricing import PlotInventory, InventoryStatus
            from core.models.pipeline import PipelineInstance, PipelineStage
            
            # Check inventory status
            try:
                deal = Deal.objects.get(id=deal_id)
                plot_inventory = PlotInventory.objects.get(plot_id=deal.reservation_id)  # Assuming reservation_id links to plot
                if plot_inventory.status == InventoryStatus.SOLD_COMPLETE:
                    return Response(
                        {"detail": "Cannot terminate: inventory already sold complete"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            except (Deal.DoesNotExist, PlotInventory.DoesNotExist):
                return Response(
                    {"detail": "Deal or plot inventory not found"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Check pipeline stage gates
            try:
                pipeline = PipelineInstance.objects.get(
                    content_type__model="deal",
                    object_id=deal_id
                )
                handover_stage = PipelineStage.objects.get(stage_type="handover")
                if pipeline.current_stage.order >= handover_stage.order:
                    return Response(
                        {"detail": "Cannot terminate: pipeline stage does not allow termination"},
                        status=status.HTTP_400_BAD_REQUEST
                    )
            except PipelineInstance.DoesNotExist:
                # No pipeline found - allow if inventory check passes
                pass
        
        res = super().create(request, *args, **kwargs)
        event = TerminationEvent.objects.get(id=res.data.get("id"))
        ApprovalService.create_approval_workflow(
            workflow_type="TERMINATION",
            entity_type="TerminationEvent",
            entity_id=event.id,
            entity_description=f"Terminate deal {event.deal_id}",
            transaction_amount=event.refund_amount,
            user=request.user,
        )
        return res


# Payment Plan APIs


class ProjectPaymentPolicyViewSet(viewsets.ModelViewSet):
    """Manage project payment policies (versioned, finance-owned)."""

    queryset = ProjectPaymentPolicy.objects.all()
    serializer_class = ProjectPaymentPolicySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["project_id", "status"]
    search_fields = ["project_id"]
    ordering_fields = ["created_at", "effective_at", "version"]
    ordering = ["-created_at"]


class PaymentPlanTemplateViewSet(viewsets.ModelViewSet):
    """Manage plan templates under a project policy."""

    queryset = PaymentPlanTemplate.objects.select_related("policy").all()
    serializer_class = PaymentPlanTemplateSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["policy", "visibility", "tenor_months"]
    search_fields = ["name", "description"]
    ordering_fields = ["created_at", "tenor_months"]
    ordering = ["name"]


class DealViewSet(viewsets.ModelViewSet):
    """Deals bound to policy versions and templates."""

    queryset = Deal.objects.select_related("policy", "plan_template").all()
    serializer_class = DealSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["status", "project_id", "assigned_agent_id"]
    search_fields = ["locked_price_reference", "project_name"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]

    @action(detail=True, methods=["post"])
    def generate_schedule(self, request, pk=None):
        """Generate schedule from template for this deal."""
        require_permission(PermissionRegistry.FINANCE_ADJUST_PAYMENT)(lambda r: None)(request)
        deal = self.get_object()
        if not deal.plan_template:
            return Response({"detail": "No plan template linked."}, status=status.HTTP_400_BAD_REQUEST)
        start_date = request.data.get("start_date") or timezone.now().date()
        schedule = PaymentPlanService.generate_schedule_from_template(
            deal=deal,
            template=deal.plan_template,
            start_date=start_date,
        )
        return Response(DealPaymentScheduleSerializer(schedule).data, status=status.HTTP_201_CREATED)


class DealPaymentScheduleViewSet(viewsets.ReadOnlyModelViewSet):
    """View schedules."""

    queryset = DealPaymentSchedule.objects.select_related("deal").all()
    serializer_class = DealPaymentScheduleSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["deal", "status"]
    ordering_fields = ["schedule_version", "created_at"]
    ordering = ["-schedule_version"]

    @action(detail=True, methods=["post"])
    def evaluate_arrears(self, request, pk=None):
        """Evaluate arrears using policy grace."""
        schedule = self.get_object()
        grace = request.data.get("grace_days", 0)
        arrears = PaymentPlanService.evaluate_arrears(schedule, grace_days=int(grace))
        return Response(ArrearsStatusSerializer(arrears).data)


class DealPaymentScheduleLineViewSet(viewsets.ReadOnlyModelViewSet):
    """View schedule lines."""

    queryset = DealPaymentScheduleLine.objects.select_related("schedule", "schedule__deal").all()
    serializer_class = DealPaymentScheduleLineSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["schedule", "status", "item_type"]
    ordering_fields = ["due_date", "created_at"]
    ordering = ["due_date"]


class DealProposalViewSet(viewsets.ModelViewSet):
    """Website proposal intake."""

    queryset = DealProposal.objects.select_related("selected_template").all()
    serializer_class = DealProposalSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["status", "project_id"]
    search_fields = ["project_id"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]


class ArrearsStatusViewSet(viewsets.ReadOnlyModelViewSet):
    """Arrears status per deal."""

    queryset = ArrearsStatus.objects.select_related("deal", "schedule").all()
    serializer_class = ArrearsStatusSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["status", "deal"]
    ordering_fields = ["created_at"]
    ordering = ["-created_at"]


class PaymentReminderViewSet(viewsets.ReadOnlyModelViewSet):
    """Reminder events."""

    queryset = PaymentReminder.objects.select_related("deal", "schedule_line").all()
    serializer_class = PaymentReminderSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ["reminder_type", "deal"]
    ordering_fields = ["sent_at"]
    ordering = ["-sent_at"]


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
        require_permission(PermissionRegistry.APPROVAL_APPROVE)(lambda r: None)(request)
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
        require_permission(PermissionRegistry.APPROVAL_REJECT)(lambda r: None)(request)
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





