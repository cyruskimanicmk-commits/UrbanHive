# Growth, Operations, and Finance Integrated Platform Plan

## 1. Vision & Guardrails
- **Single canonical truth** for listings, plots, deals, customers, finances, and audits across Website, REMS, AFMS.
- **One integration layer** mediating every write, enforcing auth, RBAC scopes, validation, idempotency, audit, and reliability (retries, outbox, DLQ, signed webhooks).
- **AFMS as monetary authority**: only system allowed to create/update/reverse invoices, receipts, journals, reconciliations, cashbooks, period close.
- **REMS as operational console**: drafts listings, manages inventory state machines, approvals, marketing orchestration, offline-first workflows, omnichannel messaging.
- **Website**: public read-only listings, lead capture, consent handling, server-side measurement, deterministic routing to integration layer.

## 2. Canonical Data Model & Shared IDs
| Entity | Fields (non-exhaustive) | Notes |
| --- | --- | --- |
| Listing (`ListingId`) | metadata, publication state, readiness gates, marketing ranking signals | Publication separate from plot operational state. |
| Plot (`PlotId`) | project, geom, ownership, operational_state machine | Operational states: Draft → Surveyed → ReadyForFinance → Reserved → SoldComplete → Archived. |
| Deal (`DealId`) | listing_id, plot_id, customer_id, payment_schedule_id, sales_stage, approvals | Deep links: Listing → Plot → Deal. |
| Customer (`CustomerId`) | PII profile, consent flags, KYC docs | Consent propagation to messaging + CRM sync. |
| Payment Schedule (`PaymentScheduleId`) | stages, deposit amount, milestone dates, AFMS authoritative schedule | Created upon REMS request, activated by AFMS event. |
| Receipt (`ReceiptId`) | deal_id, payment_schedule_id, journal_id, cleared flag | Linked to AFMS receipts, used for offline conversions. |
| Invoice (`InvoiceId`) | deal_id, schedule_id, due dates, line items | AFMS authoritative. |
| Journal (`JournalId`) | double-entry, source_document_id, reversal links | Immutable besides reversal. |
| Document Pack (`DocumentPackId`) | listing_id, plot_id, approvals, notarized docs | Required for transfer workflows. |
| Audit Event (`AuditEventId`) | actor, scope, action, object_ref, correlation_id | Immutable ledger for every mutation. |
| Transfer (`TransferId`) | plot_id, buyer/seller, checks | Blocked until AFMS milestones + docs complete. |

### Deep Links & Drilldowns
- `/rems/listings/{ListingId}` → tabs for Plots, Deals, Marketing, Document Packs.
- `/rems/plots/{PlotId}` → state timeline, linked deals, finance milestones.
- `/rems/deals/{DealId}` → Payment schedule, Receipts, Journals, Transfer readiness.
- `/afms/receipts/{ReceiptId}` → Journal entries, bank reconciliation, associated Deal.
- `/afms/journals/{JournalId}` → Source event, reversal history, correlation ids.

a. All links embed `correlation_id` + `trace_id` for distributed tracing.

## 3. Integration & Reliability Patterns
1. **API Gateway** (REST + GraphQL read projections) with HMAC-signed requests, mutual TLS for trusted origins.
2. **Command Bus** (REMS → AFMS) using `PaymentScheduleRequested`, `DepositReceiptingRequested`, `PaymentClaimSubmitted`, `RefundRequested`, `WriteOffRequested`, `RescheduleRequested`, `TransferReadyForFinanceCheck`.
3. **Event Bus** (AFMS → REMS) publishing `PaymentScheduleActivated`, `ReceiptPosted`, `ClearedDepositConfirmed`, `ClearedFinalPaymentConfirmed`, `ArrearsStateChanged`, `RefundPosted`, `ReversalPosted`, `PeriodClosed`.
4. **Outbox pattern** per module; integration layer polls & dispatches with retries, exponential backoff, DLQ.
5. **Idempotency keys** required on every write, deduplicated per scope + payload hash.
6. **Signed webhooks** to external connectors (Meta, Google, TikTok, LinkedIn, X, email/SMS) with rotation schedule and vault-stored secrets.
7. **Connector Health Dashboards**: status, latency, error %, backlog, last successful sync, last DLQ entry.
8. **State Enforcement**: Listing publication vs Plot operational state machines validated in integration layer. Reserved/SoldComplete transitions only after AFMS confirmed events.
9. **Document Pack gating**: Transfer commands require DocumentPackId + AFMS milestone flags.

## 4. Measurement & Conversion Governance
- **Server-side event gateway** inside integration layer standardizes events: `campaign`, `ad_set`, `creative`, `message`, `landing_page_variant`, `listing_id`, `location_id`, `lead_id`, `deal_id`, `receipt_id`, `transfer_id`.
- Sends events to Meta CAPI, Google Enhanced Conversions, TikTok Events API, LinkedIn Conversion API with same payload → reduces browser loss.
- Offline conversions triggered only by AFMS `ClearedDepositConfirmed` and `ClearedFinalPaymentConfirmed` to protect ROAS.
- Explanation dashboards in REMS show ranking logic: weight of demand signals (lead velocity, schedule activations, cleared receipts). Provide “Why this listing ranks higher?” narrative plus recommended actions.

## 5. REMS Marketing Orchestration
- Campaign hierarchy mirroring Meta Business Suite: Campaign → Ad Sets → Creatives/Placements.
- Stored budgets, spend caps, schedule, target personas, approvals, brand guardrails.
- Asset library with briefing templates, brand rules, auto-checks for fonts/colors.
- Approval workflows: Draft (Creator) → Review (Marketing Lead) → Finance spend approval (Admin1/2) → Publish.
- Integrations: Meta system user token in vault; connectors for LinkedIn, X, TikTok reuse same retry/audit stack.
- Insights ingestion via background jobs; anomalies trigger alerts to Marketing Ops + Finance for spend deviations.

## 6. Omnichannel Messaging & Lead Ops
- Messaging engine inside REMS referencing consent registry, suppression rules, throttling, deliverability metrics.
- Templates tied to Listing, Deal, Lead, Location. Each send logged w/ AuditEventId, ResponseId.
- Master Lead record with deterministic dedupe (email+phone+ID doc), consent propagation, CRM sync via integration layer connectors.
- Assignment workflows: scoring rules, SLA timers, escalation to Sales Manager if idle.
- Preference center exposed on Website, writes go via integration layer.

## 7. Workflow Efficiency & AI Assistance
- Task Inbox: queue per role (Sales, Marketing, Legal, Finance, Customer Service). SLA clocks, reminders, escalations, pause reasons.
- AI copilots (REMS + AFMS) with RBAC-aware retrieval; can summarize deals, draft messages, propose workflows; require human confirmation for writes.
- Dual approvals: Admin1/2 for spend changes, publishing, refunds, journals, permissions, exports, token rotation. Operational writes require user confirmation dialog referencing audit excerpt.

## 8. Observability & Performance
- Listings search index (OpenSearch/Algolia) w/ canonical data. Website uses cached projections + CDN.
- Caching strategy: per-listing fragments, marketing ranking cache, rate-limited lead submissions/title searches.
- Distributed tracing (OpenTelemetry) across Website → Integration Layer → REMS/AFMS; propagate `traceparent` + `correlation_id`.
- Metrics: latency, error rate, queue backlog, webhook failures, connector health, reconciliation breaks, backlog growth, refund anomalies, stalled transfers, export spikes.
- Background jobs for heavy work (imports, statement ingestion, reporting, sync) with retries + DLQ.

## 9. RBAC & Approval Matrix (excerpt)
| Action | Roles | Approvals |
| --- | --- | --- |
| Publish Listing | Listings Manager + Legal Reviewer | Finance readiness + Admin1/2 for spend if marketing tied |
| Price/Spend change | Marketing Strategist request → Finance Ops + Admin1/2 | Dual approval enforced |
| Reserve Plot | Sales Exec, but state transition only after AFMS `ClearedDepositConfirmed` | Integration layer enforces |
| Mark SoldComplete | Finance Controller after `ClearedFinalPaymentConfirmed` + Document pack complete | |
| Issue Refund | Finance Controller request → Admin1 + Admin2 approval | |
| Journal Posting/Reversal | Finance Controller + Internal Controls reviewer | |
| Token rotation, connector secret update | IT/Security Admin | Admin1/2 |
| Exports (PII/Finance) | Role-specific + Admin approval + audit entry |

RBAC anchored on shared_rbac service, scopes like `rems.listings.publish`, `afms.finance.journal.post`, `integration.connectors.rotate`. Approval workflows stored as state machine records linked to AuditEventId.

## 10. Phase Plan & Deliverables
### Phase 1 – Foundations
- Shared IDs + canonical registry service (already partially scaffolded in `shared/` + AFMS). Extend to Listing/Plot/Deal/Customer/DocumentPack.
- Integration layer enforcement: idempotency, outbox, signed webhooks, retry/DLQ, health dashboards.
- Event contracts (commands/events) + OpenAPI for Integration Layer v1 (website read APIs, REMS command APIs, AFMS confirmations).
- Schemas & migrations for canonical registry tables, integration audit, document packs, new state machines.
- End-to-end tests for milestone-driven status changes (e.g., Deposit request → AFMS receipt → REMS state update).

### Phase 2 – Marketing & Measurement
- Marketing orchestration module, asset library, approval flows.
- Server-side event gateway + connectors for Meta/Google/LinkedIn/TikTok/X.
- AFMS gated offline conversions, measurement model linking campaign artifacts to listings/deals/receipts.
- Dashboards explaining rankings & demand signals.

### Phase 3 – Omnichannel Messaging & Preference Center
- Messaging engine (email/SMS) with consent registry, suppression, throttling, deliverability KPIs.
- Preference center UI on Website, flows through integration layer.
- Measurement linkage dashboards connecting campaigns → leads → deals → receipts → transfers.

### Phase 4 – Advanced Automation & AI Copilots
- Task inbox with SLA automation, cross-department workflows.
- AI chat assistants with RBAC guardrails, action suggestion pipelines, admin-reviewed playbooks.
- Optimization workflows (auto budget recommendations, anomaly detection, automated reconciliations).

## 11. Deliverables Checklist
1. **OpenAPI specs**
   - Integration Layer v1: public listing read endpoints, lead submission (rate limited), REMS command endpoints, AFMS event callbacks, measurement event gateway.
   - REMS internal APIs: marketing orchestration, messaging, task inbox.
   - AFMS finance APIs: receipts, journals, reconciliation status.
2. **Schemas & migrations**
   - Canonical registry tables referencing shared IDs.
   - Listing/Plot/Deal state machine tables (history, approvals).
   - Document pack + workflow tables.
   - Marketing entities (campaign, ad set, creative) & asset library.
   - Messaging tables (templates, sends, suppression lists, preference center logs).
   - Audit & AI action ledger (records prompt, response, approvals).
3. **UI maps**
   - Website: Landing pages, listing detail, preference center, consent UX.
   - REMS: Listings workspace, plot drilldowns, marketing pipeline, task inbox, messaging composer, connector health dashboards.
   - AFMS: Receipts/journals console, reconciliation board, approval queue, AI assistant pane.
4. **RBAC & approval matrices** covering all high-risk operations.
5. **Audit & AI action ledgers** definitions (schemas, retention policies, export controls).
6. **E2E integration tests** verifying idempotency, milestone-driven transitions, command/event choreography, failure retries.
7. **Incident runbook** for connector outages, reconciliation delays, token incidents, recovery steps (failover, replay).

## 12. Next Steps
1. Finalize canonical schema ERD + migrations (Phase 1 entry criteria).
2. Extend integration layer OpenAPI and generate clients for Website/REMS/AFMS.
3. Implement command/event handlers with outbox + DLQ instrumentation.
4. Prototype marketing orchestration data model + approval flows.
5. Draft UI maps/wireframes aligning with RBAC rules and deep links.
6. Define observability dashboards + alert routing per module.
7. Author incident runbook templates covering detection → triage → recovery.
