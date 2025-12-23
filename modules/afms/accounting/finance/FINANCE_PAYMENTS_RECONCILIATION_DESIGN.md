# Payments & Reconciliation Capability (Kenya Land Selling)

## Text Architecture Diagram
- **Website & CRM (Public/Marketing)** → only **non-financial** signals (arrears status, cleared milestones) pushed outbound. No direct posting.
- **Real Estate Management System (REMS)** → submits DealPaymentSchedule requests, schedule amendments, and Payment Claims. Never posts accounting. Uses Integration Layer client with idempotency keys.
- **Integration Layer** → single ingress/egress: signed webhooks, outbox, retries, DLQ, health. Publishes/consumes versioned events. Enforces idempotency + correlation IDs (PartyId, DealId, PlotId, ProjectId, ReceiptId, JournalId, SourceDocumentPackId).
- **Finance & Accounting (System of Record)** → owns journals, receipts, matching engine, arrears, approvals, period close. Stores immutable inbound transactions + raw payloads. Drives cleared milestone events.
- **Downstream consumers** → Operations inventory updates (Reserved on ClearedDepositConfirmed, SoldComplete on ClearedFinalPaymentConfirmed), Ownership transfer gating, Analytics/Ads conversion only from Finance-confirmed milestones with consent.

## Repository Structure (delta)
- `finance/models/reconciliation_ext.py` — inbound transaction vault, payment claims, matching rules, recon runs/matches.
- `finance/migrations/0007_reconciliation_ext.py` — schema for above.
- `finance/FINANCE_PAYMENTS_RECONCILIATION_DESIGN.md` — this design.
- OpenAPI additions: `/api/finance/reconciliation/*` (ingestion, claims, matching workbench) and event payload contracts.

## Domain Model Extensions
- **InboundTransaction (immutable)**: raw payload, hash, connector+processor version, idempotency, DLQ fields, county/project/parcel/plot/channel dimensions, optional Bank/M-Pesa account, status (UNMATCHED|MATCHED|POSTED|REJECTED), matched receipt/line + confidence.
- **PaymentClaim**: REMS-submitted evidence (payer phone/ref, attachments). Finance can match/request info/reject; never clears funds. ApprovalRequired mixin retained.
- **MatchingRuleSet**: per-project tolerances & weights (amount/phone/reference), auto-match threshold, cross-customer flag.
- **ReconciliationRun**: segregation of duties (started/reviewed/approved), supports MPesa/bank, variance tracking.
- **ReconciliationMatch**: allocation detail, dual-control flag, posted journal link.

## Integration Contracts (Events)
All events carry correlation IDs: `party_id, deal_id, plot_id, project_id, receipt_id, journal_id, source_document_pack_id, correlation_id, idempotency_key, occurred_at`.

- `PaymentScheduleRequested` (REMS→Finance): deal_id, customer, project, proposed template, lines with amounts/dates, channel, requestor, doc_pack_id.
- `PaymentScheduleActivated` (Finance→REMS): schedule_version, line_refs, amounts, due dates, visibility hints.
- `InboundTransactionIngested` (Integration→Finance): inbound_transaction_id, source_type, source_id, amount, currency, payer_phone, reference, hash, connector_version.
- `MatchProposed` (Finance→REMS): inbound_transaction_id, candidate_line_ref(s), confidence, requires_review.
- `MatchConfirmed` (Finance→REMS): inbound_transaction_id, receipt_id, line_ref, allocated_amount, confidence, method.
- `ReceiptPosted` (Finance→REMS/Analytics): receipt_id, payment_reference, amount, method, journal_id.
- `ClearedPaymentConfirmed` (Finance→REMS): line_ref, amount, receipt_id, journal_id.
- `ClearedDepositConfirmed` / `ClearedFinalPaymentConfirmed` (Finance→REMS): trigger inventory state to Reserved/SoldComplete after document checks.
- `RefundApproved`, `RefundPosted`, `ReversalPosted`, `WriteOffApproved` (Finance→REMS/CRM): include reason_code, approval metadata.
- `PeriodClosed` (Finance→All): period_id, status, checklist results, prohibits late postings.

## OpenAPI (summary of new/updated endpoints)
```
POST /api/finance/reconciliation/inbound/webhook   # signed webhook ingestion (idempotent)
POST /api/finance/reconciliation/inbound/statement # bulk import with source hashes
GET  /api/finance/reconciliation/inbound/{id}      # read-only inbound tx

POST /api/rems/payment-claims                      # REMS submits claim with evidence
GET  /api/finance/payment-claims/{id}
POST /api/finance/payment-claims/{id}/request-info
POST /api/finance/payment-claims/{id}/reject
POST /api/finance/payment-claims/{id}/match        # link to inbound/receipt (Finance)

POST /api/finance/reconciliation/runs              # start run (requires role)
POST /api/finance/reconciliation/runs/{id}/review  # reviewer step (SoD)
POST /api/finance/reconciliation/runs/{id}/approve # dual control for posting
POST /api/finance/reconciliation/runs/{id}/match   # manual match + allocation

GET  /api/finance/reconciliation/rules/{project_id}
PATCH/PUT /api/finance/reconciliation/rules/{project_id}
```

## Matching Engine Strategy
- Inputs: inbound tx, receipts, schedule lines, PaymentClaims, MatchingRuleSet per project.
- Scoring: weighted sum (amount within tolerance, phone match, reference/line_ref match, timing window). Auto if `score >= auto_match_threshold` and no cross-customer violation; else manual queue.
- Supports partial/overpayments: allocation_detail allows multi-line splits; requires Finance approval + reason codes for reallocations.
- Step-up auth: enforced when allocated_amount exceeds project threshold or cross-customer movement.

## Reference Strategy
- `line_ref` stays unique. Generate per line a **payment hint** `PRJ-LLL-####` (short, uppercase, checksum) designed for M-Pesa/BANK/SACCO narratives that may truncate to 12–16 chars.
- Accept partial/over/ split allocations; Finance must approve reallocations with `ReasonCode` and preserved audit events.

## Operational Hooks
- Inventory gating: REMS consumes `ClearedDepositConfirmed` → Plot moves to Reserved; `ClearedFinalPaymentConfirmed` → SoldComplete; ownership transfer blocked until Finance cleared + DocumentPack attachments present.
- CRM isolation: only statuses (arrears, cleared milestone) pushed; no financial amounts.
- Reporting dimensions: every Receipt/JournalLine retains County, Project, Parcel, Plot, Channel via dimensions; management reporting drills from KPIs → receipt → allocation → inbound → journal.

## Security & Controls
- Tokens/credentials encrypted; Admin1+Admin2 dual control for connector creds, period overrides, reconciliation postings that move money.
- Least-privilege RBAC with county/project scopes; immutable audit events for every action.
- Immutable inbound storage; corrections only via reversal/adjustment workflows (journal reversals).

## Runbook (delta)
- Daily: ingest webhooks/statement imports, start recon run per account/project, review unmatched queue, dual-control approvals, post matches, emit events.
- Exceptions: dead-letter reasons resolved by replay with new idempotency key, retain raw payload hash.
- Outage recovery: replay from DLQ/outbox; verify connector health dashboards; re-open periods only via dual control.
- Audit: trace from Journal → ReconciliationMatch → InboundTransaction (raw payload) with correlation IDs.
