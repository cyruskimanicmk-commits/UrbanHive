Migration Checklist (Monolith → Website, REMS, AFMS)
====================================================

1) Code moves
- Website: move marketing_site, frontend into /website; re-point imports to shared/core-domain and Integration Layer client.
- REMS: move core, listings, leads, marketing, dashboard, desktop_app into /rems; remove direct finance calls; add Integration Layer adapters.
- AFMS: move finance (and finance tests) into /afms; expose commands/events only via Integration Layer.
- Shared: move shared_rbac, shared_audit, monitoring, graphql_schema into /shared packages; publish versions.

2) Config/env
- Copy ops/env/.env.*.example per module; set module-specific DB URLs; shared JWT keys in .env.shared.
- Update settings to read module env files; remove cross-module DB connections.

3) Interface boundaries
- Replace cross-app imports with shared package SDKs.
- Add Integration Layer client adapters in each module for interop.
- Keep legacy routes under /api/v1/legacy/* proxied via gateway during transition.

4) Data
- Split DBs: website, rems, afms, integration, audit.
- Migrate finance data into AFMS DB; REMS keeps UUID references only.
- Enable outbox and idempotency on all event producers.

5) Security & RBAC
- Enforce Admin1/Admin2 as only super-admins; dual control for high-risk actions.
- Service-to-service JWT with rotated keys; mTLS optional.

6) Testing & cutover
- Contract tests against shared schemas and gateway routes.
- E2E: listing publish → lead capture → deal → invoice/receipt → journal.
- Monitor legacy proxy usage; remove after expiry.
