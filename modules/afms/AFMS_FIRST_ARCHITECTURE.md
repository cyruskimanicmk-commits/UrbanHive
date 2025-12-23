# AFMS-First Finance Architecture

## Executive Summary

The Accounting & Finance Management System (AFMS) is the **single source of truth** for all monetary facts in the UrbanHive Kenya land selling ecosystem. This architecture enforces strict ownership boundaries where REMS (Real Estate Management System) handles operations and property management, while AFMS exclusively owns all financial and accounting concerns.

---

## System Architecture Diagram

```
┌───────────────────────────────────────────────────────────────────────────────────────────┐
│                              URBANHIVE ECOSYSTEM                                           │
├───────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                           │
│  ┌─────────────────────────────────────────────────────────────────────────────────────┐  │
│  │                              WEBSITE MODULE                                          │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐                │  │
│  │  │   Lead      │  │  Listing    │  │   Client    │  │   Content   │                │  │
│  │  │  Capture    │  │   Display   │  │   Portal    │  │    CMS      │                │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘                │  │
│  └─────────────────────────────────────────────────────────────────────────────────────┘  │
│                                          │                                                │
│                                          │ Leads, Inquiries, Portal Actions              │
│                                          ▼                                                │
│  ┌─────────────────────────────────────────────────────────────────────────────────────┐  │
│  │                         INTEGRATION LAYER (Central Nervous System)                   │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────┐  │  │
│  │  │  Versioned  │  │   Signed    │  │   Event     │  │ Idempotency │  │  Outbox   │  │  │
│  │  │    APIs     │  │  Webhooks   │  │    Bus      │  │    Keys     │  │  Pattern  │  │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘  └───────────┘  │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────┐  │  │
│  │  │   Retry     │  │    DLQ      │  │  Connector  │  │   RBAC      │  │  Audit    │  │  │
│  │  │   Engine    │  │  Handler    │  │   Health    │  │  Enforcer   │  │  Logger   │  │  │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘  └───────────┘  │  │
│  └─────────────────────────────────────────────────────────────────────────────────────┘  │
│              │                                                        │                   │
│              │ REMS-to-AFMS Commands                                 │ AFMS-to-REMS      │
│              │ (Finance Requests)                                    │ Events            │
│              ▼                                                        ▼ (Confirmed        │
│  ┌─────────────────────────────────────┐    ┌─────────────────────────────────────────┐  │
│  │              REMS MODULE            │    │               AFMS MODULE               │  │
│  │         (Operations Owner)          │◄───│         (Finance Source of Truth)       │  │
│  │                                     │    │                                         │  │
│  │  ┌───────────────────────────────┐  │    │  ┌─────────────────────────────────────┐│  │
│  │  │        Land Inventory          │  │    │  │          GENERAL LEDGER            ││  │
│  │  │  • Counties, Localities        │  │    │  │  • Chart of Accounts               ││  │
│  │  │  • Parcels, Projects           │  │    │  │  • Double-Entry Journals           ││  │
│  │  │  • Plots (Status: AFMS-gated)  │  │    │  │  • Period Framework                ││  │
│  │  └───────────────────────────────┘  │    │  │  • Trial Balance                    ││  │
│  │                                     │    │  └─────────────────────────────────────┘│  │
│  │  ┌───────────────────────────────┐  │    │                                         │  │
│  │  │        Deal Management         │  │    │  ┌─────────────────────────────────────┐│  │
│  │  │  • Reservations               │  │    │  │         CUSTOMER SUBLEDGER          ││  │
│  │  │  • Contracts                  │  │    │  │  • Customer Accounts                ││  │
│  │  │  • Ownership Transfer         │  │    │  │  • Payment Schedules                ││  │
│  │  │    (Blocked until AFMS clears)│  │    │  │  • Receivables Aging                ││  │
│  │  └───────────────────────────────┘  │    │  │  • Unapplied Cash Control           ││  │
│  │                                     │    │  └─────────────────────────────────────┘│  │
│  │  ┌───────────────────────────────┐  │    │                                         │  │
│  │  │        Survey & Planning       │  │    │  ┌─────────────────────────────────────┐│  │
│  │  │  • Survey Milestones          │  │    │  │          VENDOR SUBLEDGER           ││  │
│  │  │  • Title Processing           │  │    │  │  • Vendor Accounts                  ││  │
│  │  │  • Document Collection        │  │    │  │  • Purchase Orders                  ││  │
│  │  └───────────────────────────────┘  │    │  │  • Payables Aging                   ││  │
│  │                                     │    │  │  • Accruals & Prepayments           ││  │
│  │  ┌───────────────────────────────┐  │    │  └─────────────────────────────────────┘│  │
│  │  │        Document Packs          │  │    │                                         │  │
│  │  │  • Reservation Pack           │  │    │  ┌─────────────────────────────────────┐│  │
│  │  │  • Contract Pack              │  │    │  │            CASHBOOKS                ││  │
│  │  │  • Payment Pack               │  │    │  │  • Bank Accounts (KCB, Equity)      ││  │
│  │  │  • Transfer Pack              │  │    │  │  • M-Pesa Ledgers                   ││  │
│  │  │    (Completion gates AFMS)    │  │    │  │  • Flutterwave Settlement           ││  │
│  │  └───────────────────────────────┘  │    │  │  • Statement Lines                  ││  │
│  │                                     │    │  │  • Matching Engine                  ││  │
│  │  ┌───────────────────────────────┐  │    │  └─────────────────────────────────────┘│  │
│  │  │     HR & Employee Records      │  │    │                                         │  │
│  │  │  • Staff Profiles             │  │    │  ┌─────────────────────────────────────┐│  │
│  │  │  • Lead Attribution           │  │    │  │      INVENTORY & COST LEDGER        ││  │
│  │  │    (Locked at Reservation)    │  │    │  │  • Cost Codes by Location           ││  │
│  │  └───────────────────────────────┘  │    │  │  • Project Cost Capitalization      ││  │
│  └─────────────────────────────────────┘    │  │  • Cost of Sales                    ││  │
│                                              │  │  • Profitability by County/Project ││  │
│                                              │  └─────────────────────────────────────┘│  │
│                                              │                                         │  │
│                                              │  ┌─────────────────────────────────────┐│  │
│                                              │  │       INVOICES & RECEIPTS           ││  │
│                                              │  │  • Sales Invoices                   ││  │
│                                              │  │  • Credit Notes                     ││  │
│                                              │  │  • Payment Receipts                 ││  │
│                                              │  │  • Refunds & Reversals              ││  │
│                                              │  └─────────────────────────────────────┘│  │
│                                              │                                         │  │
│                                              │  ┌─────────────────────────────────────┐│  │
│                                              │  │     COMMISSIONS & PAYROLL           ││  │
│                                              │  │  • Commission Calculations          ││  │
│                                              │  │  • Clawbacks & Adjustments          ││  │
│                                              │  │  • Payroll Journals                 ││  │
│                                              │  │  • Statutory Deductions             ││  │
│                                              │  └─────────────────────────────────────┘│  │
│                                              │                                         │  │
│                                              │  ┌─────────────────────────────────────┐│  │
│                                              │  │     TAX & STATUTORY REPORTING       ││  │
│                                              │  │  • VAT Tracking                     ││  │
│                                              │  │  • Withholding Tax                  ││  │
│                                              │  │  • Stamp Duty                       ││  │
│                                              │  │  • Capital Gains Support            ││  │
│                                              │  │  • KRA iTax Export                  ││  │
│                                              │  └─────────────────────────────────────┘│  │
│                                              │                                         │  │
│                                              │  ┌─────────────────────────────────────┐│  │
│                                              │  │       PROCUREMENT & PAYABLES        ││  │
│                                              │  │  • Purchase Requests                ││  │
│                                              │  │  • Purchase Orders                  ││  │
│                                              │  │  • Goods Received Notes             ││  │
│                                              │  │  • Supplier Invoices                ││  │
│                                              │  │  • Payment Vouchers                 ││  │
│                                              │  └─────────────────────────────────────┘│  │
│                                              └─────────────────────────────────────────┘  │
│                                                                                           │
└───────────────────────────────────────────────────────────────────────────────────────────┘

```

---

## Ownership Boundaries

### AFMS Exclusive Ownership (REMS Cannot Touch)

| Domain | AFMS Responsibilities |
|--------|----------------------|
| **Invoices** | Create, post, credit note, void |
| **Receipts** | Generate, post, reverse, clear |
| **Journals** | Create, validate balance, post, reverse |
| **Reconciliations** | Bank, M-Pesa, gateway matching and approval |
| **Cashbooks** | All cash/bank/mobile money ledger entries |
| **Commissions** | Calculate, accrue, make payable, clawback |
| **Payroll Postings** | Gross, deductions, employer contributions, journals |
| **Tax Outputs** | VAT, WHT, stamp duty, capital gains computations |
| **Period Close** | Soft close checks, hard close locks, carry forward |
| **Subledgers** | Customer AR, Vendor AP, daily reconciliation |
| **Cost Ledger** | Cost capitalization, allocation, derecognition |
| **Profitability** | Revenue vs cost matching, margin calculations |

### REMS Exclusive Ownership (AFMS Cannot Touch)

| Domain | REMS Responsibilities |
|--------|----------------------|
| **Land Inventory** | Counties, localities, parcels, projects, plots |
| **Deals** | Reservations, contracts, deal lifecycle |
| **Document Packs** | Collection, verification, completeness gates |
| **Survey & Planning** | Survey milestones, title processing |
| **HR Records** | Staff profiles, employment data |
| **Lead Attribution** | Sales agent assignment, locked at reservation |
| **Customer Communications** | SMS, email, WhatsApp notifications |

### Shared Concerns (Via Integration Layer)

| Concern | Integration Approach |
|---------|---------------------|
| **Plot Status** | REMS manages status, but `Reserved` and `SoldComplete` transitions require AFMS milestone events |
| **Ownership Transfer** | REMS manages transfer task, but blocked until AFMS confirms `ClearedFinalPaymentConfirmed` + complete DocumentPack |
| **Commission Attribution** | REMS locks lead attribution at reservation, AFMS calculates commission from cleared collections |
| **Document Packs** | REMS owns pack content, AFMS links financial artifacts to packs |

---

## Event Flow: REMS to AFMS Commands

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                           REMS → AFMS COMMAND FLOW                                       │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                         │
│  REMS Operation              Integration Layer              AFMS Processing             │
│  ─────────────────          ──────────────────            ───────────────────           │
│                                                                                         │
│  Deal Created ─────────────► CreateDealAccount ─────────► Create Customer Account       │
│                              (idempotency_key)             Post Opening Journal          │
│                                                                                         │
│  Reservation Made ─────────► RequestPaymentSchedule ────► Generate Schedule Lines       │
│                              (deal_id, terms)              Create Customer Invoice       │
│                                                            ──► PaymentScheduleActivated │
│                                                                                         │
│  Deposit Received ─────────► RequestDepositReceipting ──► Match to Schedule Line        │
│  (via Gateway)               (transaction_id, amount)      Post Receipt Journal          │
│                                                            ──► ReceiptPosted             │
│                                                            ──► ClearedDepositConfirmed   │
│                                                                                         │
│  Payment Evidence ─────────► SubmitPaymentClaimWithEvidence─► Verify & Match            │
│  Uploaded                    (claim_id, attachments)        Queue for Reconciliation    │
│                                                                                         │
│  Schedule Change ──────────► RequestReschedule ──────────► Version Schedule             │
│  Required                    (deal_id, new_terms)          Cancel Old Lines              │
│                                                            Create New Lines              │
│                                                            ──► PaymentScheduleActivated  │
│                                                                                         │
│  Customer Refund ──────────► RequestRefund ──────────────► Verify Entitlement           │
│  Requested                   (deal_id, amount, reason)     Dual Approval                 │
│                                                            Post Refund Journal           │
│                                                            ──► RefundPosted              │
│                                                                                         │
│  Bad Debt ─────────────────► RequestWriteOff ────────────► Dual Approval                │
│  Identified                  (deal_id, amount, reason)     Post Write-Off Journal        │
│                                                            Update Aging                  │
│                                                                                         │
│  Commission Calc ──────────► RequestCommissionCalculation─► Calculate from Cleared      │
│  Period End                  (period, staff_id)            Apply Scheme Rules            │
│                                                            ──► CommissionAccrued         │
│                                                            ──► CommissionPayable         │
│                                                                                         │
│  Transfer Ready ───────────► RequestTransferFinanceCheck─► Verify Final Payment         │
│                              (deal_id, document_pack_id)   Verify Document Pack          │
│                                                            ──► TransferFundsCleared      │
│                                                                                         │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Event Flow: AFMS to REMS Events

```
┌─────────────────────────────────────────────────────────────────────────────────────────┐
│                           AFMS → REMS EVENT FLOW                                         │
├─────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                         │
│  AFMS Event                  Effect in REMS                                              │
│  ──────────────────          ─────────────────────────────────────────────              │
│                                                                                         │
│  PaymentScheduleActivated    REMS updates Deal.payment_schedule_status = 'active'       │
│                              Enables customer self-service payment views                 │
│                                                                                         │
│  ReceiptPosted               REMS updates Deal.last_payment_date                        │
│                              Logs payment in deal timeline                               │
│                                                                                         │
│  ClearedDepositConfirmed     REMS transitions Plot.status to 'Reserved'                 │
│                              Blocks plot from other reservations                         │
│                              Sends customer confirmation SMS                             │
│                                                                                         │
│  ClearedInstallmentConfirmed REMS updates Deal.installments_paid counter                │
│                              Updates customer portal progress bar                        │
│                                                                                         │
│  ClearedFinalPaymentConfirmed REMS marks Deal.fully_paid = true                         │
│                               Enables transfer task creation (but not completion)        │
│                                                                                         │
│  ArrearsStateChanged         REMS updates Deal.arrears_status                           │
│                              Triggers reminder workflow if arrears_days > threshold      │
│                              Blocks certain actions if in severe arrears                 │
│                                                                                         │
│  RefundPosted                REMS updates Deal.refund_status                            │
│                              Logs refund in deal timeline                                │
│                              May trigger plot release if full refund                     │
│                                                                                         │
│  ReversalPosted              REMS logs reversal in deal timeline                        │
│                              May revert previous status changes                          │
│                                                                                         │
│  CommissionAccrued           REMS updates Staff.accrued_commission for display          │
│                              No status changes (informational)                           │
│                                                                                         │
│  CommissionPayable           REMS updates Staff.payable_commission                      │
│                              Triggers payroll integration notification                   │
│                                                                                         │
│  TransferFundsCleared        REMS enables TransferTask.complete() action                │
│                              With DocumentPack complete, allows ownership transfer       │
│                                                                                         │
│  PeriodClosed                REMS logs period closure in audit trail                    │
│                              Blocks any backdated financial actions to closed period     │
│                                                                                         │
└─────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Canonical Shared Identifiers

All identifiers are UUIDs and must remain consistent across REMS and AFMS:

| Identifier | Created In | Used In | Purpose |
|------------|------------|---------|---------|
| `ListingId` | REMS | REMS, AFMS | Links plot listings to invoices |
| `PlotId` | REMS | REMS, AFMS | Links plots to inventory cost ledger |
| `DealId` | REMS | REMS, AFMS | Primary link for customer account, schedules, receipts |
| `CustomerId` (PartyId) | Integration Layer | REMS, AFMS | Customer identity across systems |
| `PaymentScheduleId` | AFMS | REMS, AFMS | Payment plan reference |
| `ScheduleLineId` | AFMS | AFMS, Gateways | Individual payment line matching |
| `ReceiptId` | AFMS | AFMS | Posted receipt reference |
| `InvoiceId` | AFMS | AFMS | Invoice reference |
| `JournalId` | AFMS | AFMS | Posted journal reference |
| `StatementLineId` | AFMS | AFMS | Bank/M-Pesa statement line |
| `VendorId` | AFMS | AFMS, REMS | Supplier/vendor identity |
| `EmployeeId` | REMS | REMS, AFMS | Staff identity for commissions/payroll |
| `DocumentPackId` | REMS | REMS, AFMS | Document collection reference |

---

## Integration Layer Guarantees

### API Versioning
- All APIs versioned: `/api/v1/afms/...`
- Breaking changes require new version
- Deprecation window: 6 months minimum

### Signed Webhooks
- HMAC-SHA256 signatures on all webhooks
- Timestamp validation (±5 minutes)
- Secret rotation with overlap period

### Idempotency Keys
- Required on all state-changing commands
- 24-hour key retention
- Duplicate requests return cached response

### Outbox Pattern
- All events written to outbox table in same transaction as business operation
- Background processor delivers to subscribers
- Guaranteed ordering per aggregate

### Retry with Backoff
- Exponential backoff: 1s, 2s, 4s, 8s, 16s, 32s, 64s
- Maximum 10 attempts
- Circuit breaker after 5 consecutive failures

### Dead Letter Queue
- Failed events after max retries go to DLQ
- Manual review and replay capability
- Alerting on DLQ depth thresholds

### Connector Health Monitoring
- Heartbeat checks every 60 seconds
- Automatic circuit breaker on failures
- Dashboard visibility of all connector states

---

## REMS Plot Status Gates

REMS plot status transitions are **gated by AFMS events**:

```
Plot Status Flow with AFMS Gates
─────────────────────────────────

  Available ──► (Customer makes reservation) ──► Pending
      │                                              │
      │                                              │
      │                                              ▼
      │                              ┌──────────────────────────┐
      │                              │ AFMS: ClearedDepositConfirmed │
      │                              └──────────────────────────┘
      │                                              │
      │                                              ▼
      │                                         Reserved
      │                                              │
      │                        (All installments paid)
      │                                              │
      │                                              ▼
      │                              ┌───────────────────────────────┐
      │                              │ AFMS: ClearedFinalPaymentConfirmed │
      │                              └───────────────────────────────┘
      │                                              │
      │                              ┌───────────────────────────────┐
      │                              │ REMS: DocumentPack Complete   │
      │                              └───────────────────────────────┘
      │                                              │
      │                                              ▼
      └───────────────────────────────────────► SoldComplete

```

---

## Security & Approval Requirements

### Dual Control Actions (Admin 1 + Admin 2)
- Connector credential updates
- Token rotation
- Period override (posting to closed period)
- High-value refunds (> KES 500,000)
- Write-offs (> KES 100,000)
- Reconciliation reallocations
- Chart of accounts changes

### Step-Up Authentication
- Required for: refunds, write-offs, period close, manual journal posting
- Methods: OTP, hardware key, biometric (where available)

### Segregation of Duties

| Action | Initiator | Approver | Cannot Be Same Person |
|--------|-----------|----------|----------------------|
| Purchase Request | Any Staff | Department Head | ✓ |
| Purchase Order | Procurement | Finance Manager | ✓ |
| Goods Receipt | Warehouse | Procurement | ✓ |
| Payment Voucher | Accounts Payable | Finance Manager | ✓ |
| Journal Posting | Accountant | Senior Accountant | ✓ |
| Bank Reconciliation | Accountant | Finance Manager | ✓ |
| Refund Processing | Customer Service | Finance Manager | ✓ |
| Period Close | Senior Accountant | CFO | ✓ |

---

## AI Assistance Boundaries

### AI Can Do (With Audit Logging)
- Query permitted records based on user's RBAC scope
- Draft customer messages and communications
- Prepare reconciliation match suggestions
- Generate report summaries
- Answer questions about financial data within scope

### AI Cannot Do (Requires Human Approval)
- Post any journal entry
- Approve any refund or write-off
- Execute period close
- Change inventory status
- Modify customer accounts
- Approve reconciliation exceptions

---

## Monitoring & Alerting

### Reconciliation Breaks
- Alert if unmatched items > 24 hours old
- Escalate if unmatched items > 48 hours old
- Block period close if unreconciled items exist

### Overdue Receivables
- Daily report of aging buckets
- Alert on accounts > 90 days overdue
- Escalate to management on accounts > 120 days

### Unusual Refunds
- Alert on refunds > KES 100,000
- Alert on multiple refunds to same customer in 30 days
- Alert on refund/receipt ratio > 20% for any period

### Chargebacks
- Immediate alert on any chargeback
- Auto-create investigation task
- Block related transactions pending review

### Stalled Transfers
- Alert on deals with `fully_paid = true` but no transfer > 14 days
- Weekly report of stalled transfers to management

### Policy Violations
- Alert on journal posted without proper approval
- Alert on period override usage
- Alert on failed dual-control attempts

---

This architecture ensures AFMS maintains complete control over all monetary facts while REMS handles operational concerns, with a clean integration boundary that provides auditability, reliability, and security.









