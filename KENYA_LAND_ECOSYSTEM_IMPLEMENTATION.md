# Kenya Land Ecosystem Platform — Unified Design & Implementation Blueprint

## 1. Executive Overview
The UrbanHive platform operates as a single ecosystem spanning three primary execution environments:
1. **Public Website** – discovery, funnels, self-service, policy-controlled listings.
2. **Offline-first Real Estate Management System (REMS)** – operational console for land projects, desktop sync client with resilient conflict handling.
3. **Accounting & Financial Management System (AFMS)** – finance system of record for cash, journals, statutory artefacts.

All inter-module traffic flows through a hardened **Integration Layer (IL)** that exposes versioned APIs, signed webhooks, and an event backbone with outbox delivery, idempotency keys, retries, DLQ handling, connector health checks, and adapters for Zoho CRM, Meta Business Suite workflows, Google tracking, and productivity tools.

## 2. Text Architecture Diagram
```
                          +-------------------------------+
                          | Executive / Strategy Console  |
                          +-------------------------------+
                                       ^
                                       |
                                read-only KPIs
                                       |
                +----------------------+-----------------------+
                |                                              |
         +------+-------+                                  +---+---+
         |  Website    |<--signed webhooks-->[Integration Layer]<-->[Connectors]
         | (Next.js    |        ^        ^        ^   ^   ^       (Zoho CRM,
         |  + Django)  |        |        |        |   |   |        Meta, Google,
         +------+-------+    event bus  APIs   Outbox  DLQ  Health  Productivity)
                |                 |        \
                |                 |         \\
          Client funnels      Canonical     \\
                |             Events          \\
                v                               v
        [REMS Offline App] <----Hybrid Sync----> [AFMS]
        (Electron + DRF)                        (FastAPI + Ledger)
                ^                                     ^
                |                                     |
         AI Assistant (RBAC-scoped, logs)   AI Assistant (RBAC-scoped, logs)
```

## 3. Repository Structure & Service Boundaries
```
/website                     → Public web + CMS modules (Django apps + frontend)
/rems                        → Offline-first desktop app (Electron shell + DRF core)
/afms                        → Finance microservice (FastAPI, Celery workers)
/integration-layer/service   → IL API gateway, event router, connectors, monitoring
/shared                      → Canonical models (Pydantic), shared libs, toolkits
/shared_rbac                 → RBAC rules engine, policies, enforcement middleware
/shared_audit                → Audit ledger writer, evidence packaging
/docs                        → Specs (OpenAPI, event contracts, UI maps, tests)
/tests/e2e                   → Cross-module E2E suites (Playwright + pytest)
```

### Component responsibilities
| Component | Responsibilities | Boundaries |
| --- | --- | --- |
| Website | Listings UX, funnels, self-service forms, AI-powered discovery, public APIs | No finance state, no direct DB writes outside website schemas |
| REMS | Operational console, offline sync queue, workflows, AI assistant for ops | Cannot settle money, must consume confirmed finance events for inventory changes |
| AFMS | Receipting, invoicing, schedules, reconciliation, journals, payroll, statutory | Authoritative source for all monetary objects |
| Integration Layer | Canonical API, event routing, contract enforcement, connectors, AI tooling endpoint | Only channel for cross-domain data, enforces idempotency, signatures, audit |

## 4. Canonical Objects & Schemas
Each module links to shared IDs managed by IL. Example schema snippets (fields abbreviated for brevity):

| Object | Key Fields | Notes |
| --- | --- | --- |
| **Party** | `party_id (UUID)`, `party_type`, `legal_name`, `id_number`, `contacts[]`, `county_scope[]` | Drives RBAC scopes and ownership |
| **Lead** | `lead_id`, `party_id`, `source`, `status`, `assigned_to`, `funnel_stage`, `consent_flags` | Sales owns follow-up; marketing can view funnel metrics |
| **Parcel** | `parcel_id`, `county`, `gps_polygon`, `ownership_status`, `acquisition_case_id` | Links to Land Sourcing workflows |
| **Project** | `project_id`, `parcel_ids[]`, `visibility_state`, `lifecycle_state`, `budget_id` | Lifecycle states: Active/Paused/Closed/Terminated/Archived |
| **Plot** | `plot_id`, `project_id`, `parcel_id`, `beacon_status`, `readiness_gate`, `operational_state` | Publication state decoupled via Listing |
| **Listing** | `listing_id`, `plot_id`, `public_state`, `price_versions[]`, `marketing_assets`, `approval_chain` | Only Website publishes, after approvals |
| **Deal** | `deal_id`, `listing_id`, `party_id`, `status`, `reservation_token`, `finance_gate_state` | Moves forward only on Finance confirmed events |
| **PaymentSchedule** | `schedule_id`, `deal_id`, `plan_template_id`, `version`, `milestones[]`, `arrears_rules` | Versioned templates per project |
| **Receipt** | `receipt_id`, `deal_id`, `amount`, `channel`, `bank_ref`, `confirmed_at`, `finance_hash` | Created only by AFMS |
| **Invoice** | `invoice_id`, `deal_id`, `line_items`, `taxes`, `due_dates`, `status` | AFMS exclusive |
| **JournalEntry** | `journal_id`, `posting_date`, `lines[] (account, amount, ref)`, `origin_system`, `approval_chain` | Dual-control for high risk |
| **DocumentPack** | `doc_pack_id`, `object_refs[]`, `required_docs[]`, `custody_status`, `hash_chain` | Legal + Compliance ownership |
| **Task** | `task_id`, `workflow_stage`, `owner_role`, `SLA`, `dependencies` | Queues per department |
| **Approval** | `approval_id`, `object_type`, `threshold`, `approvers[]`, `status`, `dual_control_flag` | Server-side enforcement |
| **AuditEvent** | `event_id`, `actor`, `scope`, `action`, `object_ref`, `hash`, `evidence_uri` | Immutable ledger |

Migrations include shared sequences to keep IDs stable across modules (e.g., Postgres UUID default + `shared_id_registry` table).

## 5. Integration Layer APIs & Connectors
- **REST (OpenAPI v3) `/il/v1/`**: canonical CRUD+actions for Parties, Leads, Parcels, Projects, Plots, Listings, Deals, Schedules, Receipts, Invoices, Journals, Tasks, Approvals, AuditEvents.
- **gRPC** for high-volume streaming (demand ranking updates, telemetry).
- **Signed Webhooks**: Finance events (`finance.receipt.confirmed`, `finance.journal.posted`), Inventory updates, Marketing campaign outcomes.
- **Event Bus Topics** (Kafka/PubSub): `party.*`, `lead.*`, `listing.*`, `deal.*`, `finance.*`, `compliance.*`, `ai.actions.*`.
- **Outbox pattern**: REMS/AFMS write to local outbox tables; IL service tails outbox via Debezium, publishes to bus with idempotency keys.
- **DLQ Handling**: Dead-letter topics per event family; ops console surfaces failure count, replay controls.
- **Connector Adapters**:
  - **Zoho CRM**: push curated lead snapshots and status updates, ingest tasks.
  - **Meta Business Suite**: campaign provisioning, spend updates, creative approvals via Admin tokens; strict audit logs.
  - **Google Tracking**: GA4 + Ads conversions via server-side tagging with consent enforcement.
  - **Productivity tools**: MS Teams / Slack notifications, task mirroring.

## 6. Website Experience (47 Counties)
- Location hierarchy: Country → County → Constituency → Ward → Area. Filter combos persisted in query params.
- Map + list view with synchronized highlighting; map uses tiled vector layers for parcels/plots.
- **Demand Ranking Service** (deployed in IL): consumes inquiries, saved listings, shares, view dwell times, finance readiness to rank listings per user & county.
- Only listings with `public_state = approved` and `operational_state ∈ {Available, ComingSoon}` render; reserved/sold data masked per policy. Deep links embed canonical IDs enabling REMS navigation from listing detail.

## 7. Installment Plan & Inventory Control
- **Payment Policy Catalog**: per project, versioned; includes standard schedules, penalty rates, discount rules.
- **Plan Templates**: e.g., 20/80, 30/70, custom; stored with approver metadata.
- **Exception Workflow**: Sales raises request, Finance + Exec approves; IL issues `payment_plan.exception.approved` event.
- **Arrears Rules**: auto reminders, restructure workflow with compliance gates.
- **Inventory Progression**: Finance emits `finance.milestone.cleared` events after reconciliation; REMS listens and toggles Plot from Reserved → SoldComplete → TransferReady. Legal cannot finalize transfer without finance gate flag.

## 8. Department Alignment (Modules, Workflows, KPIs)
| Department | Module(s) | Scope & Ownership | Workflows/Dashboards | Handoff Rules |
| --- | --- | --- | --- | --- |
| Executive & Strategy | Exec console (website + REMS read dashboards) | Governance, portfolio KPIs | County/project scorecards, approval backlog, performance heatmaps | Read-only but auditable; can trigger oversight tasks |
| Sales | REMS | Lead follow-up, visits, reservations, negotiations, closings | Lead queues, visit calendar, deal pipeline, AI assistant drafts | Inventory shifts only after Finance events; handoff to Customer Service post-close |
| Marketing & Acquisition | Website CMS + IL marketing module | Listings content, funnels, campaigns, analytics, Meta posting | Campaign builder, spend approvals, funnel analytics, pixel validation | Cannot publish without Legal + Inventory approval; audit spend logs |
| Customer Service & After Sales | REMS + client portal | Onboarding, reminders, issues, transfers | Unified customer timeline (read-only finance facts), SLA dashboards | No financial edits; escalate to Finance for money issues |
| Land Sourcing & Acquisition | REMS sourcing workspace | Sourcing cases, broker agreements, due diligence kickoff | Case pipeline, cost tracker, procurement links | Budget + cost entries require Procurement + Finance integration |
| Legal & Compliance | REMS legal console | Due diligence, contract templates, title search, disputes | Checklist UI, document custody, readiness gates | Can block workflows until evidence uploaded |
| Survey, Planning & Delivery | REMS project delivery module | Subdivision, beacons, utilities, handovers | Project plan Gantt, readiness forms feeding Listing gates | Changes propagate to Inventory team via IL events |
| Land Inventory & Listings Mgmt | REMS inventory + Website CMS | Parcel/Project/Plot structure, price lists, publications | Availability matrix, price versioning, publication approvals | Listing state separate from Plot state; receives readiness events |
| Finance & Accounting | AFMS + admin console | Receipting, invoicing, schedules, reconciliation, journals, payroll, period close | Bank/M-Pesa recon dashboards, cashbooks, statutory reports | Emits authoritative events; dual-control for high risk |
| Procurement & Administration | AFMS + REMS vendor portal | Vendor onboarding, purchasing, logistics, fleet | Approval chains, budget controls, posting hooks | Finance posts accounting impact via IL |
| Human Resources | REMS HR workspace + AFMS payroll | Hiring, contracts, training, disciplinary, payroll inputs | Workforce planning dashboards, appraisal workflows | Payroll outputs feed AFMS; joiner/mover/leaver flows to IT |
| Information Technology & Security | Admin console | Identity, SSO, RBAC, backups, cybersecurity, device mgmt | Health board, incident runbooks, token rotation UI | Owns secrets, rotation, integration credentials |
| Risk, Internal Controls & Audit | Admin console (restricted) | Policy compliance, approvals testing, fraud monitoring | Control dashboards, exception queues, immutable audits | Can halt workflows; read-only on financial amounts |
| Business Development & Partnerships (optional) | REMS BD module | Partnership leads, JV tracking | Pipeline dashboards, contract status | Shares data with Legal + Finance through IL |
| Data & Analytics (optional) | Analytics warehouse + Looker | Models, KPIs, simulations | County/project insights, demand scoring tuning | Read-only; uses IL mirror with governance |
| Corporate Communications (optional) | Website CMS + IL content bus | Press releases, brand assets | Content approval, crisis comms runbooks | Coordinates with Marketing for campaign assets |
| Health, Safety & Environment (optional) | REMS HSE module | Site inspections, incidents | HSE dashboards, corrective action tasks | Escalations to Project Delivery + Risk |

Each department has explicit data ownership, server-enforced boundaries, and escalation routes defined in workflow configs (YAML per department loaded by REMS).

## 9. Deep Link & Traceability Strategy
- Canonical IDs embedded in URLs: `/rems/listings/{listing_id}?plot={plot_id}&deal={deal_id}`.
- UI chips provide quick jump from Listing → Plot → Deal → Receipts → Journals.
- Trace graph stored in `audit.trace_edges` table for deterministic lineage queries.

## 10. RBAC Model & Scope Rules
- **Role = Permission Bundle + Scope Filters**. Scope dimensions: `county`, `project`, `department`, `workflow_stage`.
- Enforcement via `shared_rbac.middleware.ScopeGuard` across Website, REMS, AFMS, IL, exports, analytics, docs, social publishing, AI tools, admin console.
- **Sample Roles**: `ExecutiveObserver`, `SalesLead`, `MarketingPublisher`, `FinanceController`, `FinancePoster`, `LegalManager`, `InventoryAdmin`, `ProcurementOfficer`, `HRPartner`, `ITAdmin`, `RiskAuditor`, `BDManager`, `AnalyticsViewer`, `CommsManager`, `HSEOfficer`.
- **Super Admins**: `Admin 1`, `Admin 2` – unique credentials, hardware MFA, no shared secrets; dual control enforced for high-risk actions (listing publication, price change, journal postings, refunds, period close, token rotation, RBAC changes). Actions require `approval.policy = dual_control` and audit linking both admin signatures.
- **Joiner/Mover/Leaver**: automated scope adjustments, token revocation, secret rotation, device wipe hooks.

## 11. Approval Workflows & Checklists
- **Lead → Deal pipeline**: Marketing qualifies → Sales accepts → Legal doc prep → Finance schedule activation → Customer Service onboarding.
- **Listing Publication**: Inventory readiness gate + Legal evidence + Marketing content + Finance price confirmation → dual approval → Website publish.
- **Transfer Readiness**: Survey readiness + Legal due diligence + Finance clearance + Compliance check → release DocumentPack.
- **Procurement Spend**: Request → Budget check → Procurement approval → Finance posting → Vendor notification.
- **Period Close**: Trial balance review → Adjustments (dual control) → Audit sign-off → locking entries.
- Each stage described by YAML checklists stored in `approval_checklists` table with required tasks, evidence types, escalation timers.

## 12. Audit & Evidence Design
- **AuditEvent** ledger stored in append-only table + object storage for evidence (hash-chained).
- **AI Action Ledger**: every AI interaction logs input synopsis, datasets touched, output, user confirmation, admin override if high impact.
- **Document Custody**: DocumentPack service maintains checksum, custody chain, access grants.
- **Immutable Logs**: Write-ahead log replicated to cold storage nightly.

## 13. Monitoring & Alerting
- **Health Metrics**: IL connectors, outbox lag, DLQ depth, sync backlog, AI action approvals, RBAC violations, reconciliation breaks.
- **Dashboards**: Grafana dashboards per domain; Exec summary board shows SLA breaches.
- **Alerts**: PagerDuty for DLQ overflow, failed token rotations, dual-control pending > SLA, AI assistant denied actions, reconciliation mismatches.
- **Runbooks**: Integration Operational Runbook + Incident response (IT/Security) covering isolation, rollback, notification chains.

## 14. AI Assistant Design
- Embedded in REMS & AFMS; interacts only via IL exposed toolset (search, summarize, draft, propose actions).
- RBAC scope filters queries/responses; sensitive data masked unless role permits.
- Requires explicit user confirmation before mutations; high-impact actions require Admin approval plus dual control tokens.
- AI ledger entries link to AuditEvents and maintain cause-effect chain.

## 15. Tests & Validation
- **Integration E2E**: simulate end-to-end deal from lead capture → listing view → reservation → finance receipts → journal posting → transfer.
- **Posting Integrity**: golden dataset verifying double-entry journals match receipts/invoices.
- **Reconciliation Reliability**: bank + M-Pesa recon tests with synthetic data, ensures unmatched items escalate.
- **Permission Enforcement**: test matrix across roles/scopes for exports, analytics, documents, social publishing, AI operations, admin actions.
- **Offline Sync**: REMS hybrid tests verifying conflict resolution and idempotent replay via IL.
- **Connector Health**: chaos tests disconnecting Zoho/Meta/Google connectors to ensure DLQ + alerting fire.

---
This blueprint satisfies the unified platform requirements, enforces module boundaries with a single integration highway, aligns departments with clear ownership, embeds strong RBAC and approval controls, protects auditability, and provides the operational/monitoring/test scaffolding needed to launch and maintain the Kenya-wide land ecosystem.
