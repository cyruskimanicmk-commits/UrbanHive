# AFMS First Finance Architecture (Kenya Land Ecosystem)

## 1. Purpose & Guiding Principles
- **Three-module alignment**: Website (acquisition + marketing), REMS (operational execution), AFMS (finance & accounting authority).
- **Single source of monetary truth**: Only AFMS can own/emit invoices, receipts, journals, reconciliations, commissions, payroll postings, refunds, tax outputs, and period-close actions.
- **Integration discipline**: REMS and Website interact with AFMS exclusively through the Integration Layer (IL) that enforces versioned APIs, signed webhooks, an event bus, idempotency keys, outbox delivery, retries, DLQ draining, and connector observability.
- **Canonical identifiers**: ListingId, PlotId, DealId, CustomerId, PaymentScheduleId, ReceiptId, InvoiceId, JournalId, StatementLineId, VendorId, EmployeeId, DocumentPackId are generated once and reused across Website → REMS → AFMS.
- **Immutability & auditability**: Posted financial artifacts are immutable; adjustments require reversals, credit notes, or adjusting journals with reason codes, attachments, and approvals.

## 2. Text Architecture Diagram (ownership boundaries & flows)
```
[Website / Acquisition]
  - Lead capture, marketing pages, enquiry intake
  - Shares canonical ListingId + CustomerId but NEVER posts finance
        |
        | Acquisition intents (LeadCreated, ReservationIntent) via IL commands
        v
[Integration Layer]
  - API Gateway + Auth + Idempotency + Correlation IDs
  - Outbox → Event Bus (Kafka/Pulsar) → DLQ/Retry → Connector health
  - Signed webhook dispatch to Website/REMS for AFMS notifications
        |
        | REMS→AFMS Commands (REST)          AFMS→REMS Events (Webhooks)
        v                                      ^
[REMS / Operations]
  - Deal lifecycle, inventory, site visits, legal ops
  - Submits CreateDealAccount, RequestPaymentSchedule, RequestDepositReceipting,
    SubmitPaymentClaimWithEvidence, RequestReschedule, RequestRefund,
    RequestWriteOff, RequestCommissionCalculation, RequestTransferFinanceCheck
  - Gated states (Reserved, SoldComplete, OwnershipTransfer) wait for AFMS events
        |
        | Canonical events, signed payloads
        v
[AFMS / Finance & Accounting]
  - Chart of accounts, journals, subledgers, cashbooks, reconciliation, tax,
    commissions, payroll, procurement, period close, reporting
  - Publishes PaymentScheduleActivated, ReceiptPosted, ClearedDepositConfirmed,
    ClearedInstallmentConfirmed, ClearedFinalPaymentConfirmed, ArrearsStateChanged,
    RefundPosted, ReversalPosted, CommissionAccrued, CommissionPayable,
    TransferFundsCleared, PeriodClosed
        |
        v
[Shared Data Lake + Analytics]
  - Read-only replicas fed from AFMS-confirmed facts for BI, statutory exports
```

## 3. Canonical Data Model & Ownership Guardrails
- **Entity registry**: IL maintains a canonical registry ensuring UUIDs exist before downstream usage; AFMS validates IDs against registry before accepting commands.
- **Plot status gating**: REMS cannot set Plot `Reserved` without `ClearedDepositConfirmed`; cannot set `SoldComplete` or trigger ownership transfer without `ClearedFinalPaymentConfirmed` _and_ DocumentPack(Id=Transfer) completeness + AFMS `TransferFundsCleared` event.
- **Document Packs**: Reservation, Contracting, Payment, Transfer packs require attachments (ID docs, contracts, approvals, payment evidence). AFMS enforces completeness before acknowledging commands that would unlock downstream milestones.

## 4. Unified Command & Event Contracts
### 4.1 REMS → AFMS Commands (REST /integration/v1/finance/commands/...)
| Command | Purpose | Mandatory Fields |
| --- | --- | --- |
| `CreateDealAccount` | Instantiate Deal + Payment context in AFMS | DealId, ListingId, PlotId, CustomerId, Currency, PricingTemplateId, DocumentPackId |
| `RequestPaymentSchedule` | Ask AFMS to compute schedule | DealId, PaymentScheduleTemplateId or custom terms, Deposit%, Installment plan metadata |
| `RequestDepositReceipting` | Submit deposit evidence | DealId, PaymentIntentId, EvidenceDocumentIds, ExpectedAmount, ValueDate |
| `SubmitPaymentClaimWithEvidence` | Ops claim for milestone payment | DealId, ScheduleLineId, Evidence docs, RequestedAmount, ClaimReason |
| `RequestReschedule` | Adjust schedule version | DealId, CurrentScheduleVersion, ProposedPlan, Justification, ApprovalChain |
| `RequestRefund` | Ask AFMS to process refund | DealId, ReceiptId/CreditNoteId, RefundReasonCode, RequestedAmount, DestinationAccount |
| `RequestWriteOff` | Flag uncollectible amounts | DealId, InvoiceId/ScheduleLineId, ReasonCode, EvidenceId |
| `RequestCommissionCalculation` | Trigger commission accrual/payable calc | DealId, ListingId, SalesAgentIds, SplitRules, CommissionPlanId |
| `RequestTransferFinanceCheck` | Confirm funds before land transfer | DealId, PlotId, DocumentPackId |

All commands carry `Idempotency-Key`, `SourceSystem=REMS`, `CorrelationId`, `RequestedBy`, `RequestedAt`.

### 4.2 AFMS → REMS Events (signed webhooks `/rems/v1/finance/events`)
| Event | Trigger | Payload Highlights |
| --- | --- | --- |
| `PaymentScheduleActivated` | AFMS approves schedule | DealId, PaymentScheduleId, Version, Lines[], EffectiveDate |
| `ReceiptPosted` | Receipt journal posted | ReceiptId, DealId, InvoiceId, Amount, CashbookId |
| `ClearedDepositConfirmed` | Matching + reconciled deposit | DealId, ReceiptId, ScheduleLineId, StatementLineId |
| `ClearedInstallmentConfirmed` | Installment matched & reconciled | DealId, ScheduleLineId, ClearedAmount, ReceiptId |
| `ClearedFinalPaymentConfirmed` | Final milestone cleared | DealId, ReceiptId, FinalAmount, DocumentPackStatus |
| `ArrearsStateChanged` | AFMS recalculates arrears state | DealId, ScheduleVersion, DaysOverdue, PenaltyApplied |
| `RefundPosted` | Refund journal posted | RefundId, DealId, Amount, CashbookId |
| `ReversalPosted` | Reversal created | JournalId, ReversalJournalId, ReasonCode |
| `CommissionAccrued` | Commission accrual journal posted | CommissionRunId, AgentAllocations |
| `CommissionPayable` | Commission payable (due to payout) | CommissionRunId, PaymentVoucherId |
| `TransferFundsCleared` | Funds validated for title transfer | DealId, PlotId, ClearedAmount, RequiredDocumentPackId |
| `PeriodClosed` | Soft/Hard close complete | PeriodId, Type(SOFT/HARD), EffectiveDate |

Events include `EventId`, `Version`, `OccurredAt`, `Signature`, `PolicyVersion`, `CorrelationId`, `ReplayToken` for idempotent consumption.

## 5. Ledger Integrity & Period Framework
- **Fiscal calendars**: Support Company default + optional project-level fiscal calendars. Each `AccountingPeriod` stores `status ∈ {OPEN, SOFT_CLOSED, HARD_CLOSED, LOCKED}`. Back-dating prevented for `status ≥ HARD_CLOSED`.
- **Soft close checks**: Completed reconciliations, zero draft journals, pending approvals < threshold. Hard close requires Admin1 + Admin2 override for any waivers.
- **Immutability**: `JournalLine` records append-only; `posted_at` timestamped with user + policy version. Corrections require `JournalService.reverse_journal` + new adjusting journal referencing `reversal_of`.
- **Journal engine**: Validates balanced entries per journal and batch. Posting profiles enforce debit/credit account types and dimensions. Batches referencing closed periods auto-reject.

## 6. Posting Profiles & Templates
| Profile Code | Scenario | Debit | Credit | Notes |
| --- | --- | --- | --- | --- |
| `DEP-RECEIPT` | Deposit receipt | Cashbook/Bank (Asset) | Customer Control (Liability) | Tagged with PlotId, ScheduleLineId |
| `INST-RECEIPT` | Installment receipt | Cashbook/Bank | Deferred Revenue / Customer Control | Auto-splits principal/penalty |
| `REFUND` | Customer refund | Customer Control | Cashbook/Bank | Requires approval + refund doc pack |
| `CHARGEBACK` | Gateway chargeback | Chargeback Expense | Cashbook / Settlement Clearing | Auto-links StatementLine |
| `GATEWAY-FEE` | PSP fees | Gateway Fee Expense | Settlement Clearing | Derived from StatementLine fees |
| `COMMISSION-ACCR` | Commission accrual | Commission Expense | Commission Payable | Split per agent |
| `COMMISSION-PAY` | Commission payout | Commission Payable | Cashbook/Bank | Step-up for > threshold |
| `PAYROLL` | Payroll posting | Payroll Expense / Employer Contributions | Bank / Statutory Payables | Handles statutory split |
| `INVENTORY-DEREC` | Derecognition at transfer | Cost of Sales | Inventory Asset | Requires Transfer Document Pack |
| `TRANSFER-PROFIT` | Profit recognition | Deferred Revenue | Revenue | Tied to DocumentPackId |

Templates stored in `PostingProfile` table with JSON rules for account selection (county, project, parcel, cost code) and required dimensions.

## 7. Subledgers, Cashbooks & Reconciliation Controls
- **Customer Subledger**: Tracks AR per Deal/ScheduleLine; reconciled daily to GL via automated variance job. 
- **Vendor Subledger**: Tracks AP, procurement, commissions, payroll vendors. 
- **Cashbooks**: One per bank account, per MPesa ledger, per gateway settlement account. Each cashbook references GL control account and enforces daily reconciliation.
- **StatementLines**: Normalized ingestion from banks, MPesa, Flutterwave. Fields: StatementLineId, ExternalReference, Amount, Currency, FeeAmount, Timestamp, RawPayloadHash, ConnectorVersion, SourceAccountId.
- **Matching Engine**: Suggests matches with fuzzy reference, payer phone, amount tolerance, ±3-day window. Uses scoring, writes proposals to `ReconciliationMatch`. Finance users approve exceptions with step-up MFA for >KES 500k.
- **Exception queue**: Unmatched > SLA, settlement differences, chargebacks routed to queue with alerting + DLQ drain instructions.

## 8. Deal Schedules, Arrears & Unapplied Cash
- **PaymentSchedule lifecycle**: Versioned records (`version_no`, `supersedes_version_id`). Reschedule workflow cancels remaining lines on previous version, generates new version with audit trail.
- **Arrears management**: Grace periods, reminders, penalties recorded per ScheduleLine; `ArrearsStateChanged` events broadcast to REMS + CRM.
- **Unapplied cash control**: Receipts without allocation stored as `UnappliedCash` or `CustomerPrepayment`. Allocation workflow requires Finance approval, creates receipts + journal linking to subledger.

## 9. Inventory Register, Cost Ledger & Profitability
- **Inventory register**: Dimensions County → Locality → Parcel → Project → Plot. Tracks acquisition cost, development cost, carrying cost, cost codes (e.g., LAND_ACQ, SURVEY, LEGAL, INFRASTRUCTURE).
- **Cost ledger**: Costs capitalized via approved allocation templates. Inventory derecognition occurs only when AFMS receives `TransferFundsCleared` + DocumentPack completion. Journals link to Transfer DocumentPackId for audit trace.
- **Profitability**: Project profitability rollups per county/locality/parcel/project; reconciled to GL/trial balance via automated checks.

## 10. Procurement & Payables
- **Workflow**: Purchase Request → Purchase Order → Goods Received Note → Supplier Invoice → Payment Voucher. Each stage enforces segregation of duties (request vs approval vs receipt vs payment). 
- **Accruals/Prepayments**: Templates automatically reverse in next period if flagged. Period-aware posting ensures accruals fall into correct fiscal period.

## 11. Commissions & Payroll
- **Commissions**: Calculated from cleared collections only. Lead attribution locked at reservation (DocumentPack). Supports splits, clawbacks through controlled adjustments + reversal journals.
- **Payroll**: Stores gross pay, PAYE, NHIF, NSSF, employer contributions, remittance schedules, attachments. Payroll journals posted via AFMS with period controls + audit trails.

## 12. Tax & Statutory Reporting
- **Tax layer**: VAT, withholding tax, stamp duty, capital gains, corporate tax summaries. Each calculation versioned with effective dates. 
- **Reporting**: Trial balance, GL, aged receivables, customer/vendor statements, cash flow, profitability, commission reports, procurement spend, tax summaries. Exporters produce Excel/PDF with drill-down to Journal/StatementLine/AuditEvent references.

## 13. Document Packs, RBAC & Audit
- **Document pack taxonomy**: Reservation, Contracting, Payment, Transfer. Each pack includes attachment completeness gates (IDs, contracts, approvals, payment slips). Linked to DealId, PlotId, DocumentPackId.
- **RBAC & SoD**:
  - Scopes: `finance.reports.view`, `finance.journals.post`, `finance.reconciliation.approve`, `finance.refunds.approve`, `finance.period.close`, `finance.procurement.pay`, `finance.payroll.post`, `finance.tax.export`, `finance.ai.assist.view`.
  - Segregation: Reconciliation prep vs approval, refund request vs approval, journal creation vs posting, procurement request vs payment, period close vs override.
  - **Admin 1 + Admin 2 dual control**: Required for connector credential changes, token rotation, period overrides, >KES 1M refunds/write-offs, reconciliation reallocations, DLQ replay overrides.
- **Audit**: Immutable events capture every posting, reversal, approval, document attachment, matching decision. Each report line can drill to Journal → Subledger entry → StatementLine → DocumentPack entry via stable IDs.

## 14. AI Assistance & Monitoring
- **Embedded AI**: Context-limited assistants inside AFMS/REMS support queries ("show unapplied cash vs schedule"), draft narratives, propose reconciliation matches. Human approval required for postings, refunds, write-offs, period close, inventory status changes.
- **Monitoring**: Track reconciliation breaks, overdue receivables, unusual refunds, chargebacks, stalled transfers, policy violations. Alerts route by role; Admin dashboard aggregates severity.

## 15. Repository Structure & Implementation Assets
```
modules/
├── website/                 # Acquisition layer, lead capture
├── rems/                    # Real Estate Management System (operations)
├── afms/                    # Finance (bounded context)
│   └── accounting/finance/
│       ├── models/          # Ledger, schedules, cashbooks, subledgers, inventory
│       ├── migrations/      # Schema migrations (see §16)
│       ├── services/        # Journal, posting, reconciliation, period close
│       ├── tax_compliance/  # VAT/WHT/etc logic
│       ├── reporting/       # Trial balance, profitability, statutory exports
│       ├── ui_components/   # Finance workbench UI descriptors
│       └── tests/           # Unit + e2e tests (pytest)
integration-layer/
├── service/                 # Versioned APIs, event bus clients, webhook signing
├── core/models/outbox.py    # Outbox pattern for AFMS events
└── consumers/finance_*.py   # Command/event dispatchers
shared/
├── canonical_models/        # Shared Pydantic/DRF serializers for canonical IDs
└── audit/, rbac/            # Cross-cutting audit + RBAC enforcement
```

## 16. Schemas & Migration Highlights
- **Ledger core**: `finance_journal`, `finance_journal_line`, `finance_posting_profile`, `finance_reason_code`, `finance_accounting_period`, `finance_period_close_checklist`.
- **Subledgers**: `finance_customer_subledger_entry`, `finance_vendor_subledger_entry` with `balance_snapshot` tables for daily reconciliation.
- **Cashbooks & statements**: `finance_cashbook`, `finance_bank_account`, `finance_mpesa_account`, `finance_statement_line` (unique `(source_account_id, external_reference)`), `finance_reconciliation_run`, `finance_reconciliation_match`.
- **Payment schedules**: `finance_deal`, `finance_payment_schedule`, `finance_payment_schedule_line`, `finance_schedule_version`, `finance_arrears_status`, `finance_unapplied_cash`, `finance_prepayment_allocation`.
- **Inventory & cost ledger**: `finance_inventory_register`, `finance_cost_code`, `finance_cost_ledger_entry`, `finance_transfer_pack_link`.
- **Procurement & payables**: `procurement_purchase_request`, `procurement_purchase_order`, `procurement_grn`, `procurement_supplier_invoice`, `procurement_payment_voucher`, `procurement_approval_stage`.
- **Commissions & payroll**: `commission_run`, `commission_allocation`, `payroll_cycle`, `payroll_entry`, `payroll_statutory_line`.
- **Tax**: `tax_rate_version`, `tax_return`, `tax_withholding_certificate`, `tax_stamp_duty_record`.
- **Document packs**: `document_pack`, `document_pack_item`, `document_pack_attachment`, `document_pack_approval`.

Migrations enforce FK relationships to canonical IDs and add partial indexes (e.g., statement line hash, arrears status by SLA).

## 17. OpenAPI Specifications
1. **Finance Commands API (`/integration/v1/finance/commands`)**
   - Paths: `/create-deal-account`, `/request-payment-schedule`, `/request-deposit-receipting`, `/submit-payment-claim`, `/request-reschedule`, `/request-refund`, `/request-write-off`, `/request-commission-calculation`, `/request-transfer-finance-check`.
   - Security: `BearerAuth` + `X-Idempotency-Key`, `X-Signature`.
   - Schemas: `DealContext`, `PaymentScheduleRequest`, `PaymentClaimEvidence`, `RefundRequest`, `CommissionSplit`.
2. **Finance Events Webhooks (`/rems/v1/finance/events`)**
   - Single POST endpoint with `event_type` discriminator. Shared headers: `X-Signature`, `X-Event-Version`, `X-Delivery-Id`.
3. **Finance Workbench API (`/finance/v1/workbench`)**
   - Actions: `/reconciliation-runs`, `/reconciliation-runs/{id}/propose-match`, `/reconciliation-runs/{id}/approve`, `/periods/{id}/soft-close`, `/periods/{id}/hard-close`, `/document-packs/{id}/status`, `/unapplied-cash/{id}/allocate`.
   - Supports AI suggestion endpoints `/ai/matching-suggestions` (read-only) requiring human approval tokens.

## 18. Posting Profiles, Cost Codes & Location Dimensions
- **Cost code catalog (sample)**: `CC-100` Land Acquisition, `CC-110` Survey & Beaconing, `CC-120` Legal Fees, `CC-200` Infrastructure (roads, power), `CC-210` Marketing Capitalized, `CC-300` Inventory Holding Costs.
- **Kenya location dimensions**: Counties (Machakos, Kiambu, Kajiado, Nakuru), Localities (Juja Farm, Ruiru East, Kitengela North), Parcels/Projects (ProjectCode e.g., KCK-A001). Each dimension stored in `LocationSegment` and referenced on journals, schedules, cost ledger entries.

## 19. RBAC Matrix & Approval Rules
| Role | Key Permissions | Dual-Control Requirements |
| --- | --- | --- |
| Finance Accountant | Create journals, view reports, initiate reconciliations | Cannot approve own reconciliations |
| Finance Controller | Approve journals, approve reconciliations, run soft close | Requires Admin partner for hard close override |
| Treasury Manager | Manage cashbooks, approve payments/refunds, monitor statements | Needs Admin1+Admin2 for >KES1M refunds |
| Procurement Lead | Approve purchase orders, supplier invoices | Payment vouchers require Treasury approval |
| Payroll Manager | Post payroll, export statutory reports | Payroll overrides need Admin approval |
| Admin 1 & Admin 2 | Credential mgmt, token rotation, DLQ override, period override | Must act together; actions logged with joint attestation |
| Auditor | Read-only access to journals, statements, document packs | No posting rights |

Segregation enforced via workflow engine + RBAC checks + audit policy. Step-up MFA required for reconciliation reallocations, refunds, write-offs, DLQ replays.

## 20. Testing Strategy (End-to-End & Integrity)
1. **Idempotency**: Replay commands with same key → ensure single journal/receipt created.
2. **Balanced journals**: Attempt unbalanced postings → expect HTTP 400; valid postings recorded and verified per batch.
3. **Reconciliation approval flow**: Simulate inbound statement → matching proposals → dual approval → GL updates.
4. **Period close locks**: Post journal in hard-closed period → expect rejection; reopen requires Admin1+Admin2 tokens.
5. **Milestone-driven inventory change**: REMS attempts `SoldComplete` before `ClearedFinalPaymentConfirmed` → blocked; after event, inventory derecognition journal posts and DocumentPack locked.
6. **Exception queue**: Inject mismatched settlement → expect entry in exception queue + alert.
7. **DLQ replay**: Force webhook failure → DLQ entry → replay with same idempotency key → AFMS processes once.
8. **RBAC/SoD**: Ensure same user cannot prepare & approve reconciliation or request & approve refunds.
9. **AI assistance guardrail**: AI suggestion without human approval cannot post transactions.

## 21. Operations Runbook Snapshot
- **Daily**: Validate connector health, ingest statements, review unmatched queue, run reconciliations, dispatch alerts, ensure Cleared events published before REMS milestones.
- **Weekly**: Review arrears dashboard, exception SLAs, commission accrual accuracy, DLQ backlog, document pack completeness.
- **Month-end**: Execute soft close checklist, finalize accruals/prepayments, complete reconciliations, run tax/statutory exports, perform hard close with Admin dual approval, snapshot profitability + cash positions.
- **Incident handling**: Follow DLQ replay + audit trace steps; never bypass idempotency or posting profiles.
- **Audit investigations**: Use drill-through (Report → Journal → Subledger → StatementLine → DocumentPack → AuditEvent) with canonical IDs.

---
**Status**: Drafted for AFMS-first rollout • **Owner**: Finance Systems Architecture • **Updated**: 2025-12-21
