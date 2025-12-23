## UrbanHive REMS/AFMS/Website execution plan (integration-first, read-optimized web)

Authoritative scope: Website + landing read surfaces; Integration Layer as single write ingress (signed webhooks, idempotency keys, outbox, retries, DLQ, connector health scoring); REMS as the only operational console (listings, sales workflow, approvals, marketing orchestration, offline); AFMS as monetary source of truth (reconciliations, journals, period control); shared canonical IDs.

### 1) Canonical IDs and shared references
- IDs: ListingId, PlotId, DealId, CustomerId, ReceiptId, InvoiceId, JournalId, LocationId, SessionId, LeadId, SegmentId, ExportJobId.
- Rules: Plot 1:1 Listing (unique constraint). Canonical public URL per listing. All events include ListingId + LocationId + LeadId + DealId when applicable.

### 2) Domain model (entities → columns → constraints)
- **listing**: id (pk), plot_id (unique fk), project_id fk, location_id fk, canonical_url unique, status (draft/approved/published/archived), visibility (public/internal/archived), published_at, search_index_version int, attrs jsonb, created_at, updated_at.
- **plot**: id (pk), project_id fk, listing_id unique fk, lat, lng, google_place_id, geometry (geojson), zoning, availability_state (derived from AFMS confirmations), created_at, updated_at.
- **landing_page_variant**: id, listing_id fk, canonical_url, variant_url unique, utm_source/medium/campaign/content/term, gclid_template, fbclid_template, tracking_template jsonb (immutable), created_at.
- **social_job** / **ad_job**: id, listing_id fk, platform (meta/google/linkedin/x/tiktok), platform_campaign_id, platform_adset_id, platform_ad_id, status (draft/pending_approval/approved/scheduled/published/failed), required_checks jsonb, approvals jsonb, audit_log jsonb, health_score float, scheduled_at, published_at, last_reconciled_at.
- **measurement_linkage**: id, listing_id fk, deal_id fk, lead_id fk, location_id fk, session_id, utm bundle, click ids (gclid/fbclid), first_touch_ts, last_touch_ts, attribution_model, version.
- **event_gateway_event**: id, name, source (web/ads/email/sms), listing_id, lead_id, deal_id, location_id, session_id, payload jsonb, dedup_key unique, signature, status (accepted/fanned_out/failed/dlq), meta_receipt jsonb, google_receipt jsonb, dlq_ref, retries.
- **lead**: id, master_lead_id, phone, email, dedup_hash (unique), consent_state, utm bundle, click ids, stage (new/contacted/qualified/visit_booked/reserved/sold), owner_user_id, suppression_flags jsonb, created_at, updated_at.
- **segment**: id, name, definition jsonb, refresh_strategy (on_write/scheduled/manual), version, last_built_at.
- **message_campaign**: id, channel (email/sms/whatsapp), segment_id, template_id, schedule, approval_refs jsonb, status, deliverability_metrics jsonb, suppression_rules jsonb, audit_log jsonb.
- **export_job**: id, scope, filters jsonb, format (csv/excel/sheets), rbac_context jsonb, approvals jsonb, download_link, share_link, status, audit_log jsonb, created_by, created_at.
- **audit_event**: id, event_type, actor_id, actor_role, scopes jsonb, subject_type, subject_id, action, from_state, to_state, approvals jsonb, timestamp, client_ip, user_agent, signature, reason, notes.

### 3) Migrations (sequenced)
1) Shared IDs + constraints: create listing, plot, location, landing_page_variant, social_job, ad_job, measurement_linkage, event_gateway_event tables; unique(plot_id), unique(listing.canonical_url), unique(landing_page_variant.variant_url), unique(event_gateway_event.dedup_key).
2) RBAC extensions: add scope tables (county/project/department), role, permission, role_permission, user_role_assignment scoped; approval tables for high-risk actions.
3) Audit table + triggers: emit audit_event rows on stateful transitions (publish, spend change, token rotation, export share).
4) Messaging/export tables: segment, message_campaign, export_job, suppression lists.

### 4) Integration/event flow
- Website/Landing: read-only; forms POST → Integration Layer /lead-intake with signature + idempotency key; rate limiting + bot controls.
- Integration Layer: enqueue_outbox(event_type, aggregate_id, payload) → Celery/worker dispatch → signed webhooks to REMS/AFMS. Retries with backoff; DLQ with reason; health scoring per connector.
- Event Gateway (server-side): accepts normalized events (ListingView, LeadSubmit, VisitBook, ReservationRequest, DepositCleared, FinalPaymentCleared, TransferCompleted). DepositCleared/FinalPaymentCleared only accepted from AFMS origin.
- AFMS ↔ REMS contract: REMS emits ReservationRequest; AFMS confirms DepositCleared/FinalPaymentCleared after reconciliation; REMS transitions inventory to Reserved/SoldComplete only on AFMS confirmation. AFMS posts offline conversions; Integration Layer forwards to Meta/Google.
- Search index: on listing publish in REMS → Integration Layer updates search index, creates LandingPageVariant (immutable tracking template), and creates SocialJob/AdJob in draft pending approvals.

### 5) API / OpenAPI surfaces (outline)
- Integration Layer:
  - POST /lead-intake (idempotent, signed)
  - POST /event-gateway (normalized events, dedup_key, signature)
  - POST /outbox/dispatch (internal worker)
- REMS Marketing/Inventory:
  - POST /listings/{id}/publish
  - POST /social-jobs; PATCH /social-jobs/{id}/{approve|schedule|publish}; GET /social-jobs/{id}/drift
  - POST /ad-jobs; same lifecycle
  - POST /segments; POST /message-campaigns; POST /exports; GET /drift/review-queue; POST /drift/{id}/resolve
- AFMS:
  - POST /funds/deposit-cleared; POST /funds/final-payment-cleared (authoritative)
  - GET /deals/{id}/payment-status
- Insights ingest:
  - POST /meta/insights (signed); POST /google/insights (signed)
- Exports:
  - POST /exports; GET /exports/{id}/download; POST /exports/{id}/share (RBAC + approvals)

### 6) RBAC + approvals
- Scopes: county, project, department (Marketing, Sales, Finance, Ops).
- Roles (examples): Marketing Drafter, Reviewer, Approver, Publisher; Finance Clerk/Approver; Sales Agent/Manager; Admin1, Admin2 (dual control).
- High-risk actions (require Admin1+Admin2 + step-up MFA): spend change, token rotation, paid media publish, exports with PII, permission changes.
- Enforcement: middleware checks scopes per API; approvals stored; audit event emitted per transition.

### 7) Audit events (schema pattern)
- Fields: event_type, actor_id, actor_role, scopes, subject_type, subject_id, action, from_state, to_state, approvals, timestamp, client_ip, user_agent, signature, reason, notes.
- Key events: PublishRequested, PublishApproved, SpendChanged, TokenRotated, ExportRequested, ExportDownloaded, ExportShared, DriftDetected, DriftResolved.

### 8) Connectors and health scoring
- Meta: system user token from vault; signed webhooks; periodic reconciliation (campaign/adset/ad status, spend); drift detection → review queue.
- Google: Measurement Protocol + Ads API; reconciliation on campaigns/budgets; upload offline conversions only from AFMS milestones.
- Adapters (LinkedIn/X/TikTok): common interface (create campaign/adset/ad, fetch insights, webhooks where available, reconciliation job, health score).
- Health score: uptime, error rate, latency, webhook freshness, reconciliation drift, token expiry proximity.

### 9) Tests (E2E/contract)
- Canonical URL enforcement on publish (unique); search index updated; variant created.
- Attribution persistence: UTM + gclid/fbclid captured at landing; stored on Lead, Session, Deal; survives dedup.
- Idempotent delivery: lead-intake/event-gateway same dedup_key → single record; outbox retries safe.
- AFMS-gated conversions: Reserved/SoldComplete only after DepositCleared/FinalPaymentCleared from AFMS.
- Lead dedupe: deterministic on phone/email/approved IDs; consent retained.
- Drift detection: simulate platform change → drift surfaced in review queue.
- RBAC enforcement: scope checks on publish, spend change, exports; step-up required for high-risk.
- Connector health scoring: degraded state triggers pause on publish/spend change.

### 10) Runbook (summaries)
- Connector outage: raise alert, pause publishes/spend changes, queue jobs, retry with backoff, fail to DLQ, show banner in REMS, reconcile when healthy.
- Webhook failure: retry; aged → reconciliation sync; validate signatures/timestamps.
- Attribution gaps: fallback to server-side events; flag missing gclid/fbclid; store UTM-only; log gaps for backfill.
- Token rotation: dual approval; rotate in vault; smoke test; resume queues; revoke old tokens.
- Reconciliation delays: hold state transitions; display “awaiting AFMS confirmation”; escalate on SLA breach.
- Performance: rate limit public writes; cache reads; monitor latency/error/backlog; autoscale workers; DLQ drain procedure.

### 11) Delivery phases
1) Foundation: shared IDs, constraints, migrations; Integration Layer idempotent ingress + outbox/DLQ; event gateway schema.
2) Publish pipeline: listing publish hook → search index + variant + jobs; canonical URL enforcement.
3) Connectors: Meta + Google full; adapters for LinkedIn/X/TikTok; reconciliation + drift surfacing.
4) AFMS milestones: enforce gating for Reserved/SoldComplete; offline conversion uploads from AFMS confirmations.
5) Messaging/exports: segments, campaigns, exports with RBAC + approvals + audit; Sheets connector controlled.
6) Hardening: health scoring, observability dashboards, E2E tests, runbook drills.
