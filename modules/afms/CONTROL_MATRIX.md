# AFMS Finance Integrity Control Matrix

## Overview

This control matrix maps each revenue leakage and financial integrity risk to:
- **Control**: The automated control that prevents or detects the risk
- **Alert**: The notification triggered when control fails
- **Audit Artifact**: The evidence maintained for investigation

---

## Revenue Leakage Controls

| ID | Risk | Control | Alert | Audit Artifact |
|----|------|---------|-------|----------------|
| RL-001 | Deal without payment schedule | **Deal Coverage Control** - Validates every Deal has a PaymentSchedule | Daily integrity report to Finance Manager | `deal_coverage_validation_log` with deal IDs and status |
| RL-002 | Uncovered schedule line (no receipt, waiver, or write-off) | **Schedule Line Coverage** - Checks each line has valid coverage status | Immediate alert for lines > 30 days overdue | `schedule_line_audit` with coverage status history |
| RL-003 | Cash received but not matched to receipt | **Cash-to-Receipt SLA Control** - Tracks unmatched cash with 48h SLA | Escalation after 48h, critical after 72h | `unmatched_cash_queue` with timestamps and resolution |
| RL-004 | Unapplied cash aged beyond SLA | **Unapplied Cash SLA** - Monitors unapplied items with 72h resolution SLA | Daily aging report, escalation for aged items | `unapplied_cash_register` with allocation trail |
| RL-005 | Receipt created without journal entry | **Receipt-to-Journal Control** - Verifies every receipt has journal | Critical alert, blocks further receipts | `receipt_journal_linkage` with creation timestamps |
| RL-006 | Receipt amount != journal amount | **Receipt Amount Match** - Validates receipt and journal amounts | Immediate investigation alert | `amount_variance_log` with before/after values |
| RL-007 | Premature plot status change | **Inventory Milestone Gate** - Blocks status change without AFMS event | Rejection with reason, admin notification | `milestone_gate_log` with required vs actual events |
| RL-008 | Transfer without cleared funds | **Transfer Funds Check** - Requires ClearedFinalPaymentConfirmed | Transfer blocked, alert to Finance | `transfer_readiness_check` with all prerequisites |
| RL-009 | Derecognition without complete pack | **Transfer Derecognition Control** - Requires complete document pack + legal approval | Transaction blocked, pack status shown | `derecognition_gate_log` with checklist status |
| RL-010 | Missing commission calculation | **Commission Coverage** - Verifies commissions calculated for cleared deals | Monthly report of uncalculated deals | `commission_calculation_log` with deal linkage |

---

## Financial Integrity Controls

| ID | Risk | Control | Alert | Audit Artifact |
|----|------|---------|-------|----------------|
| FI-001 | Unbalanced journal entry | **Journal Balance Enforcement** - Rejects DR != CR | Posting blocked with balance error | `journal_validation_log` with attempted amounts |
| FI-002 | Line with both debit and credit | **Single-Sided Entry Rule** - Rejects dual-sided lines | Posting blocked with validation error | `journal_line_validation` with line details |
| FI-003 | Posting to closed period | **Period Status Check** - Validates period is open | Posting blocked, period status shown | `period_access_log` with attempt details |
| FI-004 | Modification of posted entry | **Immutability Enforcement** - Locks posted records | Modification attempt logged and rejected | `modification_attempt_log` with user and action |
| FI-005 | Reversal without reason code | **Reversal Requirements** - Mandates reason and evidence | Reversal blocked until requirements met | `reversal_request_log` with completeness check |
| FI-006 | Reversal without approval | **Reversal Approval Workflow** - Requires manager approval | Reversal pending in approval queue | `reversal_approval_trail` with workflow status |
| FI-007 | Duplicate transaction | **Duplicate Detection Engine** - Checks unique constraints | Exception queue entry, processing blocked | `duplicate_exception_queue` with match details |
| FI-008 | Duplicate M-Pesa receipt | **M-Pesa Receipt Uniqueness** - Unique constraint on receipt number | Transaction rejected, original shown | `duplicate_mpesa_log` with both records |
| FI-009 | Trial balance imbalance | **Trial Balance Integrity** - Daily balance check | Critical alert to Admin 1 and Admin 2 | `trial_balance_history` with balance proof |
| FI-010 | Subledger-GL mismatch | **Subledger Reconciliation** - Control totals check | Period-end blocker, variance report | `subledger_gl_reconciliation` with variances |

---

## Reconciliation Controls

| ID | Risk | Control | Alert | Audit Artifact |
|----|------|---------|-------|----------------|
| RC-001 | Unreconciled bank statement | **Daily Reconciliation Completeness** - Tracks reconciliation status | EOD alert for incomplete reconciliation | `daily_reconciliation_status` with completion percentage |
| RC-002 | Incorrect match | **Match Verification** - Finance approval required for matches | Match pending until approved | `match_approval_workflow` with approver trail |
| RC-003 | High-value clear without review | **Value Threshold Check** - Step-up auth for high values | Manager approval required, 2FA prompt | `high_value_clearance_log` with approval chain |
| RC-004 | Settlement mismatch | **Settlement Reconciliation** - Compares gateway vs internal | Exception queue with variance | `settlement_variance_log` with source comparison |
| RC-005 | Statement line tampering | **Statement Immutability** - Hash verification on read | Integrity alert, feed quarantined | `feed_integrity_check` with hash verification |
| RC-006 | Aged reconciliation item | **Reconciliation SLA** - Tracks aging of pending items | Weekly aging report | `reconciliation_aging_analysis` with action timeline |

---

## Access and Authorization Controls

| ID | Risk | Control | Alert | Audit Artifact |
|----|------|---------|-------|----------------|
| AC-001 | Unauthorized posting | **RBAC Enforcement** - Role-based access control | Access denied, attempt logged | `access_denial_log` with user and permission |
| AC-002 | Cross-county access | **Scope Rules** - County-based data isolation | Access denied outside scope | `scope_violation_log` with attempted scope |
| AC-003 | Segregation of duties violation | **SoD Matrix** - Incompatible role combinations blocked | Configuration blocked, alert to Admin | `sod_violation_log` with role combination |
| AC-004 | Missing dual control | **Dual Approval Requirement** - Admin 1 + Admin 2 for sensitive actions | Action pending until both approve | `dual_control_queue` with approval status |
| AC-005 | Sensitive export without approval | **Export Authorization** - Report exports require approval | Export blocked, approval requested | `export_authorization_log` with request details |
| AC-006 | Token rotation bypass | **Credential Management** - Enforced rotation with dual control | Rotation reminder, eventual lockout | `credential_rotation_log` with compliance status |

---

## Data Quality Controls

| ID | Risk | Control | Alert | Audit Artifact |
|----|------|---------|-------|----------------|
| DQ-001 | Missing customer reference | **Party Reference Validation** - Ensures customer exists | Posting blocked, reference required | `reference_validation_log` with missing data |
| DQ-002 | Invalid account type posting | **Account Type Rules** - Enforces posting profiles | Posting blocked with rule violation | `account_type_violation` with attempted posting |
| DQ-003 | Orphaned journal line | **Journal Integrity** - Ensures all lines linked to header | Orphan detection and cleanup | `data_integrity_scan` with orphan list |
| DQ-004 | Missing correlation IDs | **Correlation Enforcement** - Requires deal/receipt linkage | Warning on incomplete correlation | `correlation_completeness` with missing IDs |
| DQ-005 | Invalid period format | **Period Validation** - YYYY-MM format enforcement | Input rejected with format error | `input_validation_log` with rejected values |

---

## System Integrity Controls

| ID | Risk | Control | Alert | Audit Artifact |
|----|------|---------|-------|----------------|
| SI-001 | Event delivery failure | **Outbox Pattern** - Reliable event delivery | Retry with exponential backoff | `outbox_delivery_log` with retry count |
| SI-002 | DLQ accumulation | **DLQ Monitoring** - Alerts on queue depth | Alert when depth > threshold | `dlq_depth_history` with processing stats |
| SI-003 | Connector failure | **Health Monitoring** - Continuous connector health checks | Immediate alert on failure | `connector_health_log` with failure details |
| SI-004 | Event signature mismatch | **Webhook Signature Verification** - HMAC validation | Event rejected, security alert | `signature_verification_log` with payload hash |
| SI-005 | Idempotency violation | **Idempotency Key Tracking** - Duplicate request handling | Existing result returned | `idempotency_log` with key usage |

---

## Alert Routing Matrix

| Alert Severity | Recipient | Response SLA | Escalation |
|----------------|-----------|--------------|------------|
| **CRITICAL** | Admin 1, Admin 2, Finance Manager | 1 hour | CEO after 2 hours |
| **HIGH** | Finance Manager, Reconciliation Officer | 4 hours | Admin 1 after 8 hours |
| **MEDIUM** | Finance Team Lead | 24 hours | Finance Manager after 48 hours |
| **LOW** | Finance Officer | 48 hours | Team Lead after 72 hours |
| **INFO** | Daily digest to Finance Team | N/A | N/A |

---

## Control Testing Schedule

| Control Category | Testing Frequency | Test Type | Owner |
|------------------|-------------------|-----------|-------|
| Revenue Leakage (RL-*) | Daily automated | Unit + Integration | Finance QA |
| Financial Integrity (FI-*) | Every posting | Real-time validation | Journal Engine |
| Reconciliation (RC-*) | Daily EOD | Completeness check | Reconciliation Team |
| Access Control (AC-*) | Continuous | Real-time enforcement | RBAC Engine |
| Data Quality (DQ-*) | Pre-commit | Validation rules | Data Validation |
| System Integrity (SI-*) | Every 5 minutes | Health checks | Infrastructure |

---

## Audit Evidence Retention

| Artifact Type | Retention Period | Storage | Access |
|---------------|------------------|---------|--------|
| Transaction logs | 7 years | Immutable archive | Auditor role |
| Approval workflows | 7 years | Immutable archive | Admin role |
| Access logs | 3 years | Security archive | Admin 1 + Admin 2 |
| Validation logs | 2 years | Operational store | Finance team |
| Health checks | 90 days | Monitoring store | Operations |
| DLQ records | Until resolved + 1 year | Operational store | Admin role |

---

## Control Effectiveness Metrics

| Metric | Target | Measurement | Review Frequency |
|--------|--------|-------------|------------------|
| Revenue leakage prevention rate | 100% | Deals with complete coverage / Total deals | Monthly |
| Cash matching SLA compliance | > 95% | Matched within 48h / Total | Weekly |
| Journal balance accuracy | 100% | Balanced journals / Total | Daily |
| Period close timeliness | Day 5 | Actual close day | Monthly |
| Reconciliation completeness | 100% | Reconciled items / Total | Daily |
| Duplicate prevention rate | > 99.9% | Caught duplicates / Total inbound | Weekly |
| Control exception resolution | < 24h avg | Average resolution time | Weekly |

---

## Exception Handling Procedures

### 1. Duplicate Detection Exception

```
1. Exception routed to Duplicate Exception Queue
2. Reconciliation Officer reviews within 4 hours
3. Resolution options:
   a. REJECT - Confirm as duplicate, reject new
   b. MERGE - Merge with existing record
   c. ACCEPT - Override as non-duplicate with evidence
4. Resolution logged with reason and approver
5. If high-value (>500K KES): Finance Manager approval required
```

### 2. Unbalanced Journal Attempt

```
1. Posting rejected by Journal Engine
2. User notified with balance details
3. Event logged to validation_failures
4. User corrects and resubmits
5. If pattern detected: Alert to Finance Manager
```

### 3. Period Close Override Request

```
1. Request submitted with justification
2. Admin 1 reviews and approves/rejects
3. If approved: Admin 2 second approval required
4. Override executed with full audit trail
5. Post-override review within 24 hours
```

### 4. Reconciliation SLA Breach

```
1. Alert triggered at SLA threshold
2. Reconciliation Team Lead assigned
3. Root cause analysis within 2 hours
4. Escalation if not resolved within 4 hours
5. Finance Manager intervention if needed
6. Post-incident review and process improvement
```

---

This control matrix ensures comprehensive coverage of all financial integrity and revenue leakage risks with clear ownership, alerting, and audit trail requirements.









