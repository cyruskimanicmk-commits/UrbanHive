# AFMS RBAC Matrix and Approval Framework

## Role Definitions

### Finance Roles

| Role | Code | Description | Level |
|------|------|-------------|-------|
| Finance Officer | `FIN_OFFICER` | Day-to-day transaction processing | L1 |
| Senior Accountant | `SR_ACCOUNTANT` | Journal review, subledger management | L2 |
| Finance Manager | `FIN_MANAGER` | Approvals, reconciliation oversight | L3 |
| Finance Controller | `FIN_CONTROLLER` | Period close, policy exceptions | L4 |
| CFO | `CFO` | Final authority, dual control approver | L5 |

### Operations Roles (Limited Finance Access)

| Role | Code | Finance Access |
|------|------|----------------|
| Sales Agent | `SALES_AGENT` | View own commission accruals |
| Sales Manager | `SALES_MGR` | View team commission, request refunds |
| Operations Manager | `OPS_MGR` | View reports, request financial checks |
| Customer Service | `CUST_SVC` | Initiate refund requests |

### System Roles

| Role | Code | Purpose |
|------|------|---------|
| Admin 1 | `ADMIN_1` | First dual-control approver |
| Admin 2 | `ADMIN_2` | Second dual-control approver |
| Integration Service | `INT_SVC` | System-to-system operations |
| AI Assistant | `AI_ASSIST` | Query-only, no write access |

---

## Permission Matrix

### Journals & Posting

| Permission | FIN_OFFICER | SR_ACCOUNTANT | FIN_MANAGER | FIN_CONTROLLER | CFO |
|------------|:-----------:|:-------------:|:-----------:|:--------------:|:---:|
| Create Draft Journal | ✓ | ✓ | ✓ | ✓ | ✓ |
| Post Standard Journal | ✗ | ✓ | ✓ | ✓ | ✓ |
| Post High-Value Journal (>500K) | ✗ | ✗ | ✓ | ✓ | ✓ |
| Reverse Posted Journal | ✗ | ✗ | ✓ | ✓ | ✓ |
| Post to Soft-Closed Period | ✗ | ✗ | ✗ | ✓ | ✓ |
| Post to Hard-Closed Period | ✗ | ✗ | ✗ | Dual | Dual |
| Delete Draft Journal | ✓ | ✓ | ✓ | ✓ | ✓ |

### Receipts & Payments

| Permission | FIN_OFFICER | SR_ACCOUNTANT | FIN_MANAGER | FIN_CONTROLLER | CFO |
|------------|:-----------:|:-------------:|:-----------:|:--------------:|:---:|
| Create Receipt | ✓ | ✓ | ✓ | ✓ | ✓ |
| Post Receipt | ✓ | ✓ | ✓ | ✓ | ✓ |
| Reverse Receipt | ✗ | ✗ | ✓ | ✓ | ✓ |
| Process Refund (<100K) | ✗ | ✓ | ✓ | ✓ | ✓ |
| Process Refund (100K-500K) | ✗ | ✗ | ✓ | ✓ | ✓ |
| Process Refund (>500K) | ✗ | ✗ | ✗ | Dual | Dual |
| Write-Off (<100K) | ✗ | ✗ | ✓ | ✓ | ✓ |
| Write-Off (>100K) | ✗ | ✗ | ✗ | Dual | Dual |

### Reconciliation

| Permission | FIN_OFFICER | SR_ACCOUNTANT | FIN_MANAGER | FIN_CONTROLLER | CFO |
|------------|:-----------:|:-------------:|:-----------:|:--------------:|:---:|
| Import Statements | ✓ | ✓ | ✓ | ✓ | ✓ |
| Auto-Match (System) | Auto | Auto | Auto | Auto | Auto |
| Approve Standard Match | ✓ | ✓ | ✓ | ✓ | ✓ |
| Approve Exception Match | ✗ | ✓ | ✓ | ✓ | ✓ |
| Approve High-Value Match | ✗ | ✗ | ✓ | ✓ | ✓ |
| Reallocate Payments | ✗ | ✗ | ✓ | ✓ | ✓ |
| Approve Reallocation | ✗ | ✗ | ✗ | ✓ | ✓ |
| Complete Bank Reconciliation | ✗ | ✓ | ✓ | ✓ | ✓ |
| Approve Bank Reconciliation | ✗ | ✗ | ✓ | ✓ | ✓ |

### Period Controls

| Permission | FIN_OFFICER | SR_ACCOUNTANT | FIN_MANAGER | FIN_CONTROLLER | CFO |
|------------|:-----------:|:-------------:|:-----------:|:--------------:|:---:|
| Open Period | ✗ | ✗ | ✗ | ✓ | ✓ |
| Complete Close Checklist | ✓ | ✓ | ✓ | ✓ | ✓ |
| Initiate Soft Close | ✗ | ✓ | ✓ | ✓ | ✓ |
| Approve Soft Close | ✗ | ✗ | ✓ | ✓ | ✓ |
| Initiate Hard Close | ✗ | ✗ | ✗ | ✓ | ✓ |
| Approve Hard Close | ✗ | ✗ | ✗ | ✗ | ✓ |
| Request Period Override | ✓ | ✓ | ✓ | ✓ | ✓ |
| Approve Period Override (1st) | ✗ | ✗ | ✓ | ✓ | ✓ |
| Approve Period Override (2nd) | ✗ | ✗ | ✗ | ✓ | ✓ |

### Subledgers

| Permission | FIN_OFFICER | SR_ACCOUNTANT | FIN_MANAGER | FIN_CONTROLLER | CFO |
|------------|:-----------:|:-------------:|:-----------:|:--------------:|:---:|
| View Customer Subledger | ✓ | ✓ | ✓ | ✓ | ✓ |
| Create Subledger Entry | ✓ | ✓ | ✓ | ✓ | ✓ |
| Post Subledger Entry | ✓ | ✓ | ✓ | ✓ | ✓ |
| Reverse Subledger Entry | ✗ | ✓ | ✓ | ✓ | ✓ |
| Generate Customer Statement | ✓ | ✓ | ✓ | ✓ | ✓ |
| Subledger to GL Reconciliation | ✗ | ✓ | ✓ | ✓ | ✓ |

### Procurement

| Permission | FIN_OFFICER | SR_ACCOUNTANT | FIN_MANAGER | FIN_CONTROLLER | CFO |
|------------|:-----------:|:-------------:|:-----------:|:--------------:|:---:|
| Create Purchase Request | Any | Any | Any | Any | Any |
| Approve Purchase Request | ✗ | ✗ | ✓ | ✓ | ✓ |
| Create Purchase Order | ✓ | ✓ | ✓ | ✓ | ✓ |
| Approve Purchase Order | ✗ | ✗ | ✓ | ✓ | ✓ |
| Create GRN | Warehouse | Warehouse | Warehouse | - | - |
| Create Supplier Invoice | ✓ | ✓ | ✓ | ✓ | ✓ |
| Approve Supplier Invoice | ✗ | ✗ | ✓ | ✓ | ✓ |
| Create Payment Voucher | ✓ | ✓ | ✓ | ✓ | ✓ |
| Approve Payment Voucher | ✗ | ✗ | ✓ | ✓ | ✓ |
| Execute Payment | ✗ | ✗ | Treasury | Treasury | ✓ |

### Commissions

| Permission | FIN_OFFICER | SR_ACCOUNTANT | FIN_MANAGER | FIN_CONTROLLER | CFO |
|------------|:-----------:|:-------------:|:-----------:|:--------------:|:---:|
| View Own Commission | Agent | Agent | Agent | Agent | Agent |
| Run Commission Calculation | ✗ | ✓ | ✓ | ✓ | ✓ |
| Approve Commission | ✗ | ✗ | ✓ | ✓ | ✓ |
| Apply Clawback | ✗ | ✗ | ✓ | ✓ | ✓ |
| Post Commission Accrual | ✗ | ✓ | ✓ | ✓ | ✓ |
| Process Commission Payment | ✗ | ✗ | ✓ | ✓ | ✓ |

### Payroll

| Permission | FIN_OFFICER | SR_ACCOUNTANT | FIN_MANAGER | FIN_CONTROLLER | CFO |
|------------|:-----------:|:-------------:|:-----------:|:--------------:|:---:|
| View Payroll Data | ✗ | ✗ | HR/Payroll | HR/Payroll | ✓ |
| Create Payroll Entry | ✗ | ✗ | Payroll | Payroll | - |
| Approve Payroll | ✗ | ✗ | ✗ | ✓ | ✓ |
| Post Payroll Journal | ✗ | ✗ | ✗ | ✓ | ✓ |
| Process Statutory Remittance | ✗ | ✗ | ✓ | ✓ | ✓ |
| Approve Statutory Remittance | ✗ | ✗ | ✗ | ✓ | ✓ |

### Reports

| Permission | FIN_OFFICER | SR_ACCOUNTANT | FIN_MANAGER | FIN_CONTROLLER | CFO |
|------------|:-----------:|:-------------:|:-----------:|:--------------:|:---:|
| View Trial Balance | ✓ | ✓ | ✓ | ✓ | ✓ |
| View General Ledger | ✓ | ✓ | ✓ | ✓ | ✓ |
| View Aged Receivables | ✓ | ✓ | ✓ | ✓ | ✓ |
| View Cash Flow | ✗ | ✓ | ✓ | ✓ | ✓ |
| View Profitability | ✗ | ✗ | ✓ | ✓ | ✓ |
| Export Financial Data | ✗ | ✓ | ✓ | ✓ | ✓ |
| View Tax Reports | ✗ | ✓ | ✓ | ✓ | ✓ |
| Export Tax Data | ✗ | ✗ | ✓ | ✓ | ✓ |

---

## Segregation of Duties Rules

### Rule 1: Creator Cannot Approve
```
RULE: segregation_creator_approver
CONDITION: action.creator_id == action.approver_id
RESULT: DENY
MESSAGE: "Creator cannot approve their own {action_type}"
APPLIES_TO: [
  PurchaseRequest,
  PurchaseOrder,
  PaymentVoucher,
  RefundRequest,
  PeriodOverrideRequest,
  WriteOffRequest
]
```

### Rule 2: Sequential Approval Separation
```
RULE: segregation_dual_approval
CONDITION: action.first_approver_id == action.second_approver_id
RESULT: DENY
MESSAGE: "Dual control requires different approvers"
APPLIES_TO: [
  HighValueRefund,
  HighValueWriteOff,
  HardClosePeriod,
  ConnectorCredentialChange
]
```

### Rule 3: Procurement Separation
```
RULE: segregation_procurement_receipt
CONDITION: grn.receiver_id IN purchase_order.creators
RESULT: DENY
MESSAGE: "Procurement staff cannot receive goods they ordered"
```

### Rule 4: Payment Separation
```
RULE: segregation_invoice_payment
CONDITION: payment_voucher.creator_id == payment_voucher.payment_executor_id
RESULT: DENY (if amount > threshold)
MESSAGE: "Invoice creator cannot execute high-value payment"
```

---

## Dual Control Actions (Admin 1 + Admin 2)

These actions require approval from two different administrators:

| Action | First Approver | Second Approver | Step-Up Auth |
|--------|---------------|-----------------|--------------|
| Connector Credential Update | FIN_CONTROLLER+ | CFO | Required |
| Token Rotation | ADMIN_1 | ADMIN_2 | Required |
| Period Override (Hard Close) | FIN_CONTROLLER | CFO | Required |
| Refund > KES 500,000 | FIN_MANAGER | FIN_CONTROLLER | Required |
| Write-Off > KES 100,000 | FIN_MANAGER | FIN_CONTROLLER | Required |
| Reconciliation Reallocation | SR_ACCOUNTANT | FIN_MANAGER | Optional |
| Chart of Accounts Change | FIN_CONTROLLER | CFO | Required |
| Commission Scheme Change | FIN_MANAGER | CFO | Required |

---

## Step-Up Authentication Requirements

Actions requiring additional authentication:

| Action Category | Method Options | Session Validity |
|-----------------|----------------|------------------|
| High-Value Refund | OTP, Hardware Key | 5 minutes |
| Period Override | Hardware Key, Biometric | 5 minutes |
| Write-Off Approval | OTP, Hardware Key | 5 minutes |
| Token Rotation | Hardware Key only | 1 minute |
| Manual Journal Post | OTP | 15 minutes |
| Credential Change | Hardware Key, Biometric | 1 minute |

---

## Approval Workflow Definitions

### Standard Approval (Single Approver)

```yaml
workflow: standard_approval
applies_to:
  - invoice_under_threshold
  - receipt_posting
  - standard_journal
  
steps:
  - name: submit
    actor: initiator
    next: approve
    
  - name: approve
    actor: approver (min_level: L3)
    conditions:
      - approver != initiator
    next: complete
    
  - name: complete
    action: execute_transaction
```

### Dual Control Approval

```yaml
workflow: dual_control_approval
applies_to:
  - high_value_refund
  - period_override
  - write_off_high_value
  
steps:
  - name: submit
    actor: initiator
    next: first_approval
    
  - name: first_approval
    actor: first_approver (min_level: L3)
    conditions:
      - first_approver != initiator
    actions:
      - require_step_up_auth
    next: second_approval
    
  - name: second_approval
    actor: second_approver (min_level: L4)
    conditions:
      - second_approver != initiator
      - second_approver != first_approver
    actions:
      - require_step_up_auth
    next: complete
    
  - name: complete
    action: execute_transaction
    notifications:
      - notify_audit
      - notify_compliance
```

### Escalation Workflow

```yaml
workflow: escalation
triggers:
  - approval_pending > 24_hours
  - high_priority_request
  
steps:
  - name: escalate
    action: notify_next_level
    conditions:
      - current_approver.pending_time > 24h
    
  - name: auto_escalate_48h
    action: escalate_to_cfo
    conditions:
      - total_pending_time > 48h
```

---

## Document Pack Integration

### Financial Artifact Links

Every document pack must include references to financial artifacts:

```yaml
document_pack_finance_links:
  reservation_pack:
    required:
      - deposit_receipt_id
      - payment_schedule_id
    optional:
      - initial_invoice_id
      
  contracting_pack:
    required:
      - contract_invoice_id
      - payment_schedule_id
    optional:
      - deposit_receipt_id
      
  payment_pack:
    required:
      - receipt_ids[]
      - payment_schedule_id
    optional:
      - credit_note_ids[]
      
  transfer_pack:
    required:
      - final_payment_receipt_id
      - cost_of_sales_journal_id
      - revenue_journal_id
      - stamp_duty_receipt
    optional:
      - refund_ids[]
```

### Completeness Gates

```python
def validate_transfer_pack_finance_completeness(pack):
    """
    Validate all financial requirements for transfer.
    """
    errors = []
    
    # Check payment completion
    if not pack.deal.is_fully_paid:
        errors.append("Deal is not fully paid")
    
    # Check final receipt exists
    if not pack.final_payment_receipt_id:
        errors.append("Final payment receipt not attached")
    
    # Check cost of sales posted
    if not pack.cost_of_sales_journal_id:
        errors.append("Cost of sales journal not posted")
    
    # Check stamp duty
    if pack.deal.requires_stamp_duty and not pack.stamp_duty_receipt:
        errors.append("Stamp duty receipt not attached")
    
    return len(errors) == 0, errors
```

---

## AI Access Boundaries

### Permitted AI Actions (Query Only)

| Data Category | AI Can Query | AI Can Modify |
|---------------|:------------:|:-------------:|
| Trial Balance | ✓ | ✗ |
| Customer Statements | ✓ (scoped) | ✗ |
| Aged Receivables | ✓ | ✗ |
| Commission Summary | ✓ (own data) | ✗ |
| Reconciliation Status | ✓ | ✗ |
| Report Exports | ✗ | ✗ |

### Prohibited AI Actions (Require Human)

- Post any journal entry
- Approve any transaction
- Execute any payment
- Modify any posted record
- Access raw bank statements
- Export sensitive financial data
- Change any configuration

### AI Suggestion Workflow

```yaml
ai_suggestion_workflow:
  reconciliation_suggestions:
    ai_action: propose_matches
    human_action: approve_or_reject
    audit: log_ai_suggestion
    
  collection_reminders:
    ai_action: draft_message
    human_action: review_and_send
    audit: log_message_sent
    
  report_queries:
    ai_action: execute_query
    human_action: none (read-only)
    audit: log_query
```

---

## Audit Requirements

### Logged Events

All the following events are logged immutably:

1. **Authentication**: Login, logout, step-up auth, failed attempts
2. **Authorization**: Permission checks, denials, escalations
3. **Data Access**: Queries, exports, report generation
4. **Modifications**: Creates, updates (with before/after)
5. **Approvals**: Requests, approvals, rejections
6. **System Events**: Period opens/closes, integrations, errors

### Audit Log Schema

```sql
CREATE TABLE afms_audit_log (
    id UUID PRIMARY KEY,
    event_timestamp TIMESTAMP NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    actor_id UUID NOT NULL,
    actor_type VARCHAR(50) NOT NULL,  -- user, system, ai
    actor_roles JSONB,
    resource_type VARCHAR(100),
    resource_id UUID,
    action VARCHAR(100) NOT NULL,
    action_result VARCHAR(20),  -- success, denied, error
    before_state JSONB,
    after_state JSONB,
    metadata JSONB,
    ip_address INET,
    user_agent TEXT,
    correlation_id UUID,
    
    -- Immutability
    created_at TIMESTAMP DEFAULT NOW(),
    hash_chain VARCHAR(64)  -- SHA-256 of previous + current
);

-- No UPDATE or DELETE triggers allowed
```

### Retention Policy

| Data Category | Hot Storage | Cold Storage | Total Retention |
|---------------|-------------|--------------|-----------------|
| Authentication Logs | 90 days | 2 years | 7 years |
| Financial Transactions | 2 years | 5 years | 7 years |
| Approval Logs | 2 years | 5 years | 7 years |
| Period Close Records | Permanent | - | Permanent |
| AI Query Logs | 30 days | 1 year | 2 years |

---

This RBAC matrix ensures proper separation of duties, multi-level approval workflows, and comprehensive audit trails for all financial operations in AFMS.









