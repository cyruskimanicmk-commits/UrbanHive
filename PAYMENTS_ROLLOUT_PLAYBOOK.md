# Payments & Contracts Rollout Playbook

## Phase 0: Dry-Run (No Money Flow)
- Enable reservation intent only; generate invoice IDs, no capture
- Accept sandbox webhooks; log payloads, no state changes
- KPIs: invoice creation p95 < 400ms; portal updates within SLA; zero PII leaks

## Phase 1: Internal Canary (1–5%)
- M-Pesa STK sandbox; map checkout_request_id ↔ booking
- Daily reconciliation job (bookings vs payments); manual override path
- Alerts: webhook failures, reconciliation mismatches, queue spikes
- Exit: expected payment success band; no mismatches for 7 days

## Phase 2: Limited Public Rollout (10–25%)
- Feature flag by cohort/region; real receipts; auto-issue contracts on paid
- E-Sign sandbox → `contract_signed` → portal update ≤ 5m
- Dual-control for refunds; audit entries verified
- Exit: API p95 < 500ms; event SLA hit > 99%; refund flow tested

## Phase 3: Full Rollout with Guardrails
- Ramp 50% → 100%; maintain canary for rollback
- Enable WAF/rate limits; autoscale Celery workers
- Weekly reconciliation sign-off; monthly DR drill on payment stack

## Backout / Rollback Plan
- Toggle flag off → reservation intent only
- Disable contract issuance; pause queues; enable DLQ
- Notify support; provide manual payment links if needed

## Verification Checklist per Deploy
- Health: `/healthz`, `/readyz` green; migrations run; caches warm
- Payments: STK + callback exercised; DLQ empty; retries healthy
- Contracts: template version correct; e-sign callback processed & audited
- Observability: dashboards live; alert rules active; Sentry release tagged

## Ongoing Operational Controls
- Maker-checker approvals for refunds and contract template changes
- Quarterly key rotation (HMAC/JWT/3rd-party)
- SLA review; capacity plan ahead of traffic spikes
