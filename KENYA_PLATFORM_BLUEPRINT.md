Kenya Real Estate Platform Blueprint
====================================

This blueprint aligns the UrbanHive ecosystem with the Kenya-focused requirements across architecture, departments, RBAC, workflows, and compliance. It ties the public Website, offline-first Real Estate Management System (REMS), Finance/Accounting subsystem (AFMS), and the Integration Layer into one governed platform.

## 1. Text Architecture Diagram

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                                EXTERNAL SERVICES                             │
│  Zoho CRM │ Meta Business Suite │ Google Analytics/Maps │ Productivity Tools │
│  Payment Gateways (M-Pesa, Banks) │ Telco SMS │ Gov APIs │ Identity Providers │
└──────────────────────────────────────────────────────────────────────────────┘
                                   │ Signed Webhooks / OAuth / SDKs
                                   ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                              INTEGRATION LAYER                               │
│  • REST/API Gateway (versioned)  • Event Bus (Kafka topic groups)            │
│  • Signed Webhooks + Idempotency • Outbox + DLQ + Retry Engine               │
│  • Connector Health Monitor      • Secrets/Token Vault + Rotation            │
│  • AI Tooling Proxy              • Audit + Metrics Export                    │
│  Connectors: Zoho CRM, Meta Ads, Google Tracking, Productivity/Email Suites  │
└──────────────────────────────────────────────────────────────────────────────┘
                                   │ Only highway
                                   ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                                 INTERNAL SURFACE                             │
│  ┌───────────────┐   ┌────────────────┐   ┌────────────────┐   ┌───────────┐ │
│  │ Public Website│   │  REMS Desktop  │   │ Finance (AFMS) │   │ Admin CN  │ │
│  │ • Kenya-wide  │   │ • Operational  │   │ • System of    │   │ • Admin1/2│ │
│  │   Listings    │   │   console      │   │   record money │   │ • DualCtl │ │
│  │ • Map/List    │   │ • Offline-first│   │ • Journals,    │   │ • Integr. │ │
│  │ • Demand rank │   │ • Workflow HUB │   │   Period close │   │   status  │ │
│  └───────────────┘   └────────────────┘   └────────────────┘   └───────────┘ │
│                    AI Assistant Chat Panels (REMS + AFMS via Integration)    │
└──────────────────────────────────────────────────────────────────────────────┘
                                   │ Shared Foundation
                                   ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│ Shared Domain Models + Services + Core Logic                                  │
│ • Canonical IDs: Party, Lead, Parcel, Project, Plot, Listing, Deal,           │
│   PaymentSchedule, Receipt, Invoice, JournalEntry, DocumentPack, Task,        │
│   Approval, AuditEvent                                                        │
│ • RBAC (roles + scopes for county/project/department/workflow)                │
│ • Audit/Event Stores, Monitoring, Shared Assets, Tests                        │
└──────────────────────────────────────────────────────────────────────────────┘
```

## 2. Repository Structure Snapshot

```
UrbanHive/
├── website/              # Public website (Next.js) w/ Kenya UX, filters, map
├── rems/                 # Real Estate Management System (Django + desktop shell)
├── afms/                 # Accounting & Financial Management System
├── integration-layer/    # Integration services, connectors, OpenAPI specs
├── shared/               # Shared core logic, RBAC, audit, services
├── tests/                # End-to-end + subsystem tests (pytest)
├── docs/                 # (root *.md) Runbooks, setup, governance
└── scripts/              # Initialization, validation, automation
```

## 3. Service Boundaries & Responsibilities

| Module | Responsibilities | Boundaries & Dependencies |
| --- | --- | --- |
| Public Website | Kenya-wide discovery, approved listings, lead capture, consent, client self-service (receipts/documents projections) | Read-only projections via Integration Layer; cannot mutate internal states; exposures limited to `status ∈ {Published, Available}`; demand ranking service consumes anonymized signals |
| REMS Desktop | Operational console for Sales, Marketing, Customer Service, Land Sourcing, Legal, Survey/Project Delivery, Listings, Procurement, HR | Offline-first w/ hybrid sync (local store + conflict policies). Writes go through Integration Layer; inventory state transitions blocked until Finance-confirmed events |
| AFMS (Finance) | Money system of record: receipts, invoices, payment schedules, reconciliation, payroll, statutory reporting, period close | Accepts events/commands only from Integration Layer; publishes `finance.confirmed` events for inventory gating; double entry enforced |
| Integration Layer | Sole inter-module highway: versioned REST, event bus, signed webhooks, connectors (Zoho CRM, Meta Business Suite, Google Tracking, productivity/identity providers) | Enforces idempotency, outbox pattern, retries (1s→60s exponential), DLQ triage, health dashboards, secrets rotation, rate limits |
| Admin Console | Dedicated UI for Admin 1 & Admin 2 with MFA and dual-control flows | Not visible to other roles; can orchestrate approvals, token rotation, emergency runbooks |
| AI Assistant Proxy | Exposes curated toolset (search, query, summarise, propose) via Integration Layer; logs into AI Action Ledger | Requires user confirmation for writes; high-impact ops escalate to Admin approval; respects RBAC scopes |

## 4. Canonical Schemas & Migration Guidelines

* Entities defined in `shared/domain` & `DOMAIN_MODEL.md` with UUID PKs and versioned migrations per module.
* Key tables: `party`, `lead_profiles`, `projects`, `parcels`, `plots`, `listings`, `deals`, `payment_schedules`, `receipts`, `invoices`, `journal_entries`, `document_packs`, `tasks`, `approvals`, `audit_events`.
* Migrations: 
  * `rems/core/migrations` for operational entities and workflow metadata.
  * `afms/accounting/migrations` for finance-specific ledgers (chart of accounts, journals, periods).
  * `shared/migrations` for RBAC, audit, AI action ledger.
* Foreign keys follow shared identifier patterns; each migration includes `department_owner` metadata columns where relevant for analytics.

## 5. Integration Layer APIs & OpenAPI References

* `integration-layer/INTEGRATION_LAYER_OPENAPI.yaml`: versioned endpoints for:
  * `/v1/listings`, `/v1/deals`, `/v1/finance/payments`, `/v1/approvals`, `/v1/ai/tools`.
* Signed webhooks (`X-Signature`, timestamp) for Zoho, Meta, payment gateways, productivity tools.
* Event bus topics: `lead.events`, `listing.events`, `finance.events`, `compliance.events`, `ai.actions`.
* Connectors module maps:
  * Zoho CRM: lead lifecycle sync, consent propagation.
  * Meta Business Suite: campaign CRUD, spend telemetry, targeting updates (through Marketing module approvals).
  * Google Tracking: GA4 + Ads conversions, map data (47 counties), demand-ranking signals.
  * Productivity Tools: email/SMS providers, document storage, calendar, identity providers (SSO).

## 6. Event Contracts & Inventory Gating

* `ListingPublished`: `{ listing_id, plot_id, project_id, department_owner: "land_inventory", supporting: ["marketing","legal"], demand_rank }`
* `DealReserved`: triggered from REMS, but `status=Reserved` only persists when `FinanceConfirmedFunds` event equals deposit requirement.
* `FinanceConfirmedFunds`: emitted by AFMS after reconciliation; drives:
  * Plot state `Available → Reserved`.
  * `Reserved → SoldComplete` only when schedule principal = price + fees.
* `TransferReady`: emitted by Legal & Compliance when all evidence uploaded; gates Customer Service transfers.
* `AIActionRequested`, `AIActionApproved`, `AIActionExecuted`: all AI interactions logged with RBAC scope snapshot.
* DLQ entries contain `department_owner` for triage by Risk/Internal Controls & IT.

## 7. Department Ownership & Data Boundaries

| Department | Module Scope | Data Ownership & Workflow Notes |
| --- | --- | --- |
| Executive & Strategy | Cross-module dashboards, portfolio heatmaps, performance scorecards | Read-only (audited) across counties/projects; approves overrides; cannot mutate finance or inventory |
| Sales | REMS modules for leads, visits, reservations, negotiations, closing tasks | Inventory `Reserved/Sold` transitions depend on Finance events; Sales cannot bypass finance gating |
| Marketing & Customer Acquisition | Listings content, funnels, campaigns; digital marketing module integrates Meta tokens via admin approvals | All ad spend & targeting changes logged; no direct Meta logins needed |
| Customer Service & After Sales | Unified customer timeline, onboarding, reminders, issue resolution, transfer support | Consumes read-only finance snapshots; cannot edit monetary records |
| Land Sourcing & Acquisition | Sourcing cases, broker agreements, acquisition costs, due diligence initiation | Linked with Procurement (budgets) and Finance (cost ledger) via Integration Layer |
| Legal & Compliance | Due diligence, contract templates (versioned), title searches, document custody, dispute workflows, transfer readiness | Blocks progression when evidence missing; controls document packs |
| Survey, Planning & Project Delivery | Subdivision, beacons, roads, utilities coordination, handovers, plot readiness | Feeds Listing Readiness Gate; updates require approvals |
| Land Inventory & Listings Mgmt | Parcel/Project/Plot structure, price versioning, availability states, publication approvals, archival | Maintains separation between Listing state and Plot operational state |
| Finance & Accounting | Receipting, invoicing, schedules, reconciliation, cashbooks, refunds, payroll, journals, statutory reporting | System of record for money; produces audit-ready reports with source drill-down |
| Procurement & Administration | Vendor onboarding, purchasing, logistics, vehicles, facilities, operational spend | Posts to Finance ledger via approved workflows; budget controls enforced |
| Human Resources | Hiring, contracts, training, appraisals, disciplinary, payroll inputs, JML flows | Integrates with Finance (payroll outputs) + IT (access provisioning) |
| IT & Security | Identity/SSO, RBAC enforcement, backups, cybersecurity, device management, integration secrets, token rotation | Owns monitoring and incident response runbooks |
| Risk, Internal Controls & Audit | Policy compliance, approvals testing, fraud prevention, operational risk dashboards, audit evidence | Restricted access; immutable logs; monitors AI Action Ledger |
| Business Development & Partnerships (optional) | Partner pipelines, land banking deals, JV contracts | Hooks into Sales & Legal for approvals; reporting via Executive dashboards |
| Data & Analytics (optional) | Advanced analytics, data products, ML models (demand ranking) | Read-only scoped datasets; publishes KPI packs per department |
| Corporate Communications (optional) | Press releases, stakeholder comms, crisis response | Receives alerts from Executive & Marketing; limited system writes |
| Health, Safety & Environment (optional) | HSE inspections, incident tracking, compliance with OSHA & environmental regs | Works with Project Delivery & Legal for gating |

Server-side enforcement includes `department_owner` column per record, approval metadata, and Integration Layer routing policies.

## 8. RBAC Model & Scope Rules

* Roles: `admin1`, `admin2`, `executive_viewer`, `sales_rep`, `sales_manager`, `marketing_manager`, `customer_service_agent`, `land_sourcing_lead`, `legal_officer`, `survey_manager`, `inventory_controller`, `finance_officer`, `procurement_officer`, `hr_partner`, `it_security_admin`, `risk_audit_analyst`, optional department roles.
* Scopes: `county:<code>`, `project:<uuid>`, `department:<slug>`, `workflow_stage:<stage>`.
* Access evaluation = `role.permissions ∩ department_scope ∩ (county||project filters) ∩ workflow_stage`.
* Admin 1 & 2: unique credentials, enforced MFA, can only exercise high-risk actions through dual-control approvals.
* Coverage: exports, analytics, document downloads, social publishing, AI tools, admin actions. 
* Example matrix snippet:

| Permission | Admin1/2 | Sales Manager | Finance Officer | Marketing Manager | IT Security |
| --- | --- | --- | --- | --- | --- |
| `listing.publish` | Requires dual control | Submit for approval | View only | Prepare content | No |
| `deal.reserve` | Approve | Yes (pending finance confirmation) | View | View | No |
| `receipt.post` | Approve | No | Yes (within scope) | No | No |
| `campaign.deploy` | Oversight | No | No | Yes (with internal approval + admin token) | No |
| `rbac.modify` | Yes (dual control) | No | No | No | Yes (with approvals) |

## 9. Approval Workflows & Checklists (Pipeline Stages)

1. **Land Sourcing Intake**: Land Sourcing → Procurement → Legal due diligence → Finance budget sign-off → Executive go/no-go.
2. **Listing Readiness Gate**: Survey/Project Delivery verifies beacons/utilities → Legal contract pack → Inventory controller finalizes data → Marketing preps content → Dual Admin publication approval.
3. **Deal Lifecycle**: Sales qualifies lead → Reservation request → Finance deposit confirmation (auto) → Legal contract issue → Customer Service onboarding → Finance schedule activation.
4. **Price Change**: Inventory owner request → Marketing justification → Finance impact assessment → Executive/Legal final approval (dual control >10%).
5. **Financial Postings**: Accountant drafts journal/receipt → Finance manager review → Admin dual control for high value → AFMS posts → Audit event logged.
6. **Procurement Spend**: Requestor → Procurement review → Budget control check → Finance pre-commit → Admin sign-off if above threshold.
7. **AI High-Impact Actions**: User request → AI prepares draft → User confirmation → Admin approval for publish/price/journal/refund/period-close/token rotation/permission change.

Each workflow links to departmental checklists stored in Document Packs and referenced in `APPROVAL_WORKFLOWS.md`.

## 10. UI Navigation & Screen Maps (Department Mapping)

* Website: county hierarchy (47 counties → sub-counties → wards) with map/list toggle, filters for price, acreage, tenure, amenities, payment plans, demand-ranking badges.
* REMS: department dashboards and queues; e.g., Sales queue shows leads/reservations, Marketing board shows campaigns, Finance workbench for reconciliations, Legal Kanban for due diligence, Survey map for readiness, Procurement spend board, HR onboarding, IT incident center, Risk audit dashboards.
* Finance Subsystem: period close cockpit, reconciliation board, statutory reporting, drill-down to receipts/journals/documents.
* Admin Console: health, approvals, RBAC, audit, integration status.
* Optional departments plug in via nav groups (Business Dev under Executive, Data & Analytics under Executive, Corporate Comms under Marketing, HSE under Project Delivery).

## 11. AI Assistant Design

* Embedded chat panels in REMS & AFMS; uses Integration Layer tools (search, fetch, propose, draft).
* RBAC-constrained context: AI only accesses data within user scopes; tool invocations require audit signatures.
* AI Action Ledger (shared/audit) logs: `action_id`, `user_id`, `department_owner`, `tool_used`, `input_hash`, `outputs`, `requires_confirmation`, `confirmed_by`, `admin_approval_id`.
* Writes require user confirmation; high-impact list escalates to Admin 1/2 dual control automatically.

## 12. Audit & Evidence Design

* Immutable audit events (`shared/audit`) with `department_owner`, `supporting_departments`.
* Document Packs store evidence for due diligence, compliance, approvals; Legal ensures custody.
* Risk dashboards surface missing evidence; approvals blocked until required attachments present.
* AI ledger entries link to AuditEvent rows for end-to-end traceability.

## 13. Monitoring & Alerting Plan

* Integration Layer: connector heartbeats, retry/DLQ metrics, error budgets per connector; instrumentation exported to monitoring stack.
* REMS Sync: offline/online health, conflict counters, device posture (IT & Security).
* Finance: posting latency, reconciliation gaps, period close status.
* Website: listing publish pipeline, demand rank freshness, CDN health.
* Security: failed logins, RBAC changes, API anomalies.
* Alerts route via `department_owner` metadata to responsible teams; Exec & Risk get summary dashboards.

## 14. End-to-End Tests (tests/ directory)

1. **Integration Correctness**: Simulate lead → deal → payment → finance confirmation; verify events flow only via Integration Layer and inventory gating works.
2. **Posting Integrity**: Create receipts in AFMS, ensure double entry balanced, period close prevents postings, website never shows reserved/sold details.
3. **Reconciliation Reliability**: M-Pesa + bank statements ingestion; AFMS reconciles and emits `FinanceConfirmedFunds`; REMS updates plot state accordingly.
4. **Permission Enforcement**: Attempt unauthorized exports, campaign edits, price changes, AI actions; expect RBAC denials and audit logs.
5. **AI Assistant Guardrails**: Tests ensure AI cannot bypass approvals, logs ledger entries, escalates high-impact actions.
6. **Demand Ranking**: Ingest demand signals per county; verify ranking updates and website displays expected order.
7. **Installment Plans**: Validate project templates, exception approvals, arrears reminders, restructuring workflows, Finance milestone control.

## 15. Kenya-Wide Listings UX & Demand Ranking

* Location hierarchy: Country → County (47) → Sub-County → Ward; stored in shared tables referenced by listings.
* UX: map + list view, heatmap overlays for demand ranking, filters for payment plans, tenure, readiness gates.
* Demand ranking service listens to `lead.events`, `site.analytics`, `finance.events` to adjust listing order; results cached per county.
* Public website only surfaces `listing.status ∈ {Published}` and `plot.visibility = public`, masking reserved/sold details per policy.

## 16. Installment Plans & Payment Policy Catalog

* Project-level payment policies stored with versioning; templates (standard, accelerated, flexible).
* Client-specific plans derived from template + exceptions (requires approval).
* Arrears handling: automated reminders, restructure workflows, Finance + Customer Service coordination.
* Finance-confirmed milestones lock/unlock inventory progression, transfer gates, Customer Service transitions.

---

This blueprint ties departmental responsibilities, technical boundaries, governance, and UX flows into a cohesive Kenya-compliant platform. Cross-reference supporting docs (`DOMAIN_MODEL.md`, `APPROVAL_WORKFLOWS.md`, `RBAC_*`, `INTEGRATION_LAYER_DESIGN.md`, `UI_ROUTING_MAP.md`, `OPERATIONAL_RUNBOOK.md`, `REALTIME_DASHBOARD_SETUP.md`, `HR_COMPLIANCE_*`) for deeper implementation detail.
