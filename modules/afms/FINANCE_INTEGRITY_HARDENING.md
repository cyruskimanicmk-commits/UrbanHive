# Finance Integrity and Performance Hardening Architecture

## Executive Summary

This document defines the integrity controls, revenue leakage prevention mechanisms, and performance optimizations for the AFMS (Accounting and Financial Management System) to ensure:
- **Zero revenue leakage** through end-to-end financial trails
- **No silent financial errors** through double-entry enforcement and immutability
- **High performance** through optimized ledger design
- **Cohesive integration** with REMS through event-driven architecture

---

## Architecture Diagram: AFMS Integrity Controls

```
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                              AFMS INTEGRITY CONTROL ARCHITECTURE                             │
├─────────────────────────────────────────────────────────────────────────────────────────────┤
│                                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────────────────────┐   │
│  │                           INTEGRATION LAYER (Gateway)                                │   │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────┐  │   │
│  │  │   Signed    │  │ Idempotency │  │   Outbox    │  │   Retry     │  │   DLQ     │  │   │
│  │  │  Webhooks   │  │    Keys     │  │   Pattern   │  │   Engine    │  │  Handler  │  │   │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └─────────────┘  └───────────┘  │   │
│  └─────────────────────────────────────────────────────────────────────────────────────┘   │
│                                          │                                                  │
│                          ┌───────────────┴───────────────┐                                 │
│                          ▼                               ▼                                 │
│  ┌───────────────────────────────────┐   ┌───────────────────────────────────────────┐    │
│  │    INGESTION CONTROLS             │   │         POSTING CONTROLS                   │    │
│  │  ┌─────────────────────────────┐  │   │  ┌─────────────────────────────────────┐  │    │
│  │  │ Duplicate Detection Engine  │  │   │  │        JOURNAL ENGINE               │  │    │
│  │  │ • ProviderTxnId unique     │  │   │  │  • Debit = Credit validation        │  │    │
│  │  │ • MpesaReceiptNumber check │  │   │  │  • Account type rules               │  │    │
│  │  │ • BankStatementLineHash    │  │   │  │  • Posting profile enforcement      │  │    │
│  │  │ • Idempotency key verify   │  │   │  │  • Batch-level balance check        │  │    │
│  │  └─────────────────────────────┘  │   │  │  • Period status validation         │  │    │
│  │  ┌─────────────────────────────┐  │   │  │  • Immutability enforcement         │  │    │
│  │  │ Exception Queue Router      │  │   │  └─────────────────────────────────────┘  │    │
│  │  │ • Duplicate → DuplicateQ   │  │   │  ┌─────────────────────────────────────┐  │    │
│  │  │ • Mismatch → ReconcileQ    │  │   │  │      SUBLEDGER SYNC ENGINE          │  │    │
│  │  │ • High Value → ApprovalQ   │  │   │  │  • Customer AR updates              │  │    │
│  │  └─────────────────────────────┘  │   │  │  • Vendor AP updates                │  │    │
│  └───────────────────────────────────┘   │  │  • GL control reconciliation        │  │    │
│                                          │  └─────────────────────────────────────┘  │    │
│                                          └───────────────────────────────────────────┘    │
│                                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────────────────────┐   │
│  │                    REVENUE LEAKAGE PREVENTION CONTROLS                               │   │
│  │  ┌─────────────────────────────────────────────────────────────────────────────┐    │   │
│  │  │                                                                             │    │   │
│  │  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐            │    │   │
│  │  │  │ DEAL COVERAGE   │  │ CASH-TO-RECEIPT │  │ RECEIPT-TO-     │            │    │   │
│  │  │  │    CONTROL      │  │    CONTROL      │  │ JOURNAL CONTROL │            │    │   │
│  │  │  │                 │  │                 │  │                 │            │    │   │
│  │  │  │ Every Deal has: │  │ Every Tx has:   │  │ Every Receipt:  │            │    │   │
│  │  │  │ • Schedule      │  │ • Matched Rcpt  │  │ • Journal ✓     │            │    │   │
│  │  │  │ • Each line:    │  │ • Or Unapplied  │  │ • Subledger ✓   │            │    │   │
│  │  │  │   - Receipt OR  │  │ • SLA tracked   │  │ • Balance ✓     │            │    │   │
│  │  │  │   - Waiver OR   │  │                 │  │                 │            │    │   │
│  │  │  │   - WriteOff OR │  │                 │  │                 │            │    │   │
│  │  │  │   - Arrears     │  │                 │  │                 │            │    │   │
│  │  │  └─────────────────┘  └─────────────────┘  └─────────────────┘            │    │   │
│  │  │                                                                             │    │   │
│  │  │  ┌─────────────────┐  ┌─────────────────┐                                  │    │   │
│  │  │  │ INVENTORY       │  │ TRANSFER        │                                  │    │   │
│  │  │  │ MILESTONE       │  │ DERECOGNITION   │                                  │    │   │
│  │  │  │ CONTROL         │  │ CONTROL         │                                  │    │   │
│  │  │  │                 │  │                 │                                  │    │   │
│  │  │  │ Status change   │  │ Derecognition   │                                  │    │   │
│  │  │  │ ONLY after:     │  │ ONLY when:      │                                  │    │   │
│  │  │  │ • AFMS event    │  │ • Legal ✓       │                                  │    │   │
│  │  │  │ • Cleared funds │  │ • Funds ✓       │                                  │    │   │
│  │  │  │                 │  │ • Pack locked   │                                  │    │   │
│  │  │  └─────────────────┘  └─────────────────┘                                  │    │   │
│  │  │                                                                             │    │   │
│  │  └─────────────────────────────────────────────────────────────────────────────┘    │   │
│  └─────────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────────────────────┐   │
│  │                         RECONCILIATION CONTROLS                                      │   │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │   │
│  │  │ CASHBOOKS       │  │ MATCHING        │  │ RECONCILIATION  │  │ DAILY           │ │   │
│  │  │ • Bank feeds    │  │ ENGINE          │  │ WORKBENCH       │  │ COMPLETENESS    │ │   │
│  │  │ • M-Pesa feeds  │  │ • Reference     │  │ • Ingestion     │  │ • Unreconciled  │ │   │
│  │  │ • Gateway feeds │  │ • Phone         │  │ • Review        │  │ • Aged items    │ │   │
│  │  │ • Raw + Hash    │  │ • Amount ±tol   │  │ • Approval      │  │ • Settlement    │ │   │
│  │  │ • Immutable     │  │ • Date window   │  │ • Posting       │  │   mismatches    │ │   │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────┘  └─────────────────┘ │   │
│  └─────────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────────────────────┐   │
│  │                           PERIOD & IMMUTABILITY CONTROLS                             │   │
│  │  ┌─────────────────────────────────────────────────────────────────────────────┐    │   │
│  │  │                                                                             │    │   │
│  │  │   OPEN           SOFT CLOSE           HARD CLOSE           LOCKED           │    │   │
│  │  │    │                 │                    │                   │             │    │   │
│  │  │    │  Checklist      │  CFO Approval      │   Audit           │             │    │   │
│  │  │    │  Complete       │  Required          │   Complete        │             │    │   │
│  │  │    ▼                 ▼                    ▼                   ▼             │    │   │
│  │  │  ┌───┐            ┌───┐               ┌───┐              ┌───┐             │    │   │
│  │  │  │ ● │ ─────────► │ ● │ ────────────► │ ● │ ───────────► │ ● │             │    │   │
│  │  │  └───┘            └───┘               └───┘              └───┘             │    │   │
│  │  │  Post OK          Override OK         NO posting         Archived          │    │   │
│  │  │                   (dual control)                                            │    │   │
│  │  │                                                                             │    │   │
│  │  │  IMMUTABILITY: All posted rows are immutable → Corrections via reversals   │    │   │
│  │  │                                                                             │    │   │
│  │  └─────────────────────────────────────────────────────────────────────────────┘    │   │
│  └─────────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                             │
│  ┌─────────────────────────────────────────────────────────────────────────────────────┐   │
│  │                            AUDIT & ALERT SYSTEM                                      │   │
│  │  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │   │
│  │  │ IMMUTABLE AUDIT │  │ DAILY INTEGRITY │  │ ANOMALY         │  │ MANAGEMENT      │ │   │
│  │  │ TRAIL           │  │ REPORTS         │  │ DETECTION       │  │ PACKS           │ │   │
│  │  │ • Every action  │  │ • Unreconciled  │  │ • Unusual       │  │ • Trial Balance │ │   │
│  │  │ • Before/after  │  │ • Duplicates    │  │   refunds       │  │ • Cash Flow     │ │   │
│  │  │ • Approvals     │  │ • Arrears       │  │ • High value    │  │ • Aged AR       │ │   │
│  │  │ • Evidence      │  │ • DLQ backlog   │  │ • Policy        │  │ • Profitability │ │   │
│  │  │ • Hash chain    │  │                 │  │   violations    │  │                 │ │   │
│  │  └─────────────────┘  └─────────────────┘  └─────────────────┘  └─────────────────┘ │   │
│  └─────────────────────────────────────────────────────────────────────────────────────┘   │
│                                                                                             │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Non-Negotiable Integrity Rules

### 1. Single Source of Truth for Money

```
RULE: Only AFMS can create monetary records

ALLOWED (AFMS):
  ✓ Create receipts
  ✓ Create invoices
  ✓ Create credit notes
  ✓ Create refunds
  ✓ Create journal entries
  ✓ Create reconciliations
  ✓ Mark funds as cleared

PROHIBITED (REMS/Website/CRM):
  ✗ Create any receipt
  ✗ Create any invoice
  ✗ Post any journal
  ✗ Mark funds as cleared
  ✗ Modify posted accounting

REMS CAN ONLY:
  ○ Submit payment evidence
  ○ Request schedule changes
  ○ Request refunds
  ○ Query financial status
```

### 2. Double-Entry Enforcement

```python
class JournalEngine:
    """
    Enforces double-entry accounting at journal and batch level.
    Rejects any unbalanced posting.
    """
    
    def validate_journal(self, journal):
        # Rule 1: Journal must balance
        total_debit = sum(line.debit for line in journal.lines)
        total_credit = sum(line.credit for line in journal.lines)
        
        if abs(total_debit - total_credit) > Decimal("0.01"):
            raise JournalBalanceError(
                f"Journal {journal.id} does not balance: "
                f"DR {total_debit} != CR {total_credit}"
            )
        
        # Rule 2: Each line must be single-sided
        for line in journal.lines:
            if line.debit > 0 and line.credit > 0:
                raise InvalidJournalLineError(
                    f"Line {line.id} has both debit and credit"
                )
        
        # Rule 3: Account type rules
        for line in journal.lines:
            self._validate_account_type_rules(line)
        
        # Rule 4: Posting profile compliance
        self._validate_posting_profile(journal)
        
        return True
    
    def validate_batch(self, batch):
        # Batch-level balance check
        batch_debit = Decimal("0")
        batch_credit = Decimal("0")
        
        for journal in batch.journals:
            self.validate_journal(journal)
            batch_debit += journal.total_debit
            batch_credit += journal.total_credit
        
        if abs(batch_debit - batch_credit) > Decimal("0.01"):
            raise BatchBalanceError(
                f"Batch {batch.id} does not balance"
            )
        
        return True
```

### 3. Immutability and Corrections

```
POSTED RECORDS ARE IMMUTABLE

After posting:
  • JournalEntry → Immutable
  • JournalLine → Immutable
  • Receipt → Immutable
  • SubledgerEntry → Immutable

To correct an error:
  1. Create REVERSAL entry
     - Links to original entry
     - Opposite debit/credit amounts
     - Requires: reason_code, evidence, approval
  
  2. Create ADJUSTING entry
     - Corrected amounts
     - Links to reversal
     - Requires: reason_code, evidence, approval
  
  3. Audit trail captures:
     - Who requested correction
     - Who approved correction
     - Original values
     - Reason and evidence
```

### 4. Period Controls

```
Period Lifecycle:

┌─────────────────────────────────────────────────────────────┐
│ Status: FUTURE                                               │
│ • Not yet started                                           │
│ • No postings allowed                                       │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼ (Auto on period start date)
┌─────────────────────────────────────────────────────────────┐
│ Status: OPEN                                                 │
│ • Normal postings allowed                                   │
│ • Any Finance user with permissions                         │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼ (Checklist complete + FM approval)
┌─────────────────────────────────────────────────────────────┐
│ Status: SOFT_CLOSE                                           │
│ • Adjustments require override approval                     │
│ • Reconciliations can continue                              │
│ • Dual control for any posting                              │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼ (CFO approval)
┌─────────────────────────────────────────────────────────────┐
│ Status: HARD_CLOSE                                           │
│ • NO postings permitted                                     │
│ • Exception: Audit adjustment (CEO + CFO)                   │
│ • Period is finalized                                       │
└─────────────────────────────────────────────────────────────┘
                           │
                           ▼ (After annual audit)
┌─────────────────────────────────────────────────────────────┐
│ Status: LOCKED                                               │
│ • Archived                                                  │
│ • Read-only                                                 │
│ • Policy versions frozen                                    │
└─────────────────────────────────────────────────────────────┘
```

### 5. Unique References and Anti-Duplication

```sql
-- Unique constraint enforcement
ALTER TABLE afms_receipts ADD CONSTRAINT 
    uq_receipt_id UNIQUE (receipt_id);

ALTER TABLE afms_statement_lines ADD CONSTRAINT 
    uq_provider_txn UNIQUE (cashbook_id, provider_txn_id);

ALTER TABLE afms_statement_lines ADD CONSTRAINT 
    uq_mpesa_receipt UNIQUE (mpesa_receipt_number) 
    WHERE mpesa_receipt_number IS NOT NULL;

ALTER TABLE afms_statement_lines ADD CONSTRAINT 
    uq_statement_hash UNIQUE (cashbook_id, statement_line_hash);

-- Idempotency key tracking
CREATE TABLE afms_idempotency_keys (
    key_hash VARCHAR(64) PRIMARY KEY,
    original_request_id UUID NOT NULL,
    response_data JSONB NOT NULL,
    created_at TIMESTAMP NOT NULL,
    expires_at TIMESTAMP NOT NULL
);

CREATE INDEX idx_idempotency_expires ON afms_idempotency_keys(expires_at);
```

---

## Revenue Leakage Prevention Controls

### Control 1: Deal Coverage

```python
class DealCoverageControl:
    """
    Verifies every Deal has complete financial coverage.
    """
    
    def validate_deal_coverage(self, deal_id: str) -> ControlResult:
        results = []
        
        # Check 1: Deal has a payment schedule
        schedule = PaymentSchedule.objects.filter(deal_id=deal_id).first()
        if not schedule:
            results.append(ControlFailure(
                control="DEAL_HAS_SCHEDULE",
                deal_id=deal_id,
                message="Deal has no payment schedule"
            ))
            return ControlResult(passed=False, failures=results)
        
        # Check 2: Every schedule line has valid status
        for line in schedule.lines.all():
            status = self._get_line_status(line)
            
            if status not in ['cleared', 'waived', 'written_off', 'arrears']:
                results.append(ControlFailure(
                    control="SCHEDULE_LINE_COVERAGE",
                    deal_id=deal_id,
                    line_id=str(line.id),
                    message=f"Line {line.line_number} has invalid status: {status}"
                ))
        
        return ControlResult(
            passed=len(results) == 0,
            failures=results
        )
    
    def _get_line_status(self, line) -> str:
        if line.receipt_id and line.is_cleared:
            return 'cleared'
        if line.waiver_id:
            return 'waived'
        if line.write_off_id:
            return 'written_off'
        if line.is_overdue:
            return 'arrears'
        if line.due_date > date.today():
            return 'future'  # Not yet due
        return 'uncovered'  # PROBLEM!
```

### Control 2: Cash-to-Receipt

```python
class CashToReceiptControl:
    """
    Verifies every cleared inbound transaction is matched.
    """
    
    SLA_HOURS = 48  # Resolution SLA
    
    def validate_cash_coverage(self, cashbook_id: str, as_of: datetime) -> ControlResult:
        results = []
        
        # Get all cleared transactions
        transactions = StatementLine.objects.filter(
            cashbook_id=cashbook_id,
            status='pending',
            transaction_date__lt=as_of
        )
        
        for txn in transactions:
            age_hours = (as_of - txn.imported_at).total_seconds() / 3600
            
            if age_hours > self.SLA_HOURS:
                results.append(ControlFailure(
                    control="CASH_TO_RECEIPT_SLA",
                    transaction_id=str(txn.id),
                    age_hours=age_hours,
                    amount=str(txn.amount),
                    message=f"Transaction unmatched for {age_hours:.1f} hours"
                ))
        
        # Check unapplied cash items
        unapplied = UnappliedCash.objects.filter(
            cashbook_id=cashbook_id,
            status='pending',
            created_at__lt=as_of - timedelta(hours=self.SLA_HOURS)
        )
        
        for item in unapplied:
            results.append(ControlFailure(
                control="UNAPPLIED_CASH_SLA",
                item_id=str(item.id),
                amount=str(item.amount),
                message=f"Unapplied cash exceeds {self.SLA_HOURS}h SLA"
            ))
        
        return ControlResult(
            passed=len(results) == 0,
            failures=results
        )
```

### Control 3: Receipt-to-Journal

```python
class ReceiptToJournalControl:
    """
    Verifies every receipt produces expected journal postings.
    """
    
    def validate_receipt_journals(self, receipt_id: str) -> ControlResult:
        results = []
        
        receipt = Receipt.objects.get(id=receipt_id)
        
        # Check 1: Journal entry exists
        if not receipt.journal_entry_id:
            results.append(ControlFailure(
                control="RECEIPT_HAS_JOURNAL",
                receipt_id=receipt_id,
                message="Receipt has no journal entry"
            ))
            return ControlResult(passed=False, failures=results)
        
        journal = JournalEntry.objects.get(id=receipt.journal_entry_id)
        
        # Check 2: Journal is posted
        if journal.status != 'posted':
            results.append(ControlFailure(
                control="RECEIPT_JOURNAL_POSTED",
                receipt_id=receipt_id,
                journal_id=str(journal.id),
                message=f"Journal is not posted: {journal.status}"
            ))
        
        # Check 3: Subledger entry exists
        subledger_entry = SubledgerEntry.objects.filter(
            source_document_id=receipt.id,
            source_document_type='receipt'
        ).first()
        
        if not subledger_entry:
            results.append(ControlFailure(
                control="RECEIPT_SUBLEDGER_ENTRY",
                receipt_id=receipt_id,
                message="Receipt has no subledger entry"
            ))
        
        # Check 4: Amounts match
        if subledger_entry and subledger_entry.credit_amount != receipt.amount:
            results.append(ControlFailure(
                control="RECEIPT_AMOUNT_MATCH",
                receipt_id=receipt_id,
                receipt_amount=str(receipt.amount),
                subledger_amount=str(subledger_entry.credit_amount),
                message="Receipt and subledger amounts do not match"
            ))
        
        return ControlResult(
            passed=len(results) == 0,
            failures=results
        )
```

### Control 4: Inventory Milestone

```python
class InventoryMilestoneControl:
    """
    Ensures plot status changes only after AFMS confirmation.
    """
    
    REQUIRED_EVENTS = {
        'reserved': 'ClearedDepositConfirmed',
        'sold_complete': 'ClearedFinalPaymentConfirmed',
    }
    
    def validate_status_change(
        self, 
        plot_id: str, 
        new_status: str
    ) -> ControlResult:
        
        if new_status not in self.REQUIRED_EVENTS:
            return ControlResult(passed=True)  # No gate for this status
        
        required_event = self.REQUIRED_EVENTS[new_status]
        
        # Check for AFMS event
        event = AFMSEvent.objects.filter(
            event_type=required_event,
            plot_id=plot_id,
            status='confirmed'
        ).order_by('-occurred_at').first()
        
        if not event:
            return ControlResult(
                passed=False,
                failures=[ControlFailure(
                    control="INVENTORY_MILESTONE_GATE",
                    plot_id=plot_id,
                    required_event=required_event,
                    new_status=new_status,
                    message=f"Cannot change to {new_status} without {required_event}"
                )]
            )
        
        # Verify funds are actually cleared
        deal = Deal.objects.filter(plot_id=plot_id).first()
        if not self._verify_cleared_funds(deal, new_status):
            return ControlResult(
                passed=False,
                failures=[ControlFailure(
                    control="INVENTORY_FUNDS_CLEARED",
                    plot_id=plot_id,
                    message="Funds not verified as cleared"
                )]
            )
        
        return ControlResult(passed=True)
```

### Control 5: Transfer Derecognition

```python
class TransferDerecognitionControl:
    """
    Controls inventory derecognition on ownership transfer.
    """
    
    def validate_transfer_derecognition(
        self, 
        deal_id: str,
        document_pack_id: str
    ) -> ControlResult:
        results = []
        
        deal = Deal.objects.get(id=deal_id)
        pack = DocumentPack.objects.get(id=document_pack_id)
        
        # Check 1: Legal has marked transfer complete
        if pack.status != 'complete':
            results.append(ControlFailure(
                control="TRANSFER_LEGAL_COMPLETE",
                deal_id=deal_id,
                pack_status=pack.status,
                message="Document pack not complete"
            ))
        
        # Check 2: AFMS has confirmed cleared funds
        cleared_event = AFMSEvent.objects.filter(
            event_type='ClearedFinalPaymentConfirmed',
            deal_id=deal_id
        ).exists()
        
        if not cleared_event:
            results.append(ControlFailure(
                control="TRANSFER_FUNDS_CONFIRMED",
                deal_id=deal_id,
                message="AFMS has not confirmed final payment"
            ))
        
        # Check 3: No outstanding balance
        outstanding = self._calculate_outstanding(deal)
        if outstanding > Decimal("0"):
            results.append(ControlFailure(
                control="TRANSFER_ZERO_BALANCE",
                deal_id=deal_id,
                outstanding=str(outstanding),
                message=f"Outstanding balance: {outstanding}"
            ))
        
        if results:
            return ControlResult(passed=False, failures=results)
        
        # All checks passed - post derecognition
        self._post_derecognition_journal(deal, pack)
        
        # Lock the transaction pack
        pack.locked = True
        pack.locked_at = timezone.now()
        pack.save()
        
        return ControlResult(passed=True)
```

---

## Control Matrix

| Risk | Control | Alert | Audit Artifact |
|------|---------|-------|----------------|
| Deal without schedule | Deal Coverage Control | Daily report | Coverage validation log |
| Uncovered schedule line | Schedule Line Coverage | Immediate | Line status audit |
| Unmatched cash > 48h | Cash-to-Receipt SLA | Escalation | Exception queue entry |
| Unapplied cash aged | Unapplied Cash SLA | Daily report | Resolution timeline |
| Receipt without journal | Receipt-to-Journal | Post-receipt | Journal linkage log |
| Amount mismatch | Receipt Amount Match | Immediate | Variance investigation |
| Premature status change | Inventory Milestone Gate | Block action | Gate validation log |
| Funds not cleared | Funds Cleared Check | Block action | Clearance verification |
| Incomplete transfer | Transfer Derecognition | Block action | Transfer checklist |
| Duplicate transaction | Duplicate Detection | Exception queue | Duplicate audit |
| Unbalanced journal | Journal Balance Check | Reject posting | Balance validation |
| Period violation | Period Status Check | Reject/Override | Override audit |
| Unauthorized posting | RBAC Check | Reject action | Access audit |
| High-value unreviewed | Value Threshold Check | Approval queue | Approval audit |
| Reconciliation incomplete | Daily Completeness | EOD alert | Reconciliation status |
| Settlement mismatch | Settlement Validation | Exception queue | Variance analysis |

---

## Performance Optimizations

### Ledger Schema Design

```sql
-- Partitioned journal tables for high throughput
CREATE TABLE afms_journal_entries (
    id UUID NOT NULL,
    entry_number VARCHAR(50) NOT NULL,
    posting_date DATE NOT NULL,
    accounting_period VARCHAR(7) NOT NULL,
    company_id UUID NOT NULL,
    journal_type VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL,
    total_debit DECIMAL(18,2) NOT NULL,
    total_credit DECIMAL(18,2) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    posted_at TIMESTAMP,
    -- ... other fields
    PRIMARY KEY (id, posting_date)
) PARTITION BY RANGE (posting_date);

-- Create monthly partitions
CREATE TABLE afms_journal_entries_2025_01 
    PARTITION OF afms_journal_entries
    FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');

CREATE TABLE afms_journal_entries_2025_02 
    PARTITION OF afms_journal_entries
    FOR VALUES FROM ('2025-02-01') TO ('2025-03-01');

-- Optimized indexes
CREATE INDEX idx_journal_period ON afms_journal_entries(accounting_period);
CREATE INDEX idx_journal_company ON afms_journal_entries(company_id, posting_date);
CREATE INDEX idx_journal_status ON afms_journal_entries(status) WHERE status != 'posted';

-- Pre-aggregated balances for fast reporting
CREATE TABLE afms_period_balances (
    id UUID PRIMARY KEY,
    accounting_period VARCHAR(7) NOT NULL,
    account_id UUID NOT NULL,
    company_id UUID NOT NULL,
    project_id UUID,
    county_id UUID,
    opening_debit DECIMAL(18,2) DEFAULT 0,
    opening_credit DECIMAL(18,2) DEFAULT 0,
    period_debit DECIMAL(18,2) DEFAULT 0,
    period_credit DECIMAL(18,2) DEFAULT 0,
    closing_debit DECIMAL(18,2) DEFAULT 0,
    closing_credit DECIMAL(18,2) DEFAULT 0,
    last_updated TIMESTAMP NOT NULL,
    UNIQUE(accounting_period, account_id, company_id, project_id, county_id)
);

CREATE INDEX idx_balance_period ON afms_period_balances(accounting_period);
CREATE INDEX idx_balance_account ON afms_period_balances(account_id);
```

### Async Processing

```python
# Celery tasks for heavy operations
@shared_task(bind=True, max_retries=3)
def generate_customer_statements(self, period: str, batch_size: int = 100):
    """Generate statements asynchronously in batches."""
    customers = SubledgerAccount.objects.filter(
        party_type='customer',
        is_active=True
    ).values_list('id', flat=True)
    
    for i in range(0, len(customers), batch_size):
        batch = customers[i:i+batch_size]
        generate_statement_batch.delay(list(batch), period)


@shared_task(bind=True, max_retries=3, acks_late=True)
def generate_statement_batch(self, customer_ids: list, period: str):
    """Process a batch of statements with idempotency."""
    for customer_id in customer_ids:
        try:
            generate_single_statement(customer_id, period)
        except Exception as e:
            # Route to DLQ after retries exhausted
            if self.request.retries >= self.max_retries:
                route_to_dlq(
                    task='generate_statement',
                    customer_id=customer_id,
                    error=str(e)
                )
            else:
                raise self.retry(exc=e, countdown=60 * (2 ** self.request.retries))
```

### Caching Strategy

```python
class TrialBalanceCache:
    """Cache trial balance with event-based invalidation."""
    
    CACHE_TTL = 3600  # 1 hour
    
    def get_trial_balance(self, period: str, force_refresh: bool = False):
        cache_key = f"trial_balance:{period}"
        
        if not force_refresh:
            cached = cache.get(cache_key)
            if cached:
                return cached
        
        # Calculate from database
        result = self._calculate_trial_balance(period)
        
        # Cache with TTL
        cache.set(cache_key, result, self.CACHE_TTL)
        
        return result
    
    def invalidate_for_posting(self, journal):
        """Invalidate cache when new journal is posted."""
        cache_key = f"trial_balance:{journal.accounting_period}"
        cache.delete(cache_key)
        
        # Also invalidate dependent reports
        cache.delete(f"balance_sheet:{journal.accounting_period}")
        cache.delete(f"income_statement:{journal.accounting_period}")
```

---

## Integration Event Contracts

### Upstream (REMS → AFMS)

| Event | Payload | Idempotency Key |
|-------|---------|-----------------|
| PaymentScheduleRequested | deal_id, customer_id, terms | deal_id |
| PaymentPlanExceptionRequested | schedule_id, exception_type, details | schedule_id + timestamp |
| PaymentClaimSubmitted | deal_id, amount, evidence[] | claim_id |
| RefundRequested | deal_id, amount, reason, evidence[] | refund_request_id |
| CommissionRequestPrepared | employee_id, period, deal_ids[] | employee_id + period |
| TransferReadyForFinanceCheck | deal_id, document_pack_id | deal_id |

### Downstream (AFMS → REMS)

| Event | Payload | Triggers |
|-------|---------|----------|
| ReceiptPosted | receipt_id, deal_id, amount, journal_id | Receipt created |
| ClearedDepositConfirmed | deal_id, plot_id, amount, receipt_id | Deposit cleared |
| ClearedInstallmentConfirmed | deal_id, installment_number, receipt_id | Installment cleared |
| ClearedFinalPaymentConfirmed | deal_id, plot_id, total_paid | Final payment |
| ArrearsStateChanged | deal_id, status, days_overdue, amount | Arrears status change |
| RefundPosted | deal_id, refund_id, amount, journal_id | Refund processed |
| ReversalPosted | original_entry_id, reversal_id, reason | Reversal posted |
| PeriodClosed | period, status, closed_by | Period closed |

---

This architecture ensures comprehensive financial integrity through multiple layers of controls, preventing revenue leakage while maintaining high performance and full auditability.









