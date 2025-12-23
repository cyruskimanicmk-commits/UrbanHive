# UrbanHive Unified UI Ecosystem Spec

## 1. Product Posture & Narrative
- **North Star**: One continuous journey from Lead → Deal → Payment Schedule → Receipt → Journal → Reports with zero data re-entry.
- **Core Surfaces**
  1. **Public Website**: Fast, lightweight discovery, listing insight, consented capture, optional scheduling.
  2. **REMS + Marketing Console**: Operational cockpit for inventory, workflow, marketing execution, and lead/deal servicing with offline-first resilience.
  3. **AFMS Finance Workbench**: Authoritative ledger for invoices, receipts, journals, reconciliations, and period controls.
  4. **Integration Layer UI Hooks**: Surfaced via drawers/modals for approvals, audit replay, and conflict handling.
- **Progressive Disclosure**: RBAC-driven surfaces (Sales, Marketing, Finance, Admin). Visibility inherits from scopes: `public < authenticated < scoped-role < admin`.
- **Shared IDs**: `ListingId`, `PlotId`, `DealId`, `CustomerId`, `InvoiceId`, `ReceiptId`, `JournalId`, `CampaignId`, propagate via URL params and breadcrumbs to guarantee drill-down continuity.

## 2. Information Architecture & Navigation Map
```
┌──────────────────────────┐
│ Global Shell             │
│ • Brand mark + product switcher
│ • Global Search & Command Palette
│ • Notifications / Tasks / Approvals / Profile
└──────────────────────────┘
     ├─ Public Website (Unauth)
     │   • Home (hero + CTA)
     │   • Counties overview
     │   • Listings search/results
     │   • Listing detail (map, gallery, availability, visit booking)
     │   • Title search request
     │   • Contact + lead forms (consent gating)
     │   • Preference center
     │   • Client portal sign-in (handoff to authenticated shell)
     ├─ REMS Marketing & Growth (Auth scope: marketing.*)
     │   • Campaigns → Ad Sets → Creatives tree
     │   • Landing Page variants & A/B tests
     │   • Audiences & Segments
     │   • Social publishing jobs & calendar
     │   • Insights, attribution, spend efficiency
     │   • Asset library
     │   • Email/SMS orchestration with consent guardrails
     ├─ REMS Operations (Auth scope: rems.*)
     │   • Land sourcing / acquisition tracker
     │   • Projects & subdivision hierarchy
     │   • Parcel & plot inventory (map/table toggle)
     │   • Listings management & publishing workflow
     │   • Leads inbox & pipeline (kanban + list)
     │   • Site visits scheduler & tasks
     │   • Reservations & deals workspace
     │   • Customer profiles, KYC & document packs
     │   • Transfer workflow & approvals
     │   • Tasks, approvals, activity timeline
     ├─ AFMS Finance (Auth scope: afms.*)
     │   • Cashbooks & statement imports
     │   • Reconciliation workbench
     │   • Invoices, Receipts, Credit notes, Refunds
     │   • Commissions, expenses, procurement linkage
     │   • Payroll, tax, period close, GL, TB
     │   • Reports hub, audit & evidence packs
     └─ Cross cutting
         • Global search, command palette, analytics overview
         • Notifications center, My Tasks, Approvals inbox
         • Admin console (RBAC, integrations, observability, DLQs)
```
- **Navigation Pattern**: Primary sidebar grouped by domain, top-level tabs for Website vs Auth surfaces. Secondary sidebar within modules (e.g., REMS) for sub-features. Breadcrumbs reflect shared IDs.
- **Routing Prefixes (Next.js /app)**
  - `/` Public site (marketing)
  - `/portal/*` Auth shell
  - `/portal/rems/*` (operations & marketing) with nested segments
  - `/portal/afms/*`
  - `/portal/admin/*`
  - Shared utilities `/portal/search`, `/portal/command`, `/portal/audit`

## 3. RBAC & Approvals in UI
| Layer | Roles | Key Permissions | Approval Gates |
|-------|-------|-----------------|----------------|
| Public | Visitor | Read listings | Consent gates (checkbox + policy links) |
| REMS Marketing | Marketing Manager, Analyst | Manage campaigns, creatives | Publishing requires dual Admin for budgets > threshold |
| REMS Ops | Sales Agent, Ops Manager | Lead/deal CRUD, site visits, tasks | Deal approvals: Draft → Pending Review (Sales Manager) → Approved (Ops)
| AFMS | Finance Clerk, Controller | Invoice/receipt/journal actions | Receipts ≥ X require dual Admin; journals require Controller approval
| Admin | Admin1, Admin2 | RBAC config, tokens, refunds, exports | Dual control + step-up prompt + audit preview |

Approval States UI Chips: **Draft**, **Pending Review**, **Approved**, **Rejected**, **Scheduled**, **Executed**, **Rolled Back**. State machine visualized within steppers/timelines. High-risk actions show step-up modal (OTP/TOTP) + audit summary (who/what/when/idempotency key) + Admin1/Admin2 signature capture.

## 4. Design System Tokens (Dark + Light)
```css
:root {
  --font-sans: 'Sora', 'Inter', system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  --font-mono: 'JetBrains Mono', 'SFMono-Regular', Menlo, monospace;
  --color-brand-50: #e8f6ff;
  --color-brand-100: #c7e9ff;
  --color-brand-200: #97d6ff;
  --color-brand-300: #5cbfff;
  --color-brand-400: #2ba9ff;
  --color-brand-500: #0089f2;
  --color-brand-600: #006dcb;
  --color-brand-700: #0054a1;
  --color-brand-800: #003d78;
  --color-brand-900: #002f5b;
  --color-surface-0: #f7f9fc;
  --color-surface-100: #edf1f7;
  --color-surface-900: #0b1220;
  --color-text-strong: #0f1a2b;
  --color-text-muted: #5b6b86;
  --color-border: #d6dfef;
  --color-success: #12b76a;
  --color-warning: #f79009;
  --color-error: #f04438;
  --color-info: #2e90fa;
  --radius-xs: 0.25rem;
  --radius-sm: 0.375rem;
  --radius-md: 0.5rem;
  --radius-lg: 0.75rem;
  --radius-xl: 1rem;
  --shadow-sm: 0 1px 2px rgba(15,26,43,0.08);
  --shadow-md: 0 8px 20px rgba(7,15,29,0.12);
  --shadow-lg: 0 20px 45px rgba(3,8,20,0.18);
  --space-1: 0.25rem; --space-2: 0.5rem; --space-3: 0.75rem;
  --space-4: 1rem; --space-5: 1.25rem; --space-6: 1.5rem;
  --space-8: 2rem; --space-10: 2.5rem; --space-12: 3rem;
  --transition-normal: 200ms cubic-bezier(0.4, 0, 0.2, 1);
  --transition-slow: 400ms cubic-bezier(0.4, 0, 0.2, 1);
}
[data-theme='dark'] {
  --color-surface-0: #050810;
  --color-surface-100: #0f1729;
  --color-text-strong: #f4f6fb;
  --color-text-muted: #9fb0cc;
  --color-border: #1f2a44;
  --shadow-sm: 0 1px 2px rgba(0,0,0,0.6);
  --shadow-md: 0 8px 20px rgba(0,0,0,0.45);
  --shadow-lg: 0 20px 45px rgba(0,0,0,0.55);
}
```
- Include CSS variables for role accents (Sales, Marketing, Finance) to tint dashboards.
- Motion rules: entrance fade/slide for modals (200ms), skeleton shimmer (1200ms linear).

## 5. Component Library (React/TS)
| Component | Variants | Notes |
|-----------|----------|-------|
| `AppShell` | `light/dark`, `collapsed sidebar` | Contains brand switcher, global top bar, RBAC-driven nav |
| `SidebarNav` | grouped sections | Accepts `NavNode[]` with `scopes` array. Hidden if user lacks scope |
| `TopBar` | search input, command, tasks, profile | Shows step-up prompts when action flagged |
| `GlobalSearch` | overlay, debounced | Query across listings, leads, deals, receipts using search index |
| `CommandPalette` | `Cmd+K` overlay | Actions filtered by permission + idempotency key injection |
| `DataTable` | `virtualized`, `selectable`, `dense` | Built-in filters, column store, quick actions |
| `Stepper` | statuses | For approvals, payments, transfer workflow |
| `Timeline` | audit + activity | Accepts correlation IDs + filter chips |
| `RecordHeader` | breadcrumbs, statuses | Always shows IDs + copy-to-clipboard |
| `InsightTile` | KPI tile, drill link | Variation for dashboards; includes state badges |
| `Drawer` / `Modal` | form vs summary | Auto-inject audit summary for destructive ops |
| `Toast` | success/error/info | Actionable with undo (where safe) |
| `EmptyState` | CTA + docs link | Align iconography per domain |
| `ErrorState` | error codes, correlation ID | Provide retry/report actions |
| `Skeleton` | rectangular/list/card | For data loading |
| `ApprovalBadge` | statuses | color-coded per state |
| `SyncStatusPill` | `Local`, `Queued`, `Synced`, `Failed` | Tied to offline engine |
| `OutboxList` | queued actions | supports retry, cancel, inspect payload |
| `AuditTrailViewer` | filter bar, timeline | displays actor, action, entity, correlation |

All components exposed via `/src/design-system/index.ts` for reuse.

## 6. Key Screens & Validation Rules
### Unified Dashboard (/portal/dashboard)
- Metrics: leads, visits, reservations, cleared deposits/finals, revenue, arrears, pending transfers, reconciliation backlog, marketing spend efficiency.
- Layout: hero narrative banner, KPI grid, role-specific tabs (Sales/Marketing/Finance). Each card links to filtered list.
- Validation: KPI tiles require matching scope; if AFMS data stale >15m, show warning badge.

### Lead Profile (/portal/rems/leads/[leadId])
- Panels: Overview, Attribution (campaign, landing variant, UTMs, click IDs), Consent & Preferences, Engagement Timeline, Next Best Action, Conversion path.
- Stage transitions locked: Lead → Qualified → Reservation with approvals. Step-up for manual data edits (PII).
- Validation: cannot convert to deal without consent + verified contact.

### Deal Workspace (/portal/rems/deals/[dealId])
- Sections: Reservation summary, Payment plan timeline (linked to AFMS schedule), Documents checklist, Tasks/approvals, Transfer readiness indicator.
- Finance snapshot: read-only AFMS data (cleared/unpaid). No ledger edit access.
- Deal Health chip merges arrears risk, docs, tasks, blockers (score algorithm).

### Plot Inventory View (/portal/rems/plots)
- Map/table toggle, filters (county, sub county, project, status). Map uses tile layer + shape overlays.
- Inventory state badges (Draft, Available, Reserved, Sold, Locked, Archived) with tooltip describing gate criteria.
- Bulk actions panel → queue with approvals + offline outbox indicator.

### Finance Posting & Reconciliation (/portal/afms/reconciliation)
- Receipt posting view: left column statement lines, middle auto-match suggestions, right resulting journal preview.
- Manual adjustment modal enforces reason codes, attachments, dual approval for >threshold.
- Period status banner (Open/Closed). Back-date attempts trigger warning + block if closed.

### Reports Hub (/portal/reports)
- Report catalog grouped (Sales, Profitability, Commission, Cash, Aged Receivables, Arrears Heatmaps, Marketing performance tied to AFMS conversions).
- Drill-through path: Report line → Journal → Receipt → Statement line → Evidence pack. Provide breadcrumb + open-in-drawer options.
- Exports: watermark overlay, export log entry, requires Admin approval + step-up for sensitive sets.

## 7. Integration Flows & UI Hooks
1. **Website Lead Capture** → Integration layer validates consent, stores lead, returns confirmation + optional visit scheduling.
2. **Lead Inbox** shows origin context, recommended actions. Accept/reserve actions call integration layer write endpoints (with idempotency keys) and show audit summary.
3. **Deal → AFMS Payment Schedule**: Deal approval triggers AFMS tasks; UI shows pending until AFMS returns schedule reference.
4. **AFMS Receipts** send cleared milestones to REMS, updating dashboards, plot states, marketing attribution.
5. **Transfer completion** blocked until AFMS confirms final payment + documents complete; UI displays dependencies.

## 8. Offline, Sync & Conflict Handling
- **Sync Status Component** always visible (footer bar). States: Local (draft), Queued (payload staged), Synced (confirmed), Failed (retry/cancel).
- **Outbox Page** accessible from top bar > sync indicator. Shows queued actions, attempt count, failure reasons, safe replay/cancel.
- **Conflict Resolution Drawer**: diff viewer (field-level), actor/time labels, inline approvals for merges. Sensitive merges require dual approval.
- **Audit Trail Viewer**: filter by entity, actor, action type, time range; correlation IDs link cross-modular events.

## 9. Performance & Reliability UX
- Public listings served via search index with caching; filters debounced (250ms). Anti-bot challenges on write forms.
- Background jobs for heavy tasks with progress statuses in UI (reports, statement imports, connectors). Show `Processing`, `Preparing Download`, `Ready`.
- Observability dashboard (Admin): connector health, DLQ backlog, reconciliation delays, SLO badges.

## 10. AI Assistant UX with Governance
- Embedded chat in REMS/AFMS side drawer. Scope indicator lists modules/data accessible given user scopes.
- AI can draft communications, creative copy, reconciliation suggestions; user must confirm. High impact actions (publish ads, spend changes, refunds, journals, exports, RBAC edits) require Admin approval + AI action ledger entry.
- AI ledger panel per record logs prompt, data used, proposed action, approvals.

## 11. Accessibility & Testing Checklist
- WCAG 2.1 AA compliant contrast and focus states.
- Keyboard navigation for command palette, drawers, tables (roving tabindex).
- Screen-reader labels for state chips, map markers, KPI deltas.
- Testing: visual regression (Chromatic), interaction tests (Playwright), accessibility snapshots (axe), offline/resync cypress flows, RBAC snapshot tests verifying hidden modules per scope, approval workflow unit tests (state transitions), audit trail e2e verifying correlation IDs.

## 12. Delivery Sequence (Implementation Plan)
1. **Foundations**: Layout shell, tokens, theming, RBAC-driven nav, search + command palette, audit timeline.
2. **Core flows**: Unified dashboard, Lead profile, Deal workspace, Plot inventory, Reconciliation, Reports hub (scaffolds + data contracts).
3. **Marketing orchestration**: Campaigns, creatives, attribution dashboards with AFMS conversion gating.
4. **Advanced operations**: Offline outbox, conflict resolution, admin observability dashboards, AI action ledger, export guardrails.

## 13. Prototype Guidance
- Build clickable prototype (Figma or Storybook) mirroring Next.js route map. Primary journeys: (a) Lead capture → Lead inbox → Deal workspace → AFMS receipts → Transfer completion; (b) Marketing campaign → Attribution dashboard; (c) Finance reconciliation → Reports.
- Prototype components correspond 1:1 with React implementations to minimize drift.
