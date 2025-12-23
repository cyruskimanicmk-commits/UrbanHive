"""Constants for the Finance subsystem."""

from enum import Enum


# Account Types
class AccountType(str, Enum):
    """Account types for chart of accounts."""
    ASSET = 'ASSET'
    LIABILITY = 'LIABILITY'
    EQUITY = 'EQUITY'
    REVENUE = 'REVENUE'
    EXPENSE = 'EXPENSE'


# Normal balances for account types
NORMAL_BALANCES = {
    AccountType.ASSET: 'DEBIT',
    AccountType.EXPENSE: 'DEBIT',
    AccountType.LIABILITY: 'CREDIT',
    AccountType.EQUITY: 'CREDIT',
    AccountType.REVENUE: 'CREDIT',
}


# Journal Status
class JournalStatus(str, Enum):
    """Journal posting status."""
    DRAFT = 'DRAFT'
    PENDING_APPROVAL = 'PENDING_APPROVAL'
    APPROVED = 'APPROVED'
    POSTED = 'POSTED'
    REVERSED = 'REVERSED'
    CANCELLED = 'CANCELLED'


# Journal Types
class JournalType(str, Enum):
    """Types of journal entries."""
    SALE = 'SALE'
    RECEIPT = 'RECEIPT'
    PAYMENT = 'PAYMENT'
    REFUND = 'REFUND'
    CREDIT_NOTE = 'CREDIT_NOTE'
    DEPOSIT = 'DEPOSIT'
    ADJUSTMENT = 'ADJUSTMENT'
    ACCRUAL = 'ACCRUAL'
    REVERSAL = 'REVERSAL'
    CLOSING = 'CLOSING'
    OPENING = 'OPENING'


# Payment Methods
class PaymentMethod(str, Enum):
    """Payment methods."""
    CASH = 'CASH'
    BANK_TRANSFER = 'BANK_TRANSFER'
    CHEQUE = 'CHEQUE'
    MPESA = 'MPESA'
    MPESA_PAYBILL = 'MPESA_PAYBILL'
    MPESA_TILL = 'MPESA_TILL'
    CARD = 'CARD'
    OTHER = 'OTHER'


# Document Types
class DocumentType(str, Enum):
    """Document types for attachments."""
    CONTRACT = 'CONTRACT'
    QUOTATION = 'QUOTATION'
    PROFORMA = 'PROFORMA'
    INVOICE = 'INVOICE'
    RECEIPT = 'RECEIPT'
    BANK_SLIP = 'BANK_SLIP'
    MPESA_STATEMENT = 'MPESA_STATEMENT'
    BANK_STATEMENT = 'BANK_STATEMENT'
    SEARCH_REPORT = 'SEARCH_REPORT'
    TRANSFER_DOCUMENT = 'TRANSFER_DOCUMENT'
    APPROVAL_MEMO = 'APPROVAL_MEMO'
    CUSTOMER_ID = 'CUSTOMER_ID'
    OTHER = 'OTHER'


# Invoice Status
class InvoiceStatus(str, Enum):
    """Tax invoice status."""
    DRAFT = 'DRAFT'
    ISSUED = 'ISSUED'
    PARTIALLY_PAID = 'PARTIALLY_PAID'
    FULLY_PAID = 'FULLY_PAID'
    OVERDUE = 'OVERDUE'
    CANCELLED = 'CANCELLED'
    CREDITED = 'CREDITED'


# Receipt Status
class ReceiptStatus(str, Enum):
    """Receipt status."""
    DRAFT = 'DRAFT'
    POSTED = 'POSTED'
    RECONCILED = 'RECONCILED'
    REVERSED = 'REVERSED'


# Period Status
class PeriodStatus(str, Enum):
    """Accounting period status."""
    OPEN = 'OPEN'
    SOFT_CLOSED = 'SOFT_CLOSED'
    HARD_CLOSED = 'HARD_CLOSED'
    LOCKED = 'LOCKED'


# Approval Status
class ApprovalStatus(str, Enum):
    """Approval workflow status."""
    PENDING = 'PENDING'
    APPROVED = 'APPROVED'
    REJECTED = 'REJECTED'
    CANCELLED = 'CANCELLED'
    EXPIRED = 'EXPIRED'


# Dimension Types
class DimensionType(str, Enum):
    """Dimension types for analytics."""
    PARCEL = 'PARCEL'
    PLOT = 'PLOT'
    STAFF = 'STAFF'
    CHANNEL = 'CHANNEL'
    CUSTOMER = 'CUSTOMER'
    PROJECT = 'PROJECT'


# Source Modules
class SourceModule(str, Enum):
    """Source modules for integration."""
    SALES = 'SALES'
    CRM = 'CRM'
    INVENTORY = 'INVENTORY'
    PROCUREMENT = 'PROCUREMENT'
    PAYROLL = 'PAYROLL'
    FINANCE = 'FINANCE'
    MANUAL = 'MANUAL'


# Reconciliation Status
class ReconciliationStatus(str, Enum):
    """Reconciliation status."""
    IN_PROGRESS = 'IN_PROGRESS'
    COMPLETED = 'COMPLETED'
    APPROVED = 'APPROVED'
    REJECTED = 'REJECTED'


# M-Pesa Transaction Status
class MPesaStatus(str, Enum):
    """M-Pesa transaction status."""
    UNMATCHED = 'UNMATCHED'
    MATCHED = 'MATCHED'
    RECONCILED = 'RECONCILED'
    DISPUTED = 'DISPUTED'


# Tax Types (Kenya)
class TaxType(str, Enum):
    """Tax types for Kenya."""
    VAT = 'VAT'
    WITHHOLDING_TAX = 'WITHHOLDING_TAX'
    STAMP_DUTY = 'STAMP_DUTY'
    CAPITAL_GAINS_TAX = 'CAPITAL_GAINS_TAX'
    CORPORATE_TAX = 'CORPORATE_TAX'


# Kenya Locations
KENYA_LOCATIONS = [
    ('KCK', 'Machakos'),
    ('MTT', 'Matuu'),
    ('JUJ', 'Juja Farm'),
    ('RRU', 'Ruiru'),
    ('GTD', 'Gatundu'),
    ('NRB', 'Nairobi'),
    ('KSM', 'Kisumu'),
    ('MBS', 'Mombasa'),
]


# Tax Rates (Configurable)
TAX_RATES = {
    'VAT_STANDARD': 0.16,  # 16%
    'VAT_ZERO': 0.00,
    'CORPORATE_TAX': 0.30,  # 30%
    'CAPITAL_GAINS': 0.05,  # 5%
    'WITHHOLDING_VAT': 0.06,  # 6%
    'STAMP_DUTY_LAND': 0.04,  # 4%
}


# Currencies
DEFAULT_CURRENCY = 'KES'
SUPPORTED_CURRENCIES = ['KES', 'USD', 'EUR', 'GBP']


# Posting Tolerance
POSTING_TOLERANCE = 0.01  # 1 cent tolerance for rounding


# Reconciliation Tolerances
RECONCILIATION_TOLERANCES = {
    'AMOUNT_TOLERANCE': 1.00,  # KES 1 tolerance
    'TIMING_TOLERANCE_DAYS': 3,  # 3 days for timing differences
    'AUTO_MATCH_THRESHOLD': 0.95,  # 95% confidence for auto-matching
    'LINE_AMOUNT_TOLERANCE': 50.00,  # tolerance when matching receipts to schedule lines
}


# Reason Codes
REASON_CODES = {
    'DISCOUNT_STANDARD': 'Standard sales discount',
    'DISCOUNT_EARLY_PAYMENT': 'Early payment discount',
    'DISCOUNT_BULK': 'Bulk purchase discount',
    'WRITEOFF_BAD_DEBT': 'Bad debt write-off',
    'WRITEOFF_SMALL_BALANCE': 'Small balance write-off',
    'CORRECTION_DATA_ENTRY': 'Data entry correction',
    'CORRECTION_CALCULATION': 'Calculation error correction',
    'WAIVER_PENALTY': 'Penalty waiver',
    'WAIVER_INTEREST': 'Interest waiver',
    'REFUND_OVERPAYMENT': 'Overpayment refund',
    'REFUND_CANCELLED_SALE': 'Cancelled sale refund',
}


# Workflow Types
WORKFLOW_TYPES = {
    'DISCOUNT': {
        'name': 'Discount Approval',
        'thresholds': [
            {'max_amount': 50000, 'roles': ['SALES_MANAGER']},
            {'max_amount': 200000, 'roles': ['FINANCE_MANAGER']},
            {'max_amount': None, 'roles': ['FINANCE_MANAGER', 'FINANCE_DIRECTOR']},
        ]
    },
    'WRITEOFF': {
        'name': 'Write-off Approval',
        'thresholds': [
            {'max_amount': 10000, 'roles': ['FINANCE_MANAGER']},
            {'max_amount': None, 'roles': ['FINANCE_MANAGER', 'FINANCE_DIRECTOR', 'CEO']},
        ]
    },
    'REFUND': {
        'name': 'Refund Approval',
        'thresholds': [
            {'max_amount': 100000, 'roles': ['FINANCE_MANAGER']},
            {'max_amount': None, 'roles': ['FINANCE_MANAGER', 'FINANCE_DIRECTOR']},
        ]
    },
    'CREDIT_NOTE': {
        'name': 'Credit Note Approval',
        'thresholds': [
            {'max_amount': 50000, 'roles': ['FINANCE_MANAGER']},
            {'max_amount': None, 'roles': ['FINANCE_MANAGER', 'FINANCE_DIRECTOR']},
        ]
    },
}


# Period Close Checklist
PERIOD_CLOSE_CHECKLIST = [
    {
        'code': 'ALL_JOURNALS_POSTED',
        'name': 'All journals posted',
        'description': 'No journals in draft or pending approval status',
        'type': 'BLOCKING',
        'check_function': 'check_all_journals_posted',
    },
    {
        'code': 'ALL_RECEIPTS_RECONCILED',
        'name': 'All receipts reconciled',
        'description': 'All receipts matched and reconciled',
        'type': 'BLOCKING',
        'check_function': 'check_all_receipts_reconciled',
    },
    {
        'code': 'BANK_RECS_COMPLETE',
        'name': 'Bank reconciliations complete',
        'description': 'All bank accounts reconciled for the period',
        'type': 'BLOCKING',
        'check_function': 'check_bank_recs_complete',
    },
    {
        'code': 'MPESA_RECS_COMPLETE',
        'name': 'M-Pesa reconciliations complete',
        'description': 'All M-Pesa accounts reconciled for the period',
        'type': 'BLOCKING',
        'check_function': 'check_mpesa_recs_complete',
    },
    {
        'code': 'TRIAL_BALANCE',
        'name': 'Trial balance balanced',
        'description': 'Trial balance debits equal credits',
        'type': 'BLOCKING',
        'check_function': 'check_trial_balance',
    },
    {
        'code': 'NO_PENDING_APPROVALS',
        'name': 'No pending approvals',
        'description': 'All approval workflows resolved',
        'type': 'WARNING',
        'check_function': 'check_no_pending_approvals',
    },
    {
        'code': 'INTERCOMPANY_BALANCED',
        'name': 'Intercompany accounts balanced',
        'description': 'Intercompany balances match',
        'type': 'WARNING',
        'check_function': 'check_intercompany_balanced',
    },
]


# Report Definitions
REPORT_DEFINITIONS = {
    'TRIAL_BALANCE': {
        'name': 'Trial Balance',
        'category': 'STATUTORY',
        'format': ['EXCEL', 'PDF'],
    },
    'GENERAL_LEDGER': {
        'name': 'General Ledger',
        'category': 'STATUTORY',
        'format': ['EXCEL', 'PDF'],
    },
    'BALANCE_SHEET': {
        'name': 'Statement of Financial Position',
        'category': 'STATUTORY',
        'format': ['EXCEL', 'PDF'],
    },
    'INCOME_STATEMENT': {
        'name': 'Statement of Profit or Loss',
        'category': 'STATUTORY',
        'format': ['EXCEL', 'PDF'],
    },
    'CASH_FLOW': {
        'name': 'Statement of Cash Flows',
        'category': 'STATUTORY',
        'format': ['EXCEL', 'PDF'],
    },
    'AGED_RECEIVABLES': {
        'name': 'Aged Receivables',
        'category': 'MANAGEMENT',
        'format': ['EXCEL', 'PDF'],
    },
    'CUSTOMER_STATEMENT': {
        'name': 'Customer Statement',
        'category': 'MANAGEMENT',
        'format': ['EXCEL', 'PDF'],
    },
    'COMMISSION_REPORT': {
        'name': 'Commission Report',
        'category': 'MANAGEMENT',
        'format': ['EXCEL', 'PDF'],
    },
    'PARCEL_PROFITABILITY': {
        'name': 'Parcel Profitability',
        'category': 'MANAGEMENT',
        'format': ['EXCEL', 'PDF'],
    },
    'VAT_SUMMARY': {
        'name': 'VAT Summary',
        'category': 'TAX',
        'format': ['EXCEL', 'PDF'],
    },
    'STAMP_DUTY_REGISTER': {
        'name': 'Stamp Duty Register',
        'category': 'TAX',
        'format': ['EXCEL', 'PDF'],
    },
}


# API Version
API_VERSION = 'v1'


# Sync Settings
SYNC_SETTINGS = {
    'BATCH_SIZE': 100,
    'MAX_RETRY': 3,
    'RETRY_DELAY_SECONDS': 5,
    'CONFLICT_RESOLUTION': 'SERVER_WINS',
}





