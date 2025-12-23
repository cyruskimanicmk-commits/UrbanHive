"""
AFMS Posting Profiles and Templates

Defines standardized journal posting templates for all financial transactions.
Enforces balanced double-entry at journal and batch level.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional
from enum import Enum


class PostingProfileType(str, Enum):
    """Types of posting profiles."""
    DEPOSIT = "deposit"
    INSTALLMENT = "installment"
    FINAL_PAYMENT = "final_payment"
    REFUND = "refund"
    CHARGEBACK = "chargeback"
    GATEWAY_FEE = "gateway_fee"
    COMMISSION_ACCRUAL = "commission_accrual"
    COMMISSION_PAYMENT = "commission_payment"
    PREPAYMENT = "prepayment"
    ACCRUAL = "accrual"
    INVENTORY_DERECOGNITION = "inventory_derecognition"
    COST_OF_SALES = "cost_of_sales"
    PAYROLL = "payroll"
    STATUTORY_REMITTANCE = "statutory_remittance"
    SUPPLIER_INVOICE = "supplier_invoice"
    VENDOR_PAYMENT = "vendor_payment"
    WRITE_OFF = "write_off"
    REVERSAL = "reversal"


@dataclass
class JournalLineTemplate:
    """Template for a single journal line."""
    account_code: str
    account_name: str
    debit_formula: str  # Can use placeholders like {amount}, {fee}, {net}
    credit_formula: str
    description_template: str
    dimension_mappings: Dict[str, str] = field(default_factory=dict)  # dimension: source_field


@dataclass
class PostingProfile:
    """
    Complete posting profile for a transaction type.
    
    Defines all journal lines needed to record a transaction.
    """
    profile_type: PostingProfileType
    profile_name: str
    description: str
    journal_type: str  # Maps to JournalType enum
    lines: List[JournalLineTemplate]
    validation_rules: List[str] = field(default_factory=list)
    requires_approval: bool = False
    requires_attachment: bool = False
    
    def validate_balance(self, amounts: Dict[str, Decimal]) -> bool:
        """Validate that debits equal credits for given amounts."""
        total_debit = Decimal("0")
        total_credit = Decimal("0")
        
        for line in self.lines:
            debit = self._evaluate_formula(line.debit_formula, amounts)
            credit = self._evaluate_formula(line.credit_formula, amounts)
            total_debit += debit
            total_credit += credit
        
        return abs(total_debit - total_credit) < Decimal("0.01")
    
    def _evaluate_formula(self, formula: str, amounts: Dict[str, Decimal]) -> Decimal:
        """Evaluate a formula with amount placeholders."""
        if not formula or formula == "0":
            return Decimal("0")
        
        result = formula
        for key, value in amounts.items():
            result = result.replace(f"{{{key}}}", str(value))
        
        try:
            return Decimal(str(eval(result)))
        except:
            return Decimal("0")


# ============================================================================
# KENYA CHART OF ACCOUNTS CODES
# ============================================================================

class KenyaAccountCodes:
    """Standard account codes for Kenya land sales business."""
    
    # Assets
    BANK_KCB = "1112"
    BANK_EQUITY = "1113"
    MPESA_PAYBILL = "1114"
    ACCOUNTS_RECEIVABLE = "1120"
    INVENTORY_LAND = "1130"
    PREPAID_EXPENSES = "1140"
    
    # Liabilities
    ACCOUNTS_PAYABLE = "2110"
    CUSTOMER_DEPOSITS = "2120"
    UNAPPLIED_CASH = "2125"
    VAT_PAYABLE = "2130"
    PAYE_PAYABLE = "2141"
    NHIF_PAYABLE = "2142"
    NSSF_PAYABLE = "2143"
    HOUSING_LEVY_PAYABLE = "2144"
    COMMISSION_PAYABLE = "2150"
    ACCRUED_EXPENSES = "2160"
    
    # Equity
    SHARE_CAPITAL = "3100"
    RETAINED_EARNINGS = "3200"
    
    # Revenue
    LAND_SALES_REVENUE = "4110"
    COMMISSION_INCOME = "4120"
    OTHER_INCOME = "4190"
    
    # Cost of Sales
    COST_OF_SALES_LAND = "5110"
    
    # Expenses
    MARKETING_EXPENSE = "5210"
    SALARY_EXPENSE = "5220"
    COMMISSION_EXPENSE = "5230"
    GATEWAY_FEE_EXPENSE = "5240"
    LEGAL_EXPENSE = "5250"
    ADMINISTRATIVE_EXPENSE = "5260"
    BAD_DEBT_EXPENSE = "5270"


# ============================================================================
# POSTING PROFILES
# ============================================================================

POSTING_PROFILES: Dict[PostingProfileType, PostingProfile] = {
    
    PostingProfileType.DEPOSIT: PostingProfile(
        profile_type=PostingProfileType.DEPOSIT,
        profile_name="Customer Deposit Receipt",
        description="Records receipt of customer deposit payment",
        journal_type="RECEIPT",
        lines=[
            JournalLineTemplate(
                account_code=KenyaAccountCodes.BANK_KCB,
                account_name="Bank Account - KCB",
                debit_formula="{net_amount}",
                credit_formula="0",
                description_template="Deposit received from {customer_name}",
                dimension_mappings={"project": "project_id", "deal": "deal_id"}
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.GATEWAY_FEE_EXPENSE,
                account_name="Gateway/Transaction Fees",
                debit_formula="{fee_amount}",
                credit_formula="0",
                description_template="Transaction fee for {payment_reference}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.CUSTOMER_DEPOSITS,
                account_name="Customer Deposits (Liability)",
                debit_formula="0",
                credit_formula="{gross_amount}",
                description_template="Deposit from {customer_name} for {plot_reference}",
                dimension_mappings={"deal": "deal_id", "customer": "customer_id"}
            ),
        ],
        validation_rules=["net_amount + fee_amount = gross_amount"],
    ),
    
    PostingProfileType.INSTALLMENT: PostingProfile(
        profile_type=PostingProfileType.INSTALLMENT,
        profile_name="Installment Payment Receipt",
        description="Records receipt of installment payment against contract",
        journal_type="RECEIPT",
        lines=[
            JournalLineTemplate(
                account_code=KenyaAccountCodes.BANK_KCB,
                account_name="Bank Account",
                debit_formula="{net_amount}",
                credit_formula="0",
                description_template="Installment {installment_number} from {customer_name}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.GATEWAY_FEE_EXPENSE,
                account_name="Gateway Fees",
                debit_formula="{fee_amount}",
                credit_formula="0",
                description_template="Fee for installment payment",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.ACCOUNTS_RECEIVABLE,
                account_name="Accounts Receivable",
                debit_formula="0",
                credit_formula="{gross_amount}",
                description_template="Installment {installment_number} for {plot_reference}",
                dimension_mappings={"deal": "deal_id", "customer": "customer_id"}
            ),
        ],
    ),
    
    PostingProfileType.FINAL_PAYMENT: PostingProfile(
        profile_type=PostingProfileType.FINAL_PAYMENT,
        profile_name="Final Payment Receipt",
        description="Records final payment and triggers transfer readiness",
        journal_type="RECEIPT",
        lines=[
            JournalLineTemplate(
                account_code=KenyaAccountCodes.BANK_KCB,
                account_name="Bank Account",
                debit_formula="{net_amount}",
                credit_formula="0",
                description_template="Final payment from {customer_name}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.GATEWAY_FEE_EXPENSE,
                account_name="Gateway Fees",
                debit_formula="{fee_amount}",
                credit_formula="0",
                description_template="Fee for final payment",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.ACCOUNTS_RECEIVABLE,
                account_name="Accounts Receivable",
                debit_formula="0",
                credit_formula="{gross_amount}",
                description_template="Final payment for {plot_reference}",
                dimension_mappings={"deal": "deal_id", "customer": "customer_id"}
            ),
        ],
    ),
    
    PostingProfileType.REFUND: PostingProfile(
        profile_type=PostingProfileType.REFUND,
        profile_name="Customer Refund",
        description="Records refund payment to customer",
        journal_type="REFUND",
        requires_approval=True,
        lines=[
            JournalLineTemplate(
                account_code=KenyaAccountCodes.CUSTOMER_DEPOSITS,
                account_name="Customer Deposits",
                debit_formula="{refund_amount}",
                credit_formula="0",
                description_template="Refund to {customer_name} - {reason}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.BANK_KCB,
                account_name="Bank Account",
                debit_formula="0",
                credit_formula="{refund_amount}",
                description_template="Refund payment to {customer_name}",
            ),
        ],
    ),
    
    PostingProfileType.CHARGEBACK: PostingProfile(
        profile_type=PostingProfileType.CHARGEBACK,
        profile_name="Payment Chargeback",
        description="Records chargeback from payment gateway",
        journal_type="ADJUSTMENT",
        requires_approval=True,
        lines=[
            JournalLineTemplate(
                account_code=KenyaAccountCodes.ACCOUNTS_RECEIVABLE,
                account_name="Accounts Receivable",
                debit_formula="{chargeback_amount}",
                credit_formula="0",
                description_template="Chargeback - original receipt {receipt_reference}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.GATEWAY_FEE_EXPENSE,
                account_name="Chargeback Fee",
                debit_formula="{chargeback_fee}",
                credit_formula="0",
                description_template="Chargeback fee",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.BANK_KCB,
                account_name="Bank Account",
                debit_formula="0",
                credit_formula="{total_amount}",
                description_template="Chargeback debit by gateway",
            ),
        ],
    ),
    
    PostingProfileType.COMMISSION_ACCRUAL: PostingProfile(
        profile_type=PostingProfileType.COMMISSION_ACCRUAL,
        profile_name="Commission Accrual",
        description="Accrues commission expense and liability",
        journal_type="ACCRUAL",
        lines=[
            JournalLineTemplate(
                account_code=KenyaAccountCodes.COMMISSION_EXPENSE,
                account_name="Commission Expense",
                debit_formula="{commission_amount}",
                credit_formula="0",
                description_template="Commission for {employee_name} - {period}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.COMMISSION_PAYABLE,
                account_name="Commission Payable",
                debit_formula="0",
                credit_formula="{commission_amount}",
                description_template="Commission payable to {employee_name}",
            ),
        ],
    ),
    
    PostingProfileType.COMMISSION_PAYMENT: PostingProfile(
        profile_type=PostingProfileType.COMMISSION_PAYMENT,
        profile_name="Commission Payment",
        description="Records payment of commission to employee",
        journal_type="PAYMENT",
        lines=[
            JournalLineTemplate(
                account_code=KenyaAccountCodes.COMMISSION_PAYABLE,
                account_name="Commission Payable",
                debit_formula="{commission_amount}",
                credit_formula="0",
                description_template="Commission payment to {employee_name}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.BANK_KCB,
                account_name="Bank Account",
                debit_formula="0",
                credit_formula="{commission_amount}",
                description_template="Commission payment",
            ),
        ],
    ),
    
    PostingProfileType.INVENTORY_DERECOGNITION: PostingProfile(
        profile_type=PostingProfileType.INVENTORY_DERECOGNITION,
        profile_name="Inventory Derecognition (Sale)",
        description="Removes plot from inventory upon ownership transfer",
        journal_type="SALE",
        lines=[
            JournalLineTemplate(
                account_code=KenyaAccountCodes.ACCOUNTS_RECEIVABLE,
                account_name="Accounts Receivable",
                debit_formula="{sale_price}",
                credit_formula="0",
                description_template="Sale of {plot_reference} to {customer_name}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.LAND_SALES_REVENUE,
                account_name="Land Sales Revenue",
                debit_formula="0",
                credit_formula="{sale_price}",
                description_template="Revenue from {plot_reference}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.COST_OF_SALES_LAND,
                account_name="Cost of Sales - Land",
                debit_formula="{cost_of_sales}",
                credit_formula="0",
                description_template="Cost of {plot_reference}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.INVENTORY_LAND,
                account_name="Inventory - Land",
                debit_formula="0",
                credit_formula="{cost_of_sales}",
                description_template="Derecognition of {plot_reference}",
            ),
        ],
    ),
    
    PostingProfileType.PAYROLL: PostingProfile(
        profile_type=PostingProfileType.PAYROLL,
        profile_name="Payroll Journal",
        description="Records monthly payroll",
        journal_type="PAYROLL",
        lines=[
            JournalLineTemplate(
                account_code=KenyaAccountCodes.SALARY_EXPENSE,
                account_name="Salary Expense",
                debit_formula="{gross_pay}",
                credit_formula="0",
                description_template="Payroll for {period}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.PAYE_PAYABLE,
                account_name="PAYE Payable",
                debit_formula="0",
                credit_formula="{paye}",
                description_template="PAYE deducted",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.NHIF_PAYABLE,
                account_name="NHIF Payable",
                debit_formula="0",
                credit_formula="{nhif_employee}",
                description_template="NHIF employee contribution",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.NSSF_PAYABLE,
                account_name="NSSF Payable",
                debit_formula="0",
                credit_formula="{nssf_employee}",
                description_template="NSSF employee contribution",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.HOUSING_LEVY_PAYABLE,
                account_name="Housing Levy Payable",
                debit_formula="0",
                credit_formula="{housing_levy}",
                description_template="Housing levy deducted",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.BANK_KCB,
                account_name="Bank Account",
                debit_formula="0",
                credit_formula="{net_pay}",
                description_template="Net payroll payment",
            ),
        ],
    ),
    
    PostingProfileType.SUPPLIER_INVOICE: PostingProfile(
        profile_type=PostingProfileType.SUPPLIER_INVOICE,
        profile_name="Supplier Invoice",
        description="Records supplier invoice to payables",
        journal_type="PURCHASE",
        lines=[
            JournalLineTemplate(
                account_code="{expense_account}",
                account_name="Expense Account",
                debit_formula="{net_amount}",
                credit_formula="0",
                description_template="Invoice {invoice_number} from {vendor_name}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.ACCOUNTS_PAYABLE,
                account_name="Accounts Payable",
                debit_formula="0",
                credit_formula="{net_amount}",
                description_template="Payable to {vendor_name}",
            ),
        ],
    ),
    
    PostingProfileType.VENDOR_PAYMENT: PostingProfile(
        profile_type=PostingProfileType.VENDOR_PAYMENT,
        profile_name="Vendor Payment",
        description="Records payment to vendor",
        journal_type="PAYMENT",
        lines=[
            JournalLineTemplate(
                account_code=KenyaAccountCodes.ACCOUNTS_PAYABLE,
                account_name="Accounts Payable",
                debit_formula="{payment_amount}",
                credit_formula="0",
                description_template="Payment to {vendor_name}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.BANK_KCB,
                account_name="Bank Account",
                debit_formula="0",
                credit_formula="{net_payment}",
                description_template="Payment voucher {voucher_number}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.PAYE_PAYABLE,  # WHT to KRA
                account_name="Withholding Tax Payable",
                debit_formula="0",
                credit_formula="{withholding_tax}",
                description_template="WHT on payment to {vendor_name}",
            ),
        ],
    ),
    
    PostingProfileType.WRITE_OFF: PostingProfile(
        profile_type=PostingProfileType.WRITE_OFF,
        profile_name="Bad Debt Write-Off",
        description="Writes off uncollectible receivable",
        journal_type="ADJUSTMENT",
        requires_approval=True,
        lines=[
            JournalLineTemplate(
                account_code=KenyaAccountCodes.BAD_DEBT_EXPENSE,
                account_name="Bad Debt Expense",
                debit_formula="{write_off_amount}",
                credit_formula="0",
                description_template="Write-off for {customer_name} - {reason}",
            ),
            JournalLineTemplate(
                account_code=KenyaAccountCodes.ACCOUNTS_RECEIVABLE,
                account_name="Accounts Receivable",
                debit_formula="0",
                credit_formula="{write_off_amount}",
                description_template="Receivable write-off",
            ),
        ],
    ),
}


def get_posting_profile(profile_type: PostingProfileType) -> PostingProfile:
    """Get a posting profile by type."""
    return POSTING_PROFILES.get(profile_type)


def validate_journal_balance(lines: List[Dict[str, Decimal]]) -> bool:
    """Validate that journal lines are balanced."""
    total_debit = sum(line.get('debit', Decimal("0")) for line in lines)
    total_credit = sum(line.get('credit', Decimal("0")) for line in lines)
    return abs(total_debit - total_credit) < Decimal("0.01")









