# AFMS Operations Runbook

## Overview

This runbook provides operational procedures for the AFMS (Accounting & Finance Management System) in the UrbanHive Kenya land selling ecosystem.

---

## Table of Contents

1. [Daily Operations](#daily-operations)
2. [Month-End Close](#month-end-close)
3. [Reconciliation Procedures](#reconciliation-procedures)
4. [Exception Handling](#exception-handling)
5. [Outage Response](#outage-response)
6. [Audit Investigations](#audit-investigations)
7. [Emergency Procedures](#emergency-procedures)

---

## Daily Operations

### Morning Checklist (Before 9:00 AM EAT)

#### 1. System Health Check
```bash
# Check AFMS service health
curl -s https://api.urbanhive.co.ke/afms/health | jq

# Expected response:
{
  "status": "healthy",
  "database": "connected",
  "redis": "connected",
  "integrations": {
    "mpesa": "connected",
    "flutterwave": "connected",
    "bank_feeds": "connected"
  }
}
```

#### 2. Import Bank Statements

**M-Pesa Settlements**
1. Navigate to: Finance → Reconciliation → Statement Import
2. Select Cashbook: `MPESA-PAYBILL-XXX`
3. Click "Fetch Today's Settlements"
4. Review import summary
5. Confirm import

**Bank Statements**
1. Download statements from bank portal
2. Navigate to: Finance → Reconciliation → Statement Import
3. Upload CSV/PDF file
4. Map columns if required
5. Review and confirm import

#### 3. Process Auto-Matched Transactions

1. Navigate to: Finance → Reconciliation → Pending Matches
2. Filter: Status = "Auto-Matched"
3. Review auto-match summary
4. Click "Approve All Auto-Matches" (if confidence > 95%)
5. Document any exceptions

#### 4. Review Exception Queue

**Priority: High (> KES 100,000)**
1. Navigate to: Finance → Reconciliation → Exceptions
2. Sort by Amount DESC
3. For each exception:
   - Review statement line details
   - Search for matching schedule line
   - Apply match or escalate
   
**Priority: Aged (> 24 hours)**
1. Filter: Created > 24 hours ago
2. Investigate each item
3. Resolve or escalate to Finance Manager

### Afternoon Tasks (2:00 PM - 4:00 PM EAT)

#### 5. Process Refund Requests

1. Navigate to: Finance → Refunds → Pending Approval
2. For each refund:
   - Verify entitlement (customer paid amount)
   - Review supporting documents
   - Check refund policy compliance
   - Approve or reject with reason

#### 6. Generate Daily Reports

```
Reports to Generate:
□ Daily Collections Summary
□ Aged Receivables (if Friday)
□ Reconciliation Status
□ Exception Summary
□ Refund Summary
```

### End of Day (5:00 PM EAT)

#### 7. Reconciliation Status Check

All cashbooks should show:
- ✅ Today's statements imported
- ✅ Auto-matches processed
- ✅ No unresolved exceptions > 48 hours

#### 8. Backup Verification

```bash
# Verify daily backup completed
aws s3 ls s3://urbanhive-backups/afms/$(date +%Y-%m-%d)/ | head -5

# Expected: Database backup files with today's date
```

---

## Month-End Close

### Close Timeline

| Day | Activity | Owner | Approver |
|-----|----------|-------|----------|
| M-3 | Soft Close Warning | System | - |
| M-2 | Complete all reconciliations | Sr. Accountant | Fin Manager |
| M-1 | Post accruals & adjustments | Sr. Accountant | Fin Manager |
| M | Soft Close | Fin Controller | - |
| M+2 | Final adjustments | Fin Controller | CFO |
| M+3 | Hard Close | CFO | - |

### Pre-Close Checklist

```markdown
## Period Close Checklist - [YYYY-MM]

### Reconciliations
- [ ] Bank KCB Reconciliation Complete
- [ ] Bank Equity Reconciliation Complete  
- [ ] M-Pesa Reconciliation Complete
- [ ] Flutterwave Settlement Reconciliation Complete
- [ ] Accounts Receivable to GL Reconciliation
- [ ] Accounts Payable to GL Reconciliation

### Adjustments
- [ ] Accruals Posted
- [ ] Prepayment Reversals Posted
- [ ] Depreciation Posted
- [ ] Commission Accruals Posted

### Reviews
- [ ] Trial Balance Reviewed
- [ ] Bank Reconciliation Approved
- [ ] Subledger Reconciliation Approved
- [ ] Unusual Transactions Reviewed

### Approvals
- [ ] Finance Manager Approval
- [ ] Finance Controller Approval
- [ ] CFO Final Approval (for Hard Close)
```

### Soft Close Procedure

1. **Verify Checklist Completion**
   ```
   Navigation: Finance → Periods → [Period] → Close Checklist
   Status: All required items must show ✓
   ```

2. **Generate Pre-Close Reports**
   - Trial Balance
   - General Ledger
   - Aged Receivables
   - Bank Reconciliation Summary

3. **Initiate Soft Close**
   ```
   Navigation: Finance → Periods → [Period] → Actions → Soft Close
   
   Confirm: "This will restrict posting to this period. 
             Override requests will be required for future postings."
   
   Auth: Step-up authentication required
   ```

4. **Notify Stakeholders**
   - Send period close notification
   - Include report links
   - Note deadline for final adjustments

### Hard Close Procedure

**Requirements:**
- Period must be in Soft Close status
- All reconciliations approved
- CFO authorization required

1. **Final Review**
   ```
   Checklist:
   □ No unreconciled items
   □ No pending approvals
   □ No exceptions in queue
   □ Trial balance balanced
   ```

2. **Initiate Hard Close**
   ```
   Navigation: Finance → Periods → [Period] → Actions → Hard Close
   
   First Approval: Finance Controller
   Second Approval: CFO (different person)
   
   Both require step-up authentication (Hardware Key or Biometric)
   ```

3. **Post-Close Actions**
   - Generate final period reports
   - Archive to cold storage
   - Carry forward opening balances
   - Open next period

---

## Reconciliation Procedures

### Bank Reconciliation

**Daily Process:**

```
1. IMPORT STATEMENT
   Source: Bank portal download or API feed
   Format: CSV, MT940, or PDF
   
2. AUTO-MATCHING
   System matches by:
   - Reference number (exact match)
   - Amount + Date + Payer name
   - Amount + Payer phone (M-Pesa)
   
3. REVIEW MATCHES
   - Auto-matched (confidence > 95%): Bulk approve
   - Proposed matches (50-95%): Individual review
   - Unmatched: Investigation required

4. COMPLETE RECONCILIATION
   Statement Balance: [from bank]
   + Deposits in Transit: [uncleared receipts]
   - Outstanding Payments: [uncleared payments]
   = Adjusted Bank Balance: [calculated]
   
   Book Balance: [from cashbook]
   + Unrecorded Interest: [if any]
   - Unrecorded Fees: [if any]
   = Adjusted Book Balance: [calculated]
   
   Variance: [must be zero or explained]
```

### M-Pesa Reconciliation

**Special Considerations:**

1. **Transaction References**
   - M-Pesa codes: 10-12 alphanumeric characters
   - Match pattern: Starts with letter, contains numbers
   
2. **Fee Handling**
   - Paybill fees are deducted from settlement
   - Gross amount posted to customer account
   - Net amount posted to bank
   - Fee posted to expense

3. **Timing Differences**
   - Transactions after 11:00 PM settle next day
   - Weekend transactions settle Monday

### Payment Gateway (Flutterwave) Reconciliation

**Settlement Batch Process:**

```
1. RECEIVE SETTLEMENT REPORT
   - Daily settlement file (usually 7 AM EAT)
   - Contains: Transaction ID, Amount, Fee, Net, Status
   
2. MATCH TO INBOUND TRANSACTIONS
   - Match by Flutterwave transaction ID
   - Verify amounts match (allow for FX variance if applicable)
   
3. RECONCILE FEES
   Expected Fee = Transaction Amount × Fee Rate
   Actual Fee = Per settlement report
   Variance = Flag if > 0.1%
   
4. POST SETTLEMENT
   DR: Bank Account (Net Amount)
   DR: Gateway Fee Expense (Fee Amount)
   CR: Gateway Settlement Account (Gross Amount)
```

### Exception Resolution

**Exception Categories:**

| Category | Action | SLA |
|----------|--------|-----|
| Unmatched - Low Value (<5K) | Auto-escalate after 48h | 5 days |
| Unmatched - Medium (5K-100K) | Finance review | 48 hours |
| Unmatched - High (>100K) | Immediate escalation | 24 hours |
| Amount Mismatch | Manual investigation | 48 hours |
| Duplicate Suspected | Hold for verification | 24 hours |
| Chargeback | Immediate investigation | 4 hours |

---

## Exception Handling

### Chargeback Response

**CRITICAL: 4-hour SLA**

1. **Immediate Actions**
   ```
   - Flag transaction as "Chargeback"
   - Block related schedule lines
   - Notify customer service
   - Preserve all evidence
   ```

2. **Investigation**
   ```
   - Pull original transaction
   - Verify customer identity
   - Check delivery/service proof
   - Document timeline
   ```

3. **Response**
   ```
   - Prepare chargeback response
   - Submit to gateway
   - Post chargeback journal if confirmed
   ```

### Unmatched Deposits

**Investigation Steps:**

1. Search by:
   - Payer phone number (all deals)
   - Amount (±10% tolerance)
   - Date range (±7 days)
   - Reference string (partial match)

2. Common causes:
   - Wrong account number
   - Different payer than customer
   - Advance payment
   - Payment for cancelled deal

3. Resolution:
   - If match found: Apply with approval
   - If no match: Mark as Unapplied Cash
   - If customer identified: Create receipt and allocate

### Refund Failures

**When payout fails:**

1. Check failure reason
2. Verify customer details
3. Retry with corrected info
4. If persistent, contact customer for alternative

---

## Outage Response

### AFMS Service Outage

**Severity Levels:**

| Level | Impact | Response Time | Escalation |
|-------|--------|---------------|------------|
| P1 | Full outage | 15 min | CFO, CTO |
| P2 | Partial (e.g., payments) | 30 min | Fin Controller |
| P3 | Degraded performance | 1 hour | Fin Manager |
| P4 | Minor issues | 4 hours | Sr. Accountant |

**P1 Response:**

```
1. ASSESS (0-5 min)
   - Confirm outage scope
   - Check monitoring dashboards
   - Identify affected systems

2. COMMUNICATE (5-10 min)
   - Notify stakeholders
   - Update status page
   - Enable maintenance mode

3. INVESTIGATE (10-30 min)
   - Check logs
   - Database connectivity
   - External service status

4. REMEDIATE
   - Apply fix or rollback
   - Verify services restored
   - Test critical flows

5. POST-INCIDENT
   - Document timeline
   - Root cause analysis
   - Preventive measures
```

### Payment Gateway Outage

**Failover Procedure:**

1. Switch to backup gateway (if configured)
2. Enable manual payment recording
3. Queue reconciliation for later
4. Notify customers of delays

### Bank Feed Outage

**Manual Process:**

1. Download statements manually
2. Import via file upload
3. Process reconciliation normally
4. Document gap in audit log

---

## Audit Investigations

### Responding to Audit Requests

**Common Audit Queries:**

1. **Transaction Detail**
   ```
   Query: Provide all transactions for customer X for period Y
   
   Navigation: Reports → Transaction History
   Filters: Customer, Date Range
   Export: Excel with all fields
   Include: Receipts, Journals, Statements
   ```

2. **Reconciliation Evidence**
   ```
   Query: Provide bank reconciliation for period Y
   
   Navigation: Reports → Bank Reconciliation
   Include: 
   - Reconciliation summary
   - Outstanding items list
   - Supporting statements
   - Approval signatures
   ```

3. **Period Close Documentation**
   ```
   Query: Evidence of period close controls
   
   Provide:
   - Close checklist (completed)
   - Approval trail
   - Trial balance (before/after close)
   - Adjusting journals
   ```

### Audit Trail Access

**Log Retention:**
- Hot storage: 90 days (instant access)
- Warm storage: 2 years (minutes to access)
- Cold storage: 7 years (hours to access)

**Query Examples:**
```sql
-- All actions by user in period
SELECT * FROM afms_audit_log
WHERE actor_id = 'user-uuid'
AND event_timestamp BETWEEN '2025-01-01' AND '2025-01-31'
ORDER BY event_timestamp;

-- All modifications to journal
SELECT * FROM afms_audit_log
WHERE resource_type = 'journal_entry'
AND resource_id = 'journal-uuid'
ORDER BY event_timestamp;

-- Failed authorization attempts
SELECT * FROM afms_audit_log
WHERE action_result = 'denied'
AND event_timestamp > NOW() - INTERVAL '7 days'
ORDER BY event_timestamp DESC;
```

---

## Emergency Procedures

### Period Override Request

**When: Posting needed to closed period**

1. Submit override request with:
   - Detailed justification
   - Amount and journal type
   - Supporting documentation
   
2. Approval chain:
   - Soft closed: Finance Manager
   - Hard closed: Finance Controller + CFO

3. Execution:
   - Use override token within 24 hours
   - Complete posting
   - Document in audit notes

### Credential Rotation

**Scheduled: Quarterly**
**Emergency: Immediately on suspected compromise**

```
Process:
1. Generate new credentials
2. Update configuration (blue-green)
3. Verify connectivity
4. Revoke old credentials
5. Update documentation

Requires: Admin 1 + Admin 2 approval
```

### Data Recovery

**From Daily Backup:**
```bash
# List available backups
aws s3 ls s3://urbanhive-backups/afms/ --recursive | tail -10

# Restore to test environment first
./scripts/restore_backup.sh --env=test --date=2025-01-15

# Verify data integrity
./scripts/verify_restore.sh --env=test

# If verified, restore to production (requires dual approval)
./scripts/restore_backup.sh --env=prod --date=2025-01-15 --approval-ticket=JIRA-XXX
```

---

## Contacts

| Role | Name | Phone | Escalation |
|------|------|-------|------------|
| Finance Controller | [Name] | +254 XXX | P1, P2 |
| CFO | [Name] | +254 XXX | P1 |
| IT On-Call | [Rotation] | +254 XXX | P1, P2, P3 |
| Gateway Support (M-Pesa) | Safaricom | 0722 XXX | P1 |
| Gateway Support (Flutterwave) | Flutterwave | support@... | P1 |

---

## Document History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2025-01-15 | Finance Team | Initial release |

---

*This runbook should be reviewed and updated quarterly or after any significant process changes.*









