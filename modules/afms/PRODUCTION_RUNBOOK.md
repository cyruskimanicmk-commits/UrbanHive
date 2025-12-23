# AFMS Finance Integrity Production Runbook

## Overview

This runbook provides operational procedures for the AFMS Finance Integrity and Performance Hardening system. It covers:
- Daily close procedures
- Reconciliation operations
- Incident response
- Rollback procedures
- Audit investigations

---

## Table of Contents

1. [Daily Operations](#daily-operations)
2. [Reconciliation Procedures](#reconciliation-procedures)
3. [Period Close](#period-close)
4. [Incident Response](#incident-response)
5. [Rollback Procedures](#rollback-procedures)
6. [Audit Investigations](#audit-investigations)
7. [Emergency Contacts](#emergency-contacts)

---

## Daily Operations

### Daily Close Checklist

**Time: 6:00 PM EAT (or after last transaction)**

```
┌─────────────────────────────────────────────────────────────────────┐
│                    DAILY CLOSE CHECKLIST                             │
├─────────────────────────────────────────────────────────────────────┤
│  □ 1. All bank feeds imported and hashed                            │
│  □ 2. M-Pesa settlements processed                                  │
│  □ 3. Payment gateway settlements reconciled                        │
│  □ 4. Daily reconciliation completed                                │
│  □ 5. Exceptions reviewed and actioned                              │
│  □ 6. Integrity checks passed                                       │
│  □ 7. Trial balance verified                                        │
│  □ 8. Admin report generated and reviewed                           │
│  □ 9. Alerts acknowledged                                           │
│  □ 10. DLQ cleared or escalated                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Step-by-Step Daily Procedures

#### 1. Bank Feed Import (8:00 AM)

```bash
# Trigger bank feed import
python manage.py import_bank_feeds --date today

# Verify import
python manage.py verify_feed_import --date today
```

**Verification Checklist:**
- [ ] All expected banks imported
- [ ] Feed hashes computed and stored
- [ ] No parsing errors
- [ ] Transaction counts match expected

**If Import Fails:**
1. Check connector health: `GET /api/v1/connectors/health`
2. Review connector logs in CloudWatch/Kibana
3. If network issue: Retry import after 30 minutes
4. If parse error: Contact integration team
5. Log incident if not resolved in 2 hours

#### 2. M-Pesa Settlement Processing (9:00 AM)

```bash
# Process M-Pesa settlements
python manage.py process_mpesa_settlements --date yesterday

# Verify settlement
python manage.py verify_mpesa_settlement --date yesterday
```

**Expected Output:**
```
Settlement Date: 2025-12-20
Total Transactions: 1,247
Total Amount: KES 45,678,900.00
Settlement Amount: KES 45,220,121.00
Fees Deducted: KES 458,779.00
Status: RECONCILED
```

**If Mismatch:**
1. Compare AFMS totals vs M-Pesa statement
2. Identify missing transactions
3. Route to exception queue
4. Escalate if variance > KES 10,000

#### 3. Daily Reconciliation (10:00 AM - 4:00 PM)

```bash
# Run auto-matching
python manage.py run_auto_match --date today

# Generate reconciliation report
python manage.py generate_recon_report --date today
```

**Reconciliation Workflow:**

```
                                    ┌──────────────────┐
                                    │  Import Feeds    │
                                    └────────┬─────────┘
                                             │
                                             ▼
                                    ┌──────────────────┐
                                    │  Auto-Match      │
                                    │  (Reference,     │
                                    │   Phone, Amount) │
                                    └────────┬─────────┘
                                             │
                            ┌────────────────┼────────────────┐
                            ▼                ▼                ▼
                   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
                   │   Matched    │  │   Proposed   │  │  Unmatched   │
                   │   (Auto)     │  │   (Review)   │  │  (Exception) │
                   └──────────────┘  └──────────────┘  └──────────────┘
                            │                │                │
                            ▼                ▼                ▼
                   ┌──────────────┐  ┌──────────────┐  ┌──────────────┐
                   │   Post       │  │   Approve/   │  │  Investigate │
                   │   Receipt    │  │   Reject     │  │  & Resolve   │
                   └──────────────┘  └──────────────┘  └──────────────┘
```

**High-Value Transaction Approval (> KES 500,000):**
1. Finance Officer identifies transaction
2. Routes to Finance Manager
3. Finance Manager reviews evidence
4. Step-up authentication (2FA)
5. Approval logged with timestamp

#### 4. Integrity Checks (5:00 PM)

```bash
# Run all integrity controls
python manage.py run_integrity_checks

# Expected output
Running integrity checks...
  ✓ Deal Coverage Control: PASSED (1,247 deals checked)
  ✓ Cash-to-Receipt Control: PASSED (892 transactions matched)
  ✓ Receipt-to-Journal Control: PASSED (892 receipts verified)
  ✓ Trial Balance Check: PASSED (balanced)
  ✓ DLQ Backlog Check: PASSED (0 items)

All integrity checks passed.
```

**If Any Check Fails:**
1. Do not proceed with daily close
2. Review failure details in report
3. Resolve issues before 6:00 PM
4. If unresolvable: Escalate to Admin 1

#### 5. Generate Admin Report (5:30 PM)

```bash
# Generate daily report
python manage.py generate_admin_report --date today --output daily_report.json

# Send to Admin 1 and Admin 2
python manage.py send_admin_report --date today
```

**Report Contents:**
- Unreconciled cash summary
- Aged unapplied items
- Duplicate exceptions
- Arrears concentration
- Refund/reversal trends
- Posting failures
- DLQ status

---

## Reconciliation Procedures

### Handling Unmatched Transactions

#### Scenario 1: Transaction with Wrong Reference

**Symptoms:**
- Payment appears in bank statement
- No matching schedule line found
- Customer claims they paid

**Resolution:**
1. Search by amount and date range
2. Search by payer phone/name
3. If match found: Manually link with approval
4. If no match: Create unapplied cash record

```python
# Manual match via API
POST /api/v1/afms/integrity/reconciliation/workbench/propose-match
{
    "statement_line_id": "uuid-of-statement-line",
    "expected_item_id": "uuid-of-schedule-line",
    "expected_item_type": "schedule_line",
    "notes": "Customer used wrong reference. Verified via phone confirmation."
}

# Then approve
POST /api/v1/afms/integrity/reconciliation/workbench/approve-match
{
    "match_id": "uuid-of-proposal",
    "notes": "Approved after phone verification"
}
```

#### Scenario 2: Duplicate Transaction Detected

**Symptoms:**
- System flags duplicate M-Pesa receipt number
- Two transactions with same provider_txn_id

**Resolution:**
1. Check exception queue
2. Compare both transactions
3. If true duplicate: Reject newer
4. If false positive: Override with evidence

```python
# Resolve exception
POST /api/v1/afms/integrity/exceptions/{exception_id}/resolve
{
    "resolution": "reject",  # or "accept" if false positive
    "notes": "Confirmed duplicate. Original receipt RJK123456 posted on 2025-12-20."
}
```

#### Scenario 3: Settlement Mismatch

**Symptoms:**
- Gateway settlement differs from AFMS total
- Missing transactions or fee discrepancies

**Resolution:**
1. Download gateway settlement report
2. Compare line-by-line with AFMS
3. Identify missing transactions
4. Identify fee calculation differences
5. Create adjusting entries if needed

```bash
# Compare settlements
python manage.py compare_gateway_settlement \
    --gateway flutterwave \
    --date 2025-12-20 \
    --settlement-file settlement_20251220.csv
```

### Unapplied Cash Resolution

**SLA: Resolve within 72 hours**

```
Unapplied Cash Resolution Workflow:

1. Attempt to match to pending schedule lines
2. If match found → Create receipt and post
3. If no match:
   a. Contact customer for allocation instructions
   b. If refund requested → Initiate refund process
   c. If allocation provided → Apply to specified deal
4. Document all actions in audit trail
```

---

## Period Close

### Month-End Close Process

**Timeline:**
| Day | Activity | Owner |
|-----|----------|-------|
| Day 1 | Final daily close | Finance Officer |
| Day 2 | Preliminary close review | Finance Manager |
| Day 3 | Reconciliation completion | Reconciliation Team |
| Day 4 | Soft close validation | Finance Manager |
| Day 5 | Soft close execution | Finance Manager |
| Day 10 | Hard close validation | Admin 1 |
| Day 10 | Hard close execution | Admin 1 + Admin 2 |

### Soft Close Procedure

**Prerequisites:**
- All daily reconciliations complete
- No pending high-priority exceptions
- Trial balance verified
- Subledger-GL reconciliation complete

```bash
# Validate period for soft close
python manage.py validate_period_close --period 2025-12 --type soft_close

# Expected output
Period Close Validation: 2025-12 (Soft Close)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✓ All transactions posted
✓ All receipts have journal entries
✓ Trial balance is balanced
✓ Subledgers reconciled to GL
✓ No pending reconciliation items
✓ Arrears correctly classified

Result: READY FOR SOFT CLOSE
```

**Execute Soft Close:**
```bash
# Requires Finance Manager authentication
python manage.py close_period --period 2025-12 --type soft_close --user fm@urbanhive.co.ke
```

### Hard Close Procedure

**Prerequisites:**
- Soft close complete
- All adjusting entries posted
- CFO/Admin 1 review complete
- Management pack generated

```bash
# Validate for hard close
python manage.py validate_period_close --period 2025-12 --type hard_close

# Execute hard close (requires dual control)
python manage.py close_period --period 2025-12 --type hard_close \
    --approver1 admin1@urbanhive.co.ke \
    --approver2 admin2@urbanhive.co.ke
```

### Posting After Close

**Soft Close:** Requires override approval from Finance Manager

```python
# Request override
POST /api/v1/afms/integrity/periods/2025-12/request-override
{
    "reason": "Late supplier invoice received",
    "journal_spec": { ... },
    "evidence_attachment": "attachment-uuid"
}
```

**Hard Close:** Not permitted. Must use adjusting entry in current period.

---

## Incident Response

### Incident Severity Levels

| Severity | Description | Response Time | Escalation |
|----------|-------------|---------------|------------|
| P1 - Critical | System down, data loss risk, financial exposure | 15 min | CEO, CFO |
| P2 - High | Major feature broken, significant impact | 1 hour | Admin 1, Admin 2 |
| P3 - Medium | Feature degraded, workaround available | 4 hours | Finance Manager |
| P4 - Low | Minor issue, cosmetic | 24 hours | Team Lead |

### Incident Response Procedure

#### P1 - Critical Incident

```
CRITICAL INCIDENT RESPONSE
━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. ALERT (0-5 min)
   □ Acknowledge alert
   □ Join incident bridge call
   □ Notify on-call engineer
   
2. ASSESS (5-15 min)
   □ Identify scope of impact
   □ Identify affected systems
   □ Check for data integrity issues
   
3. CONTAIN (15-30 min)
   □ Isolate affected components
   □ Stop further damage
   □ Communicate to stakeholders
   
4. RESOLVE (30 min - 2 hrs)
   □ Implement fix or rollback
   □ Verify resolution
   □ Monitor for recurrence
   
5. POST-INCIDENT (within 24 hrs)
   □ Root cause analysis
   □ Prevention measures
   □ Documentation update
```

### Common Incident Scenarios

#### Scenario: Journal Balance Violation Detected

**Symptoms:**
- Trial balance shows imbalance
- Integrity check fails
- Reporting inconsistencies

**Response:**
1. **Isolate:** Pause new postings
2. **Identify:** Find unbalanced journals
   ```sql
   SELECT id, entry_number, total_debit, total_credit
   FROM afms_journal_headers
   WHERE ABS(total_debit - total_credit) > 0.01
   AND status = 'posted';
   ```
3. **Analyze:** Determine root cause
4. **Correct:** Post reversal and correcting entry
5. **Verify:** Run trial balance check

#### Scenario: Duplicate Payments Processed

**Symptoms:**
- Customer overpaid
- Multiple receipts for same payment
- Duplicate detection bypassed

**Response:**
1. **Identify:** Find all related transactions
2. **Freeze:** Prevent further processing
3. **Analyze:** Determine which is valid
4. **Correct:** Reverse duplicate receipts
5. **Refund:** Process refund if money received
6. **RCA:** Why was duplicate not caught

```sql
-- Find potential duplicates
SELECT mpesa_receipt_number, COUNT(*), array_agg(id)
FROM afms_statement_lines
WHERE mpesa_receipt_number IS NOT NULL
GROUP BY mpesa_receipt_number
HAVING COUNT(*) > 1;
```

#### Scenario: DLQ Backlog Growing

**Symptoms:**
- DLQ items accumulating
- Events not processing
- Integration failures

**Response:**
1. **Assess:** Check DLQ depth and age
   ```bash
   python manage.py check_dlq_status
   ```
2. **Classify:** Group by error type
3. **Retry:** Process retriable items
   ```bash
   python manage.py retry_dlq --max-retries 3
   ```
4. **Escalate:** Dead items to engineering
5. **Monitor:** Track resolution progress

---

## Rollback Procedures

### Journal Rollback

**Use Case:** Incorrect batch of journals posted

```bash
# Identify batch
python manage.py find_journals --batch-id BATCH-2025-12-21-001

# Create reversal batch
python manage.py create_reversal_batch \
    --original-batch BATCH-2025-12-21-001 \
    --reason "Incorrect posting profile used" \
    --approver admin1@urbanhive.co.ke
```

### Statement Import Rollback

**Use Case:** Corrupt or incorrect bank feed imported

```bash
# Mark import as failed
python manage.py rollback_feed_import \
    --import-id IMPORT-2025-12-21-001 \
    --reason "Duplicate transactions in source file"

# This will:
# 1. Mark all statement lines from import as 'rolled_back'
# 2. Unlink any matches (puts items back in pending)
# 3. Create audit trail
# 4. NOT reverse posted receipts (manual action required)
```

### Period Reopen

**Use Case:** Need to post critical adjustment to closed period

**Requires:** Admin 1 + Admin 2 + CEO approval

```bash
# Request reopen
python manage.py request_period_reopen \
    --period 2025-11 \
    --reason "Critical error in cost of sales" \
    --evidence attachments/evidence.pdf

# After approval chain complete:
python manage.py reopen_period \
    --period 2025-11 \
    --approval-token APPROVAL-TOKEN-FROM-EMAIL

# Period will be in SOFT_CLOSE status for 24 hours
# Make corrections and re-close
```

---

## Audit Investigations

### Audit Data Access

**Authorized Roles:** Auditor, Admin 1, Admin 2, CFO

```python
# Generate audit report for a deal
GET /api/v1/afms/audit/deal/{deal_id}/full-history

# Output includes:
# - Deal creation and all modifications
# - Payment schedule versions
# - All receipts with journals
# - All matches and reconciliations
# - All approvals and overrides
# - Document pack history
```

### Common Audit Queries

#### Trace a Payment End-to-End

```sql
-- From bank statement to revenue recognition
WITH payment_trail AS (
    SELECT 
        sl.id as statement_line_id,
        sl.amount as bank_amount,
        sl.transaction_date as bank_date,
        r.id as receipt_id,
        r.receipt_number,
        r.amount as receipt_amount,
        je.id as journal_id,
        je.entry_number,
        jl.account_code,
        jl.debit_amount,
        jl.credit_amount
    FROM afms_statement_lines sl
    JOIN afms_receipts r ON sl.receipt_id = r.id
    JOIN afms_journal_headers je ON r.journal_entry_id = je.id
    JOIN afms_journal_lines jl ON je.id = jl.journal_id
    WHERE sl.id = :statement_line_id
)
SELECT * FROM payment_trail;
```

#### Find All Changes to a Deal

```sql
SELECT 
    ae.occurred_at,
    ae.event_type,
    ae.user_id,
    ae.data->>'before' as before_state,
    ae.data->>'after' as after_state,
    ae.data->>'reason' as reason
FROM afms_audit_events ae
WHERE ae.entity_type = 'deal'
AND ae.entity_id = :deal_id
ORDER BY ae.occurred_at;
```

#### Verify Approval Chain

```sql
SELECT 
    ae.occurred_at,
    ae.event_type,
    ae.user_id,
    ae.data->>'approval_level' as level,
    ae.data->>'approved' as approved,
    ae.data->>'notes' as notes
FROM afms_audit_events ae
WHERE ae.data->>'entity_id' = :entity_id
AND ae.event_type LIKE '%approval%'
ORDER BY ae.occurred_at;
```

### Evidence Preservation

For legal/compliance investigations:

```bash
# Export complete audit trail for a deal
python manage.py export_audit_trail \
    --entity-type deal \
    --entity-id DEAL-UUID \
    --output audit_export_deal_xyz.zip

# Includes:
# - All audit events (JSON)
# - All related documents (PDF)
# - All journal entries (CSV)
# - Hash verification file
# - Timestamp certification
```

---

## Emergency Contacts

| Role | Name | Phone | Email |
|------|------|-------|-------|
| Admin 1 | [Name] | +254 XXX XXX XXX | admin1@urbanhive.co.ke |
| Admin 2 | [Name] | +254 XXX XXX XXX | admin2@urbanhive.co.ke |
| Finance Manager | [Name] | +254 XXX XXX XXX | fm@urbanhive.co.ke |
| On-Call Engineer | Rotates Weekly | +254 XXX XXX XXX | oncall@urbanhive.co.ke |
| CFO | [Name] | +254 XXX XXX XXX | cfo@urbanhive.co.ke |
| CEO | [Name] | +254 XXX XXX XXX | ceo@urbanhive.co.ke |

### Escalation Matrix

```
Level 1: Finance Officer → Finance Team Lead (30 min)
Level 2: Finance Team Lead → Finance Manager (1 hour)
Level 3: Finance Manager → Admin 1/Admin 2 (2 hours)
Level 4: Admin 1/Admin 2 → CFO (4 hours)
Level 5: CFO → CEO (8 hours)
```

---

## Appendix: Quick Reference Commands

```bash
# Daily Operations
python manage.py import_bank_feeds --date today
python manage.py run_auto_match --date today
python manage.py run_integrity_checks
python manage.py generate_admin_report --date today

# Reconciliation
python manage.py check_unreconciled --cashbook-id UUID
python manage.py resolve_unapplied --item-id UUID --action allocate

# Period Close
python manage.py validate_period_close --period YYYY-MM --type soft_close
python manage.py close_period --period YYYY-MM --type soft_close

# Troubleshooting
python manage.py check_dlq_status
python manage.py retry_dlq --max-retries 3
python manage.py verify_trial_balance --period YYYY-MM

# Audit
python manage.py export_audit_trail --entity-type deal --entity-id UUID
python manage.py trace_payment --statement-line-id UUID
```

---

*Last Updated: December 2025*
*Document Owner: Finance Operations Team*
*Review Frequency: Quarterly*









