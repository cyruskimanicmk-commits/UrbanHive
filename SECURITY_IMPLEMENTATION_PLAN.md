# AFMS + REMS Security Implementation Plan (Initial Milestones)

This plan sequences the checklist in `SECURITY_REQUIREMENTS.md` into actionable milestones. Each milestone is small enough to deliver in a sprint and includes acceptance checks.

## Milestone 1 — Identity, Sessions, JML
- Implement SSO + MFA baseline; add step-up MFA for refunds/reversals, exports, bank detail changes, token rotation, period-close overrides.
- Enforce refresh-token rotation with device binding; detect reuse and revoke sessions.
- Add device posture checks for desktop clients; block finance actions on untrusted devices.
- Automate joiner/mover/leaver (JML): immediate token/session revocation on offboarding; least-privilege reprovision on mover.
- Acceptance: Automated tests for step-up triggers; token rotation/reuse detection; JML revokes; device trust gate on finance endpoints.

**Starter tasks**
- Identity/SSO: wire SSO provider config; ensure MFA required; add step-up policy hooks in auth middleware.
- Session hardening: implement refresh-token rotation + binding to device fingerprint; add reuse detection + revocation.
- Device posture: add device attestation endpoint + middleware that blocks finance actions if posture missing/untrusted.
- Step-up triggers: integrate into refund/reversal/export/bank-detail-change/token-rotation/period-close endpoints.
- JML automation: add joiner/mover/leaver handlers to revoke tokens/sessions and re-provision roles; add forced logout endpoint; add tests.

## Milestone 2 — AuthZ Depth (RBAC + ABAC + SoD)
- Add ABAC filters on county/project/team/ownership + time-of-day + device trust/risk to privileged endpoints.
- Enforce segregation of duties: block same principal from (a) creating & approving refunds, (b) matching & clearing reconciliation exceptions, (c) editing payroll inputs & running payroll posting.
- Add approval workflow hooks for REMS publishing/price/inventory changes; drive reserved/sold from AFMS cleared-funds events only.
- Acceptance: Policy unit tests for ABAC constraints; SoD negative tests; REMS change requests fail without approvals; reserved/sold changes rejected unless AFMS event present.

## Milestone 3 — Data Minimization & Field Protection
- Mask finance data by default in REMS/UI (bands + milestone states); restrict detailed views to Finance scope.
- Add column-level encryption/tokenization for national ID, bank details, payroll IDs, provider tokens with separated KMS keys; restrict decrypt to Finance/HR service identities.
- Structured logging redaction for tokens, phone, ID; format-preserving masking in UI.
- Acceptance: Views/API responses masked for non-Finance; encrypted columns present; decrypt attempts audited; redaction verified in logs.

## Milestone 4 — Integration Layer Hardening
- Require signed requests + timestamp + replay window on all cross-module and external webhooks; store payload hashes.
- Idempotency keys enforced on all writes; duplicate detection logged.
- Add rate limiting + schema validation + threat detection on public endpoints; MQ + DLQ with alerts.
- Acceptance: Signature/replay tests; idempotency negative tests; load tests see rate-limit responses; DLQ alerts on poison messages.

## Milestone 5 — Exports, Documents, Client Portal
- Exports: dedicated permission, step-up MFA, size caps, time-boxed URLs, watermark with requester/time; log filter criteria.
- Documents: private buckets, short-lived signed URLs, per-document ACLs, download audit events, watermark payroll/statements/transfer packs; legal-hold flag blocks deletion.
- Client portal: per-tenant scoping; strong auth/session; no internal finance states.
- Acceptance: Export flows fail without step-up/perm; URLs expire; watermarks present; downloads logged; legal hold blocks deletion attempts.

## Milestone 6 — Ledger Integrity & Period Controls
- Make posted journals immutable; corrections via reversal/adjusting entries with approvals + reason codes + attachments.
- Period-close locks prevent backdating; reopen requires approval; integrity checks (batch balance, receipt→transaction→doc pack, cleared milestone evidence) run continuously.
- Acceptance: Tests prove immutability; reversal-only pathways; reopen attempts audited; integrity check jobs emit alerts on violations.

## Milestone 7 — Keys & Secrets
- Vault all gateway/Meta/CRM tokens; dual-control rotations; domain-separated KMS keys (payroll vs customer finance vs platform tokens); key-usage scoping by service identity.
- Suspicion-triggered immediate rotation + token revocation playbook.
- Acceptance: Rotation requires two approvers; services denied access to foreign key domains; audit trail for all key ops.

## Milestone 8 — Monitoring, Fraud, AI Safety, Retention
- Alerts: export anomalies, after-hours finance access, failed login bursts, refund spikes, reconciliation overrides, period reopen attempts, payroll access anomalies, bank detail changes, commission overrides, account reallocations.
- AI: tool calls only via Integration Layer under RBAC/ABAC; mask-by-default; human approval for AI actions; AI action ledger (prompt, sources, result) restricted to Admin/Audit.
- Retention: time-bounded logs/analytics; long-term land/receipts/journals/transfer evidence; legal hold & eDiscovery indexing.
- Acceptance: Alert rules firing in tests; AI actions blocked without approval; AI logs access-controlled; retention policies enforced; legal hold prevents deletion.

## Tracking
- Map each milestone to tickets with owners/estimates.
- Add CI gates: security unit/integration tests for policies, signatures, masking, idempotency, SoD, and ledger integrity.
