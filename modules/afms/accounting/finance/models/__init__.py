"""Finance domain models."""

from .chart_of_accounts import (
    Account,
    AccountType as AccountTypeModel,
    LocationSegment,
    ProjectSegment,
    CostCenter,
    Dimension,
)
from .journal import (
    Journal,
    JournalLine,
    JournalType as JournalTypeModel,
    PostingProfile,
    ReasonCode,
)
from .customer_lifecycle import (
    Quotation,
    ProFormaInvoice,
    TaxInvoice,
    Receipt,
    ReceiptApplication,
    InstallmentSchedule,
    Arrears,
    CreditNote,
    Refund,
    ContractMilestone,
)
from .payment_plans import (
    ProjectPaymentPolicy,
    PaymentPlanTemplate,
    Deal,
    DealPaymentSchedule,
    DealPaymentScheduleLine,
    DealProposal,
    ArrearsStatus,
    PaymentReminder,
    RescheduleEvent,
    TerminationEvent,
)
from .cash_management import (
    Cashbook,
    BankAccount,
    MPesaAccount,
    MPesaTransaction,
    BankReconciliation,
    BankReconciliationLine,
    MPesaReconciliation,
    Payment,
)
from .workflows import (
    ApprovalWorkflow,
    ApprovalStage,
    WorkflowRule,
)
from .reconciliation_ext import (
    InboundTransaction,
    PaymentClaim,
    MatchingRuleSet,
    ReconciliationRun,
    ReconciliationMatch,
)
from .gateway_ingestion import (
    GatewayProviderConfig,
    GatewayWebhookLog,
    InboundTransactionVault,
    GatewaySettlementBatch,
)
from .payments import (
    ConnectorConfig,
    PaymentIntent,
    ExternalTransaction,
    SettlementBatch,
    SettlementBatchItem,
    StatementLine,
)
from .period_controls import (
    AccountingPeriod,
    PeriodCloseChecklist,
    RetainedEarnings,
)
from .documents import Document
from .audit import (
    AuditEvent,
    IntegrationEvent,
    OutboxMessage,
)

# AFMS-First Architecture Models
from .subledger import (
    SubledgerAccount,
    SubledgerEntry,
    SubledgerEntryType,
    SubledgerType,
    SubledgerReconciliation,
    CustomerStatement,
)
from .cashbook import (
    Cashbook as AFMSCashbook,
    CashbookEntry,
    CashbookType,
    CashbookStatus,
    StatementLine as AFMSStatementLine,
    StatementLineStatus,
    SettlementBatch as AFMSSettlementBatch,
    GatewayFeeTracking,
    CashbookReconciliation,
)
from .period_framework import (
    FiscalYear,
    FiscalYearStatus,
    AccountingPeriod as AFMSAccountingPeriod,
    AccountingPeriodStatus,
    PeriodCloseChecklistItem,
    PeriodOverrideRequest,
    DEFAULT_CLOSE_CHECKLIST,
)
from .inventory_cost import (
    CostCode,
    CostCodeCategory,
    InventoryRegister,
    InventoryRegisterStatus,
    CostLedgerEntry,
    CostAllocationRule,
    CostAllocationBatch,
    ProjectProfitability,
)
from .procurement import (
    PurchaseRequest,
    PurchaseRequestLine,
    PurchaseOrder,
    PurchaseOrderLine,
    GoodsReceivedNote,
    GoodsReceivedNoteLine,
    SupplierInvoice,
    SupplierInvoiceLine,
    PaymentVoucher,
    ProcurementStatus,
)
from .commission_payroll import (
    CommissionScheme,
    CommissionSplit,
    CommissionCalculation,
    CommissionCalculationLine,
    PayrollPeriod,
    PayrollEntry,
    StatutoryRemittance,
)

__all__ = [
    # Chart of Accounts
    'Account',
    'AccountTypeModel',
    'LocationSegment',
    'ProjectSegment',
    'CostCenter',
    'Dimension',
    # Journal
    'Journal',
    'JournalLine',
    'JournalTypeModel',
    'PostingProfile',
    'ReasonCode',
    # Customer Lifecycle
    'Quotation',
    'ProFormaInvoice',
    'TaxInvoice',
    'Receipt',
    'ReceiptApplication',
    'InstallmentSchedule',
    'Arrears',
    'CreditNote',
    'Refund',
    'ContractMilestone',
    # Payment Plans
    'ProjectPaymentPolicy',
    'PaymentPlanTemplate',
    'Deal',
    'DealPaymentSchedule',
    'DealPaymentScheduleLine',
    'DealProposal',
    'ArrearsStatus',
    'PaymentReminder',
    'RescheduleEvent',
    'TerminationEvent',
    # Cash Management
    'Cashbook',
    'BankAccount',
    'MPesaAccount',
    'MPesaTransaction',
    'BankReconciliation',
    'BankReconciliationLine',
    'MPesaReconciliation',
    'Payment',
    # Workflows
    'ApprovalWorkflow',
    'ApprovalStage',
    'WorkflowRule',
    # Reconciliation Extensions
    'InboundTransaction',
    'PaymentClaim',
    'MatchingRuleSet',
    'ReconciliationRun',
    'ReconciliationMatch',
    # Gateway ingestion
    'GatewayProviderConfig',
    'GatewayWebhookLog',
    'InboundTransactionVault',
    'GatewaySettlementBatch',
    # Payments/Banking
    'ConnectorConfig',
    'PaymentIntent',
    'ExternalTransaction',
    'SettlementBatch',
    'SettlementBatchItem',
    'StatementLine',
    # Period Controls
    'AccountingPeriod',
    'PeriodCloseChecklist',
    'RetainedEarnings',
    # Documents
    'Document',
    # Audit
    'AuditEvent',
    'IntegrationEvent',
    'OutboxMessage',
    
    # AFMS-First: Subledgers
    'SubledgerAccount',
    'SubledgerEntry',
    'SubledgerEntryType',
    'SubledgerType',
    'SubledgerReconciliation',
    'CustomerStatement',
    
    # AFMS-First: Cashbooks
    'AFMSCashbook',
    'CashbookEntry',
    'CashbookType',
    'CashbookStatus',
    'AFMSStatementLine',
    'StatementLineStatus',
    'AFMSSettlementBatch',
    'GatewayFeeTracking',
    'CashbookReconciliation',
    
    # AFMS-First: Period Framework
    'FiscalYear',
    'FiscalYearStatus',
    'AFMSAccountingPeriod',
    'AccountingPeriodStatus',
    'PeriodCloseChecklistItem',
    'PeriodOverrideRequest',
    'DEFAULT_CLOSE_CHECKLIST',
    
    # AFMS-First: Inventory & Cost Ledger
    'CostCode',
    'CostCodeCategory',
    'InventoryRegister',
    'InventoryRegisterStatus',
    'CostLedgerEntry',
    'CostAllocationRule',
    'CostAllocationBatch',
    'ProjectProfitability',
    
    # AFMS-First: Procurement
    'PurchaseRequest',
    'PurchaseRequestLine',
    'PurchaseOrder',
    'PurchaseOrderLine',
    'GoodsReceivedNote',
    'GoodsReceivedNoteLine',
    'SupplierInvoice',
    'SupplierInvoiceLine',
    'PaymentVoucher',
    'ProcurementStatus',
    
    # AFMS-First: Commission & Payroll
    'CommissionScheme',
    'CommissionSplit',
    'CommissionCalculation',
    'CommissionCalculationLine',
    'PayrollPeriod',
    'PayrollEntry',
    'StatutoryRemittance',
]





