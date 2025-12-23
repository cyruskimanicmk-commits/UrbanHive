# AFMS + REMS Security & Privacy Requirements

This checklist turns the prior security design into testable requirements across AFMS, REMS, and the Integration Layer.

## 1) Zoning & Data Minimization
- **Design**: AFMS is monetary system-of-record; REMS holds minimal financial facts (cleared milestones, masked balance bands). Integration Layer acts as Policy Enforcement Point (PEP) for all cross-module calls.
- **Acceptance**
  - AFMS stores full financials/payroll; REMS schemas exclude full bank details, payroll lines, raw reconciliation rows.
  - All cross-module calls require signed requests + short-lived scoped tokens verified by the Integration Layer.
  - PEP enforces purpose/consent + RBAC/ABAC before forwarding.
  - Idempotency keys logged for every cross-domain write; rejected if replayed.

## 2) Identity, Sessions, Device Trust
- **Design**: SSO + MFA for staff; step-up for sensitive actions; device posture for desktop; fast revocation on JML events.
- **Acceptance**
  - Sensitive actions (refunds/reversals, exports, bank detail changes, token rotation, period-close overrides) prompt MFA step-up and are blocked if skipped.
  - Sessions use refresh-token rotation + device binding; rotation after configurable short TTL; reuse detected and revoked.
  - Offboarding immediately revokes sessions/tokens and blocks desktop sync; mover flow reprovisions least-privilege roles.
  - Device trust (desktop): untrusted devices cannot perform finance actions.

## 3) Authorization (RBAC + ABAC + SoD)
- **Design**: Attribute constraints layered on roles; segregation of duties for finance; approvals for key REMS operations.
- **Acceptance**
  - ABAC checks enforce county/project/team/ownership + time-of-day + device trust/risk score on privileged actions.
  - SoD: no principal can both (a) create & approve refunds, (b) match & clear reconciliation exceptions, (c) edit payroll inputs & run payroll posting.
  - REMS publishing/price/inventory changes require approval workflow; reserved/sold states only change on AFMS cleared-funds events.

## 4) Data Exposure Controls
- **Design**: Mask by default; Finance-scope unlocks detail.
- **Acceptance**
  - Non-Finance views show masked bank details/payroll/reconciliation lines; operations see milestone states + balance bands only.
  - Public website shows zero internal finance states; client portal scopes to the authenticated client’s records only.

## 5) Field-Level Protection & Tokenization
- **Design**: Encrypt sensitive fields with separated keys; strict redaction.
- **Acceptance**
  - National ID, bank details, payroll IDs, provider tokens stored in encrypted columns; keys segregated by data domain.
  - Decryption allowed only to Finance/HR service identities; access attempts are logged.
  - Logs/UI use format-preserving masking; structured logging redacts tokens, phone numbers, IDs.

## 6) Document Custody
- **Design**: Encrypted object storage, private buckets, signed URLs, per-document ACLs, watermarking.
- **Acceptance**
  - All financial/legal docs stored encrypted at rest; access only via short-lived signed URLs tied to identity/scope.
  - Every download emits audit event (user, device, purpose, object ref).
  - Watermarks applied to payroll reports, financial statements, transfer packs.
  - Legal hold flag blocks deletion/version purge; evidenced in audit log.

## 7) Integration Layer Hardening
- **Design**: Treat all inbound/outbound as hostile; verify signatures, replay, schema.
- **Acceptance**
  - Webhooks (payment, CRM, Meta) require signature + timestamp; replay window enforced; payload hash stored.
  - All writes accept idempotency keys; duplicates are rejected/logged.
  - MQ + DLQ with alerts for failed deliveries; no silent drops.
  - Rate limiting + schema validation + threat detection on public endpoints.

## 8) Exports & Privacy-Aware Analytics
- **Design**: Exports are privileged, time-boxed, watermarked; small-N protections.
- **Acceptance**
  - Exports require distinct permission + step-up MFA; size capped; URLs time-boxed; watermarks include requester + timestamp.
  - Export logs capture filter criteria, row counts, requester, approval reference.
  - Dashboards enforce aggregation thresholds to prevent small-N deanonymization.
  - AI-assisted exports require explicit confirmation and respect RBAC/ABAC scope.

## 9) Ledger Integrity (AFMS)
- **Design**: Immutable posted journals; reversals/adjusting entries only; period locks.
- **Acceptance**
  - Posted journals immutable; corrections via reversal/adjusting journal with approval, reason code, attachments.
  - Period-close locks prevent backdating; reopen attempts require approval and are audited.
  - Integrity checks run continuously: batches balance; receipts link to inbound transaction + document pack; cleared milestones have accounting evidence.
  - Policy/tax versions stored with postings; reproducing statements yields identical results.

## 10) Keys & Secrets
- **Design**: Vaulted secrets; dual control; domain-separated keys.
- **Acceptance**
  - Gateway/Meta/CRM tokens stored in vault; rotation requires dual-control (Admin1+Admin2); rotations logged.
  - Separate KMS keys for payroll, customer finance, platform tokens; key usage restricted by service identity.
  - Suspicion triggers immediate secret rotation + dependent token revocation.

## 11) Monitoring & Fraud Signals
- **Design**: Privacy/fraud-focused alerts + runbook.
- **Acceptance**
  - Alerts for: unusual export volume, after-hours finance access, repeated failed logins, refund spikes, reconciliation overrides, period reopen attempts, payroll access anomalies, bank detail changes, commission overrides, account reallocations.
  - Incident runbook includes rapid token rotation, connector shutdown, forced logout, forensic audit export.

## 12) AI Safety
- **Design**: AI calls only via Integration Layer; masked by default; approvals for actions.
- **Acceptance**
  - AI tools operate under user RBAC/ABAC scope via Integration Layer only; cannot bypass PEP.
  - Sensitive fields masked unless user explicitly opts to reveal; action drafts require human approval.
  - AI action ledger stores prompt, sources accessed, proposed action, execution result; access limited to Admin/Audit.

## 13) Retention & Deletion
- **Design**: Retain what is needed legally; trim transient data; legal hold ready.
- **Acceptance**
  - Long-term retention for land transactions, receipts, journals, transfer evidence; time-bounded retention for logs/transient analytics.
  - Legal hold prevents deletion; eDiscovery indexes audit trails and document packs with immutable references.
