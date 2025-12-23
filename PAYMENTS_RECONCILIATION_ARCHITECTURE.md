# Payments and Reconciliation Architecture

## Kenya Land Real Estate Platform - Complete Integration Blueprint

**Version:** 1.0  
**Date:** December 2024  
**System:** UrbanHive Payments and Reconciliation Capability

---

## 1. Text Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────────────────┐
│                              EXTERNAL PAYMENT CHANNELS                                │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐              │
│  │   M-Pesa     │  │    Banks     │  │   SACCOs     │  │   Paystack   │              │
│  │   Paybill    │  │  (RTGS/EFT)  │  │   Payments   │  │   DPO/Tingg  │              │
│  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘  └──────┬───────┘              │
│         │                 │                 │                 │                       │
│         └────────────────┬┴─────────────────┴─────────────────┘                       │
│                          │ (Webhooks / Statement Imports / APIs)                      │
└──────────────────────────┼────────────────────────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────────────────────────┐
│                          INTEGRATION LAYER (Single Entry Point)                       │
│  ┌─────────────────────────────────────────────────────────────────────────────────┐ │
│  │                          Payment Gateway Hub                                     │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │ │
│  │  │  Webhook    │  │ Statement   │  │ Reference   │  │  Adapter    │             │ │
│  │  │  Receiver   │  │  Importer   │  │  Extractor  │  │  Registry   │             │ │
│  │  │  (Signed)   │  │  (Batch)    │  │  (Parser)   │  │  (Plugins)  │             │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘             │ │
│  └─────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                       │
│  ┌─────────────────────────────────────────────────────────────────────────────────┐ │
│  │                          Reliability Infrastructure                              │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │ │
│  │  │ Idempotency │  │   Outbox    │  │   Retry     │  │ Dead Letter │             │ │
│  │  │    Keys     │  │   Pattern   │  │   Engine    │  │    Queue    │             │ │
│  │  │ (24hr TTL)  │  │ (Transact.) │  │ (Exp.Back)  │  │  (Manual)   │             │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘             │ │
│  └─────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                       │
│  ┌─────────────────────────────────────────────────────────────────────────────────┐ │
│  │                          Security & Monitoring                                   │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐             │ │
│  │  │ HMAC-SHA256 │  │   Vault     │  │  Circuit    │  │  Connector  │             │ │
│  │  │  Signatures │  │  Secrets    │  │  Breakers   │  │   Health    │             │ │
│  │  │  (±5min)    │  │ (Dual Ctrl) │  │  (Auto)     │  │  (Heartbeat)│             │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘             │ │
│  └─────────────────────────────────────────────────────────────────────────────────┘ │
│                                                                                       │
│                     ┌─────────────────────────────────────┐                          │
│                     │      Canonical Event Bus            │                          │
│                     │  (InboundTransactionIngested,       │                          │
│                     │   MatchProposed, ReceiptPosted...)  │                          │
│                     └─────────────────┬───────────────────┘                          │
└───────────────────────────────────────┼──────────────────────────────────────────────┘
                                        │
          ┌─────────────────────────────┼─────────────────────────────┐
          │                             │                             │
          ▼                             ▼                             ▼
┌───────────────────────┐   ┌───────────────────────┐   ┌───────────────────────┐
│        AFMS           │   │         REMS          │   │         CRM           │
│  (Finance & Acctg)    │   │  (Real Estate Mgmt)   │   │  (Customer Relations) │
│  ═══════════════════  │   │  ═══════════════════  │   │  ═══════════════════  │
│  SYSTEM OF RECORD     │   │  OPERATIONAL SYSTEM   │   │  ISOLATED FROM $$$    │
│  FOR ALL MONEY        │   │  FOR WORKFLOWS        │   │  NON-FINANCIAL ONLY   │
│                       │   │                       │   │                       │
│  ┌─────────────────┐  │   │  ┌─────────────────┐  │   │  ┌─────────────────┐  │
│  │ Inbound Tx Vault│  │   │  │ DealPayment     │  │   │  │ Arrears Status  │  │
│  │ (Immutable)     │  │   │  │ Schedule Mgmt   │  │   │  │ (Read-Only)     │  │
│  └─────────────────┘  │   │  └─────────────────┘  │   │  └─────────────────┘  │
│  ┌─────────────────┐  │   │  ┌─────────────────┐  │   │  ┌─────────────────┐  │
│  │ Matching Engine │  │   │  │ Payment Claim   │  │   │  │ Milestone Flags │  │
│  │ (Configurable)  │  │   │  │ Submission      │  │   │  │ (Finance Only)  │  │
│  └─────────────────┘  │   │  └─────────────────┘  │   │  └─────────────────┘  │
│  ┌─────────────────┐  │   │  ┌─────────────────┐  │   │  ┌─────────────────┐  │
│  │ Review Workbench│  │   │  │ Inventory State │  │   │  │ Consent-Based   │  │
│  │ (SoD + StepUp)  │  │   │  │ Machine         │  │   │  │ Ad Reporting    │  │
│  └─────────────────┘  │   │  └─────────────────┘  │   │  └─────────────────┘  │
│  ┌─────────────────┐  │   │                       │   │                       │
│  │ Double-Entry    │  │   │                       │   │                       │
│  │ Posting Engine  │  │   │                       │   │                       │
│  └─────────────────┘  │   │                       │   │                       │
│                       │   │                       │   │                       │
│  EMITS:               │   │  CONSUMES:            │   │  CONSUMES:            │
│  - ReceiptPosted      │   │  - ClearedDeposit     │   │  - ArrearsStateChange │
│  - ClearedDeposit     │   │    Confirmed          │   │  - MilestoneCleared   │
│    Confirmed          │   │  - ClearedFinalPmt    │   │                       │
│  - ClearedFinalPmt    │   │    Confirmed          │   │  NEVER:               │
│    Confirmed          │   │                       │   │  - Direct Finance     │
│  - RefundPosted       │   │  INVENTORY RULES:     │   │    Connection         │
│  - ReversalPosted     │   │  - Reserved ONLY      │   │  - Posting Access     │
│  - PeriodClosed       │   │    after Deposit      │   │  - Amount Details     │
│                       │   │    Cleared            │   │                       │
│                       │   │  - Sold Complete      │   │                       │
│                       │   │    ONLY after Final   │   │                       │
│                       │   │    Pmt Cleared        │   │                       │
│                       │   │  - Transfer BLOCKED   │   │                       │
│                       │   │    until Document     │   │                       │
│                       │   │    Pack complete      │   │                       │
└───────────────────────┘   └───────────────────────┘   └───────────────────────┘
          │                             │                             │
          │                             │                             │
          └─────────────────────────────┼─────────────────────────────┘
                                        │
                                        ▼
┌──────────────────────────────────────────────────────────────────────────────────────┐
│                              SHARED INFRASTRUCTURE                                    │
│  ┌─────────────────────────────────────────────────────────────────────────────────┐ │
│  │  PostgreSQL (Primary)  │  Redis (Cache/Locks)  │  Kafka (Events)  │ Vault (Keys)│ │
│  └─────────────────────────────────────────────────────────────────────────────────┘ │
│  ┌─────────────────────────────────────────────────────────────────────────────────┐ │
│  │  Prometheus + Grafana  │  Sentry (Errors)  │  ELK (Logs)  │  Audit DB (Append)  │ │
│  └─────────────────────────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────────────────┘

                    ┌─────────────────────────────────────────┐
                    │         REPORTING DIMENSIONS            │
                    │  ┌─────┐ ┌─────┐ ┌─────┐ ┌─────┐       │
                    │  │County│ │Proj │ │Parcel│ │Plot │       │
                    │  │(47)  │ │  ID │ │  ID  │ │ ID  │       │
                    │  └─────┘ └─────┘ └─────┘ └─────┘       │
                    │  ┌─────────────────────────────┐       │
                    │  │ Channel (M-Pesa/Bank/SACCO) │       │
                    │  └─────────────────────────────┘       │
                    └─────────────────────────────────────────┘
```

---

## 2. System Boundaries and Responsibilities

### 2.1 Finance & Accounting (AFMS) - System of Record

**Primary Responsibility:** Authoritative source for all monetary facts

| Capability | Description |
|------------|-------------|
| Inbound Transaction Vault | Immutable storage of all payment data |
| Matching Engine | Configurable rules for automatic matching |
| Review Workbench | Manual review with segregation of duties |
| Receipt Posting | Double-entry journal creation |
| Cleared Confirmations | Issue cleared fund events to REMS |
| Period Management | Close periods, prevent backdating |

**Finance NEVER:**
- Directly receives data from Website or CRM
- Allows external systems to post journals
- Permits modifications to posted transactions

### 2.2 Real Estate Management System (REMS) - Operations

**Primary Responsibility:** Operational workflows and inventory management

| Capability | Description |
|------------|-------------|
| Deal Payment Schedules | Create and manage payment plans |
| Payment Claims | Staff submit customer payment evidence |
| Inventory State Machine | Drive status based on Finance events |
| Transfer Gates | Block transfers until Finance confirms |

**REMS NEVER:**
- Marks payments as cleared (Finance only)
- Posts to accounting journals
- Bypasses Finance for inventory changes

### 2.3 CRM - Customer Relations (Isolated)

**Primary Responsibility:** Customer communication and sales tracking

| Capability | Description |
|------------|-------------|
| Arrears Status | Receive read-only arrears flags |
| Milestone Status | Receive cleared milestone notifications |
| Ad Conversion Reporting | Finance-confirmed milestones with consent |

**CRM NEVER:**
- Connects directly to Finance
- Receives actual payment amounts
- Posts any accounting entries

### 2.4 Integration Layer - Single Entry Point

**Primary Responsibility:** All inter-system communication

| Capability | Description |
|------------|-------------|
| Webhook Receiver | Signed webhook ingestion from all providers |
| Statement Importer | Batch import of bank/M-Pesa statements |
| Event Bus | Canonical event distribution |
| Reliability | Idempotency, outbox, retries, DLQ |
| Security | Signature verification, vault secrets |
| Monitoring | Connector health, circuit breakers |

---

## 3. Upstream and Downstream Integration Contracts

### 3.1 REMS → Finance (Upstream Requests)

```yaml
# REMS submits to Finance via Integration Layer
PaymentScheduleCreationRequest:
  source: REMS
  destination: AFMS
  trigger: Deal confirmation
  payload:
    deal_id: uuid
    party_id: uuid
    plot_id: uuid
    project_id: uuid
    total_amount: decimal
    currency: KES
    schedule_lines:
      - line_number: 1
        description: "Deposit Payment"
        due_date: date
        amount: decimal
        payment_reference: string  # Generated by REMS
      - line_number: 2
        description: "Installment 1"
        ...

PaymentPlanChangeRequest:
  source: REMS
  destination: AFMS
  trigger: Customer requests plan change
  requires: Finance approval
  payload:
    schedule_id: uuid
    reason_code: string
    new_schedule_lines: [...]
    requested_by: user_id
    supporting_documents: [document_pack_id]

CustomerPaymentClaim:
  source: REMS
  destination: AFMS
  trigger: Staff submits payment evidence
  payload:
    claim_id: uuid
    schedule_line_id: uuid
    claimed_amount: decimal
    payer_phone: string
    payer_reference: string
    payment_date: date
    proof_documents: [document_id]
    submitted_by: user_id
    notes: string
```

### 3.2 Finance → REMS (Downstream Confirmations)

```yaml
# Finance emits events consumed by REMS
BalanceSnapshot:
  source: AFMS
  destination: REMS
  type: read-only query response
  payload:
    deal_id: uuid
    total_invoiced: decimal
    total_received: decimal
    total_cleared: decimal
    outstanding_balance: decimal
    arrears_amount: decimal
    arrears_days: integer
    next_due_date: date
    next_due_amount: decimal

ArrearsStateChange:
  source: AFMS
  destination: [REMS, CRM]
  payload:
    deal_id: uuid
    party_id: uuid
    previous_state: string  # current, 30_day, 60_day, 90_day, 120_plus
    new_state: string
    arrears_amount: decimal
    days_overdue: integer
    timestamp: datetime

ClearedPaymentConfirmed:
  source: AFMS
  destination: REMS
  payload:
    # Full correlation IDs
    correlation:
      party_id: uuid
      deal_id: uuid
      plot_id: uuid
      project_id: uuid
      receipt_id: uuid
      journal_id: uuid
      source_document_pack_id: uuid
    schedule_line_id: uuid
    cleared_amount: decimal
    payment_type: string  # deposit, installment, final
    cleared_at: datetime
    receipt_number: string

ClearedDepositConfirmed:
  source: AFMS
  destination: REMS
  triggers: Plot status → Reserved
  payload:
    # Same correlation structure
    milestone: "DEPOSIT_CLEARED"
    ...

ClearedFinalPaymentConfirmed:
  source: AFMS
  destination: REMS
  triggers: Plot status → Sold Complete
  payload:
    milestone: "FINAL_PAYMENT_CLEARED"
    transfer_eligible: boolean
    document_pack_complete: boolean
    ...
```

---

## 4. Event Types and Payload Contracts

### 4.1 Complete Event Catalog

```yaml
# All events include standard envelope
EventEnvelope:
  event_id: uuid
  event_type: string
  event_version: string  # v1, v2...
  occurred_at: datetime
  emitted_at: datetime
  idempotency_key: uuid
  correlation:
    party_id: uuid
    deal_id: uuid
    plot_id: uuid
    project_id: uuid
    receipt_id: uuid | null
    journal_id: uuid | null
    source_document_pack_id: uuid | null
  source_system: string
  connector_version: string
  processor_version: string
  department_owner: string
  supporting_departments: [string]
```

### 4.2 Schedule and Payment Events

```yaml
PaymentScheduleRequested:
  description: REMS requests new payment schedule
  payload:
    schedule_id: uuid
    deal_id: uuid
    party_id: uuid
    plot_id: uuid
    project_id: uuid
    county_code: string
    total_amount: decimal
    currency: KES
    lines_count: integer
    requested_by: user_id

PaymentScheduleActivated:
  description: Finance activates schedule after validation
  payload:
    schedule_id: uuid
    deal_id: uuid
    activated_at: datetime
    activated_by: user_id
    lines:
      - line_id: uuid
        payment_reference: string
        due_date: date
        amount: decimal
```

### 4.3 Transaction Ingestion Events

```yaml
InboundTransactionIngested:
  description: Raw payment received from provider
  payload:
    inbound_transaction_id: uuid
    provider_code: string  # mpesa, kcb, equity, sacco, paystack
    provider_tx_id: string
    amount: decimal
    fee_amount: decimal
    net_amount: decimal
    currency: KES
    payer_phone: string | null
    payer_name: string | null
    payer_reference: string | null
    narrative: string
    raw_payload_hash: string
    connector_version: string
    processor_version: string
    occurred_at: datetime
    ingested_at: datetime
```

### 4.4 Matching Events

```yaml
MatchProposed:
  description: Matching engine suggests a match
  payload:
    proposal_id: uuid
    inbound_transaction_id: uuid
    schedule_line_id: uuid
    confidence_score: decimal  # 0.0 - 1.0
    match_reasons:
      - reason_type: string  # reference_exact, phone_match, amount_tolerance
        details: string
        weight: decimal
    amount_delta: decimal
    date_delta_days: integer
    requires_review: boolean
    auto_match_eligible: boolean

MatchConfirmed:
  description: Match accepted (auto or manual)
  payload:
    match_id: uuid
    inbound_transaction_id: uuid
    schedule_line_id: uuid
    match_type: string  # auto, manual_single, manual_split
    confirmed_by: user_id | null  # null for auto
    allocation:
      - schedule_line_id: uuid
        allocated_amount: decimal
    overpayment_amount: decimal
    overpayment_handling: string  # credit_balance, refund_pending
    audit_notes: string
```

### 4.5 Receipt and Journal Events

```yaml
ReceiptPosted:
  description: Receipt posted to ledger
  payload:
    receipt_id: uuid
    receipt_number: string
    deal_id: uuid
    party_id: uuid
    total_amount: decimal
    currency: KES
    payment_method: string
    bank_account_id: uuid
    allocations:
      - schedule_line_id: uuid
        amount: decimal
    journal_id: uuid
    posted_by: user_id
    posted_at: datetime
    dimensions:
      county_code: string
      project_id: uuid
      parcel_id: uuid
      plot_id: uuid
      channel: string  # mpesa, bank, sacco, cash

ClearedPaymentConfirmed:
  description: Payment cleared and available
  payload:
    receipt_id: uuid
    deal_id: uuid
    cleared_amount: decimal
    schedule_lines_affected:
      - line_id: uuid
        new_status: string  # partial, paid

ClearedDepositConfirmed:
  description: Deposit milestone cleared - triggers Reserved
  payload:
    deal_id: uuid
    plot_id: uuid
    deposit_amount: decimal
    deposit_percentage: decimal
    cleared_at: datetime
    inventory_action: "RESERVE"

ClearedFinalPaymentConfirmed:
  description: Final payment cleared - triggers Sold Complete
  payload:
    deal_id: uuid
    plot_id: uuid
    total_paid: decimal
    cleared_at: datetime
    document_pack_complete: boolean
    transfer_eligible: boolean
    inventory_action: "COMPLETE_SALE"
```

### 4.6 Adjustment Events

```yaml
RefundApproved:
  description: Refund approved by Finance
  payload:
    refund_id: uuid
    original_receipt_id: uuid
    deal_id: uuid
    party_id: uuid
    refund_amount: decimal
    reason_code: string
    approved_by: user_id
    approval_notes: string

RefundPosted:
  description: Refund journal posted
  payload:
    refund_id: uuid
    journal_id: uuid
    disbursement_reference: string
    posted_at: datetime

ReversalPosted:
  description: Receipt reversal posted
  payload:
    reversal_id: uuid
    original_receipt_id: uuid
    original_journal_id: uuid
    reversal_journal_id: uuid
    reason_code: string
    reversal_amount: decimal
    posted_by: user_id
    approved_by: user_id

WriteOffApproved:
  description: Bad debt write-off approved
  payload:
    writeoff_id: uuid
    deal_id: uuid
    writeoff_amount: decimal
    reason_code: string
    approved_by: [user_id, user_id]  # Dual approval
    journal_id: uuid

PeriodClosed:
  description: Accounting period closed
  payload:
    period: string  # 2024-12
    closed_by: user_id
    closed_at: datetime
    locked_journals_count: integer
    closing_balance_sheet: object
```

---

## 5. Payment Reference Strategy

### 5.1 Reference Format Design

```
Format: {PROJECT}-{DEAL}-{LINE}-{CHECK}
Example: MKS-D0042-L01-A7

Components:
├── PROJECT (3 chars): Project short code
│   └── MKS = Machakos, KMB = Kiambu, NRB = Nairobi
├── DEAL (5 chars): D + 4-digit sequence
│   └── D0042 = Deal #42 in project
├── LINE (3 chars): L + 2-digit line number
│   └── L01 = First schedule line (deposit)
└── CHECK (2 chars): Mod97-based checksum
    └── A7 = Validates reference integrity
```

### 5.2 Design Principles

| Principle | Implementation |
|-----------|----------------|
| **Short** | 15 characters max (M-Pesa allows 20) |
| **Unambiguous** | No O/0, I/1, S/5 confusion |
| **Truncation-resilient** | Project code always visible |
| **Human-readable** | Spoken over phone easily |
| **Checksum validated** | Detect typos before submission |

### 5.3 Reference Generation

```python
# Reference generation algorithm
def generate_payment_reference(project_code, deal_sequence, line_number):
    base = f"{project_code}-D{deal_sequence:04d}-L{line_number:02d}"
    checksum = calculate_mod97_checksum(base)
    return f"{base}-{checksum}"

def calculate_mod97_checksum(reference):
    # Convert letters to numbers (A=10, B=11, etc.)
    numeric = ''.join(str(ord(c) - 55) if c.isalpha() else c 
                      for c in reference.replace('-', ''))
    remainder = int(numeric) % 97
    check = 98 - remainder
    return f"{chr(65 + check // 10)}{check % 10}"
```

### 5.4 Matching Tolerances

```yaml
DefaultMatchingTolerances:
  amount_tolerance_percent: 1.0  # ±1%
  amount_tolerance_absolute: 100  # ±KES 100
  date_window_days: 3  # ±3 days
  reference_strategies:
    - exact_match (weight: 100)
    - substring_match (weight: 80)
    - phone_match (weight: 60)
    - amount_only (weight: 40)
    - narrative_keywords (weight: 30)

ProjectOverrides:
  machakos_matatuu:
    amount_tolerance_percent: 2.0
    date_window_days: 5
  kiambu_juja:
    amount_tolerance_percent: 0.5
    date_window_days: 2
```

---

## 6. Payment Claim Workflow

### 6.1 Workflow Diagram

```
┌─────────────────┐
│  Customer pays  │
│  via any channel│
└────────┬────────┘
         │
         ▼
┌─────────────────┐     ┌─────────────────┐
│  Customer shows │     │  REMS Staff     │
│  proof to staff │────▶│  Opens Claim    │
└─────────────────┘     │  Form           │
                        └────────┬────────┘
                                 │
         ┌───────────────────────┼───────────────────────┐
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Upload Proof   │    │  Enter Payer    │    │  Select         │
│  Documents      │    │  Phone/Ref      │    │  Schedule Line  │
└────────┬────────┘    └────────┬────────┘    └────────┬────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │  Submit Claim to        │
                    │  Finance Queue          │
                    │  (NOT MARKED CLEARED)   │
                    └────────────┬────────────┘
                                 │
                    ═════════════╪═════════════
                    Finance Boundary
                    ═════════════╪═════════════
                                 │
                                 ▼
                    ┌─────────────────────────┐
                    │  Finance Reviews        │
                    │  in Workbench           │
                    └────────────┬────────────┘
                                 │
         ┌───────────────────────┼───────────────────────┐
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  MATCH          │    │  REQUEST        │    │  REJECT         │
│  to Inbound Tx  │    │  More Evidence  │    │  with Reason    │
└────────┬────────┘    └────────┬────────┘    └────────┬────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Post Receipt   │    │  Return to      │    │  Close Claim    │
│  Confirm Clear  │    │  REMS Staff     │    │  Audit Trail    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### 6.2 Claim States

```yaml
ClaimStates:
  DRAFT: Staff is preparing claim
  SUBMITTED: Sent to Finance queue
  UNDER_REVIEW: Finance is reviewing
  EVIDENCE_REQUESTED: Finance needs more proof
  MATCHED: Finance matched to inbound tx
  POSTED: Receipt posted, cleared confirmed
  REJECTED: Claim rejected with reason
  CANCELLED: Claim withdrawn by staff

StateTransitions:
  DRAFT → SUBMITTED: Staff submits
  SUBMITTED → UNDER_REVIEW: Finance picks up
  UNDER_REVIEW → EVIDENCE_REQUESTED: Finance needs more
  UNDER_REVIEW → MATCHED: Finance finds matching tx
  UNDER_REVIEW → REJECTED: Finance rejects
  EVIDENCE_REQUESTED → UNDER_REVIEW: Staff provides more
  MATCHED → POSTED: Finance posts receipt
  DRAFT → CANCELLED: Staff cancels
```

---

## 7. Reconciliation Matching Engine

### 7.1 Matching Pipeline

```
┌─────────────────────────────────────────────────────────────────────┐
│                    MATCHING ENGINE PIPELINE                          │
└─────────────────────────────────────────────────────────────────────┘
         │
         ▼
┌─────────────────┐
│ 1. REFERENCE    │  Extract and parse payment reference from:
│    EXTRACTION   │  - M-Pesa account narrative
│                 │  - Bank transfer reference
│                 │  - SACCO payment description
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 2. CANDIDATE    │  Find possible schedule lines:
│    SELECTION    │  - Reference matches
│                 │  - Party phone matches
│                 │  - Amount within tolerance
│                 │  - Due date within window
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 3. SCORING      │  Calculate confidence score:
│                 │  - Reference weight × match quality
│                 │  - Phone weight × verification
│                 │  - Amount weight × (1 - delta%)
│                 │  - Date weight × (1 - days/window)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 4. RANKING      │  Sort by:
│                 │  - Confidence score (desc)
│                 │  - Amount exactness (desc)
│                 │  - Date proximity (asc)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ 5. AUTO-MATCH   │  If confidence > threshold:
│    DECISION     │  - Single candidate: Auto-match
│                 │  - Multiple: Route to review
│                 │  - Below threshold: Route to review
└────────┬────────┘
         │
    ┌────┴────┐
    │         │
    ▼         ▼
┌────────┐ ┌────────┐
│ AUTO   │ │ MANUAL │
│ MATCH  │ │ REVIEW │
└────────┘ └────────┘
```

### 7.2 Matching Rules Configuration

```yaml
MatchingRuleSet:
  version: "2024.12.1"
  effective_from: "2024-12-01"
  
  rules:
    - name: "exact_reference"
      priority: 1
      weight: 100
      conditions:
        reference_match: exact
      auto_match: true
      confidence_boost: 0.5
      
    - name: "reference_in_narrative"
      priority: 2
      weight: 80
      conditions:
        reference_match: substring
        narrative_contains: payment_reference
      auto_match: true
      confidence_boost: 0.3
      
    - name: "phone_and_amount"
      priority: 3
      weight: 70
      conditions:
        payer_phone_match: true
        amount_tolerance_percent: 1.0
      auto_match: false
      requires_review: true
      
    - name: "amount_only"
      priority: 4
      weight: 40
      conditions:
        amount_exact: true
        no_other_matches: true
        date_within_days: 3
      auto_match: false
      requires_review: true
      
    - name: "partial_payment"
      priority: 5
      weight: 50
      conditions:
        amount_less_than_due: true
        reference_match: any
      auto_match: false
      requires_review: true
      requires_approval: true
      
    - name: "overpayment"
      priority: 6
      weight: 50
      conditions:
        amount_greater_than_due: true
      auto_match: false
      requires_review: true
      requires_approval: true
      approval_reason_required: true

  project_overrides:
    machakos_matatuu:
      amount_tolerance_percent: 2.0
      date_window_days: 5
      
    kiambu_juja:
      amount_tolerance_percent: 0.5
      date_window_days: 2
      # Stricter matching due to volume
      
  thresholds:
    auto_match_confidence: 0.85
    review_required_confidence: 0.50
    reject_below_confidence: 0.20
    high_value_step_up: 500000  # KES
```

---

## 8. Manual Review Workbench

### 8.1 Segregation of Duties Matrix

| Role | Data Entry | Review | Approve | Post | Reallocate |
|------|------------|--------|---------|------|------------|
| Finance Clerk | ✓ | ✗ | ✗ | ✗ | ✗ |
| Finance Officer | ✗ | ✓ | ✗ | ✗ | ✗ |
| Finance Supervisor | ✗ | ✗ | ✓ | ✓ | ✗ |
| Finance Manager | ✗ | ✗ | ✓ | ✓ | ✓ |
| Finance Controller | ✗ | ✗ | ✓ | ✓ | ✓ |

### 8.2 Step-Up Authentication Triggers

```yaml
StepUpTriggers:
  high_value_clear:
    threshold: 500000  # KES 500,000
    auth_method: mfa_totp
    additional_approval: finance_supervisor
    
  cross_customer_reallocation:
    always: true
    auth_method: mfa_totp
    dual_approval: [finance_manager, finance_controller]
    audit_justification: required
    
  period_override:
    always: true
    auth_method: mfa_totp
    dual_approval: [admin1, admin2]
    
  connector_credential_change:
    always: true
    auth_method: mfa_totp
    dual_approval: [admin1, admin2]
    audit_complete_before_after: true
```

### 8.3 Workbench Actions

```yaml
WorkbenchActions:
  match_single:
    description: Match inbound tx to single schedule line
    permissions: [finance_officer, finance_supervisor]
    step_up_if: amount > 500000
    
  match_split:
    description: Split payment across multiple schedule lines
    permissions: [finance_supervisor, finance_manager]
    requires_approval: true
    
  request_evidence:
    description: Request more evidence for claim
    permissions: [finance_officer, finance_supervisor]
    notifies: [claim_submitter]
    
  reject_claim:
    description: Reject claim with reason
    permissions: [finance_supervisor, finance_manager]
    requires_reason: true
    audit_explanation: required
    
  reallocate:
    description: Move allocation to different customer/deal
    permissions: [finance_manager, finance_controller]
    dual_approval: true
    step_up: always
    
  create_reversal:
    description: Create reversal for posted receipt
    permissions: [finance_manager]
    requires_approval: finance_controller
    reason_code: required
```

---

## 9. Immutable Transaction Storage

### 9.1 Inbound Transaction Vault Schema

```sql
-- Core immutable transaction table
CREATE TABLE inbound_transaction_vault (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    
    -- Provider identification
    provider_code VARCHAR(50) NOT NULL,
    provider_tx_id VARCHAR(200) NOT NULL,
    provider_batch_id VARCHAR(200),
    
    -- Transaction data
    amount DECIMAL(15, 2) NOT NULL,
    fee_amount DECIMAL(15, 2) DEFAULT 0,
    net_amount DECIMAL(15, 2) GENERATED ALWAYS AS (amount - fee_amount) STORED,
    currency VARCHAR(3) NOT NULL DEFAULT 'KES',
    
    -- Payer information
    payer_phone VARCHAR(50),
    payer_phone_hash VARCHAR(64),  -- SHA256 for matching
    payer_name VARCHAR(200),
    payer_account VARCHAR(100),
    
    -- Reference data
    payment_reference VARCHAR(100),
    extracted_reference VARCHAR(20),  -- Parsed from narrative
    narrative TEXT,
    
    -- Raw data preservation
    raw_payload JSONB NOT NULL,
    raw_payload_hash VARCHAR(64) NOT NULL,  -- SHA256
    raw_headers JSONB,
    
    -- Processing metadata
    connector_version VARCHAR(50) NOT NULL,
    processor_version VARCHAR(50) NOT NULL,
    ingestion_pipeline_version VARCHAR(50) NOT NULL,
    
    -- Timestamps
    occurred_at TIMESTAMP WITH TIME ZONE NOT NULL,
    settled_at TIMESTAMP WITH TIME ZONE,
    ingested_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- Idempotency
    idempotency_key VARCHAR(200) UNIQUE NOT NULL,
    
    -- Status (processing only, not transaction status)
    processing_status VARCHAR(50) NOT NULL DEFAULT 'pending',
    
    -- Dimensions for reporting
    county_code VARCHAR(10),
    project_id UUID,
    channel VARCHAR(50),
    
    -- Constraints
    CONSTRAINT uk_provider_tx UNIQUE (provider_code, provider_tx_id),
    CONSTRAINT chk_amount_positive CHECK (amount > 0)
);

-- Indexes for efficient matching
CREATE INDEX idx_vault_payer_phone_hash ON inbound_transaction_vault(payer_phone_hash);
CREATE INDEX idx_vault_extracted_ref ON inbound_transaction_vault(extracted_reference);
CREATE INDEX idx_vault_occurred ON inbound_transaction_vault(occurred_at);
CREATE INDEX idx_vault_amount ON inbound_transaction_vault(amount);
CREATE INDEX idx_vault_status ON inbound_transaction_vault(processing_status);
CREATE INDEX idx_vault_project ON inbound_transaction_vault(project_id);
CREATE INDEX idx_vault_county ON inbound_transaction_vault(county_code);

-- Audit trigger for any access
CREATE TABLE inbound_transaction_audit (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    transaction_id UUID NOT NULL REFERENCES inbound_transaction_vault(id),
    action VARCHAR(50) NOT NULL,  -- view, match, export
    performed_by UUID NOT NULL,
    performed_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    client_ip INET,
    user_agent TEXT,
    query_context JSONB
);
```

### 9.2 Correction Workflow (Reversal Only)

```sql
-- Corrections only through reversal workflow
CREATE TABLE transaction_corrections (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    correction_type VARCHAR(50) NOT NULL,  -- reversal, adjustment, writeoff
    
    -- References
    original_receipt_id UUID NOT NULL,
    original_journal_id UUID NOT NULL,
    correction_journal_id UUID,
    
    -- Amounts
    original_amount DECIMAL(15, 2) NOT NULL,
    correction_amount DECIMAL(15, 2) NOT NULL,
    
    -- Reason and documentation
    reason_code VARCHAR(50) NOT NULL,
    reason_description TEXT NOT NULL,
    supporting_documents JSONB,  -- Array of document pack IDs
    
    -- Approval chain
    requested_by UUID NOT NULL,
    requested_at TIMESTAMP WITH TIME ZONE NOT NULL,
    approved_by UUID,
    approved_at TIMESTAMP WITH TIME ZONE,
    second_approver_by UUID,  -- For dual control
    second_approved_at TIMESTAMP WITH TIME ZONE,
    
    -- Status
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    
    -- Audit
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    CONSTRAINT chk_correction_type CHECK (
        correction_type IN ('reversal', 'adjustment', 'writeoff')
    )
);
```

---

## 10. Multi-Location Reporting Dimensions

### 10.1 Kenya 47 Counties Structure

```sql
-- Kenya administrative hierarchy
CREATE TABLE kenya_counties (
    code VARCHAR(10) PRIMARY KEY,  -- 001-047
    name VARCHAR(100) NOT NULL,
    region VARCHAR(50) NOT NULL,  -- Central, Coast, Eastern, etc.
    is_active BOOLEAN DEFAULT true
);

CREATE TABLE kenya_sub_counties (
    code VARCHAR(20) PRIMARY KEY,
    county_code VARCHAR(10) NOT NULL REFERENCES kenya_counties(code),
    name VARCHAR(100) NOT NULL,
    is_active BOOLEAN DEFAULT true
);

-- Seed all 47 counties
INSERT INTO kenya_counties (code, name, region) VALUES
('001', 'Mombasa', 'Coast'),
('002', 'Kwale', 'Coast'),
('003', 'Kilifi', 'Coast'),
('004', 'Tana River', 'Coast'),
('005', 'Lamu', 'Coast'),
('006', 'Taita-Taveta', 'Coast'),
('007', 'Garissa', 'North Eastern'),
('008', 'Wajir', 'North Eastern'),
('009', 'Mandera', 'North Eastern'),
('010', 'Marsabit', 'Eastern'),
('011', 'Isiolo', 'Eastern'),
('012', 'Meru', 'Eastern'),
('013', 'Tharaka-Nithi', 'Eastern'),
('014', 'Embu', 'Eastern'),
('015', 'Kitui', 'Eastern'),
('016', 'Machakos', 'Eastern'),
('017', 'Makueni', 'Eastern'),
('018', 'Nyandarua', 'Central'),
('019', 'Nyeri', 'Central'),
('020', 'Kirinyaga', 'Central'),
('021', 'Murang''a', 'Central'),
('022', 'Kiambu', 'Central'),
('023', 'Turkana', 'Rift Valley'),
('024', 'West Pokot', 'Rift Valley'),
('025', 'Samburu', 'Rift Valley'),
('026', 'Trans Nzoia', 'Rift Valley'),
('027', 'Uasin Gishu', 'Rift Valley'),
('028', 'Elgeyo-Marakwet', 'Rift Valley'),
('029', 'Nandi', 'Rift Valley'),
('030', 'Baringo', 'Rift Valley'),
('031', 'Laikipia', 'Rift Valley'),
('032', 'Nakuru', 'Rift Valley'),
('033', 'Narok', 'Rift Valley'),
('034', 'Kajiado', 'Rift Valley'),
('035', 'Kericho', 'Rift Valley'),
('036', 'Bomet', 'Rift Valley'),
('037', 'Kakamega', 'Western'),
('038', 'Vihiga', 'Western'),
('039', 'Bungoma', 'Western'),
('040', 'Busia', 'Western'),
('041', 'Siaya', 'Nyanza'),
('042', 'Kisumu', 'Nyanza'),
('043', 'Homa Bay', 'Nyanza'),
('044', 'Migori', 'Nyanza'),
('045', 'Kisii', 'Nyanza'),
('046', 'Nyamira', 'Nyanza'),
('047', 'Nairobi', 'Nairobi');
```

### 10.2 Reporting Dimensions on Every Transaction

```sql
-- Add dimensions to all financial records
ALTER TABLE receipts ADD COLUMN dimensions JSONB NOT NULL DEFAULT '{}';
ALTER TABLE journal_lines ADD COLUMN dimensions JSONB NOT NULL DEFAULT '{}';

-- Dimension structure
-- {
--   "county_code": "016",
--   "county_name": "Machakos",
--   "project_id": "uuid",
--   "project_code": "MKS-001",
--   "parcel_id": "uuid",
--   "plot_id": "uuid",
--   "plot_number": "P-0042",
--   "channel": "mpesa",
--   "channel_provider": "safaricom"
-- }

-- Materialized view for drill-down reporting
CREATE MATERIALIZED VIEW mv_receipt_dimensions AS
SELECT 
    r.id as receipt_id,
    r.receipt_number,
    r.amount,
    r.posted_at,
    r.dimensions->>'county_code' as county_code,
    r.dimensions->>'county_name' as county_name,
    r.dimensions->>'project_id' as project_id,
    r.dimensions->>'parcel_id' as parcel_id,
    r.dimensions->>'plot_id' as plot_id,
    r.dimensions->>'channel' as channel,
    j.id as journal_id,
    j.entry_number as journal_number
FROM receipts r
LEFT JOIN journals j ON j.source_document_id = r.id
WHERE r.status = 'posted';

CREATE INDEX idx_mv_receipt_county ON mv_receipt_dimensions(county_code);
CREATE INDEX idx_mv_receipt_project ON mv_receipt_dimensions(project_id);
CREATE INDEX idx_mv_receipt_channel ON mv_receipt_dimensions(channel);
```

### 10.3 Management Reporting Drill-Down

```yaml
ReportingHierarchy:
  level_1_kpi_totals:
    metrics:
      - total_collections
      - total_cleared
      - total_pending
      - collections_by_county
      - collections_by_channel
    drill_down: county
    
  level_2_county:
    group_by: county_code
    metrics:
      - county_collections
      - county_cleared
      - county_pending
    drill_down: project
    
  level_3_project:
    group_by: project_id
    metrics:
      - project_collections
      - project_sales
      - project_receivables
    drill_down: receipt
    
  level_4_receipt:
    group_by: receipt_id
    details:
      - receipt_number
      - amount
      - payer_info
      - allocations
    drill_down: allocation
    
  level_5_allocation:
    group_by: allocation_id
    details:
      - schedule_line
      - deal_id
      - plot_id
    drill_down: inbound_transaction
    
  level_6_inbound_transaction:
    details:
      - provider_tx_id
      - raw_data
      - matching_info
    drill_down: journal
    
  level_7_journal:
    details:
      - journal_entries
      - debit_credit_lines
      - posting_profile
```

---

## 11. Security Controls

### 11.1 Encryption and Token Storage

```yaml
EncryptionPolicy:
  at_rest:
    database: AES-256-GCM
    backups: AES-256-GCM
    documents: AES-256-GCM
    
  in_transit:
    apis: TLS 1.3
    webhooks: TLS 1.3 + HMAC-SHA256
    internal: mTLS
    
  sensitive_fields:
    payer_phone: hashed (SHA-256) + encrypted
    payer_name: encrypted
    national_id: hashed + encrypted
    bank_account: encrypted
    
  tokens_and_secrets:
    storage: HashiCorp Vault
    access: RBAC + audit log
    rotation: automatic every 90 days
    dual_control: create, rotate, revoke
```

### 11.2 RBAC with County and Project Scopes

```yaml
RBACModel:
  roles:
    finance_clerk:
      permissions:
        - inbound_tx.view
        - claim.view
        - receipt.view
      scopes:
        county: assigned
        project: assigned
        
    finance_officer:
      permissions:
        - inbound_tx.view
        - inbound_tx.match
        - claim.review
        - receipt.view
      scopes:
        county: assigned
        project: all_in_county
        
    finance_supervisor:
      permissions:
        - inbound_tx.view
        - inbound_tx.match
        - inbound_tx.approve_match
        - claim.review
        - claim.approve
        - receipt.post
        - receipt.view
      scopes:
        county: assigned
        project: all_in_county
        
    finance_manager:
      permissions:
        - "*"  # All finance permissions
        - reversal.create
        - reversal.approve
        - reallocation.approve
      scopes:
        county: all
        project: all
        
    finance_controller:
      permissions:
        - "*"
        - period.close
        - writeoff.approve
      scopes:
        county: all
        project: all
        
    admin_1:
      permissions:
        - connector.view
        - connector.request_change
        - audit.export
      dual_control_with: admin_2
      
    admin_2:
      permissions:
        - connector.view
        - connector.approve_change
        - audit.export
      dual_control_with: admin_1
```

### 11.3 Immutable Audit Events

```sql
-- Append-only audit log
CREATE TABLE audit_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_time TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    
    -- Actor
    actor_id UUID NOT NULL,
    actor_type VARCHAR(50) NOT NULL,  -- user, system, connector
    actor_ip INET,
    actor_session_id VARCHAR(200),
    
    -- Action
    action VARCHAR(100) NOT NULL,
    action_category VARCHAR(50) NOT NULL,
    
    -- Resource
    resource_type VARCHAR(100) NOT NULL,
    resource_id UUID NOT NULL,
    
    -- Context
    context JSONB NOT NULL,
    
    -- Change data
    before_state JSONB,
    after_state JSONB,
    
    -- Correlation
    correlation_id UUID,
    request_id UUID,
    
    -- Immutability protection
    event_hash VARCHAR(64) NOT NULL,  -- SHA256 of content + previous hash
    previous_event_hash VARCHAR(64)   -- Chain for tamper detection
);

-- No UPDATE or DELETE allowed
REVOKE UPDATE, DELETE ON audit_events FROM PUBLIC;
REVOKE UPDATE, DELETE ON audit_events FROM finance_app;

-- Only INSERT via function
CREATE FUNCTION log_audit_event(
    p_actor_id UUID,
    p_action VARCHAR,
    p_resource_type VARCHAR,
    p_resource_id UUID,
    p_context JSONB,
    p_before JSONB DEFAULT NULL,
    p_after JSONB DEFAULT NULL
) RETURNS UUID AS $$
DECLARE
    v_event_id UUID;
    v_prev_hash VARCHAR;
    v_event_hash VARCHAR;
BEGIN
    -- Get previous hash for chain
    SELECT event_hash INTO v_prev_hash 
    FROM audit_events 
    ORDER BY event_time DESC 
    LIMIT 1;
    
    -- Calculate new hash
    v_event_hash := encode(
        sha256(
            (COALESCE(v_prev_hash, '') || 
             p_actor_id::text || 
             p_action || 
             p_resource_id::text || 
             NOW()::text)::bytea
        ), 'hex'
    );
    
    INSERT INTO audit_events (
        actor_id, actor_type, action, action_category,
        resource_type, resource_id, context,
        before_state, after_state,
        event_hash, previous_event_hash
    ) VALUES (
        p_actor_id, 'user', p_action, 'finance',
        p_resource_type, p_resource_id, p_context,
        p_before, p_after,
        v_event_hash, v_prev_hash
    ) RETURNING id INTO v_event_id;
    
    RETURN v_event_id;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;
```

### 11.4 Dual Control Operations

```yaml
DualControlOperations:
  connector_credential_create:
    initiator: admin_1 OR admin_2
    approver: admin_2 OR admin_1 (different from initiator)
    timeout: 24 hours
    audit: full before/after state
    
  connector_credential_rotate:
    initiator: admin_1 OR admin_2
    approver: admin_2 OR admin_1
    timeout: 4 hours
    audit: full before/after state
    
  period_override:
    initiator: finance_controller
    approver: admin_1 AND admin_2
    timeout: 1 hour
    audit: full justification required
    
  high_value_reallocation:
    initiator: finance_manager
    approver: finance_controller
    timeout: 24 hours
    audit: full transaction chain
    
  writeoff_approval:
    initiator: finance_manager
    approver: finance_controller
    second_approver: cfo OR ceo
    timeout: 72 hours
    audit: full documentation required
```

---

## 12. Summary of Integration Flows

### 12.1 Happy Path: Customer Payment to Cleared Milestone

```
1. Customer pays via M-Pesa using payment reference
   └─→ M-Pesa webhook → Integration Layer
   
2. Integration Layer processes webhook
   └─→ Validates signature (HMAC-SHA256)
   └─→ Checks idempotency (prevents duplicates)
   └─→ Stores in Inbound Transaction Vault (immutable)
   └─→ Emits: InboundTransactionIngested
   
3. Matching Engine runs
   └─→ Extracts reference from narrative
   └─→ Finds matching schedule line
   └─→ Calculates confidence score
   └─→ If confidence > 0.85: Auto-match
   └─→ Emits: MatchConfirmed
   
4. Finance posts receipt
   └─→ Creates Receipt record
   └─→ Creates Journal entries (double-entry)
   └─→ Updates schedule line status
   └─→ Emits: ReceiptPosted
   
5. Finance confirms cleared funds
   └─→ Checks settlement confirmation
   └─→ Emits: ClearedPaymentConfirmed
   └─→ If deposit: Emits ClearedDepositConfirmed
   └─→ If final: Emits ClearedFinalPaymentConfirmed
   
6. REMS receives event
   └─→ Updates inventory status
   └─→ If deposit cleared: Plot → Reserved
   └─→ If final cleared: Plot → Sold Complete
   
7. CRM receives non-financial event
   └─→ Updates milestone status
   └─→ Clears arrears flag if applicable
```

### 12.2 Exception Path: Manual Claim with Review

```
1. Customer pays but reference incorrect/missing
   └─→ M-Pesa records payment
   
2. Customer shows proof to REMS staff
   └─→ Staff creates Payment Claim
   └─→ Uploads proof documents
   └─→ Enters payer phone + reference
   └─→ Submits to Finance queue
   └─→ (NOT marked as cleared)
   
3. Finance reviews claim in Workbench
   └─→ Searches Inbound Transaction Vault
   └─→ Finds matching transaction
   └─→ Creates manual match proposal
   
4. Finance Supervisor approves match
   └─→ Step-up authentication if > threshold
   └─→ Confirms match
   └─→ Posts receipt
   └─→ Emits: ReceiptPosted, ClearedPaymentConfirmed
   
5. REMS and CRM receive events (same as happy path)
```

---

This architecture ensures strict separation of concerns while enabling seamless integration across all systems. Finance remains the authoritative source for all monetary facts, while REMS drives operational workflows and CRM stays isolated from direct financial access.









