Canonical Domain Model
=====================

This document defines the canonical domain model for the UrbanHive integrated real estate ecosystem. All entities use shared identifiers (UUID primary keys) to enable deep linking and consistent referencing across the public website, desktop real estate management system, and finance subsystem.

## Shared Identifier Convention

- All entities use `UUID` as primary key
- Format: RFC 4122 UUID v4
- Used for deep linking: `/party/{uuid}`, `/project/{uuid}`, etc.
- Enables cross-system navigation without context loss

## Core Entities

### 1. Party
**Shared Identifier:** `party.id` (UUID)
**Description:** Master record for all persons (customers, leads, vendors, staff)
**Key Attributes:**
- email, phone, national_id, kra_pin
- fingerprint (deterministic deduplication hash)
- first_name, last_name, company_name
- Profile types: LeadProfile, CustomerProfile, VendorProfile, StaffProfile

**Relationships:**
- One-to-one with profiles
- Many-to-many with projects (staff assignments)
- Referenced by all transaction entities

### 2. Lead
**Shared Identifier:** `party.id` (inherited from Party)
**Description:** Marketing-qualified leads from website/CRM
**Key Attributes:**
- source, campaign, ad_set, creative
- consent_status, consent_granted_at
- landing_page, referrer, gclid, fbclid
- Inherited: email, phone, etc. from Party

### 3. Parcel
**Shared Identifier:** `parcel.id` (UUID)
**Description:** Land parcel within a project
**Key Attributes:**
- project (foreign key)
- parcel_number (unique within project)
- title_number
- acreage, size_sqm
- legal_status, planning_status
- tenure (freehold/leasehold)
- geojson (geographic boundaries)

### 4. Project
**Shared Identifier:** `project.id` (UUID)
**Description:** Real estate development project
**Key Attributes:**
- name, slug, description
- county, sub_county, ward
- latitude, longitude
- legal_status, planning_status, zoning_status
- county_compliance_status
- subdivision_pathway_confirmed
- marketing_launch_allowed
- is_active
- State: Active/Paused/Closed/Terminated/Archived

### 5. Plot
**Shared Identifier:** `plot.id` (UUID)
**Description:** Individual plot within parcel
**Key Attributes:**
- parcel (foreign key), block (optional)
- plot_number (unique within parcel)
- acreage, size_sqm
- legal_status, planning_status (inherited)
- ready_for_sale, beacons_installed
- listing_readiness_gate_passed
- is_publicly_listed
- geojson (plot boundaries)

### 6. Listing
**Shared Identifier:** `listing.id` (UUID)
**Description:** Market listing for plot
**Key Attributes:**
- plot (one-to-one)
- public_id (separate UUID for public URLs)
- category, tenure, zoning, serviced
- status: draft/ready_review/approved/published/unpublished/expired/retired
- visibility: public/internal/archived
- price, pricing_version
- media (file references)
- demand_score (calculated)
- effective_state (computed from plot availability)

### 7. Deal
**Shared Identifier:** `deal.id` (UUID) - Note: Currently implemented as Booking
**Description:** Sales agreement for plot
**Key Attributes:**
- party (customer)
- plot (sold plot)
- listing (source listing)
- deal_reference (unique)
- total_price_kes
- payment_schedule
- status: pending/active/completed/cancelled
- signed_contract_url
- commission_due

### 8. Payment Schedule
**Shared Identifier:** `payment_schedule.id` (UUID)
**Description:** Installment payment plan for deal
**Key Attributes:**
- deal (foreign key)
- name, description
- deposit_percent, months
- terms (JSON: payment milestones)
- is_active
- versioned via project policy

### 9. Receipt
**Shared Identifier:** `receipt.id` (UUID)
**Description:** Payment receipt (cash/money movement)
**Key Attributes:**
- deal (foreign key)
- amount_kes
- method: mpesa/bank/cash
- mpesa_receipt (unique)
- paid_at
- reconciled (finance confirmation)
- journal_entry (posted to)

### 10. Invoice
**Shared Identifier:** `invoice.id` (UUID)
**Description:** Billing document for services/fees
**Key Attributes:**
- party (billed to)
- deal (optional)
- amount_kes, tax_kes
- status: draft/sent/paid/overdue
- due_date
- journal_entry (posted to)
- line_items (JSON)

### 11. Journal Entry
**Shared Identifier:** `journal_entry.id` (UUID)
**Description:** Double-entry accounting transaction
**Key Attributes:**
- journal_type: sale/receipt/payment/refund/etc.
- posting_date
- amount (debit/credit pairs)
- account_from, account_to
- dimensions (project, department, etc.)
- source_module (real_estate/finance)
- status: draft/posted/reversed
- approval_required, approved_by

### 12. Document Pack
**Shared Identifier:** `document_pack.id` (UUID)
**Description:** Collection of documents for process (closure pack, KYC, etc.)
**Key Attributes:**
- entity_type, entity_id (generic foreign key)
- pack_type: closure/kyc/sale/etc.
- status: draft/submitted/approved/rejected
- documents (file references)
- checklist_items (required docs)
- submitted_at, approved_at

### 13. Task
**Shared Identifier:** `task.id` (UUID)
**Description:** Workflow task (closure tasks, approvals, etc.)
**Key Attributes:**
- process_type, process_id
- task_type: review/approval/signoff/etc.
- assigned_to (party)
- status: pending/in_progress/completed
- due_date, completed_at
- checklist_items (subtasks)

### 14. Approval
**Shared Identifier:** `approval.id` (UUID)
**Description:** Approval request for high-risk actions
**Key Attributes:**
- request_type: listing_publish/price_change/journal_post/etc.
- entity_type, entity_id
- requested_by, approved_by
- status: pending/approved/rejected
- approval_level: admin1/admin2/dual_control
- expires_at
- audit_trail (decisions)

### 15. Audit Event
**Shared Identifier:** `audit_event.id` (UUID)
**Description:** Immutable audit trail for all changes
**Key Attributes:**
- entity_type, entity_id
- event_type: create/update/delete/state_change
- user_id (who made change)
- timestamp
- old_values, new_values (JSON)
- source_ip, user_agent
- encrypted_payload (for sensitive data)

## Entity Relationships

```
Party (1) ──── (M) LeadProfile/CustomerProfile/etc.
Party (1) ──── (M) Deal
Party (1) ──── (M) Invoice
Party (1) ──── (M) Approval

Project (1) ──── (M) Parcel
Parcel (1) ──── (M) Plot
Plot (1) ──── (1) Listing
Listing (1) ──── (M) Deal

Deal (1) ──── (M) PaymentSchedule
Deal (1) ──── (M) Receipt
Deal (1) ──── (M) Invoice
Deal (1) ──── (1) DocumentPack

Receipt (M) ──── (1) JournalEntry
Invoice (M) ──── (1) JournalEntry

Task ──── Generic FK to any entity
Approval ──── Generic FK to any entity
AuditEvent ──── Generic FK to any entity
DocumentPack ──── Generic FK to any entity
```

## Identifier Usage Patterns

### Deep Linking
- Public: `/listing/{listing.public_id}`
- Internal: `/project/{project.id}/plot/{plot.id}`
- Cross-system: From website listing → desktop deal → finance receipts

### API References
- All APIs accept UUID identifiers
- Responses include full entity URLs
- Integration events include entity UUIDs

### RBAC Scopes
- County-level: project.county filter
- Project-level: project.id filter
- Department-level: staff_profile.department filter
- Role-level: user roles and permissions

## Data Consistency

- All entities inherit timestamps: created_at, updated_at
- Audit events logged for all changes
- Soft deletes where appropriate (archived status)
- Versioning for critical entities (listings, payment schedules)
- State machines prevent invalid transitions
