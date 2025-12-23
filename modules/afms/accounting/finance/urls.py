"""URL configuration for Finance API."""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import (
    AccountViewSet,
    JournalViewSet,
    QuotationViewSet,
    TaxInvoiceViewSet,
    ReceiptViewSet,
    MPesaTransactionViewSet,
    BankReconciliationViewSet,
    AccountingPeriodViewSet,
    ApprovalWorkflowViewSet,
    SyncViewSet,
    ProjectPaymentPolicyViewSet,
    PaymentPlanTemplateViewSet,
    DealViewSet,
    DealPaymentScheduleViewSet,
    DealPaymentScheduleLineViewSet,
    DealProposalViewSet,
    ArrearsStatusViewSet,
    PaymentReminderViewSet,
    InboundTransactionViewSet,
    PaymentClaimViewSet,
    MatchingRuleSetViewSet,
    ReconciliationRunViewSet,
)

app_name = 'finance'

# API v1 Router
router = DefaultRouter()
router.register(r'accounts', AccountViewSet, basename='account')
router.register(r'journals', JournalViewSet, basename='journal')
router.register(r'quotations', QuotationViewSet, basename='quotation')
router.register(r'invoices', TaxInvoiceViewSet, basename='taxinvoice')
router.register(r'receipts', ReceiptViewSet, basename='receipt')
router.register(r'mpesa-transactions', MPesaTransactionViewSet, basename='mpesa-transaction')
router.register(r'bank-reconciliations', BankReconciliationViewSet, basename='bank-reconciliation')
router.register(r'accounting-periods', AccountingPeriodViewSet, basename='accounting-period')
router.register(r'approval-workflows', ApprovalWorkflowViewSet, basename='approval-workflow')
router.register(r'sync', SyncViewSet, basename='sync')
router.register(r'payment-policies', ProjectPaymentPolicyViewSet, basename='payment-policy')
router.register(r'payment-plan-templates', PaymentPlanTemplateViewSet, basename='payment-plan-template')
router.register(r'deals', DealViewSet, basename='deal')
router.register(r'deal-schedules', DealPaymentScheduleViewSet, basename='deal-schedule')
router.register(r'deal-schedule-lines', DealPaymentScheduleLineViewSet, basename='deal-schedule-line')
router.register(r'deal-proposals', DealProposalViewSet, basename='deal-proposal')
router.register(r'arrears-status', ArrearsStatusViewSet, basename='arrears-status')
router.register(r'payment-reminders', PaymentReminderViewSet, basename='payment-reminder')
router.register(r'inbound-transactions', InboundTransactionViewSet, basename='inbound-transaction')
router.register(r'payment-claims', PaymentClaimViewSet, basename='payment-claim')
router.register(r'matching-rules', MatchingRuleSetViewSet, basename='matching-rule-set')
router.register(r'reconciliation-runs', ReconciliationRunViewSet, basename='reconciliation-run')

urlpatterns = [
    path('v1/', include(router.urls)),
]





