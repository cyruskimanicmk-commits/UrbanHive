# Finance & Accounting Subsystem Architecture

## Executive Summary

This document outlines the architecture for UrbanHive's Finance and Accounting subsystem - a production-ready, bounded context designed for Kenya-based land selling operations. The system implements true double-entry bookkeeping, complete customer lifecycle management, M-Pesa integration, and statutory compliance.

## Bounded Context Design

### Core Principles

1. **Isolation**: Finance has its own database schema, domain models, and business rules
2. **Integration**: Clean boundaries with Sales, CRM, Land Inventory, Procurement, and Payroll via versioned APIs
3. **System of Record**: Finance is the authoritative source for all monetary facts
4. **Event-Driven**: Other modules submit validated source events; Finance posts through controlled workflows
5. **Immutability**: Posted journals cannot be edited; only reversed or adjusted

### Technology Stack

- **Backend**: Django 4.2+ with Django REST Framework
- **Database**: PostgreSQL (server) + SQLite (offline desktop)
- **Integration**: REST APIs with JWT authentication, signed webhooks
- **Offline Sync**: Custom hybrid sync engine with conflict resolution
- **UI**: React/TypeScript (web) + Electron (desktop)
- **Testing**: pytest, pytest-django, factory_boy

## Domain Model

### 1. Chart of Accounts

```
AccountType (Enum)
├── ASSET
├── LIABILITY
├── EQUITY
├── REVENUE
└── EXPENSE

Account
├── code: string (e.g., "1100-001-KCK")
├── name: string
├── account_type: AccountType
├── parent_account: FK(Account, nullable)
├── location_segment: FK(LocationSegment)
├── project_segment: FK(ProjectSegment)
├── cost_center: FK(CostCenter)
├── is_active: boolean
├── requires_dimension: boolean (parcel, plot, staff, channel)
└── control_account: boolean (subledger driven)

LocationSegment
├── code: string (e.g., "KCK" = Machakos, "JUJ" = Juja)
├── name: string
└── region: string

ProjectSegment
├── code: string
├── name: string
└── status: string

CostCenter
├── code: string
├── name: string
└── manager: FK(Staff)

Dimension
├── dimension_type: string (PARCEL, PLOT, STAFF, CHANNEL)
├── entity_id: string
└── entity_name: string
```

### 2. Journal Engine

```
Journal
├── journal_id: UUID (primary key)
├── journal_number: string (auto-generated, e.g., "JNL-2025-00123")
├── journal_date: date
├── journal_type: FK(JournalType)
├── posting_profile: FK(PostingProfile)
├── source_module: string (SALES, CRM, PROCUREMENT, PAYROLL, MANUAL)
├── source_document_id: UUID
├── source_document_type: string
├── description: string
├── reason_code: FK(ReasonCode)
├── status: string (DRAFT, PENDING_APPROVAL, POSTED, REVERSED)
├── posted_at: datetime
├── posted_by: FK(User)
├── period: FK(AccountingPeriod)
├── idempotency_key: string (unique)
├── reversal_of: FK(Journal, nullable)
└── attachments: M2M(Document)

JournalLine
├── line_id: UUID
├── journal: FK(Journal)
├── line_number: integer
├── account: FK(Account)
├── debit_amount: decimal(19,4)
├── credit_amount: decimal(19,4)
├── currency: string (default KES)
├── exchange_rate: decimal(12,6)
├── dimension_parcel: FK(Parcel, nullable)
├── dimension_plot: FK(Plot, nullable)
├── dimension_staff: FK(Staff, nullable)
├── dimension_channel: FK(Channel, nullable)
├── description: string
└── metadata: jsonb

JournalType
├── code: string (e.g., "SALE", "RECEIPT", "PAYMENT", "ADJUSTMENT")
├── name: string
├── requires_approval: boolean
└── default_posting_profile: FK(PostingProfile)

PostingProfile
├── code: string
├── name: string
├── transaction_type: string
├── debit_account_rule: jsonb
├── credit_account_rule: jsonb
└── dimension_rules: jsonb

ReasonCode
├── code: string (e.g., "DISCOUNT", "WRITEOFF", "CORRECTION")
├── description: string
├── requires_approval: boolean
└── approval_hierarchy: jsonb
```

### 3. Customer Lifecycle

```
Quotation
├── quotation_id: UUID
├── quotation_number: string
├── customer: FK(Customer)
├── parcel: FK(Parcel)
├── plot: FK(Plot)
├── quoted_price: decimal
├── discount_percentage: decimal
├── discount_amount: decimal
├── final_amount: decimal
├── valid_until: date
├── status: string (DRAFT, SENT, ACCEPTED, EXPIRED, CONVERTED)
├── sales_agent: FK(Staff)
└── created_at: datetime

ProFormaInvoice
├── proforma_id: UUID
├── proforma_number: string
├── quotation: FK(Quotation, nullable)
├── customer: FK(Customer)
├── parcel: FK(Parcel)
├── plot: FK(Plot)
├── amount: decimal
├── valid_until: date
├── status: string
└── created_at: datetime

TaxInvoice
├── invoice_id: UUID
├── invoice_number: string (statutory format)
├── invoice_date: date
├── customer: FK(Customer)
├── parcel: FK(Parcel)
├── plot: FK(Plot)
├── subtotal: decimal
├── vat_applicable: boolean
├── vat_rate: decimal
├── vat_amount: decimal
├── stamp_duty: decimal
├── total_amount: decimal
├── status: string (DRAFT, ISSUED, PARTIALLY_PAID, FULLY_PAID, CANCELLED)
├── journal: FK(Journal)
└── attachments: M2M(Document)

Receipt
├── receipt_id: UUID
├── receipt_number: string
├── receipt_date: date
├── customer: FK(Customer)
├── invoice: FK(TaxInvoice, nullable)
├── payment_method: string (CASH, BANK_TRANSFER, CHEQUE, MPESA)
├── payment_reference: string
├── amount: decimal
├── cashbook: FK(Cashbook, nullable)
├── bank_account: FK(BankAccount, nullable)
├── mpesa_transaction: FK(MPesaTransaction, nullable)
├── journal: FK(Journal)
├── status: string (DRAFT, POSTED, RECONCILED, REVERSED)
└── attachments: M2M(Document)

InstallmentSchedule
├── schedule_id: UUID
├── invoice: FK(TaxInvoice)
├── installment_number: integer
├── due_date: date
├── principal_amount: decimal
├── interest_amount: decimal
├── total_amount: decimal
├── status: string (PENDING, PAID, OVERDUE, WAIVED)
└── paid_date: date

Arrears
├── arrears_id: UUID
├── installment: FK(InstallmentSchedule)
├── days_overdue: integer
├── penalty_rate: decimal
├── penalty_amount: decimal
├── status: string (ACTIVE, WAIVED, PAID)
└── waiver_reason: FK(ReasonCode, nullable)

CreditNote
├── credit_note_id: UUID
├── credit_note_number: string
├── credit_note_date: date
├── original_invoice: FK(TaxInvoice)
├── reason_code: FK(ReasonCode)
├── amount: decimal
├── status: string (DRAFT, APPROVED, POSTED, APPLIED)
├── journal: FK(Journal)
└── approval_workflow: FK(ApprovalWorkflow)

Refund
├── refund_id: UUID
├── refund_number: string
├── customer: FK(Customer)
├── credit_note: FK(CreditNote, nullable)
├── refund_amount: decimal
├── refund_method: string (BANK_TRANSFER, CHEQUE, MPESA)
├── refund_reference: string
├── status: string (REQUESTED, APPROVED, PROCESSED, REJECTED)
├── journal: FK(Journal)
└── approval_workflow: FK(ApprovalWorkflow)

ContractMilestone
├── milestone_id: UUID
├── invoice: FK(TaxInvoice)
├── milestone_name: string (e.g., "Deposit", "Site Visit Fee", "Final Payment")
├── required_percentage: decimal
├── required_amount: decimal
├── actual_amount_paid: decimal
├── completion_date: date
├── status: string (PENDING, IN_PROGRESS, COMPLETED, BLOCKED)
├── locks_inventory: boolean
└── triggers_title_transfer: boolean
```

### 4. Cash Management

```
Cashbook
├── cashbook_id: UUID
├── cashbook_code: string
├── name: string (e.g., "Machakos Sales Office Cashbook")
├── location: FK(LocationSegment)
├── account: FK(Account) (linked to GL)
├── opening_balance: decimal
├── current_balance: decimal
├── responsible_user: FK(User)
└── status: string (ACTIVE, CLOSED, SUSPENDED)

BankAccount
├── bank_account_id: UUID
├── account_number: string
├── bank_name: string
├── branch: string
├── account_name: string
├── currency: string
├── account: FK(Account) (linked to GL)
├── opening_balance: decimal
├── current_balance: decimal
└── status: string

MPesaAccount
├── mpesa_account_id: UUID
├── account_type: string (PAYBILL, TILL, LIPA_NA_MPESA)
├── shortcode: string
├── account_name: string
├── account: FK(Account) (linked to GL)
├── opening_balance: decimal
├── current_balance: decimal
└── status: string

MPesaTransaction
├── transaction_id: UUID
├── mpesa_receipt: string (unique)
├── transaction_date: datetime
├── sender_phone: string
├── sender_name: string
├── amount: decimal
├── account: FK(MPesaAccount)
├── reference: string (customer reference)
├── status: string (UNMATCHED, MATCHED, RECONCILED)
└── matched_receipt: FK(Receipt, nullable)

BankReconciliation
├── reconciliation_id: UUID
├── bank_account: FK(BankAccount)
├── statement_date: date
├── statement_opening_balance: decimal
├── statement_closing_balance: decimal
├── book_balance: decimal
├── status: string (IN_PROGRESS, COMPLETED, APPROVED)
├── reconciled_by: FK(User)
└── reconciled_at: datetime

BankReconciliationLine
├── line_id: UUID
├── reconciliation: FK(BankReconciliation)
├── transaction_date: date
├── reference: string
├── description: string
├── amount: decimal
├── matched: boolean
├── matched_receipt: FK(Receipt, nullable)
├── matched_payment: FK(Payment, nullable)
└── timing_difference_days: integer

MPesaReconciliation
├── reconciliation_id: UUID
├── mpesa_account: FK(MPesaAccount)
├── statement_period_start: date
├── statement_period_end: date
├── statement_transactions_count: integer
├── statement_total_amount: decimal
├── system_transactions_count: integer
├── system_total_amount: decimal
├── matched_count: integer
├── unmatched_count: integer
├── variance: decimal
├── status: string
└── reconciled_at: datetime
```

### 5. Approval Workflows

```
ApprovalWorkflow
├── workflow_id: UUID
├── workflow_type: string (DISCOUNT, WRITEOFF, REFUND, CREDIT_NOTE, ETC)
├── entity_type: string
├── entity_id: UUID
├── requested_by: FK(User)
├── requested_at: datetime
├── current_stage: integer
├── status: string (PENDING, APPROVED, REJECTED, CANCELLED)
└── notes: text

ApprovalStage
├── stage_id: UUID
├── workflow: FK(ApprovalWorkflow)
├── stage_number: integer
├── approver_role: FK(Role)
├── approver: FK(User, nullable)
├── approved_at: datetime
├── status: string (PENDING, APPROVED, REJECTED, SKIPPED)
├── comments: text
└── attached_documents: M2M(Document)

WorkflowRule
├── rule_id: UUID
├── workflow_type: string
├── threshold_amount: decimal (nullable)
├── approval_stages: jsonb (list of roles and conditions)
└── is_active: boolean
```

### 6. Period Controls

```
AccountingPeriod
├── period_id: UUID
├── year: integer
├── period_number: integer (1-12 for monthly)
├── period_name: string (e.g., "January 2025")
├── start_date: date
├── end_date: date
├── status: string (OPEN, SOFT_CLOSED, HARD_CLOSED, LOCKED)
├── closed_by: FK(User, nullable)
├── closed_at: datetime
└── notes: text

PeriodCloseChecklist
├── checklist_id: UUID
├── period: FK(AccountingPeriod)
├── check_name: string (e.g., "All receipts reconciled")
├── check_type: string (BLOCKING, WARNING, INFO)
├── status: string (PENDING, PASSED, FAILED, WAIVED)
├── checked_by: FK(User, nullable)
├── checked_at: datetime
└── waiver_reason: text

RetainedEarnings
├── entry_id: UUID
├── period: FK(AccountingPeriod)
├── net_income: decimal
├── retained_earnings_account: FK(Account)
├── journal: FK(Journal)
└── posted_at: datetime
```

### 7. Document Management

```
Document
├── document_id: UUID
├── document_type: string (CONTRACT, INVOICE, RECEIPT, BANK_SLIP, MPESA, SEARCH, TRANSFER)
├── file_path: string
├── file_name: string
├── file_size: integer
├── mime_type: string
├── uploaded_by: FK(User)
├── uploaded_at: datetime
├── entity_type: string
├── entity_id: UUID
├── is_mandatory: boolean
└── checksum: string (for integrity)
```

### 8. Audit Trail

```
AuditEvent
├── event_id: UUID
├── event_type: string
├── event_timestamp: datetime
├── user: FK(User)
├── entity_type: string
├── entity_id: UUID
├── action: string (CREATE, UPDATE, DELETE, POST, REVERSE)
├── old_values: jsonb
├── new_values: jsonb
├── ip_address: string
├── user_agent: string
└── session_id: string

IntegrationEvent
├── event_id: UUID
├── idempotency_key: string (unique)
├── source_module: string
├── event_type: string
├── payload: jsonb
├── received_at: datetime
├── processed_at: datetime
├── status: string (PENDING, PROCESSED, FAILED, DUPLICATE)
├── error_message: text
└── retry_count: integer

OutboxMessage
├── message_id: UUID
├── aggregate_type: string
├── aggregate_id: UUID
├── event_type: string
├── payload: jsonb
├── created_at: datetime
├── published_at: datetime
├── status: string (PENDING, PUBLISHED, FAILED)
└── retry_count: integer
```

## Integration Layer

### API Versioning

- Base URL: `/api/finance/v1/`
- Version in URL path
- Backward compatibility maintained for 2 versions
- Deprecation notices 90 days before removal

### Authentication & Authorization

- JWT tokens with 1-hour expiry
- Refresh tokens with 7-day expiry
- Role-based access control (RBAC)
- Segregation of duties enforced
- API key authentication for system integrations

### Webhook Signatures

```python
# Webhook payload structure
{
    "event_id": "uuid",
    "event_type": "sale.completed",
    "timestamp": "2025-12-19T10:30:00Z",
    "idempotency_key": "unique-key",
    "signature": "hmac-sha256-signature",
    "data": {
        # Event-specific data
    }
}

# Signature verification
signature = hmac.new(
    secret_key,
    f"{timestamp}.{event_id}.{json_payload}".encode(),
    hashlib.sha256
).hexdigest()
```

### Integration Events

#### From Sales Module

1. **sale.quotation_created**
2. **sale.quotation_accepted**
3. **sale.invoice_required**
4. **sale.payment_received**
5. **sale.deal_completed**

#### From CRM Module

1. **customer.created**
2. **customer.updated**
3. **customer.verified**

#### From Land Inventory

1. **inventory.reserved**
2. **inventory.locked**
3. **inventory.released**
4. **inventory.transferred**

#### From Procurement

1. **procurement.po_created**
2. **procurement.po_approved**
3. **procurement.goods_received**
4. **procurement.invoice_received**

#### From Payroll

1. **payroll.commission_calculated**
2. **payroll.salary_processed**
3. **payroll.deduction_required**

### Finance Outbound Events

1. **finance.invoice_posted**
2. **finance.receipt_posted**
3. **finance.payment_cleared**
4. **finance.funds_available**
5. **finance.title_transfer_approved**

## Offline-First Architecture

### Desktop App Sync Strategy

```
┌─────────────────┐
│  Desktop Client │
│    (Electron)   │
└────────┬────────┘
         │
         │ SQLite Local DB
         │
    ┌────▼─────┐
    │  Sync    │
    │  Engine  │
    └────┬─────┘
         │
         │ HTTPS + JWT
         │
    ┌────▼─────┐
    │  Server  │
    │  (Django)│
    └──────────┘
```

### Conflict Resolution Rules

1. **Server Wins**: For master data (chart of accounts, customers)
2. **Last Write Wins**: For draft documents
3. **Manual Merge**: For posted journals (rare, requires approval)
4. **Deterministic**: Same inputs always produce same output

### Sync Protocol

```
1. Client sends sync request with last_sync_timestamp
2. Server returns changes since timestamp
3. Client applies changes locally
4. Client sends local changes with idempotency_keys
5. Server validates and applies (or rejects)
6. Server confirms with new sync_timestamp
7. Client marks records as synced
```

## Reporting Architecture

### Report Types

1. **Statutory Reports**
   - Trial Balance
   - General Ledger
   - Statement of Financial Position (Balance Sheet)
   - Statement of Profit or Loss (Income Statement)
   - Statement of Cash Flows

2. **Management Reports**
   - Aged Receivables
   - Customer Statements
   - Commission Reports
   - Procurement Spend Analysis
   - Parcel Profitability by Location

3. **Tax Reports**
   - VAT Summary
   - Withholding Tax
   - Stamp Duty Register
   - Capital Gains Tax Support

### Report Generation

- On-demand generation with caching
- Scheduled generation for period-end
- Drill-down from summary to detail
- Export to Excel (openpyxl) and PDF (ReportLab)
- Audit trail of report access

## Security & Compliance

### Role-Based Access Control

```
Roles:
├── Finance Director (full access)
├── Finance Manager (approve, post, close)
├── Accountant (prepare, post)
├── Accounts Clerk (data entry)
├── Cashier (receipts, cashbook)
├── Auditor (read-only, audit trail)
└── System Admin (config, not transactions)

Segregation of Duties:
- User who creates cannot approve
- User who posts cannot reconcile
- User who receives payment cannot process refund
```

### Data Protection

- Encryption at rest (database-level)
- Encryption in transit (TLS 1.3)
- PII masking in logs
- GDPR/PDPA compliant audit trails
- Backup retention: 7 years

### Audit Requirements

- Every transaction has audit trail
- User action logs retained indefinitely
- Document attachments linked to transactions
- Immutable event log
- Tamper-evident journal chain

## Tax & Statutory Compliance (Kenya)

### Corporate Income Tax

- Tax rate: 30% (configurable)
- Quarterly provisional tax
- Annual return support

### Value Added Tax (VAT)

- Standard rate: 16%
- Zero-rated and exempt tracking
- Monthly/quarterly returns
- Input/output VAT ledgers

### Stamp Duty

- Tracking by transaction type
- Rate management by property value
- Compliance reporting

### Capital Gains Tax

- Tracking on property disposal
- 5% on transfer of land/buildings
- Exemption tracking (primary residence, etc.)

### Statutory Deadlines

- VAT Return: 20th of following month
- PAYE Return: 9th of following month
- Corporate Tax: 4 months after year-end
- Audit: 6 months after year-end

## Performance Considerations

### Database Optimization

- Indexed on: journal_date, posting_date, customer_id, account_code
- Partitioning: journals by year
- Archiving: closed periods after 2 years to archive schema

### Caching Strategy

- Chart of accounts: Redis, 24-hour TTL
- Exchange rates: Redis, 1-hour TTL
- Report results: Redis, based on period status

### Scalability

- Read replicas for reporting
- Background jobs for period close
- Async webhook processing
- Batch posting for bulk transactions

## Deployment Architecture

```
Production:
├── Web Tier (Django + Gunicorn)
├── API Tier (Django REST Framework)
├── Background Workers (Celery)
├── Database (PostgreSQL 14+)
├── Cache (Redis 7+)
├── Message Queue (Redis/RabbitMQ)
├── File Storage (S3-compatible)
└── Monitoring (Prometheus + Grafana)

Desktop:
├── Electron + React
├── SQLite database
├── Local file storage
└── Auto-update mechanism
```

## Testing Strategy

### Unit Tests

- Domain model validation
- Business rule enforcement
- Calculation accuracy

### Integration Tests

- API endpoints
- Webhook processing
- Database transactions

### End-to-End Tests

- Complete customer lifecycle
- Cash reconciliation workflow
- Period close process

### Posting Integrity Tests

- Double-entry balance verification
- Account balance reconciliation
- Period totals validation

## Runbook Scenarios

### 1. Failed Journal Posting

**Symptoms**: Journal stuck in PENDING_APPROVAL
**Resolution**:
1. Check audit log for error
2. Validate account balances
3. If imbalanced, create adjusting journal
4. If duplicate idempotency_key, mark as processed
5. Retry posting with new transaction

### 2. M-Pesa Reconciliation Variance

**Symptoms**: Statement total ≠ System total
**Resolution**:
1. Run reconciliation report
2. Check for timing differences (cutoff time)
3. Verify unmatched transactions
4. Match by phone number + amount ± tolerance
5. Post unmatched as "Suspense" for investigation
6. Create adjustment journal after resolution

### 3. Period Close Failure

**Symptoms**: Cannot close period due to failed checks
**Resolution**:
1. Review checklist failures
2. Address blocking items:
   - Unposted journals → Post or void
   - Unreconciled cashbooks → Complete reconciliation
   - Missing approvals → Obtain or waive with reason
3. Re-run period close
4. Generate retained earnings journal
5. Lock period

### 4. Reversal Required

**Symptoms**: Posted journal needs correction
**Resolution**:
1. Create reversal journal referencing original
2. Post reversal (automatically creates opposite entries)
3. Create corrected journal
4. Post corrected journal
5. Link all three in audit trail

### 5. Sync Conflict

**Symptoms**: Desktop client cannot sync
**Resolution**:
1. Check idempotency keys
2. If duplicate: Mark local as synced
3. If conflict: Apply server-wins rule
4. If local has unsynced posts: Manual review required
5. Force full sync if corruption suspected

## Success Metrics

- **Posting Accuracy**: 100% balanced journals
- **Reconciliation Rate**: >95% auto-matched within 24 hours
- **Period Close Time**: <4 hours for month-end
- **Audit Compliance**: 100% traceable transactions
- **Sync Success Rate**: >99.9% within 5 minutes
- **Report Generation**: <30 seconds for standard reports

## Next Steps

1. Database migrations
2. Core domain models
3. Journal engine
4. Customer lifecycle
5. Cash management
6. Approval workflows
7. Period controls
8. Reporting
9. Integration layer
10. UI components
11. Automated tests
12. Deployment scripts

---

**Document Version**: 1.0  
**Last Updated**: 2025-12-19  
**Maintained By**: Finance Development Team





