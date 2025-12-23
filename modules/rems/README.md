Real Estate Management System (REMS)
====================================
Operational console with offline-first desktop sync. Owns listings administration, inventory state machines, payment plan proposals, approvals, document packs, marketing operations, and CRM synchronization.

Rules
- No direct access to Website or AFMS; communicate only via Integration Layer REST/events.
- Use shared/core-domain contracts and shared/auth + shared/rbac for identity and scopes.
- Enforce dual control for high-risk actions (publish listings, price changes) via shared/policy.
- Desktop sync uses Integration Layer for event propagation and conflict resolution; rejects post-termination tokens.

Data
- Dedicated REMS DB for operational data; references canonical UUIDs; emits events for finance actions.
