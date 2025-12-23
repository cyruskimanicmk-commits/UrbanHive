# 5. Payments & Reconciliation Operations (New)

## Daily Ingestion & Reconciliation
1. **Webhook health**: Verify integration-layer connector `finance_ingestion` is healthy and signatures are valid (check metrics/alerts).
2. **Statement imports**: Use `/finance/v1/inbound-transactions/ingest_statement/` with bank/MPesa exports; ensure idempotency_key per line.
3. **Unmatched queue**: In Finance UI/API list `inbound-transactions?status=UNMATCHED`; route to workbench.
4. **Auto/Manual runs**: Start run `/reconciliation-runs/` per account/project; review, then approve (dual control).
5. **Manual matches**: Use `/reconciliation-runs/{id}/manual_match/` with allocation_detail; step-up enforced via dual control flag.
6. **Payment claims**: Ops submits `/payment-claims/`; Finance may request info, reject, or match to inbound/receipt.
7. **Cleared milestones**: Ensure Finance emits events (ClearedDepositConfirmed / ClearedFinalPaymentConfirmed) before inventory moves.

## DLQ / Outage Recovery
- **DLQ source**: integration-layer `dlq` queue `finance.ingestion`.
- **Replay**: After fixing root cause, re-run connector replay job to POST payloads with same idempotency_key; Finance ingestion is idempotent.
- **Dead-lettered reasons**: inspect DLQ record `reason`; compare payload hash to Finance `InboundTransaction.payload_hash`.
- **Signature failures**: Rotate webhook secret in Integration Layer and Finance; redeploy connector.

## Incident Response
- **Data integrity**: InboundTransaction is immutable; corrections via reversal/adjustment workflows only.
- **Dual control**: Approval of reconciliation run requires different user from reviewer; block if violated.
- **Posting integrity**: Matches cannot be double-posted; PostingIntegrity prevents duplicate journal linking.

## Monitoring & Alerts (add to dashboards)
- Webhook signature failures rate
- DLQ enqueue count for `finance.ingestion`
- Reconciliation run statuses (IN_PROGRESS/REVIEW_PENDING/POSTED)
- Auto-match vs manual-match ratio
- Cleared milestone event latency (ReceiptPosted → Cleared*)

# Finance & Accounting Subsystem - Operational Runbook

## Table of Contents

1. [System Overview](#system-overview)
2. [Common Operations](#common-operations)
3. [Troubleshooting](#troubleshooting)
4. [Failure Scenarios](#failure-scenarios)
5. [Recovery Procedures](#recovery-procedures)
6. [Monitoring & Alerts](#monitoring--alerts)

## System Overview

The Finance subsystem is the system of record for all monetary transactions. It implements true double-entry bookkeeping with immutable journals, automated posting, and comprehensive audit trails.

### Key Components

- **Journal Engine**: Core double-entry posting system
- **Customer Lifecycle**: Quotations through receipts
- **Cash Management**: Bank and M-Pesa reconciliation
- **Period Controls**: Month-end close workflows
- **Approval Workflows**: Multi-stage approvals
- **Sync Engine**: Offline-first desktop sync

### Database

- **Primary**: PostgreSQL (server)
- **Offline**: SQLite (desktop app)
- **Backup Schedule**: Hourly incremental, daily full

## Common Operations

### 1. Posting a Journal

```bash
# Via API
curl -X POST https://api.urbanhive.com/finance/v1/journals/ \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "journal_date": "2025-12-19",
    "journal_type": "SALE",
    "description": "Land sale",
    "lines": [
      {"account_id": "...", "debit_amount": 100000, "credit_amount": 0},
      {"account_id": "...", "debit_amount": 0, "credit_amount": 100000}
    ]
  }'

# Via Django shell
from finance.services import JournalService
journal = JournalService.create_journal(journal_data, lines_data, user)
JournalService.post_journal(journal.id, user)
```

### 2. Running Period Close

```bash
# Soft close (allows adjustments)
python manage.py shell
>>> from finance.services import PeriodCloseService
>>> period, checklist = PeriodCloseService.soft_close_period(period_id, user)

# Hard close (locks period)
>>> period, checklist = PeriodCloseService.hard_close_period(period_id, user)
```

### 3. M-Pesa Reconciliation

```bash
# Create reconciliation
python manage.py shell
>>> from finance.services import ReconciliationService
>>> recon = ReconciliationService.create_mpesa_reconciliation(
...     mpesa_account_id, period_start, period_end, user
... )

# Auto-match transactions
>>> matched_count = recon.run_auto_matching()

# Manual match
>>> ReconciliationService.match_mpesa_transaction(transaction_id, receipt_id)
```

### 4. Generating Reports

```bash
# Trial Balance
from finance.reporting import TrialBalanceReport
report = TrialBalanceReport(period_id=period_id)
data = report.generate()
report.export_to_excel('trial_balance.xlsx')

# Aged Receivables
from finance.reporting import AgedReceivablesReport
report = AgedReceivablesReport()
data = report.generate()
```

## Troubleshooting

### Issue: Journal Won't Post

**Symptoms**: Journal stuck in PENDING_APPROVAL or DRAFT status

**Diagnosis**:
```bash
python manage.py shell
>>> from finance.models import Journal
>>> journal = Journal.objects.get(id='journal-id')
>>> journal.validate_balance()  # Check if balanced
>>> journal.period.status  # Check period is OPEN
```

**Resolution**:
1. Verify journal is balanced (debits = credits)
2. Check period status - must be OPEN
3. If requires approval, check workflow status
4. Review audit log for errors

### Issue: M-Pesa Transaction Not Matching

**Symptoms**: M-Pesa transaction shows as UNMATCHED

**Diagnosis**:
```bash
>>> from finance.services import ReconciliationService
>>> matches = ReconciliationService.suggest_receipt_matches(transaction_id)
>>> # Review suggested matches
```

**Resolution**:
1. Check phone number format (+254...)
2. Verify amount matches within tolerance
3. Check date within tolerance window (±3 days)
4. Manual match if auto-match fails
5. Create receipt if none exists

### Issue: Period Close Failing

**Symptoms**: Hard close blocked by checklist failures

**Diagnosis**:
```bash
>>> from finance.services import PeriodCloseService
>>> checklist = PeriodCloseService.get_period_checklist_status(period_id)
>>> blocking_failures = [c for c in checklist if c['type'] == 'BLOCKING' and c['status'] == 'FAILED']
```

**Resolution**:
1. Address all BLOCKING checklist items:
   - Post all draft journals
   - Complete all reconciliations
   - Resolve pending approvals
2. Waive non-critical items with reason
3. Retry hard close

## Failure Scenarios

### Scenario 1: Failed Journal Posting

**Symptoms**:
- Journal status = PENDING
- Error in audit log

**Recovery Steps**:
1. Check error message in audit log
2. If imbalanced: Create adjusting journal
3. If duplicate idempotency_key: Mark as processed or create new
4. If closed period: Reopen period or create in new period

```bash
# Check audit log
>>> from finance.models.audit import AuditEvent
>>> events = AuditEvent.objects.filter(
...     entity_type='Journal',
...     entity_id=journal_id,
...     event_type='JOURNAL_POST_FAILED'
... )

# Create adjustment
>>> from finance.services import JournalService
>>> adjustment = JournalService.create_journal(adj_data, adj_lines, user)
```

### Scenario 2: M-Pesa Reconciliation Variance

**Symptoms**:
- Statement total ≠ System total
- Unmatched transactions

**Recovery Steps**:
1. Download M-Pesa statement
2. Compare transaction by transaction
3. Identify missing/extra transactions
4. Create receipts for missing transactions
5. Investigate duplicate/erroneous entries

```bash
# Get unmatched transactions
>>> from finance.models import MPesaTransaction
>>> unmatched = MPesaTransaction.objects.filter(
...     account_id=mpesa_account_id,
...     status='UNMATCHED'
... )

# Create missing receipt
>>> from finance.models import Receipt
>>> receipt = Receipt.objects.create(...)
>>> ReconciliationService.match_mpesa_transaction(tx.id, receipt.id)
```

### Scenario 3: Sync Conflict

**Symptoms**:
- Desktop client cannot sync
- Sync status = CONFLICT

**Recovery Steps**:
1. Review conflict details
2. Determine resolution strategy:
   - SERVER_WINS: Discard client changes
   - CLIENT_WINS: Override server
   - MANUAL: Merge manually
3. Apply resolution
4. Retry sync

```bash
# Check sync status
>>> from finance.services import SyncService
>>> status = SyncService.get_sync_status(user)

# Resolve conflict
>>> SyncService.resolve_conflict(conflict_id, 'SERVER_WINS', user)
```

### Scenario 4: Period Close Failure

**Symptoms**:
- Cannot hard close period
- Blocking checklist failures

**Recovery Steps**:
1. Run checklist report
2. Address each blocking failure
3. Post all draft journals
4. Complete all reconciliations
5. Resolve pending approvals
6. Retry close

### Scenario 5: Reversal Required

**Symptoms**:
- Posted journal contains error
- Customer requests refund

**Recovery Steps**:
1. DO NOT edit posted journal
2. Create reversal journal
3. Post reversal
4. Create correct journal if needed

```bash
# Create reversal
>>> from finance.services import JournalService
>>> reversal = JournalService.reverse_journal(
...     original_journal_id,
...     user,
...     reversal_date,
...     "Reason for reversal"
... )
```

## Recovery Procedures

### Database Corruption

1. Stop application server
2. Restore from last known good backup
3. Replay transaction log from backup point
4. Verify data integrity
5. Restart application

### Lost Transaction

1. Check audit log for transaction
2. Check outbox messages
3. If found: Retry processing
4. If not found: Recreate from source document
5. Use idempotency key to prevent duplicates

### Incorrect Posting

1. DO NOT delete posted journals
2. Create reversal journal
3. Post reversal
4. Create correct journal
5. Post correct journal
6. Document in audit notes

## Monitoring & Alerts

### Key Metrics

1. **Journal Posting Rate**: Should be >95% success
2. **Sync Success Rate**: Should be >99%
3. **Reconciliation Variance**: Should be <1%
4. **Period Close Time**: Should be <4 hours

### Alert Thresholds

- **Critical**: Journal posting failed 10+ times in 1 hour
- **Warning**: Unreconciled transactions >100
- **Info**: Period close taking >2 hours

### Health Checks

```bash
# Database connectivity
python manage.py dbshell

# Trial balance check
python manage.py shell
>>> from finance.reporting import TrialBalanceReport
>>> report = TrialBalanceReport()
>>> data = report.generate()
>>> assert data['balanced'], "Trial balance not balanced!"

# Sync queue check
>>> from finance.models.audit import OutboxMessage
>>> pending = OutboxMessage.objects.filter(status='PENDING').count()
>>> assert pending < 1000, f"Sync queue backing up: {pending}"
```

## Emergency Contacts

- **Finance Director**: ext. 101
- **System Administrator**: ext. 201
- **Database Administrator**: ext. 301
- **Vendor Support**: support@vendor.com

## Appendix

### Useful SQL Queries

```sql
-- Find unbalanced journals
SELECT j.journal_number, 
       SUM(jl.debit_amount) as total_debit,
       SUM(jl.credit_amount) as total_credit
FROM finance_journal j
JOIN finance_journal_line jl ON j.id = jl.journal_id
WHERE j.status = 'POSTED'
GROUP BY j.id, j.journal_number
HAVING SUM(jl.debit_amount) != SUM(jl.credit_amount);

-- Account balance check
SELECT a.code, a.name, 
       SUM(jl.debit_amount) - SUM(jl.credit_amount) as calculated_balance,
       a.current_balance
FROM finance_account a
JOIN finance_journal_line jl ON a.id = jl.account_id
JOIN finance_journal j ON jl.journal_id = j.id
WHERE j.status = 'POSTED'
GROUP BY a.id, a.code, a.name, a.current_balance
HAVING SUM(jl.debit_amount) - SUM(jl.credit_amount) != a.current_balance;
```

---

**Last Updated**: 2025-12-19  
**Version**: 1.0  
**Maintained By**: Finance Systems Team





