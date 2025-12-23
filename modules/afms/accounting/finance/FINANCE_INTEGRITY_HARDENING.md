# AFMS Finance Integrity & Performance Hardening (Kenya Land Selling)

## Text Architecture Diagram (event-driven, single system of record)
- **Website/CRM** → only non-financial intents (leads, arrears status view); cannot post accounting. Uses Integration Layer client with idempotency keys + signed webhooks.
- **REMS** → submits PaymentScheduleRequested, PaymentPlanExceptionRequested, PaymentClaimSubmitted, RefundRequested, CommissionRequestPrepared, TransferReadyForFinanceCheck via Integration Layer; never posts accounting.
- **Integration Layer** → outbox + retries + DLQ, signature enforcement, idempotency keys, correlation IDs (party_id, deal_id, plot_id, project_id, receipt_id, journal_id, document_pack_id). Publishes/consumes versioned events.
- **AFMS (System of Record)** → owns Receipts, Invoices, Credit Notes, Refunds, Journals, Matching Engine, Period Controls, Posting Profiles. Only module allowed to create accounting entries. Immutability + reversals only.
- **Downstream** → REMS inventory milestones gated by AFMS events (ClearedDepositConfirmed, ClearedFinalPaymentConfirmed); analytics/ads only from AFMS-confirmed milestones.

## Core Integrity Controls
- **Single source of truth**: All monetary documents created in AFMS; integration-layer ingress enforces source_module != Finance for external calls.
- **Double entry enforcement**: JournalService + PostingService require balanced lines and active posting profile; batch-level zero check; account-type validation on profiles.
- **Immutability & reversals**: JournalLine rows immutable; corrections via reversal + adjusting entry with reason_code, evidence links, approvals; audit trail captures before/after.
- **Period controls**: Open → Soft Close → Hard Close; hard-closed periods reject posting_date in window; reopening requires Admin1+Admin2 override + audit event.
- **Unique references & idempotency**: Unique constraints on receipt_id, provider_txn_id, bank_statement_hash, mpesa_receipt_number, schedule_line_ref, journal.idempotency_key. Duplicate ingress routed to exception queue + audit event.
- **Revenue leakage controls**: Deal Coverage, Cash→Receipt, Receipt→Journal, Inventory Milestones gating, Transfer Derecognition. Exceptions raise alerts + block downstream transitions.
- **Reconciliation safeguards**: Immutable InboundTransaction vault with payload_hash and connector_version; Matching Engine with approvals and step-up auth; segregation of duties for ingest/review/approve/post.

## Performance & Scalability Patterns
- **Schema**: JournalHeader + JournalLine immutable; Subledgers (Customer/Vendor/Staff); pre-aggregated balances per period and dimension for trial balance, arrears, profitability. Partition/index by posting_date, company, project, county, account.
- **Asynchronous flows**: Posting queues for heavy work (statement generation, allocation, reporting); background recalculation jobs are idempotent + resumable with DLQ.
- **Caching**: Read-heavy dashboards cached with invalidation on posting events; cache keys include period + dimensions.

## Integration Contracts (summary)
- **Upstream (REMS→AFMS via Integration Layer)**: PaymentScheduleRequested, PaymentPlanExceptionRequested, PaymentClaimSubmitted, RefundRequested, CommissionRequestPrepared, TransferReadyForFinanceCheck.
- **Downstream (AFMS→REMS)**: ReceiptPosted, ClearedDepositConfirmed, ClearedInstallmentConfirmed, ClearedFinalPaymentConfirmed, ArrearsStateChanged, RefundPosted, ReversalPosted, PeriodClosed.
- All events carry correlation IDs and idempotency keys; outbox + retry + DLQ enforced.

## Posting Profiles (governing rules)
- Profiles per transaction type: DEPOSIT, INSTALLMENT, REFUND, COMMISSION, WRITEOFF, INVENTORY_DERECOGNITION, TRANSFER_PROFIT.
- Each profile encodes debit/credit rules with account type validation, dimension rules (project, county, parcel/plot, channel), and policy_version. Auto-reject if missing or inactive.

## Data Quality & Audit
- Immutable audit events for every significant action (ingest, match, post, reverse, close period, override). Store policy_version, tax parameters, posting_profile_version on journal.
- Exception queues for duplicates and policy violations; DLQ for failed deliveries with replay using same idempotency_key.

## Daily Integrity Reports (Admin1 & Admin2)
- Unreconciled cash + aged unapplied items
- Duplicate detection exceptions
- Arrears concentration by project/county
- Refund and reversal trends
- Posting failures + DLQ backlog

## Gating Rules for Inventory & Transfers
- Plot Reserved/SoldComplete only after AFMS emits ClearedDepositConfirmed / ClearedFinalPaymentConfirmed with matching receipt/journal.
- Transfer derecognition: post inventory derecognition + profit recognition only when Legal marks transfer complete **and** AFMS confirms cleared funds; then lock transaction pack.

## Runbook Hooks (see FINANCE_RUNBOOK.md for ops)
- Daily reconciliation runs per cashbook/bank/MPesa; dual control on approvals and reallocations.
- Incident: replay DLQ/outbox; never bypass idempotency or posting profile rules.
- Audit investigation: trace Journal → Receipt → Allocation → InboundTransaction (raw payload hash) with correlation IDs.
