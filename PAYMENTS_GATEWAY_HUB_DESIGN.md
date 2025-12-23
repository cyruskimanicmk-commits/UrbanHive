# Gateway-Agnostic Payments Integration (Kenya Land Platform)

Covers Integration Layer Payment Gateway Hub, Finance ingestion/reconciliation/posting, and REMS integration guardrails.

## 1) Text Architecture Diagram
```
[Website] --(non-financial status, invoices/refs)--> [REMS]
[Website] --(checkout UI)--> [Integration Layer: Payment Gateway Hub]
[REMS] --(payment schedule/claims, no clear)--> [Integration Layer: Payment Gateway Hub]
[Integration Layer: Payment Gateway Hub]
  |-- emits canonical events via Outbox
  |-- adapters: Paystack, DPO Pay, Pesapal, Tingg, Interswitch, Kora, M-Pesa Daraja
  |-- vault-backed secrets, dual-control admin console
  |-- webhook ingress, idempotent ingestion, reference extractor
  v
[AFMS Finance]
  |-- Inbound Tx Vault (immutable)
  |-- Matching Engine + Workbench (SoD, step-up)
  |-- Posting Engine (double entry, profiles, policy versions)
  |-- Settlement/Fee recognition
  |-- Audit + Outbox events to REMS/CRM (non-financial)
[CRM]
  ^ (non-financial updates only: arrears, cleared milestones)

Boundaries: Finance is system of record; Website/CRM never connect to gateways; REMS cannot mark cleared; Finance confirms cleared -> drives inventory states.
```

## 2) Repository Structure (proposed additions)
```
integration-layer/
  service/
    gateway_hub/
      __init__.py
      contracts.py              # canonical data contracts, event payloads
      adapters/
        base.py                 # PaymentGatewayAdapter interface
        paystack.py             # concrete adapter 1
        dpopay.py               # concrete adapter 2
        pesapal_stub.py         # stubs for others
        tingg_stub.py
        interswitch_stub.py
        kora_stub.py
        mpesa_daraja_stub.py
      registry.py               # provider registry + feature flags
      api.py                    # Hub endpoints wiring to adapters
      webhook_handlers.py       # webhook ingress, idempotency, vault
      matching.py               # reference parsing & enrichment into Finance
      events.py                 # emit canonical events via outbox
      monitoring.py             # alerts, circuit breakers

afms/
  accounting/finance/
    migrations/####_gateway_ingestion.py
    migrations/####_reconciliation_match_ext.py
    migrations/####_posting_linkages.py
    models/gateway_ingestion.py
    models/reconciliation_ext.py
    services/payments_gateway_service.py  # orchestrates hub->finance ingest
    services/reconciliation_workbench.py  # SoD, step-up flows
    services/posting_profiles.py          # policy versions, posting rules
    tests/test_gateway_hub_e2e.py
rems/
  real_estate/
    integrations/payment_status_consumer.py  # consume cleared events only
    tests/test_inventory_milestones.py
ops/docs/
  payments_gateway_runbook.md
```

## 3) Canonical Data Contracts & IDs
- **IDs**: PartyId, DealId, ProjectId, PlotId, PaymentScheduleId, ScheduleLineId, InvoiceId, ReceiptId, InboundTransactionId, SettlementBatchId, JournalId, DocumentPackId.
- **Objects** (selected):
  - `PaymentIntent`: {intent_id, provider_code, amount, currency, customer_ref, deal_id, schedule_line_id, status, provider_intent_id?, expires_at}
  - `InboundTransaction`: {inbound_transaction_id, provider_code, provider_tx_id, amount, fee_amount, currency, status, payer_phone?, payer_name?, reference, schedule_line_ref?, raw_payload, payload_hash, connector_version, processor_version, occurred_at, settled_at?, settlement_batch_id?, idempotency_key}
  - `SettlementBatch`: {settlement_batch_id, provider_code, period_start, period_end, file_ref, total_gross, total_fees, total_net, currency, raw_payload, payload_hash}
  - `MatchingProposal`: {proposal_id, inbound_transaction_id, schedule_line_id, confidence, reasons[], amount_delta, date_delta}
  - `PostingProfileVersion`: {profile_id, version, effective_from, rules_blob}

## 4) Events (canonical, all include correlation_id, idempotency_key, occurred_at, connector_version, processor_version)
- Gateway Hub emits: InboundTransactionIngested, ProviderWebhookReceived, PaymentAttemptCreated, PaymentConfirmedByProvider, SettlementBatchImported, ProviderFeeRecognized, RefundRequested, RefundConfirmedByProvider, DisputeOpened, DisputeResolved.
- Finance/Operations emits: ReceiptPosted, ClearedDepositConfirmed, ClearedInstallmentConfirmed, ClearedFinalPaymentConfirmed, RefundPosted, ReversalPosted, WriteOffPosted, PeriodClosed.

## 5) Payment Reference Scheme
- Format: `PRJ{project_short}-DL{deal_seq}-SL{schedule_line_seq}-CK{checksum}`
- Checksum: mod97-10 over core string to survive truncation; include short hash suffix (4 chars) for partial matches.
- Persist on every ScheduleLine; render on invoices, statements, payment instructions.
- Matching Engine rules: reference exact/substring match, phone match, amount tolerance (default ±1%), date window (±3 days), provider metadata (checkout_request_id), tie-breaker by confidence.

## 6) Database Schemas (Django-style models/migrations)
### `gateway_ingestion`
- `GatewayProviderConfig`: provider_code (pk), display_name, status (active/paused/disabled), vault_secret_ref, webhook_secret_ref, allowed_ips, features(json), created_by, approved_by, dual_control_token, updated_at.
- `GatewayWebhookLog`: id, provider_code, received_at, headers(json), body(json), signature_valid(bool), status (accepted/rejected), idempotency_key, raw_hash.
- `InboundTransaction` (immutable vault): id (uuid), provider_code, provider_tx_id, payment_intent (fk), schedule_line_ref (char, nullable), amount (dec), fee_amount (dec), net_amount (dec), currency, status, payer_phone, payer_name, reference, raw_payload(jsonb), payload_hash, connector_version, processor_version, occurred_at, settled_at, settlement_batch_id, idempotency_key(unique), created_at.
- `SettlementBatch`: id (uuid), provider_code, period_start, period_end, currency, total_gross, total_fees, total_net, raw_payload(jsonb), payload_hash, received_at.

### `reconciliation_ext`
- `MatchingRuleSet`: id, name, version, rules(json), active_from, active_to.
- `ReconciliationRun`: id, started_by, started_at, status, rule_set(fk), filters(json).
- `ReconciliationMatch`: id, inbound_transaction(fk), schedule_line(fk), confidence(dec), status (proposed/accepted/rejected), decided_by, decided_at, reasons(json), amount_delta(dec), date_delta(int), audit_trail(json).

### `posting_linkages`
- `Receipt`: add fk to `InboundTransaction` (nullable, immutable once set).
- `Journal`: add fk to `Receipt` and `SettlementBatch` where applicable; store `posting_profile_version`, `policy_version`.
- `DealPaymentScheduleLine`: store `payment_reference`, `reference_checksum`, `policy_version`.

## 7) OpenAPI (extracts)
### Gateway Hub (integration-layer)
```yaml
openapi: 3.0.1
info:
  title: Payment Gateway Hub
  version: v1
paths:
  /payments/intents:
    post:
      summary: Create payment intent/link or push prompt
      security: [ { bearerAuth: [] } ]
      requestBody:
        required: true
        content:
          application/json:
            schema:
              type: object
              required: [amount, currency, customer_reference, schedule_line_id]
              properties:
                amount: { type: string }
                currency: { type: string, enum: [KES, USD] }
                customer_reference: { type: string }
                schedule_line_id: { type: string }
                provider_code: { type: string, description: optional to override routing }
                metadata: { type: object }
      responses:
        '201': { description: intent created }
  /payments/intents/{intent_id}/status:
    get:
      summary: Verify provider payment status
      responses:
        '200': { description: status payload }
  /webhooks/{provider_code}:
    post:
      summary: Receive provider webhook (idempotent)
      security: []
      responses:
        '202': { description: accepted }
  /settlements/{provider_code}/import:
    post:
      summary: Upload/import settlement file or fetch via adapter
      responses:
        '202': { description: batch accepted }
  /refunds:
    post:
      summary: Request refund/reversal where supported
      responses:
        '202': { description: refund request accepted }
```

### Finance Workbench (afms)
```yaml
openapi: 3.0.1
info:
  title: Finance Reconciliation & Posting Workbench
  version: v1
paths:
  /reconciliation/runs:
    post: { summary: Start reconciliation run with rule set }
  /reconciliation/proposals:
    get: { summary: List proposed matches }
  /reconciliation/proposals/{id}/decision:
    post: { summary: Accept/Reject match, requires step-up if > threshold }
  /receipts:
    post: { summary: Post receipt to cashbook, allocate across schedule lines, uses posting profiles }
  /receipts/{id}/refunds:
    post: { summary: Request refund/chargeback posting (reversal workflow) }
  /reports/settlements:
    get: { summary: Export settlement vs postings vs bank }
  /admin/connectors/{provider_code}/rotate:
    post: { summary: Dual-control secret rotation, emits audit }
```

## 8) Adapter Pattern (Integration Layer)
- `PaymentGatewayAdapter` interface methods:
  - `create_payment_request(...)` (link or intent)
  - `initiate_push_prompt(...)` (STK/USSD where supported)
  - `verify_payment_status(provider_payment_id, metadata)`
  - `validate_webhook(headers, body) -> bool`
  - `parse_webhook(body) -> NormalizedInboundTx`
  - `fetch_transactions(start, end, cursor)`
  - `fetch_settlement_batches(start, end, cursor)`
  - `calculate_fees(tx_payload)`
  - `request_refund(original_provider_tx_id, amount, reason)`
- Registry keyed by provider_code with feature flags (collections, payouts, refunds, push_prompt, card, mobile_money).

### Example: Paystack Adapter (collections, refunds)
- Use secret from vault; verify signature: `sha512(body, secret)` header `x-paystack-signature`.
- Webhook parse fields -> InboundTransaction payload {provider_tx_id, amount, fees, currency, reference, status, occurred_at}.
- Payment request: `POST /transaction/initialize` with reference = schedule line ref.

### Example: DPO Pay Adapter (collections, settlement fetch)
- Initiate tokenized payment link; verify IP whitelist + HMAC signature.
- Settlement fetch: poll `/transactions/report` -> normalize to SettlementBatch + InboundTransactions.

### Stubs: Pesapal, Tingg, Interswitch IPG, Kora, Mpesa Daraja with TODOs and feature flags.

## 9) Idempotency & Matching
- Webhooks keyed by `(provider_code, provider_tx_id)` and `idempotency_key` header from hub; ExternalTransaction unique on idempotency_key.
- Outbox pattern to emit events; consumers use `idempotency_key` for dedupe.
- Matching engine versioned; store processor_version per ingestion.

## 10) Posting & Financial Statements
- Posting Profiles: map event type + provider -> debit/credit accounts (cashbook, clearing, fees expense/payable, receivable/customer liability).
- Partial/overpayment: allocate receipts across multiple schedule lines, track residual.
- Refunds/chargebacks: create reversal journals referencing original JournalId; never edit originals.
- Period close: lock journals; store `policy_version` to keep historical reproducibility.

## 11) Inventory & CRM Rules
- REMS can submit schedules and claims; cannot mark cleared.
- Finance emits milestones: ClearedDepositConfirmed -> REMS marks Plot Reserved; ClearedFinalPaymentConfirmed -> REMS marks Sold Complete; Ownership transfer blocked until final + document pack complete.
- CRM receives arrears/cleared status via Integration Layer; Finance never calls CRM directly.

## 12) RBAC, Security, Audit
- Every API enforces roles/scopes; Finance workbench actions require FinanceOps + step-up for > threshold.
- Admin Console (Admin1/Admin2 only): enable/disable connectors, rotate tokens via vault, view monitoring dashboards.
- Audit events for webhook receipt, match decision, approval, posting, refund, reversal; immutable log.
- Vault-only secret storage; dual-control approval for create/rotate/disable.

## 13) Monitoring & Alerts
- Metrics: webhook failures, reconciliation backlog age, unusual refund volume, settlement mismatch (gross vs postings vs bank), adapter circuit breaker trips.
- Alerts routed to Admin1/Admin2.

## 14) Tests (E2E outline)
- Idempotency: repeat webhook payload -> single ExternalTransaction; outbox dedup.
- Posting correctness: ingest payment -> match -> post receipt -> verify double entry and fee recognition; settlements linked.
- Inventory transitions: ClearedDepositConfirmed -> plot Reserved; ClearedFinalPaymentConfirmed -> Sold Complete; blocked before finance confirmation.
- Refund workflow: request refund -> reversal journals; period close blocks late edits.

## 15) Operational Runbook (summary)
- Daily: pull settlements per provider; run reconciliation; resolve proposals; post receipts; export settlement vs GL.
- Outages: pause connector via admin console; switch to bank statement import; backlog replay once restored.
- Connector rotation: Admin1 raises request, Admin2 approves; rotate in vault; update connector config; send test webhook; monitor.
- Audit investigation: filter by InboundTransactionId or JournalId; trace to statements; export PDF/Excel.
- Emergency stop: disable connector feature flag and block webhooks; alert Admins.
```
Pending code: create adapters/registry modules and migrations to align with above structure. This document is the implementation blueprint.
```
