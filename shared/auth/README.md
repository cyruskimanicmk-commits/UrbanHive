Shared authentication services: SSO (Google, Microsoft 365), MFA enforcement, JWT issuance/verification, service-to-service tokens, token rotation, session mgmt for portal.

Rules
- Publish as internal package; modules consume via versioned dependency.
- No module-local secrets; rely on env/secret manager.
- Provide Django/DRF middlewares and desktop agent interceptors.
- Support signed service JWT (audience per module) and HMAC for webhooks.
