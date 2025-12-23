shared/core-domain
==================
Canonical domain contracts, versioned schemas, and generated SDKs used by Website, REMS, AFMS, and the Integration Layer.

Contents (to be populated)
- schemas/v1/: JSON/Avro schemas for Party, Lead, Parcel, Project, Plot, Listing, Deal, PaymentSchedule, Receipt, Invoice, JournalEntry, DocumentPack, Task, Approval, AuditEvent.
- sdk/python/: Generated Pydantic/Marshmallow models with validation.
- sdk/typescript/: Generated TS types and validation helpers.
- changelog.md: Semantic versioning per schema.
- tests/: Contract tests to ensure compatibility across modules.

Rules
- No module-to-module imports; only consume published versions of this package.
- Breaking changes require new major version and dual-publish for transition.
