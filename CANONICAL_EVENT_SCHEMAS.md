# Canonical Event Schemas

## Versioning Strategy

- **Schema Versioning**: Events use semantic versioning (MAJOR.MINOR.PATCH)
  - MAJOR: Breaking changes (field removal/addition)
  - MINOR: Backward-compatible additions
  - PATCH: Bug fixes or clarifications
- **Event Version Header**: Each event includes `schemaVersion` field
- **Backward Compatibility**: Consumers must handle unknown fields gracefully
- **Migration**: New versions published alongside old until consumers migrate
- **Deprecation**: Old versions marked deprecated with sunset dates

## Base Event Structure

All events follow this base structure:

```json
{
  "eventType": "EventName",
  "aggregateId": "uuid-string",
  "data": {
    // Event-specific payload
  },
  "idempotencyKey": "uuid-string",
  "emittedAt": "2024-01-01T12:00:00Z",
  "schemaVersion": "1.0.0",
  "correlationId": "optional-uuid-for-request-correlation"
}
```

## Event Schemas

### LeadCreated (v1.0.0)

Published when a new lead is created in the system.

```json
{
  "eventType": "LeadCreated",
  "aggregateId": "lead-uuid",
  "data": {
    "leadId": "string",
    "name": "string",
    "email": "string",
    "phone": "string?",
    "source": "string",
    "propertyInterest": "string?",
    "createdBy": "string",
    "createdAt": "datetime"
  },
  "idempotencyKey": "uuid",
  "emittedAt": "datetime",
  "schemaVersion": "1.0.0"
}
```

**Example:**
```json
{
  "eventType": "LeadCreated",
  "aggregateId": "123e4567-e89b-12d3-a456-426614174000",
  "data": {
    "leadId": "123e4567-e89b-12d3-a456-426614174000",
    "name": "John Doe",
    "email": "john.doe@example.com",
    "phone": "+1234567890",
    "source": "website",
    "propertyInterest": "villa-123",
    "createdBy": "user-456",
    "createdAt": "2024-01-01T10:00:00Z"
  },
  "idempotencyKey": "456e7890-e89b-12d3-a456-426614174001",
  "emittedAt": "2024-01-01T10:00:00Z",
  "schemaVersion": "1.0.0"
}
```

### LeadQualified (v1.0.0)

Published when a lead meets qualification criteria.

```json
{
  "eventType": "LeadQualified",
  "aggregateId": "lead-uuid",
  "data": {
    "leadId": "string",
    "qualificationScore": "number",
    "qualifiedAt": "datetime",
    "qualifiedBy": "string",
    "qualificationReason": "string"
  },
  "idempotencyKey": "uuid",
  "emittedAt": "datetime",
  "schemaVersion": "1.0.0"
}
```

**Example:**
```json
{
  "eventType": "LeadQualified",
  "aggregateId": "123e4567-e89b-12d3-a456-426614174000",
  "data": {
    "leadId": "123e4567-e89b-12d3-a456-426614174000",
    "qualificationScore": 85,
    "qualifiedAt": "2024-01-01T11:00:00Z",
    "qualifiedBy": "auto-qualifier",
    "qualificationReason": "High engagement score"
  },
  "idempotencyKey": "789e0123-e89b-12d3-a456-426614174002",
  "emittedAt": "2024-01-01T11:00:00Z",
  "schemaVersion": "1.0.0"
}
```

### ListingPublished (v1.0.0)

Published when a property listing is made public.

```json
{
  "eventType": "ListingPublished",
  "aggregateId": "listing-uuid",
  "data": {
    "listingId": "string",
    "propertyId": "string",
    "title": "string",
    "price": "number",
    "location": "string",
    "publishedAt": "datetime",
    "publishedBy": "string"
  },
  "idempotencyKey": "uuid",
  "emittedAt": "datetime",
  "schemaVersion": "1.0.0"
}
```

**Example:**
```json
{
  "eventType": "ListingPublished",
  "aggregateId": "234e5678-e89b-12d3-a456-426614174000",
  "data": {
    "listingId": "234e5678-e89b-12d3-a456-426614174000",
    "propertyId": "prop-789",
    "title": "Luxury Villa with Ocean View",
    "price": 500000,
    "location": "Nairobi, Kenya",
    "publishedAt": "2024-01-01T12:00:00Z",
    "publishedBy": "agent-123"
  },
  "idempotencyKey": "012e3456-e89b-12d3-a456-426614174003",
  "emittedAt": "2024-01-01T12:00:00Z",
  "schemaVersion": "1.0.0"
}
```

### ReservationCreated (v1.0.0)

Published when a property reservation is created.

```json
{
  "eventType": "ReservationCreated",
  "aggregateId": "reservation-uuid",
  "data": {
    "reservationId": "string",
    "leadId": "string",
    "listingId": "string",
    "reservationAmount": "number",
    "currency": "string",
    "createdAt": "datetime",
    "expiresAt": "datetime"
  },
  "idempotencyKey": "uuid",
  "emittedAt": "datetime",
  "schemaVersion": "1.0.0"
}
```

**Example:**
```json
{
  "eventType": "ReservationCreated",
  "aggregateId": "345e6789-e89b-12d3-a456-426614174000",
  "data": {
    "reservationId": "345e6789-e89b-12d3-a456-426614174000",
    "leadId": "123e4567-e89b-12d3-a456-426614174000",
    "listingId": "234e5678-e89b-12d3-a456-426614174000",
    "reservationAmount": 5000,
    "currency": "KES",
    "createdAt": "2024-01-01T13:00:00Z",
    "expiresAt": "2024-01-07T13:00:00Z"
  },
  "idempotencyKey": "345e6789-e89b-12d3-a456-426614174004",
  "emittedAt": "2024-01-01T13:00:00Z",
  "schemaVersion": "1.0.0"
}
```

### ClearedDepositConfirmed (v1.0.0)

Published when a deposit payment is confirmed cleared (Finance milestone).

```json
{
  "eventType": "ClearedDepositConfirmed",
  "aggregateId": "reservation-uuid",
  "data": {
    "reservationId": "string",
    "leadId": "string",
    "amount": "number",
    "currency": "string",
    "clearedAt": "datetime",
    "transactionReference": "string"
  },
  "idempotencyKey": "uuid",
  "emittedAt": "datetime",
  "schemaVersion": "1.0.0"
}
```

**Example:**
```json
{
  "eventType": "ClearedDepositConfirmed",
  "aggregateId": "345e6789-e89b-12d3-a456-426614174000",
  "data": {
    "reservationId": "345e6789-e89b-12d3-a456-426614174000",
    "leadId": "123e4567-e89b-12d3-a456-426614174000",
    "amount": 5000,
    "currency": "KES",
    "clearedAt": "2024-01-01T14:00:00Z",
    "transactionReference": "TXN-789012"
  },
  "idempotencyKey": "567e8901-e89b-12d3-a456-426614174005",
  "emittedAt": "2024-01-01T14:00:00Z",
  "schemaVersion": "1.0.0"
}
```

### ClearedFinalPaymentConfirmed (v1.0.0)

Published when final payment is confirmed cleared.

```json
{
  "eventType": "ClearedFinalPaymentConfirmed",
  "aggregateId": "reservation-uuid",
  "data": {
    "reservationId": "string",
    "leadId": "string",
    "amount": "number",
    "currency": "string",
    "clearedAt": "datetime",
    "transactionReference": "string"
  },
  "idempotencyKey": "uuid",
  "emittedAt": "datetime",
  "schemaVersion": "1.0.0"
}
```

**Example:**
```json
{
  "eventType": "ClearedFinalPaymentConfirmed",
  "aggregateId": "345e6789-e89b-12d3-a456-426614174000",
  "data": {
    "reservationId": "345e6789-e89b-12d3-a456-426614174000",
    "leadId": "123e4567-e89b-12d3-a456-426614174000",
    "amount": 495000,
    "currency": "KES",
    "clearedAt": "2024-01-02T10:00:00Z",
    "transactionReference": "TXN-789013"
  },
  "idempotencyKey": "678e9012-e89b-12d3-a456-426614174006",
  "emittedAt": "2024-01-02T10:00:00Z",
  "schemaVersion": "1.0.0"
}
```

### RefundApproved (v1.0.0)

Published when a refund is approved (Finance action).

```json
{
  "eventType": "RefundApproved",
  "aggregateId": "refund-uuid",
  "data": {
    "refundId": "string",
    "reservationId": "string",
    "leadId": "string",
    "amount": "number",
    "currency": "string",
    "approvedAt": "datetime",
    "approvedBy": "string",
    "reason": "string"
  },
  "idempotencyKey": "uuid",
  "emittedAt": "datetime",
  "schemaVersion": "1.0.0"
}
```

**Example:**
```json
{
  "eventType": "RefundApproved",
  "aggregateId": "456e7890-e89b-12d3-a456-426614174000",
  "data": {
    "refundId": "456e7890-e89b-12d3-a456-426614174000",
    "reservationId": "345e6789-e89b-12d3-a456-426614174000",
    "leadId": "123e4567-e89b-12d3-a456-426614174000",
    "amount": 5000,
    "currency": "KES",
    "approvedAt": "2024-01-03T09:00:00Z",
    "approvedBy": "finance-manager-001",
    "reason": "Buyer withdrawal"
  },
  "idempotencyKey": "789e0123-e89b-12d3-a456-426614174007",
  "emittedAt": "2024-01-03T09:00:00Z",
  "schemaVersion": "1.0.0"
}
```

### ProjectClosed (v1.0.0)

Published when a project is closed.

```json
{
  "eventType": "ProjectClosed",
  "aggregateId": "project-uuid",
  "data": {
    "projectId": "string",
    "closedAt": "datetime",
    "closedBy": "string",
    "closureReason": "string",
    "finalStatus": "string"
  },
  "idempotencyKey": "uuid",
  "emittedAt": "datetime",
  "schemaVersion": "1.0.0"
}
```

**Example:**
```json
{
  "eventType": "ProjectClosed",
  "aggregateId": "567e8901-e89b-12d3-a456-426614174000",
  "data": {
    "projectId": "567e8901-e89b-12d3-a456-426614174000",
    "closedAt": "2024-01-03T15:00:00Z",
    "closedBy": "project-manager-123",
    "closureReason": "All units sold",
    "finalStatus": "completed"
  },
  "idempotencyKey": "890e1234-e89b-12d3-a456-426614174008",
  "emittedAt": "2024-01-03T15:00:00Z",
  "schemaVersion": "1.0.0"
}
```

### UserProvisioned (v1.0.0)

Published when a user account is provisioned.

```json
{
  "eventType": "UserProvisioned",
  "aggregateId": "user-uuid",
  "data": {
    "userId": "string",
    "email": "string",
    "roles": ["string"],
    "provisionedAt": "datetime",
    "provisionedBy": "string"
  },
  "idempotencyKey": "uuid",
  "emittedAt": "datetime",
  "schemaVersion": "1.0.0"
}
```

**Example:**
```json
{
  "eventType": "UserProvisioned",
  "aggregateId": "678e9012-e89b-12d3-a456-426614174000",
  "data": {
    "userId": "678e9012-e89b-12d3-a456-426614174000",
    "email": "new.agent@urbanhive.com",
    "roles": ["agent", "lead_manager"],
    "provisionedAt": "2024-01-04T08:00:00Z",
    "provisionedBy": "admin-001"
  },
  "idempotencyKey": "901e2345-e89b-12d3-a456-426614174009",
  "emittedAt": "2024-01-04T08:00:00Z",
  "schemaVersion": "1.0.0"
}
```

### UserDeprovisioned (v1.0.0)

Published when a user account is deprovisioned.

```json
{
  "eventType": "UserDeprovisioned",
  "aggregateId": "user-uuid",
  "data": {
    "userId": "string",
    "email": "string",
    "deprovisionedAt": "datetime",
    "deprovisionedBy": "string",
    "reason": "string"
  },
  "idempotencyKey": "uuid",
  "emittedAt": "datetime",
  "schemaVersion": "1.0.0"
}
```

**Example:**
```json
{
  "eventType": "UserDeprovisioned",
  "aggregateId": "678e9012-e89b-12d3-a456-426614174000",
  "data": {
    "userId": "678e9012-e89b-12d3-a456-426614174000",
    "email": "former.agent@urbanhive.com",
    "deprovisionedAt": "2024-01-05T17:00:00Z",
    "deprovisionedBy": "admin-001",
    "reason": "Employee termination"
  },
  "idempotencyKey": "012e3456-e89b-12d3-a456-426614174010",
  "emittedAt": "2024-01-05T17:00:00Z",
  "schemaVersion": "1.0.0"
}
```
