Accounting & Financial Management System (AFMS)
===============================================
Monetary system of record with structured chart of accounts, double-entry journals, cashbooks, bank/MPesa reconciliation, receivables, invoicing, credit notes, refunds, commissions, period close, and audit-ready reporting.

Rules
- No direct connections to Website or CRM; only interacts with REMS via Integration Layer events/commands.
- Uses shared/core-domain contracts for Receipts, Invoices, JournalEntries, Deals.
- Enforces RBAC scopes and dual-control for high-risk actions (journal post, refunds).
- Publishes finance events through Integration Layer; consumes controlled operational events.

Data
- Dedicated AFMS database; immutable journal with audit trail; references canonical UUIDs.
