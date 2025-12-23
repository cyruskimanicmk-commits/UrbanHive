# Payments and Reconciliation Operations Runbook

## Kenya Land Real Estate Platform - UrbanHive

**Version:** 1.0  
**Last Updated:** December 2024  
**Owner:** Finance Operations / IT Operations

---

## Table of Contents

1. [Daily Operations](#1-daily-operations)
2. [Reconciliation Procedures](#2-reconciliation-procedures)
3. [Exception Handling](#3-exception-handling)
4. [Outage Recovery](#4-outage-recovery)
5. [Audit Investigations](#5-audit-investigations)
6. [Security Procedures](#6-security-procedures)
7. [Monitoring and Alerts](#7-monitoring-and-alerts)
8. [Troubleshooting Guide](#8-troubleshooting-guide)

---

## 1. Daily Operations

### 1.1 Daily Checklist

| Time | Task | Owner | System |
|------|------|-------|--------|
| 08:00 | Check overnight webhook processing | Finance Clerk | Integration Layer |
| 08:30 | Review connector health dashboard | IT Ops | Monitoring |
| 09:00 | Import bank statements (previous day) | Finance Officer | AFMS Workbench |
| 09:30 | Run morning reconciliation batch | Finance Officer | AFMS |
| 10:00 | Review auto-matched transactions | Finance Supervisor | AFMS Workbench |
| 10:30 | Process pending match proposals | Finance Officer | AFMS Workbench |
| 11:00 | Review payment claims from REMS | Finance Officer | AFMS Workbench |
| 14:00 | Afternoon reconciliation run | Finance Officer | AFMS |
| 16:00 | Daily reconciliation report | Finance Supervisor | AFMS Reports |
| 17:00 | End-of-day close procedures | Finance Supervisor | AFMS |

### 1.2 Bank Statement Import Procedure

```
1. Download statements from bank portals:
   - KCB: https://kcbgroup.com/corporate
   - Equity: https://equityonline.co.ke
   - Coop: https://coopnetbanking.co.ke
   - M-Pesa: https://org.safaricom.co.ke

2. Navigate to: AFMS > Reconciliation > Statement Import

3. Select bank/provider:
   - Provider: [KCB | Equity | Coop | M-Pesa | Other]
   - Account: [Select from list]
   - Statement Date: [Previous business day]

4. Upload file:
   - Supported formats: CSV, XLSX, XLS
   - Max size: 10MB

5. Review parsed transactions:
   - Verify row count matches bank statement
   - Check for parsing errors
   - Confirm amount totals

6. Submit for processing:
   - Click "Import Transactions"
   - Note batch ID for tracking
```

### 1.3 Running Reconciliation Batches

```
1. Navigate to: AFMS > Reconciliation > Runs

2. Configure run parameters:
   - Date Range: [Start] to [End]
   - Providers: [Select applicable]
   - Projects: [All or specific]
   - Rule Set: [Use active rule set]

3. Start reconciliation:
   - Click "Start Reconciliation Run"
   - Monitor progress in dashboard

4. Review results:
   - Auto-matched: Review for accuracy
   - Pending review: Process in workbench
   - Unmatched: Investigate and resolve
```

---

## 2. Reconciliation Procedures

### 2.1 Match Review Workflow

```
PROPOSED MATCH
     │
     ▼
┌─────────────────────┐
│ Review Match Details│
│ - Transaction info  │
│ - Schedule line     │
│ - Confidence score  │
│ - Match reasons     │
└──────────┬──────────┘
           │
     ┌─────┴─────┐
     │           │
     ▼           ▼
┌─────────┐ ┌─────────┐
│ ACCEPT  │ │ REJECT  │
│         │ │         │
│ - Post  │ │ - Reason│
│   receipt│ │   code  │
│ - Confirm│ │ - Notes │
│   cleared│ │         │
└─────────┘ └─────────┘
```

### 2.2 Accepting Matches

**Requirements:**
- Role: Finance Officer or higher
- Step-up authentication if amount > KES 500,000

**Procedure:**

```
1. Open match proposal in workbench

2. Verify match accuracy:
   □ Payment reference matches or is correct
   □ Amount is within tolerance (±1% or project-specific)
   □ Payer information is consistent
   □ Date is within window (±3 days)

3. If high-value (> KES 500,000):
   - Complete MFA step-up
   - Obtain supervisor approval if required

4. Accept match:
   - Click "Accept Match"
   - Add notes if applicable
   - Submit

5. Post receipt (automatic or manual):
   - Verify journal entries
   - Confirm posting

6. Confirm cleared funds:
   - Verify settlement received from provider
   - Click "Confirm Cleared"
   - System emits milestone event if applicable
```

### 2.3 Rejecting Matches

**Required:**
- Rejection reason code (from approved list)
- Detailed explanation

**Reason Codes:**

| Code | Description |
|------|-------------|
| `WRONG_CUSTOMER` | Transaction belongs to different customer |
| `WRONG_DEAL` | Transaction for different deal |
| `AMOUNT_MISMATCH` | Amount doesn't match within tolerance |
| `DUPLICATE` | Transaction already processed |
| `INVALID_REFERENCE` | Reference doesn't match schedule |
| `OTHER` | Other reason (requires explanation) |

### 2.4 Processing Payment Claims

**Requirements:**
- Review claim evidence
- Match to unprocessed inbound transaction

**Procedure:**

```
1. Open pending claim in workbench

2. Review claim details:
   - Claimed amount
   - Payment date
   - Payer information
   - Evidence documents

3. Search for matching transaction:
   - Use payer phone
   - Use transaction reference
   - Use amount and date

4. If match found:
   - Click "Match to Transaction"
   - Select transaction
   - Confirm match

5. If match not found:
   - "Request Evidence" - Ask for more proof
   - "Reject Claim" - With reason code

6. If evidence insufficient:
   - Document what's needed
   - Return to REMS staff
```

### 2.5 Split Allocations

When a single payment covers multiple schedule lines:

```
1. Accept match on primary line

2. Click "Split Allocation"

3. Add additional allocations:
   - Select schedule line
   - Enter amount
   - Repeat for each line

4. Verify total equals transaction amount

5. Submit for approval (Finance Supervisor)

6. Post split receipt
```

### 2.6 Handling Overpayments

```
1. Match accepted with overpayment flagged

2. Review overpayment amount

3. Select handling option:
   a) Credit to Balance
      - Applies to next due payment
      - Creates credit note
   
   b) Allocate to Next Line
      - Automatically applies to next schedule line
   
   c) Refund Pending
      - Creates refund request
      - Requires Finance Manager approval

4. Submit and post

5. If refund selected:
   - Complete refund approval workflow
   - Process B2C disbursement
```

---

## 3. Exception Handling

### 3.1 Unmatched Transactions

**Definition:** Transactions with no matching schedule line after reconciliation

**Investigation Steps:**

```
1. Check extracted reference:
   - Is reference valid format?
   - Was reference correctly parsed from narrative?

2. Search by payer phone:
   - Match phone to party record
   - Check if party has open deals

3. Search by amount:
   - Find schedule lines with matching amount
   - Check nearby due dates

4. Check for payment claims:
   - Has REMS staff submitted a claim?
   - Contact sales team for context

5. Resolution options:
   a) Manual match (if line found)
   b) Create new deal/schedule (if genuine sale)
   c) Mark for refund (if duplicate/error)
   d) Move to DLQ (if unresolvable)
```

### 3.2 Settlement Discrepancies

**Definition:** Mismatch between provider settlements and posted receipts

**Investigation Steps:**

```
1. Generate settlement reconciliation report:
   AFMS > Reports > Settlement vs Postings

2. Identify discrepancies:
   - Missing from postings
   - Missing from settlements
   - Amount differences

3. For missing postings:
   - Check if transaction was rejected
   - Verify webhook was received
   - Re-import if necessary

4. For missing settlements:
   - Confirm with provider
   - May be pending settlement
   - Adjust expected settlement date

5. For amount differences:
   - Check fee calculations
   - Verify currency conversions
   - Contact provider if unexplained
```

### 3.3 Failed Webhooks

**Definition:** Webhooks that failed signature validation or processing

**Investigation Steps:**

```
1. Check webhook log:
   Integration Layer > Webhooks > Failed

2. Identify failure reason:
   - Invalid signature
   - Malformed payload
   - Timeout
   - Processing error

3. For signature failures:
   - Verify webhook secret is current
   - Check for clock skew (timestamp)
   - Contact provider if persistent

4. For processing errors:
   - Check error details in log
   - Fix underlying issue
   - Replay webhook if idempotent

5. Replay procedure:
   - Export failed webhook payload
   - Manually submit via admin API
   - Verify processing succeeded
```

### 3.4 Dead Letter Queue (DLQ)

**Definition:** Messages that exceeded retry attempts

**Review Schedule:** Daily at 09:00

**Procedure:**

```
1. Access DLQ dashboard:
   Integration Layer > DLQ > Pending

2. Review each item:
   - Original event/webhook
   - Failure reason
   - Retry count
   - Last attempt

3. Resolution options:
   a) Fix and Replay
      - Address root cause
      - Click "Replay"
   
   b) Manual Resolution
      - Process transaction manually
      - Mark as "Resolved"
   
   c) Archive
      - No action needed
      - Mark as "Archived" with reason

4. Document resolution in DLQ notes
```

---

## 4. Outage Recovery

### 4.1 Provider Outage

**When:** Payment provider (M-Pesa, bank, gateway) is unavailable

**Immediate Actions:**

```
1. Confirm outage:
   - Check provider status page
   - Verify from multiple sources
   - Contact provider support

2. Notify stakeholders:
   - Finance team
   - Sales team
   - Customer service

3. Pause affected connector:
   Admin Console > Connectors > [Provider] > Pause
   
   This prevents:
   - Webhook processing failures
   - Query timeouts
   - Alert noise

4. Switch to alternative:
   - Bank statement import mode
   - Manual transaction entry
   - Redirect customers to backup channels
```

**Recovery Actions:**

```
1. Confirm provider is restored:
   - Check status page
   - Test API connectivity
   
2. Resume connector:
   Admin Console > Connectors > [Provider] > Resume

3. Backlog replay:
   - Check for queued webhooks
   - Import missed statements
   - Run reconciliation for outage period

4. Verify completeness:
   - Compare expected vs actual transactions
   - Investigate any gaps
```

### 4.2 System Outage

**When:** AFMS, Integration Layer, or database unavailable

**Immediate Actions:**

```
1. Assess impact:
   - Which systems affected?
   - What functions are down?
   
2. Notify stakeholders:
   - IT Operations
   - Finance team
   - Management

3. Activate incident response:
   - Assign incident manager
   - Track in incident system
   - Regular status updates
```

**Recovery Actions:**

```
1. Restore services:
   - Follow IT disaster recovery procedures
   - Verify database integrity
   - Check for data loss

2. Replay missed events:
   - Identify time window
   - Query provider transaction history
   - Re-import and reconcile

3. Verify system state:
   - Run data integrity checks
   - Verify transaction counts
   - Confirm balances
```

### 4.3 Data Recovery

**When:** Data corruption or accidental deletion suspected

**Procedure:**

```
1. Stop affected processes:
   - Pause reconciliation runs
   - Disable automated posting
   
2. Assess damage:
   - What data is affected?
   - What time range?
   - Can we recover from backups?

3. Recovery options:
   a) Point-in-time recovery
      - Restore database to specific time
      - Replay events from Integration Layer
   
   b) Selective restore
      - Restore specific tables
      - Merge with current data
   
   c) Event replay
      - Use Integration Layer event log
      - Re-process from raw webhooks

4. Verify recovery:
   - Run integrity checks
   - Compare with external sources
   - Document any discrepancies
```

---

## 5. Audit Investigations

### 5.1 Transaction Trace

**Purpose:** Trace a transaction from source to journal entries

**Procedure:**

```
1. Start with any identifier:
   - M-Pesa receipt number
   - Bank reference
   - Payment reference
   - Receipt number
   - Customer phone

2. Search in Integration Layer:
   Webhooks > Search > [identifier]
   
   Result: Inbound Transaction ID

3. Search in AFMS:
   Transactions > Search > [Inbound TX ID]
   
   Result: Match record, Receipt, Journal

4. Export trace report:
   - Raw webhook payload
   - Inbound transaction record
   - Match decision and audit trail
   - Receipt details
   - Journal entries
   - Allocations

5. Save report for audit file
```

### 5.2 Audit Trail Export

**Purpose:** Export complete audit trail for period

**Procedure:**

```
1. Navigate to: AFMS > Audit > Export

2. Configure export:
   - Date range: [Start] to [End]
   - Entity types: [Select all applicable]
     □ Inbound Transactions
     □ Match Decisions
     □ Receipts
     □ Journals
     □ Claims
     □ Reversals
   - Format: [Excel | PDF | CSV]

3. Generate export

4. Verify completeness:
   - Record counts
   - Date coverage
   - No gaps

5. Secure storage:
   - Save to audit archive
   - Apply access controls
   - Document retention period
```

### 5.3 User Activity Report

**Purpose:** Review user actions for audit or investigation

**Procedure:**

```
1. Navigate to: AFMS > Audit > User Activity

2. Configure report:
   - User: [Select user or all]
   - Date range: [Start] to [End]
   - Action types: [Select applicable]
     □ Match decisions
     □ Receipt posting
     □ Approvals
     □ Reversals
     □ Claims processing

3. Generate report

4. Review findings:
   - Look for patterns
   - Check for anomalies
   - Verify segregation of duties

5. Export and document
```

---

## 6. Security Procedures

### 6.1 Connector Credential Rotation

**Frequency:** Every 90 days or after personnel change

**Procedure (Dual Control):**

```
Admin 1 (Initiator):
1. Access: Admin Console > Connectors > [Provider]
2. Click "Request Credential Rotation"
3. Generate new credentials in provider portal
4. Enter new credentials
5. Submit rotation request
6. Notify Admin 2

Admin 2 (Approver):
1. Access: Admin Console > Pending Approvals
2. Review rotation request
3. Verify new credentials are correct
4. Approve rotation
5. System activates new credentials

Post-Rotation:
1. Send test webhook to verify
2. Monitor for failures
3. Delete old credentials from provider
```

### 6.2 Emergency Credential Revocation

**When:** Suspected credential compromise

**Procedure:**

```
1. Immediate: Disable connector
   Admin Console > Connectors > [Provider] > Disable
   
2. Revoke in provider portal:
   - Log into provider admin
   - Revoke API keys/secrets
   - Generate new credentials

3. Complete rotation (dual control):
   - Follow standard rotation procedure
   - Document incident

4. Review access logs:
   - Check for unauthorized access
   - Document any suspicious activity

5. Report to security team
```

### 6.3 Access Review

**Frequency:** Monthly

**Procedure:**

```
1. Export user access list:
   Admin Console > Users > Export

2. Review against:
   - Current staff roster
   - Approved access matrix
   - Recent role changes

3. Identify issues:
   - Terminated employees with access
   - Role mismatches
   - Excessive privileges

4. Remediate:
   - Disable/delete as needed
   - Update roles
   - Document changes

5. Sign-off by:
   - Finance Manager
   - IT Security
```

---

## 7. Monitoring and Alerts

### 7.1 Alert Definitions

| Alert | Threshold | Severity | Notify |
|-------|-----------|----------|--------|
| Webhook failure rate | > 5% in 1 hour | High | IT Ops, Finance |
| Reconciliation backlog | > 100 unmatched > 24hr | Medium | Finance |
| Settlement mismatch | > KES 10,000 | High | Finance Manager |
| Connector down | > 5 min | Critical | IT Ops |
| DLQ depth | > 50 items | Medium | Finance |
| High-value transaction | > KES 1,000,000 | Info | Finance Supervisor |
| Unusual refund volume | > 5 in 1 hour | High | Finance Manager |
| Step-up auth failures | > 3 in 1 hour | High | Security |

### 7.2 Dashboard URLs

| Dashboard | URL | Description |
|-----------|-----|-------------|
| Connector Health | `/admin/connectors/health` | Real-time connector status |
| Reconciliation | `/afms/dashboard/reconciliation` | Match rates, backlogs |
| Webhook Monitor | `/integration/webhooks/monitor` | Webhook success rates |
| DLQ | `/integration/dlq` | Dead letter queue |
| Settlements | `/afms/dashboard/settlements` | Settlement tracking |

### 7.3 Escalation Matrix

| Severity | Response Time | Primary | Escalation |
|----------|---------------|---------|------------|
| Critical | 15 min | IT Ops On-call | IT Manager |
| High | 1 hour | Finance Supervisor | Finance Manager |
| Medium | 4 hours | Finance Officer | Finance Supervisor |
| Low | 1 business day | Finance Clerk | Finance Officer |

---

## 8. Troubleshooting Guide

### 8.1 Common Issues

#### Webhook Not Received

```
Symptoms:
- Transaction in provider but not in system
- No webhook log entry

Checks:
1. Verify webhook URL configured in provider
2. Check firewall/network logs
3. Verify webhook secret matches
4. Check for provider-side errors

Resolution:
- Fix configuration
- Manually import transaction
- File ticket with provider
```

#### Signature Validation Failed

```
Symptoms:
- Webhook received but rejected
- Log shows "signature invalid"

Checks:
1. Compare webhook secret in system vs provider
2. Check for clock skew (> 5 min)
3. Verify signature algorithm (HMAC-SHA256)

Resolution:
- Rotate credentials
- Sync system time (NTP)
- Contact provider support
```

#### Match Not Found

```
Symptoms:
- Valid transaction in vault
- No match proposed

Checks:
1. Verify payment reference format
2. Check if schedule line exists
3. Verify tolerance settings
4. Check project-specific overrides

Resolution:
- Fix reference if incorrectly parsed
- Create claim from REMS
- Manual match in workbench
```

#### Posting Failed

```
Symptoms:
- Match accepted but posting error
- Journal not created

Checks:
1. Check posting profile configuration
2. Verify chart of accounts
3. Check period open/closed
4. Verify user permissions

Resolution:
- Fix configuration
- Open period if needed
- Retry posting
```

### 8.2 Emergency Contacts

| Role | Name | Phone | Email |
|------|------|-------|-------|
| IT Ops On-Call | [Name] | [Phone] | [Email] |
| Finance Manager | [Name] | [Phone] | [Email] |
| Finance Controller | [Name] | [Phone] | [Email] |
| M-Pesa Support | Safaricom | 0722 002 020 | - |
| Bank Support | [Bank] | [Phone] | [Email] |

---

## Appendix A: Reconciliation Rule Set Configuration

```yaml
# Default Matching Rules (v2024.12.1)
rules:
  - name: "exact_reference"
    priority: 1
    weight: 100
    auto_match: true
    
  - name: "reference_in_narrative"
    priority: 2
    weight: 80
    auto_match: true
    
  - name: "phone_and_amount"
    priority: 3
    weight: 70
    auto_match: false
    
  - name: "amount_only"
    priority: 4
    weight: 40
    auto_match: false

thresholds:
  auto_match_confidence: 0.85
  review_required: 0.50
  reject_below: 0.20

tolerances:
  amount_percent: 1.0
  amount_absolute: 100
  date_window_days: 3

project_overrides:
  machakos_matatuu:
    amount_percent: 2.0
    date_window_days: 5
```

---

## Appendix B: Reason Codes

### Match Rejection Codes

| Code | Description |
|------|-------------|
| `RJ01` | Wrong customer/party |
| `RJ02` | Wrong deal |
| `RJ03` | Amount outside tolerance |
| `RJ04` | Duplicate transaction |
| `RJ05` | Invalid reference |
| `RJ06` | Date outside window |
| `RJ99` | Other (specify) |

### Claim Rejection Codes

| Code | Description |
|------|-------------|
| `CLM01` | No matching transaction |
| `CLM02` | Insufficient evidence |
| `CLM03` | Duplicate claim |
| `CLM04` | Amount mismatch |
| `CLM05` | Invalid schedule line |
| `CLM99` | Other (specify) |

### Reversal Reason Codes

| Code | Description |
|------|-------------|
| `REV01` | Wrong allocation |
| `REV02` | Duplicate posting |
| `REV03` | Chargeback/dispute |
| `REV04` | Customer request |
| `REV05` | System error |
| `REV99` | Other (specify) |

---

**Document Control**

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | Dec 2024 | Platform Team | Initial release |

---

*This runbook should be reviewed quarterly and updated as procedures change.*









