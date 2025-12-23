# Integration Layer Test Plan

## Unit Tests

### Core Services
- [ ] `LeadService.create_lead()` - creates lead with deduplication
- [ ] `LeadService.update_lead()` - updates lead attributes
- [ ] `DeduplicationService.find_duplicate()` - finds duplicate leads
- [ ] `EventService.track_event()` - tracks events correctly

### RBAC
- [ ] `has_permission()` - checks user permissions correctly
- [ ] `get_user_permissions()` - returns all user permissions
- [ ] Role assignment and permission inheritance

## Integration Tests

### API Endpoints
- [ ] `POST /api/v1/leads/create/` - creates lead and queues sync
- [ ] `GET /api/v1/leads/` - returns leads with RBAC check
- [ ] `POST /api/v1/events/track/` - tracks event and forwards
- [ ] `POST /api/v1/sync/push/` - processes desktop sync changes
- [ ] `GET /api/v1/sync/pull/` - returns changes for desktop sync
- [ ] `POST /api/v1/social/drafts/` - creates draft with RBAC
- [ ] `POST /api/v1/webhooks/zoho/` - processes Zoho webhook

### Connectors
- [ ] Zoho CRM connector syncs lead correctly
- [ ] Meta Conversions API sends events correctly
- [ ] Google Ads connector sends conversions correctly
- [ ] OAuth token refresh works correctly

## Contract Tests

### API Contracts
- [ ] Lead creation request/response matches OpenAPI spec
- [ ] Event tracking request/response matches spec
- [ ] Webhook payload matches expected format

## End-to-End Tests

### Lead Flow
1. User submits form on website
2. Lead created in integration layer
3. Lead synced to Zoho CRM
4. Tasks created in Zoho Projects
5. Event forwarded to Meta CAPI and Google Ads

### Desktop Sync Flow
1. User creates lead in desktop app (offline)
2. Desktop app comes online
3. Changes pushed to integration layer
4. Integration layer syncs to Zoho
5. Changes pulled back to desktop app

### Social Publishing Flow
1. User drafts post (with RBAC check)
2. Post requires approval
3. Approver approves post
4. Post published to Meta and LinkedIn
5. Audit log created

## Performance Tests

- [ ] API response time < 200ms (p95)
- [ ] Can handle 1000 leads/minute
- [ ] Webhook processing < 100ms
- [ ] Sync operations complete within timeout

## Security Tests

- [ ] Webhook signature verification
- [ ] Idempotency key prevents duplicate processing
- [ ] RBAC permissions enforced correctly
- [ ] OAuth tokens encrypted at rest
- [ ] PII hashed before sending to analytics

## Test Data

- Sample leads with various sources
- Sample events with different types
- Sample OAuth tokens (encrypted)
- Sample webhook payloads





