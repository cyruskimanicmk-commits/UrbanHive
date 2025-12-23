# RBAC Policy Matrix

## Roles
- **Admin1**: Privileged role for accessing productivity dashboards and reports. Unique identity with MFA.
- **Admin2**: Privileged role for accessing productivity dashboards and reports. Unique identity with MFA.
- **Staff**: Regular employees who generate telemetry events.
- **Manager**: May have limited access to some reports (not specified in requirements).

## Permissions Matrix

| Resource/Action | Admin1 | Admin2 | Staff | Manager |
|-----------------|--------|--------|-------|---------|
| Ingest Telemetry Events | ✓ | ✓ | ✓ | ✗ |
| View Sessions (Admin Console) | ✓ | ✓ | ✗ | ✗ |
| View Work Items (Admin Console) | ✓ | ✓ | ✗ | ✗ |
| View Approvals (Admin Console) | ✓ | ✓ | ✗ | ✗ |
| Generate Reports | ✓ | ✓ | ✗ | ✗ |
| Export Reports (PDF/Excel) | ✓ | ✓ | ✗ | ✗ |
| Drill-down into Reports | ✓ | ✓ | ✗ | ✗ |
| Request Approvals | ✓ | ✓ | ✓ | ✓ |
| Decide Approvals (Dual Control) | ✓ (with Admin2) | ✓ (with Admin1) | ✗ | ✗ |
| Modify Monitoring Policy | ✓ (with Admin2) | ✓ (with Admin1) | ✗ | ✗ |
| Disable Logging | ✓ (with Admin2) | ✓ (with Admin1) | ✗ | ✗ |
| Change RBAC Policy | ✓ (with Admin2) | ✓ (with Admin1) | ✗ | ✗ |
| Rotate Integration Tokens | ✓ (with Admin2) | ✓ (with Admin1) | ✗ | ✗ |
| Approve Refunds | ✓ (with Admin2) | ✓ (with Admin1) | ✗ | ✗ |
| Close Accounting Periods | ✓ (with Admin2) | ✓ (with Admin1) | ✗ | ✗ |

## Enforcement Points
- **Authentication**: All access requires valid JWT from SSO/MFA.
- **Authorization**: Custom permission classes (e.g., Admin1Or2Permission) check user roles via shared_rbac.
- **Dual Control**: Sensitive operations require sequential approval from both Admin1 and Admin2.
  - Workflow: Admin1 initiates request, Admin2 approves/rejects.
  - Logged in Approval model with audit trail.
- **Scope Enforcement**: Row-level security via user scopes in integration layer.
- **Audit Logging**: All access to dashboards, exports, and policy changes logged immutably.

## Proof of Restriction
- Only Admin1Or2Permission allows access to AdminConsoleViewSet and ReportViewSet.
- Telemetry ingestion open to authenticated users but scoped by RBAC.
- Exports restricted and signed, with access logged.
- No other roles can view productivity data or generate reports.
