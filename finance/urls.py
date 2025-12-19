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

urlpatterns = [
    path('v1/', include(router.urls)),
]


