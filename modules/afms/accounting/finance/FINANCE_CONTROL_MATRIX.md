# Finance Integrity Control Matrix

| Risk / Leakage Scenario | Preventive Control | Detective/Alert | Audit Artifact |
| --- | --- | --- | --- |
| Duplicate receipt/provider txn / mpesa ref | Unique constraints on receipt_id, provider_txn_id, mpesa_receipt_number; idempotency_key on ingress; PostingIntegrity validation | Exception queue on duplicate, alert `finance.duplicates` | AuditEvent: DUPLICATE_INGEST_REJECT with payload hash + source headers |
| Unbalanced journal | JournalService.validate_balance (line + batch zero), PostingService profile enforcement | Failed posting alert `finance.journal_unbalanced` | AuditEvent: JOURNAL_POST_FAILED with lines snapshot |
| Wrong account types in posting | PostingProfile account-type rules + dimension validation | Alert when profile missing/inactive | AuditEvent: PROFILE_VIOLATION with rule version |
| Unauthorized module posting | Only AFMS endpoints create monetary docs; Integration Layer rejects source_module Finance from external; RBAC on /finance/* | Alert on forbidden attempt | AuditEvent: AUTHZ_DENY with actor, scope |
| Silent adjustments after posting | Ledger rows immutable; reversal + adjusting entry with approval + reason_code required | Alert on any reversal > threshold | AuditEvent: JOURNAL_REVERSED with links to original/evidence |
| Period back-dating | Period status enforced (Open/Soft/Hard); Hard close blocks posting date; reopen requires dual control | Alert on reopen request; checklist failures | AuditEvent: PERIOD_REOPENED with approvals |
| Revenue leakage from unmatched inbound cash | Cash→Receipt control; unmatched/unapplied queue with SLA; reconciliation runs required before close | Daily alert `finance.unapplied_cash` | Audit trail: InboundTransaction + ReconciliationRun + decision logs |
| Deal without full payment trail | Deal Coverage control ensuring each schedule line has cleared receipt/waiver/write-off/arrears | Daily alert `finance.deal_coverage_gaps` | Report: Deal coverage report with supporting receipts/write-offs |
| Receipt posted without journal | Receipt→Journal control; PostingIntegrity link required; blocked status if missing | Alert `finance.receipt_no_journal` | AuditEvent: RECEIPT_POST_FAILED with receipt ref |
| Inventory status advanced without cleared funds | Inventory Milestone gating on ClearedDepositConfirmed/ClearedFinalPaymentConfirmed | Alert on attempt | AuditEvent: INVENTORY_GATING_BLOCK with plot/deal IDs |
| Transfer derecognition without cleared funds/legal | Transfer Derecognition control requiring Legal complete + cleared funds | Alert on violation | AuditEvent: TRANSFER_DERECOGNITION_BLOCK |
| Refunds without approvals or above limits | Refund workflow with dual control + thresholds; connector token rotation dual control | Alert `finance.refund_threshold` | AuditEvent: REFUND_APPROVED/POSTED with approvals |
| Connector tampering / token misuse | Signed webhooks, secret rotation dual control, outbox/DLQ monitored | Alert on signature failures/DLQ spikes | AuditEvent: WEBHOOK_SIGNATURE_FAILURE, SECRET_ROTATED |
| Reconciliation collusion | Segregation of duties ingest/review/approve/post; step-up auth for reallocations | Alert on SoD violation attempts | AuditEvent: RECON_SOD_VIOLATION |
| Aging arrears hidden | ArrearsStateChanged events + daily arrears concentration report | Alert `finance.arrears_concentration` | Report with project/county drill-down |
| Performance regressions on reports | Partitioned/indexed ledger, pre-aggregates, async jobs with DLQ | Alert on job backlog latency | Ops metrics + job run audit events |
