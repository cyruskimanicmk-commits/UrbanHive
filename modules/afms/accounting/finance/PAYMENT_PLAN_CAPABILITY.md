# Payment Plan Capability (Kenya Land Platform)

Design and implementation blueprint for flexible installment plans treated as finance-owned products, proposed by Sales, and enforced by Inventory via financial stage gates. Aligned across web, offline-first desktop, and Finance/Accounting subsystems. Baseline references: existing `PaymentSchedule`, `Receipt`, `Reservation` auto-schedule, RBAC framework, integration layer.

## Domain Overview
- **Project Payment Policy Catalog**: Finance-owned, versioned, immutable after effective. Defines allowed plan templates, tenors, deposit rules, late-fee/discount policy, grace, allowed channels (bank, M-Pesa), milestone thresholds for inventory transitions.
- **Deal Payment Schedule**: Instantiated from a specific Project policy version + customer agreement. Locked to that version. Contains schedule lines with allocation (principal/fees/penalties), status (due/paid/partial/waived/disputed/reversed), unique line refs for reconciliation.
- **Customisation & Approvals**: Sales may propose changes (deposit size/date, tenor extension) within guardrails; non-standard requires staged approvals: Sales Supervisor → Finance → Legal (if terms change). Immutable audit events + evidence docs.
- **Inventory Stage Gates**: Plot status changes only from Finance-cleared milestones (events): `ClearedDepositConfirmed`, `ClearedThresholdReached` (e.g., 80%), `ClearedFinalPaymentConfirmed`. No manual edits.
- **Arrears Engine**: Evaluates schedules, applies grace, sends reminders (pre-due/on-due/post-miss), flags arrears, blocks progression, applies partial payments oldest-first unless overridden by policy.
- **Accounting & Reconciliation**: Strict double-entry journals, immutable postings, corrections via reversals/adjustments. Receipts applied to schedule lines; cleared only after bank/M-Pesa reconciliation with references/tolerances or Finance approval.
- **Reschedule/Termination**: Reschedule cancels remaining lines, issues new version, preserves prior schedule. Termination computes refund/penalties/commission clawback, posts journals, releases inventory after postings.
- **RBAC**: Agents see assigned deals; managers scoped by county/project; only Finance can post/reverse/clear/close periods. Every change emits audit trail.
- **Integration**: Single integration layer, versioned APIs, signed webhooks, idempotency keys, outbox + retries + DLQ.

## Data Model & Migrations (additive)
Tables prefixed by app for clarity; all UUID PKs, immutable `created_at/by`, `updated_at/by` where needed, `effective_at` + `version` where versioned. Draft a migration set in `finance/migrations/00xx_payment_plans.py`.

### Project-Level
- `project_payment_policy` (versioned, immutable post-effective)
  - project (FK core.Project)
  - version (int), status (draft|effective|retired|superseded)
  - effective_at, superseded_at
  - deposit_rules: {min_pct, max_pct, due_offset_days, allowed_variance_pct}
  - tenor_rules: [{months, allowed_variance_months, grace_days}]
  - late_fee_policy: {type: fixed|pct|none, rate, cap, grace_days}
  - discount_policy: {allowed: bool, max_pct, requires_approval: bool}
  - grace_period_days (global)
  - allowed_channels: [mpesa, bank, cash]
  - milestone_thresholds: {reserved_pct:20, sold_pending_pct:80, sold_complete_pct:100, allow_override:false}
  - reschedule_policy: {allow: bool, max_count, approval_required: bool}
  - termination_policy: {penalty_pct, refund_rules, clawback_rules}
  - immutable JSON schemas for calculator parameters.

- `payment_plan_template`
  - policy_version (FK project_payment_policy)
  - name, description, tenor_months, frequency (monthly/quarterly), deposit_pct, installment_structure (e.g., amortized/flat), charges (fees/penalties rules)
  - visibility (public|internal)
  - is_customizable (bool), customizable_fields (JSON: deposit_pct_range, due_date_shifts, tenor_extension_limit)

### Deal-Level
- `deal` (or link to Reservation/Booking)
  - reservation (FK core.Reservation) / booking (FK sales.Booking) for alignment
  - policy_version (FK project_payment_policy)
  - plan_template (FK payment_plan_template, nullable for custom)
  - status (proposal|active|arrears|terminated|completed|rescheduled)
  - total_amount, currency, locked_price_reference, county, project
  - assigned_agent (FK Staff)

- `deal_payment_schedule`
  - deal (FK deal, 1-1 active schedule, historical via versions)
  - schedule_version (int), supersedes (self FK nullable)
  - status (active|superseded|terminated)
  - activation_event_id (FK audit.Event)

- `deal_payment_schedule_line`
  - schedule (FK deal_payment_schedule)
  - line_ref (string unique, reconciliation key)
  - due_date, amount, currency
  - allocation: {principal, fees, penalties}
  - item_type (deposit|installment|final|penalty|adjustment|credit_note)
  - status (due|paid|partial|waived|disputed|reversed|cancelled)
  - paid_amount, waived_amount, disputed_reason_code
  - channel_hint (mpesa|bank|cash)
  - metadata (JSON: calculator inputs, custom overrides)

- `deal_proposal`
  - project, customer, parcel/plot, selected_template, intent_amount, preferred_channel
  - calculator_snapshot (inputs/outputs), created via website
  - status (submitted|under_review|accepted|rejected)
  - routed_to (desktop queue id)

### Approvals & Audit
- `approval_request` (reuse core or extend)
  - subject_type/id (e.g., deal_payment_schedule_line or deal)
  - reason_code, stage (sales_supervisor|finance|legal), status, evidence_files
  - initiated_by, approved_by, timestamps
- `audit_event` (existing shared_audit): ensure new actions emit events with idempotency key.

### Arrears & Reminders
- `arrears_status`
  - deal (FK), schedule (FK), status (healthy|warning|arrears|blocked)
  - triggered_line (FK schedule_line), grace_applied_until, blocked_at
  - auto_cleared_at, manual_override (FK approval_request)

- `payment_reminder`
  - deal, schedule_line, reminder_type (pre_due|due|post_due), sent_at, channel, status

### Reconciliation
- Extend `Receipt`:
  - line_applied_to (FK deal_payment_schedule_line, nullable for holding)
  - tolerance_result (pass|fail|manual_override), matched_reference, match_score

### Reschedule & Termination
- `reschedule_event`
  - deal, old_schedule, new_schedule, reason_code, approval_request, triggered_by, triggered_at
- `termination_event`
  - deal, reason_code, refund_amount, penalty_amount, commission_clawback, journals_batch_id, approval_request, inventory_release_at

### RBAC Hooks
- Map roles/scopes: agent_deals_read, agent_deals_write, finance_post, finance_reverse, finance_clear, finance_close_period, manager_county_view, manager_project_view.

## API & Integration (OpenAPI stubs)
- `POST /projects/{id}/payment-policies` (draft) → policy_version_id
- `POST /projects/{id}/payment-policies/{version}/templates` → template_id
- `GET /projects/{id}/payment-plans?status=effective` (website/desktop)
- `POST /deals/proposals` (website) → proposal_id
- `POST /deals/{id}/activate` (desktop/finance) → emits `ScheduleActivated`
- `POST /deals/{id}/customizations` (desktop) → creates approval_request
- `POST /receipts` (finance) → applies to line, emits `ReceiptPosted`
- `POST /receipts/{id}/clear` (finance) → emits `ClearedDepositConfirmed`/`ClearedThresholdReached`/`ClearedFinalPaymentConfirmed` events if thresholds met
- `POST /deals/{id}/reschedule` → creates reschedule_event, new schedule
- `POST /deals/{id}/terminate` → termination_event + journals + inventory release
- Webhooks (signed + versioned): `schedule.activation`, `payment.cleared`, `payment.threshold_reached`, `deal.rescheduled`, `deal.terminated`, `arrears.updated`.
- Idempotency: `Idempotency-Key` header, outbox table with retries, DLQ queue.

## Event Definitions (examples)
- `ScheduleActivated`: {deal_id, schedule_id, policy_version, template_id, activation_at}
- `ClearedDepositConfirmed`: {deal_id, line_ref, receipt_id, cleared_at, amount}
- `ClearedThresholdReached`: {deal_id, percent_paid, threshold, cleared_at}
- `ClearedFinalPaymentConfirmed`: {deal_id, receipt_id, cleared_at}
- `ArrearsUpdated`: {deal_id, status, triggered_line, grace_until, blocked_at}
- `ScheduleRescheduled`: {deal_id, old_schedule_id, new_schedule_id, reason_code}
- `DealTerminated`: {deal_id, refund, penalty, clawback, inventory_release_at}

## Reconciliation Logic (bank & M-Pesa)
- Ingest statements (CSV/API), normalize references.
- Match priority: exact transaction_id/line_ref → mpesa_receipt → amount+date within tolerance → fuzzy match with score.
- Auto-clear if score ≥ threshold and policy allows; otherwise queue for Finance approval.
- Partial payment: apply oldest due lines first unless policy override; maintain residual unapplied balance on receipt until fully allocated.

## UI Flows
- **Website**: show project plan templates (public), calculator for deposit/installments/dates, capture proposal → creates `deal_proposal`, no custom terms visible.
- **Desktop**: guided wizard — select plan template, adjust within bounds, flag exceptions → approval_request; show schedule preview; dashboards by role (agent: assigned deals, supervisor: team, manager: county/project) with arrears and threshold statuses.
- **Finance subsystem**: receipting screen applying to schedule lines, clearing after reconciliation; credit notes/refunds/reversals; approvals queue; period close restricted to Finance.

## Tests (automated)
- Schedule generation locks to policy version and template; custom overrides require approvals.
- Arrears engine: grace handling, reminders cadence, blocking progression, partial payment allocation oldest-first.
- Reconciliation: matching logic with tolerances and idempotency on receipts.
- Inventory gates: state transitions only via cleared events, no manual override.
- Reschedule preserves prior schedule, termination posts journals and releases inventory only after postings.

## Runbook (minimal)
- **Missing reference on receipt**: hold in suspense, request reference, manual match via Finance override.
- **Arrears dispute**: mark line `disputed`, create approval_request, pause reminders until resolved.
- **Reconciliation mismatch**: open discrepancy task; if aging > X days, escalate to Finance manager.
- **Outbox/DLQ**: monitor retries; replay idempotently via `Idempotency-Key`.
- **Period close**: only Finance with `finance_close_period`; prevent postings back in closed periods (require adjustment journals).

## Implementation Notes / Next Steps
1) Add migrations per model list; update `core.models.finance` to align fields (line_ref, statuses, allocations, schedule versions).  
2) Introduce services: schedule generator, arrears engine (Celery beat), reconciliation matcher, inventory gatekeeper reacting to cleared events.  
3) Extend serializers/views for new endpoints; register webhooks via integration layer with signing.  
4) Wire RBAC scopes using existing `shared_rbac` policies.  
5) Seed default policies/templates per project; backfill schedules to current reservations using effective version.  
6) Update frontend (website + desktop) flows as above; add calculator component consuming policy/template data.
