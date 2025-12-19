# Environment Hardening Checklist

## Development
- Separate `.env.dev`; never reuse staging/prod secrets
- Sandbox keys for payments/CRM; disable real money flows
- DEBUG=True only on localhost; CORS allow only localhost origins
- Restrict `/admin` (IP/VPN if possible)
- Use anonymized seed data; block outbound email except dev inbox
- Limit upload sizes/types; virus scan optional in dev
- Sentry (dev project) low sample; console logs; verbose Celery logs
- Pre-commit hooks (format, lint, secrets scan)
- Contract tests: `/api/schema`, GraphQL introspection

## Staging
- Separate `.env.staging`; unique DB/Redis/S3; sandbox gateways
- Distinct JWT signing key; short access token lifetime
- DEBUG=False; CORS to staging domains; HSTS low max-age
- Strict CSP for staging CDNs; `/admin` behind VPN/SSO; staff-only
- Synthetic/anonymized datasets; KYC virus scan enabled
- Sentry (staging project) alerts to engineering
- Prometheus scrape + non-paging alerts for SLA breaches
- Feature flags default off; canary to internal users
- Load-test smoke: p95 < 500ms before promote

## Production
- Rotate secrets 90 days; store in vault; short-lived cloud creds
- Separate env per region; unique JWT keys; SameSite=Lax; cookie domain locked
- DEBUG=False; strict CSP (no `unsafe-inline`); HSTS 31536000; XFO=DENY; Referrer-Policy strict-origin-when-cross-origin
- IP allowlist + SSO for `/admin`; WAF/rate limits on `/api` and `/webhooks`
- KYC hash-at-rest; PII masked end-to-end; DLP in logs
- Backups tested; PITR; at-rest + in-transit encryption
- SLOs: API p95 < 500ms; event delivery SLAs; error budget
- Paging alerts: 5xx > 1%/5m; queue backlog; webhook failure rate; Redis >80% mem
- Runbooks: payments, webhooks, SLA breach, reconciliation
- DR plan tested; canary/blue-green; <5m rollback
