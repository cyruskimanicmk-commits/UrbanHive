Finance Subsystem Design
=====================

The UrbanHive Finance subsystem provides enterprise-grade double-entry accounting with full integration to the real estate management system. It maintains the system of record for all monetary facts while providing comprehensive reporting and compliance capabilities.

## Core Accounting Principles

### Double-Entry Accounting
Every transaction affects at least two accounts:
- **Debit**: Increases assets, expenses; decreases liabilities, equity, revenue
- **Credit**: Decreases assets, expenses; increases liabilities, equity, revenue

**Fundamental Equation**:
```
Assets = Liabilities + Equity + Revenue - Expenses
```

### Chart of Accounts Structure
```sql
-- Chart of Accounts
CREATE TABLE accounts (
  id UUID PRIMARY KEY,
  code VARCHAR(20) UNIQUE NOT NULL,
  name VARCHAR(200) NOT NULL,
  type VARCHAR(50) NOT NULL, -- asset, liability, equity, revenue, expense
  subtype VARCHAR(50), -- current_asset, fixed_asset, etc.
  parent_id UUID REFERENCES accounts(id),
  is_active BOOLEAN DEFAULT true,
  created_at TIMESTAMP NOT NULL
);

-- Account Types Hierarchy
INSERT INTO accounts (code, name, type, subtype) VALUES
  ('1000', 'ASSETS', 'asset', 'header'),
  ('1100', 'Current Assets', 'asset', 'current'),
  ('1110', 'Cash and Cash Equivalents', 'asset', 'cash'),
  ('1111', 'Petty Cash', 'asset', 'cash'),
  ('1112', 'Bank Account - KCB', 'asset', 'cash'),
  ('1113', 'M-Pesa Account', 'asset', 'cash'),
  ('1120', 'Accounts Receivable', 'asset', 'receivable'),
  ('1130', 'Inventory', 'asset', 'inventory'),
  ('1200', 'Fixed Assets', 'asset', 'fixed'),
  ('1210', 'Land and Buildings', 'asset', 'property'),
  ('1220', 'Equipment', 'asset', 'equipment'),

  ('2000', 'LIABILITIES', 'liability', 'header'),
  ('2100', 'Current Liabilities', 'liability', 'current'),
  ('2110', 'Accounts Payable', 'liability', 'payable'),
  ('2120', 'Customer Deposits', 'liability', 'deposit'),
  ('2130', 'Loans Payable', 'liability', 'loan'),

  ('3000', 'EQUITY', 'equity', 'header'),
  ('3100', 'Share Capital', 'equity', 'capital'),
  ('3200', 'Retained Earnings', 'equity', 'retained'),

  ('4000', 'REVENUE', 'revenue', 'header'),
  ('4100', 'Sales Revenue', 'revenue', 'sales'),
  ('4110', 'Land Sales', 'revenue', 'land_sales'),
  ('4120', 'Commission Income', 'revenue', 'commission'),

  ('5000', 'EXPENSES', 'expense', 'header'),
  ('5100', 'Cost of Sales', 'expense', 'cost_of_sales'),
  ('5110', 'Land Acquisition Cost', 'expense', 'acquisition'),
  ('5200', 'Operating Expenses', 'expense', 'operating'),
  ('5210', 'Marketing', 'expense', 'marketing'),
  ('5220', 'Salaries', 'expense', 'salaries');
```

## Journal Entry System

### Journal Entry Structure
```sql
CREATE TABLE journal_entries (
  id UUID PRIMARY KEY,
  entry_number VARCHAR(20) UNIQUE NOT NULL,
  reference_date DATE NOT NULL,
  posting_date DATE NOT NULL,
  period VARCHAR(7) NOT NULL, -- YYYY-MM
  journal_type VARCHAR(50) NOT NULL,
  source_module VARCHAR(50) NOT NULL, -- real_estate, manual, integration
  source_reference VARCHAR(100), -- deal_id, receipt_id, etc.
  description TEXT NOT NULL,
  total_debit DECIMAL(15,2) NOT NULL DEFAULT 0,
  total_credit DECIMAL(15,2) NOT NULL DEFAULT 0,
  status VARCHAR(20) DEFAULT 'draft', -- draft, posted, reversed
  posted_by UUID REFERENCES users(id),
  posted_at TIMESTAMP,
  approved_by UUID REFERENCES users(id),
  approved_at TIMESTAMP,
  created_at TIMESTAMP NOT NULL,
  updated_at TIMESTAMP NOT NULL,

  CHECK (total_debit = total_credit),
  CHECK (status IN ('draft', 'posted', 'reversed'))
);

CREATE TABLE journal_lines (
  id UUID PRIMARY KEY,
  journal_entry_id UUID NOT NULL REFERENCES journal_entries(id),
  account_id UUID NOT NULL REFERENCES accounts(id),
  description TEXT,
  debit DECIMAL(15,2) DEFAULT 0,
  credit DECIMAL(15,2) DEFAULT 0,
  dimension_1 VARCHAR(100), -- project, department, etc.
  dimension_2 VARCHAR(100),
  dimension_3 VARCHAR(100),

  CHECK ((debit = 0 AND credit > 0) OR (debit > 0 AND credit = 0))
);
```

### Journal Types
- **SALE**: Revenue from land/plot sales
- **RECEIPT**: Customer payment receipts
- **PAYMENT**: Vendor/supplier payments
- **REFUND**: Customer refunds
- **CREDIT_NOTE**: Credit note issuance
- **DEPOSIT**: Customer deposit receipts
- **ADJUSTMENT**: Accounting adjustments
- **ACCRUAL**: Period-end accruals
- **REVERSAL**: Journal reversal entries
- **CLOSING**: Period-end closing entries
- **OPENING**: New period opening balances

### Automated Journal Creation
```python
class JournalService:
    def create_sale_journal(self, deal_id, amount, plot_id):
        """Create journal for land sale"""
        entry = JournalEntry.objects.create(
            journal_type='SALE',
            source_module='real_estate',
            source_reference=str(deal_id),
            description=f'Sale of plot {plot_id}',
            total_debit=amount,
            total_credit=amount
        )

        # Debit: Accounts Receivable
        JournalLine.objects.create(
            journal_entry=entry,
            account=self.get_account('1120'),  # Accounts Receivable
            debit=amount,
            dimension_1=f'plot:{plot_id}'
        )

        # Credit: Sales Revenue
        JournalLine.objects.create(
            journal_entry=entry,
            account=self.get_account('4110'),  # Land Sales
            credit=amount,
            dimension_1=f'plot:{plot_id}'
        )

        return entry

    def create_receipt_journal(self, receipt_id, amount, deal_id):
        """Create journal for payment receipt"""
        entry = JournalEntry.objects.create(
            journal_type='RECEIPT',
            source_module='real_estate',
            source_reference=str(receipt_id),
            description=f'Payment receipt for deal {deal_id}',
            total_debit=amount,
            total_credit=amount
        )

        # Debit: Cash/Bank
        JournalLine.objects.create(
            journal_entry=entry,
            account=self.get_account('1112'),  # Bank Account
            debit=amount
        )

        # Credit: Accounts Receivable
        JournalLine.objects.create(
            journal_entry=entry,
            account=self.get_account('1120'),  # Accounts Receivable
            credit=amount,
            dimension_1=f'deal:{deal_id}'
        )

        return entry
```

## Cash Management

### Bank Reconciliation
```sql
CREATE TABLE bank_statements (
  id UUID PRIMARY KEY,
  account_id UUID NOT NULL REFERENCES accounts(id),
  statement_date DATE NOT NULL,
  opening_balance DECIMAL(15,2) NOT NULL,
  closing_balance DECIMAL(15,2) NOT NULL,
  transactions JSONB, -- Array of statement transactions
  imported_at TIMESTAMP NOT NULL,
  reconciled_by UUID REFERENCES users(id),
  reconciled_at TIMESTAMP
);

CREATE TABLE reconciliation_items (
  id UUID PRIMARY KEY,
  bank_statement_id UUID NOT NULL REFERENCES bank_statements(id),
  journal_entry_id UUID REFERENCES journal_entries(id),
  statement_transaction JSONB NOT NULL,
  match_type VARCHAR(20), -- exact, partial, manual
  reconciled_amount DECIMAL(15,2) NOT NULL,
  reconciled_at TIMESTAMP NOT NULL
);
```

### M-Pesa Integration
- **Transaction Import**: Automatic import via M-Pesa API
- **Reference Matching**: Automatic matching to receipts
- **Manual Reconciliation**: UI for unmatched transactions
- **Fee Accounting**: Automatic M-Pesa fee posting

## Receivables Management

### Customer Statements
```python
class ReceivablesService:
    def generate_customer_statement(self, party_id, start_date, end_date):
        """Generate customer statement with aging"""
        transactions = JournalEntry.objects.filter(
            journal_lines__account__code='1120',  # Accounts Receivable
            journal_lines__dimension_1=f'party:{party_id}',
            posting_date__range=(start_date, end_date)
        ).distinct()

        statement = {
            'customer_id': party_id,
            'period': f'{start_date} to {end_date}',
            'opening_balance': self.get_opening_balance(party_id, start_date),
            'transactions': [],
            'closing_balance': 0,
            'aging': {
                'current': 0,
                '30_days': 0,
                '60_days': 0,
                '90_days': 0,
                '120_days_plus': 0
            }
        }

        # Process transactions and calculate aging
        # ... implementation details

        return statement
```

### Aged Receivables Report
- **Current**: 0-30 days
- **30 Days**: 31-60 days
- **60 Days**: 61-90 days
- **90 Days**: 91-120 days
- **120+ Days**: Over 120 days

## Period Controls

### Accounting Periods
```sql
CREATE TABLE accounting_periods (
  id UUID PRIMARY KEY,
  period VARCHAR(7) UNIQUE NOT NULL, -- YYYY-MM
  status VARCHAR(20) NOT NULL DEFAULT 'open', -- open, closed, locked
  start_date DATE NOT NULL,
  end_date DATE NOT NULL,
  closed_by UUID REFERENCES users(id),
  closed_at TIMESTAMP,
  created_at TIMESTAMP NOT NULL
);

-- Period Close Checklist
CREATE TABLE period_close_tasks (
  id UUID PRIMARY KEY,
  period_id UUID NOT NULL REFERENCES accounting_periods(id),
  task_name VARCHAR(200) NOT NULL,
  task_type VARCHAR(50) NOT NULL, -- reconciliation, adjustment, review
  status VARCHAR(20) DEFAULT 'pending', -- pending, completed, skipped
  completed_by UUID REFERENCES users(id),
  completed_at TIMESTAMP,
  notes TEXT
);
```

### Period Close Process
1. **Reconciliations Complete**: All bank statements reconciled
2. **Adjustments Posted**: Accruals, prepayments, depreciation
3. **Reviews Complete**: Management review of financials
4. **Lock Period**: Prevent further postings
5. **Carry Forward**: Opening balances for next period

## Reporting System

### Financial Statements

#### Trial Balance
```python
def generate_trial_balance(period):
    """Generate trial balance for period"""
    accounts = Account.objects.all()
    trial_balance = []

    for account in accounts:
        debits = JournalLine.objects.filter(
            journal_entry__period=period,
            journal_entry__status='posted',
            account=account
        ).aggregate(total=Sum('debit'))['total'] or 0

        credits = JournalLine.objects.filter(
            journal_entry__period=period,
            journal_entry__status='posted',
            account=account
        ).aggregate(total=Sum('credit'))['total'] or 0

        balance = debits - credits

        trial_balance.append({
            'account_code': account.code,
            'account_name': account.name,
            'debit': debits,
            'credit': credits,
            'balance': balance
        })

    return trial_balance
```

#### Income Statement (P&L)
```python
def generate_income_statement(start_period, end_period):
    """Generate income statement"""
    revenue_accounts = Account.objects.filter(type='revenue')
    expense_accounts = Account.objects.filter(type='expense')

    total_revenue = self.sum_account_balances(revenue_accounts, start_period, end_period)
    total_expenses = self.sum_account_balances(expense_accounts, start_period, end_period)

    gross_profit = total_revenue - self.get_cost_of_sales(start_period, end_period)
    operating_profit = gross_profit - self.get_operating_expenses(start_period, end_period)
    net_profit = operating_profit - self.get_other_expenses(start_period, end_period)

    return {
        'total_revenue': total_revenue,
        'cost_of_sales': self.get_cost_of_sales(start_period, end_period),
        'gross_profit': gross_profit,
        'operating_expenses': self.get_operating_expenses(start_period, end_period),
        'operating_profit': operating_profit,
        'other_expenses': self.get_other_expenses(start_period, end_period),
        'net_profit': net_profit
    }
```

#### Balance Sheet
```python
def generate_balance_sheet(as_of_date):
    """Generate balance sheet"""
    assets = self.sum_account_type('asset', as_of_date)
    liabilities = self.sum_account_type('liability', as_of_date)
    equity = self.sum_account_type('equity', as_of_date)

    return {
        'assets': assets,
        'liabilities': liabilities,
        'equity': equity,
        'total_liabilities_equity': liabilities + equity
    }
```

### Management Reports

#### Cash Flow Statement
- **Operating Activities**: Receipts from customers, payments to suppliers
- **Investing Activities**: Land purchases, equipment purchases
- **Financing Activities**: Loans, equity contributions

#### Profitability by Parcel/Project
```python
def profitability_by_project(project_id, period):
    """Calculate profitability for a project"""
    # Revenue from sales
    revenue = JournalLine.objects.filter(
        journal_entry__period=period,
        journal_entry__status='posted',
        account__code='4110',  # Land Sales
        dimension_1=f'project:{project_id}'
    ).aggregate(total=Sum('credit'))['total'] or 0

    # Cost of land acquisition
    land_cost = JournalLine.objects.filter(
        journal_entry__period=period,
        journal_entry__status='posted',
        account__code='5110',  # Land Acquisition Cost
        dimension_1=f'project:{project_id}'
    ).aggregate(total=Sum('debit'))['total'] or 0

    # Other project costs
    other_costs = JournalLine.objects.filter(
        journal_entry__period__lte=period,
        journal_entry__status='posted',
        account__type='expense',
        dimension_1=f'project:{project_id}'
    ).aggregate(total=Sum('debit'))['total'] or 0

    return {
        'revenue': revenue,
        'land_cost': land_cost,
        'other_costs': other_costs,
        'gross_profit': revenue - land_cost,
        'net_profit': revenue - land_cost - other_costs,
        'margin_percentage': ((revenue - land_cost - other_costs) / revenue * 100) if revenue > 0 else 0
    }
```

### Export Capabilities
- **Excel Export**: Formatted spreadsheets with formulas
- **PDF Reports**: Professional layout with charts
- **CSV Export**: Raw data for external analysis
- **API Access**: Programmatic access for BI tools

## Integration with Real Estate System

### Event-Driven Posting
- **Deal Created**: Create receivable entry
- **Payment Received**: Post cash receipt journal
- **Refund Issued**: Post refund journal
- **Commission Earned**: Accrue commission revenue
- **Period Close**: Generate closing entries

### Controlled Data Flow
- **Finance as Source of Truth**: Only Finance can post monetary journals
- **Real Estate Events**: Trigger Finance workflows but don't post directly
- **Approval Workflows**: High-value transactions require Finance approval
- **Audit Trail**: Complete traceability from real estate actions to financial postings

## Compliance & Audit

### Audit Trail
- **Immutable Logs**: All journal changes logged with full context
- **User Attribution**: Every posting linked to user who performed action
- **Approval Records**: Digital signatures on high-risk transactions
- **Change History**: Complete history of account balances and transactions

### Regulatory Reporting
- **Kenya Revenue Authority**: Tax computations and filings
- **Financial Statements**: Audit-ready reports
- **Regulatory Filings**: Automated preparation of required reports
- **Data Retention**: 7-year retention for audit purposes

This Finance subsystem provides robust, compliant accounting capabilities while maintaining tight integration with the real estate operations, ensuring accurate financial reporting and regulatory compliance.
