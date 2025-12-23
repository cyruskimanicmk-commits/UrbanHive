Shared RBAC services: roles, permissions, scopes (county/project/department), and enforcement middleware for HTTP and message consumers.

Rules
- Admin1 and Admin2 are only super-admins; dual control enforced via shared/policy.
- Provide decorators/middleware for API gateway, services, and desktop agent.
- Role/permission catalogs versioned; changes require migration notes.
