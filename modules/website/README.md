Website Module
==============
Public discovery and client self-service for Kenya-wide listings, lead capture, consent capture, and client portal views. All cross-module interactions must flow through the Integration Layer using shared SDKs and canonical schemas.

Responsibilities
- Public listings search and SEO-friendly pages
- Lead and consent capture with privacy utilities
- Client portal views (deals, receipts, documents) via Integration Layer projections
- No direct DB or API calls to REMS/AFMS

## Department-Aware UI Widgets

All frontend dashboards and widgets must tag their data sources with the mandated department slugs to keep RBAC, alerts, and personalization aligned with backend governance:

| Widget Cluster | Department Owner | Frontend Behavior |
| --- | --- | --- |
| Lead funnels, campaign attribution, consent banners | `department:marketing` | Visible to Marketing roles by default; Sales sees read-only summaries. |
| Reservation queues, deal progress, customer communications | `department:sales` | Enables Sales-only quick actions; Customer Service receives limited view for follow-up. |
| Collections, payment reminders, receipting summaries | `department:finance` | Finance-only actions (reverse, resend receipts); others see anonymized values. |
| Listing readiness, project delivery milestones, site logistics | `department:listings`, `department:project_delivery` | Controls which teams can edit vs. view gate statuses. |
| Compliance alerts, document packs, regulatory timers | `department:legal`, `department:risk_audit` | Requires Legal/Risk scopes; other roles see escalation prompts only. |
| IT/Security status, integration health, RBAC changes | `department:it_security` | Admin/IT dashboards show full telemetry; other departments receive outage banners. |

Components should include a `data-department-owner` attribute (and optional `data-supporting-departments`) so shared UI utilities can auto-hide, mask, or highlight content based on the viewer’s scopes.

Integration Rules
- Use shared/core-domain schemas for DTOs
- Call Integration Layer REST/event endpoints via generated clients
- Enforce RBAC scopes from shared/rbac; portal auth via shared/auth
- Emit events through Integration Layer only
