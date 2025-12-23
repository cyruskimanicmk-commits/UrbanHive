# Power BI Event to Table Mappings
## Canonical Events → Analytics Store Materialization

This document defines how canonical events from REMS and AFMS are transformed and materialized into the Analytics Store star schema.

---

## Event Processing Pipeline

```
Canonical Event (Event Bus)
    ↓
Event Validation (Schema, Idempotency)
    ↓
Transformation (Event → Star Schema)
    ↓
Materialization (Upsert to Analytics Store)
    ↓
Quality Validation
    ↓
Refresh Trigger (if quality passes)
```

---

## REMS Events → Table Mappings

### LeadCreated → fact_leads

**Event Schema:**
```json
{
  "eventType": "LeadCreated",
  "aggregateId": "lead-uuid",
  "data": {
    "leadId": "uuid",
    "customerId": "uuid",
    "listingId": "uuid",
    "source": "website",
    "campaignId": "uuid",
    "qualificationScore": 75,
    "status": "New"
  }
}
```

**Transformation:**
- Extract `leadId`, `customerId`, `listingId`, `campaignId`
- Lookup dimension keys: `customer_key`, `listing_key`, `campaign_key`
- Extract `date_key` from `emittedAt`
- Set `status = 'New'`, `converted_to_deal = false`
- Generate `deep_link_url = https://rems.urbanhive.com/leads/{leadId}`
- Store `correlation_id = aggregateId`

**Upsert Logic:**
```sql
INSERT INTO fact_leads (
  lead_id, date_key, customer_key, listing_key, campaign_key,
  source, qualification_score, status, correlation_id, deep_link_url
) VALUES (...)
ON CONFLICT (lead_id) DO UPDATE SET
  status = EXCLUDED.status,
  updated_at = NOW();
```

---

### LeadQualified → fact_leads (Update)

**Event Schema:**
```json
{
  "eventType": "LeadQualified",
  "aggregateId": "lead-uuid",
  "data": {
    "leadId": "uuid",
    "qualificationScore": 85,
    "qualifiedAt": "2024-01-01T11:00:00Z"
  }
}
```

**Transformation:**
- Update existing `fact_leads` row by `lead_id`
- Set `status = 'Qualified'`, `qualification_score = data.qualificationScore`
- Update `updated_at = NOW()`

---

### LeadConverted → fact_leads + fact_deals

**Event Schema:**
```json
{
  "eventType": "LeadConverted",
  "aggregateId": "lead-uuid",
  "data": {
    "leadId": "uuid",
    "dealId": "uuid",
    "convertedAt": "2024-01-01T12:00:00Z"
  }
}
```

**Transformation:**
- Update `fact_leads`: `status = 'Converted'`, `converted_to_deal = true`, `deal_id = data.dealId`
- Create/update `fact_deals` row (see DealApproved mapping)

---

### ListingPublished → dim_listing (Update) + fact_inventory_movements

**Event Schema:**
```json
{
  "eventType": "ListingPublished",
  "aggregateId": "listing-uuid",
  "data": {
    "listingId": "uuid",
    "plotId": "uuid",
    "publishedAt": "2024-01-01T12:00:00Z",
    "publishedBy": "user-uuid"
  }
}
```

**Transformation:**
- Update `dim_listing`: `status = 'published'`, `published_at = data.publishedAt`
- Create `fact_inventory_movements` row:
  - `movement_type = 'Published'`
  - `from_state = 'draft'`
  - `to_state = 'published'`

---

### ListingReserved → fact_inventory_movements + fact_deals

**Event Schema:**
```json
{
  "eventType": "ListingReserved",
  "aggregateId": "listing-uuid",
  "data": {
    "listingId": "uuid",
    "plotId": "uuid",
    "dealId": "uuid",
    "reservedAt": "2024-01-01T13:00:00Z"
  }
}
```

**Transformation:**
- Create `fact_inventory_movements` row:
  - `movement_type = 'Reserved'`
  - `from_state = 'available'`
  - `to_state = 'reserved'`
- Update `fact_deals`: `status = 'active'` (if deal exists)

---

### ListingSold → fact_inventory_movements + fact_deals

**Event Schema:**
```json
{
  "eventType": "ListingSold",
  "aggregateId": "listing-uuid",
  "data": {
    "listingId": "uuid",
    "plotId": "uuid",
    "dealId": "uuid",
    "soldAt": "2024-01-02T10:00:00Z"
  }
}
```

**Transformation:**
- Create `fact_inventory_movements` row:
  - `movement_type = 'Sold'`
  - `from_state = 'reserved'`
  - `to_state = 'sold'`
- Update `fact_deals`: `status = 'completed'`

---

### DealApproved → fact_deals

**Event Schema:**
```json
{
  "eventType": "DealApproved",
  "aggregateId": "deal-uuid",
  "data": {
    "dealId": "uuid",
    "customerId": "uuid",
    "listingId": "uuid",
    "plotId": "uuid",
    "projectId": "uuid",
    "totalPriceKes": 5000000,
    "depositAmountKes": 500000,
    "status": "active",
    "salesStage": "negotiation",
    "employeeId": "uuid"
  }
}
```

**Transformation:**
- Lookup dimension keys: `customer_key`, `listing_key`, `plot_key`, `project_key`, `employee_key`
- Extract `date_key` from `emittedAt`
- Calculate `time_to_close_days` (if applicable)
- Generate `deep_link_url = https://rems.urbanhive.com/deals/{dealId}`

**Upsert Logic:**
```sql
INSERT INTO fact_deals (
  deal_id, date_key, customer_key, listing_key, plot_key, project_key,
  employee_key, deal_reference, total_price_kes, deposit_amount_kes,
  status, sales_stage, correlation_id, deep_link_url
) VALUES (...)
ON CONFLICT (deal_id) DO UPDATE SET
  status = EXCLUDED.status,
  sales_stage = EXCLUDED.sales_stage,
  updated_at = NOW();
```

---

### PlotStatusChanged → fact_inventory_movements

**Event Schema:**
```json
{
  "eventType": "PlotStatusChanged",
  "aggregateId": "plot-uuid",
  "data": {
    "plotId": "uuid",
    "fromState": "Surveyed",
    "toState": "ReadyForFinance",
    "changedAt": "2024-01-01T14:00:00Z"
  }
}
```

**Transformation:**
- Create `fact_inventory_movements` row:
  - `movement_type = 'StatusChange'`
  - `from_state = data.fromState`
  - `to_state = data.toState`

---

### ProjectClosed → dim_project (Update)

**Event Schema:**
```json
{
  "eventType": "ProjectClosed",
  "aggregateId": "project-uuid",
  "data": {
    "projectId": "uuid",
    "closedAt": "2024-01-03T15:00:00Z",
    "finalStatus": "completed"
  }
}
```

**Transformation:**
- Update `dim_project`: `lifecycle_state = 'Closed'`

---

## AFMS Events → Table Mappings

### PaymentReceived → fact_receipts

**Event Schema:**
```json
{
  "eventType": "PaymentReceived",
  "aggregateId": "receipt-uuid",
  "data": {
    "receiptId": "uuid",
    "dealId": "uuid",
    "customerId": "uuid",
    "amountKes": 500000,
    "paymentMethod": "mpesa",
    "mpesaReceiptNumber": "QK123456789",
    "receivedAt": "2024-01-01T14:00:00Z"
  }
}
```

**Transformation:**
- Lookup dimension keys: `deal_key`, `customer_key`, `project_key`
- Extract `date_key` from `receivedAt`
- Set `reconciled = false`
- Generate `deep_link_url = https://afms.urbanhive.com/receipts/{receiptId}`

**Upsert Logic:**
```sql
INSERT INTO fact_receipts (
  receipt_id, date_key, deal_key, customer_key, project_key,
  amount_kes, payment_method, mpesa_receipt_number,
  reconciled, correlation_id, deep_link_url
) VALUES (...)
ON CONFLICT (receipt_id) DO UPDATE SET
  amount_kes = EXCLUDED.amount_kes,
  updated_at = NOW();
```

---

### PaymentCleared → fact_receipts (Update) + fact_cleared_milestones

**Event Schema:**
```json
{
  "eventType": "PaymentCleared",
  "aggregateId": "receipt-uuid",
  "data": {
    "receiptId": "uuid",
    "dealId": "uuid",
    "amountKes": 500000,
    "clearedAt": "2024-01-01T15:00:00Z",
    "transactionReference": "TXN-789012"
  }
}
```

**Transformation:**
- Update `fact_receipts`: `reconciled = true`, `reconciled_at = data.clearedAt`
- Create `fact_cleared_milestones` row:
  - `milestone_type = 'Deposit'` (or determine from schedule)
  - `amount_kes = data.amountKes`
  - `cleared_at = data.clearedAt`

---

### ClearedDepositConfirmed → fact_cleared_milestones

**Event Schema:**
```json
{
  "eventType": "ClearedDepositConfirmed",
  "aggregateId": "deal-uuid",
  "data": {
    "dealId": "uuid",
    "receiptId": "uuid",
    "scheduleId": "uuid",
    "amount": 500000,
    "clearedAt": "2024-01-01T14:00:00Z",
    "transactionReference": "TXN-789012"
  }
}
```

**Transformation:**
- Lookup `deal_key` from `deal_id`
- Extract `date_key` from `clearedAt`
- Create `fact_cleared_milestones` row:
  - `milestone_type = 'Deposit'`
  - `amount_kes = data.amount`
  - `cleared_at = data.clearedAt`
  - `transaction_reference = data.transactionReference`

**Trigger:** Event-triggered micro-batch refresh for `fact_cleared_milestones`

---

### ClearedFinalPaymentConfirmed → fact_cleared_milestones

**Event Schema:**
```json
{
  "eventType": "ClearedFinalPaymentConfirmed",
  "aggregateId": "deal-uuid",
  "data": {
    "dealId": "uuid",
    "receiptId": "uuid",
    "scheduleId": "uuid",
    "amount": 4500000,
    "clearedAt": "2024-01-02T10:00:00Z",
    "transactionReference": "TXN-789013"
  }
}
```

**Transformation:**
- Similar to `ClearedDepositConfirmed`
- Set `milestone_type = 'FinalPayment'`

**Trigger:** Event-triggered micro-batch refresh for `fact_cleared_milestones`

---

### JournalPosted → fact_journals

**Event Schema:**
```json
{
  "eventType": "JournalPosted",
  "aggregateId": "journal-uuid",
  "data": {
    "journalId": "uuid",
    "postingDate": "2024-01-01",
    "projectId": "uuid",
    "departmentCode": "finance",
    "journalType": "receipt",
    "accountFromCode": "1000",
    "accountToCode": "1200",
    "debitAmountKes": 500000,
    "creditAmountKes": 500000,
    "description": "Deposit receipt",
    "sourceDocumentId": "receipt-uuid",
    "sourceDocumentType": "Receipt",
    "status": "posted",
    "approvedBy": "user-uuid"
  }
}
```

**Transformation:**
- Lookup dimension keys: `project_key`, `department_key`
- Extract `date_key` from `postingDate`
- Create `fact_journals` row
- Generate `deep_link_url = https://afms.urbanhive.com/journals/{journalId}`

**Upsert Logic:**
```sql
INSERT INTO fact_journals (
  journal_id, date_key, posting_date, project_key, department_key,
  journal_type, account_from_code, account_to_code,
  debit_amount_kes, credit_amount_kes, description,
  source_document_id, source_document_type, status,
  approved_by, correlation_id, deep_link_url
) VALUES (...)
ON CONFLICT (journal_id) DO UPDATE SET
  status = EXCLUDED.status,
  updated_at = NOW();
```

**Quality Check:** Validate `debit_amount_kes = credit_amount_kes` (double-entry balance)

---

### RefundIssued → fact_refunds

**Event Schema:**
```json
{
  "eventType": "RefundIssued",
  "aggregateId": "refund-uuid",
  "data": {
    "refundId": "uuid",
    "dealId": "uuid",
    "receiptId": "uuid",
    "customerId": "uuid",
    "amountKes": 50000,
    "reason": "Buyer withdrawal",
    "status": "approved",
    "approvedAt": "2024-01-03T09:00:00Z",
    "approvedBy": "user-uuid"
  }
}
```

**Transformation:**
- Lookup dimension keys: `deal_key`, `customer_key`
- Extract `date_key` from `approvedAt`
- Create `fact_refunds` row
- Generate `deep_link_url = https://afms.urbanhive.com/refunds/{refundId}`

---

### InvoiceCreated → fact_receivables

**Event Schema:**
```json
{
  "eventType": "InvoiceCreated",
  "aggregateId": "invoice-uuid",
  "data": {
    "invoiceId": "uuid",
    "dealId": "uuid",
    "customerId": "uuid",
    "projectId": "uuid",
    "scheduleId": "uuid",
    "amountKes": 500000,
    "dueDate": "2024-02-01",
    "createdAt": "2024-01-01T10:00:00Z"
  }
}
```

**Transformation:**
- Lookup dimension keys: `deal_key`, `customer_key`, `project_key`
- Extract `date_key` from `createdAt`
- Calculate `days_overdue` (if past due)
- Calculate `aging_bucket` (Current/1-30/31-60/61-90/90+)
- Create `fact_receivables` row:
  - `receivable_amount_kes = data.amountKes`
  - `outstanding_amount_kes = data.amountKes`
  - `paid_amount_kes = 0`
  - `status = 'outstanding'`

---

### ReconciliationCompleted → fact_receipts (Update)

**Event Schema:**
```json
{
  "eventType": "ReconciliationCompleted",
  "aggregateId": "reconciliation-uuid",
  "data": {
    "reconciliationId": "uuid",
    "receiptIds": ["uuid1", "uuid2"],
    "reconciledAt": "2024-01-01T16:00:00Z"
  }
}
```

**Transformation:**
- Update all `fact_receipts` rows where `receipt_id IN data.receiptIds`:
  - `reconciled = true`
  - `reconciled_at = data.reconciledAt`

---

## Event Processing Rules

### Idempotency

- All materializations use `ON CONFLICT` upsert logic
- Conflict key: Primary key of fact/dimension table
- Update only non-key fields on conflict

### Late-Arriving Events

- Events can arrive out of order
- Use `updated_at` timestamp to track latest state
- Replay events if needed (event replay capability)

### Correlation IDs

- Every fact row stores `correlation_id = event.aggregateId`
- Enables traceability from Analytics Store → source event → source record

### Deep Links

- Generated for every fact row
- Format: `https://{source_system}.urbanhive.com/{entity_type}/{entity_id}`
- Used in Power BI drill-through actions

---

## Batch Processing

### Daily Batch

- Process all events from last 24 hours
- Run at 02:00 EAT
- Full refresh of all fact tables

### Micro-Batch (Event-Triggered)

- Triggered by critical events:
  - `ClearedDepositConfirmed`
  - `ClearedFinalPaymentConfirmed`
  - `PaymentCleared`
- Refresh only affected tables
- Run within 5 minutes of event

---

## Error Handling

### Failed Transformations

- Log to `analytics_error_log` table
- Retry with exponential backoff (max 3 retries)
- Dead letter queue for permanent failures

### Missing Dimension Keys

- Create placeholder dimension rows if missing
- Flag for manual review
- Alert Admin 1 and Admin 2

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: Integration Layer Team







