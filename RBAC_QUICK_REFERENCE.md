# RBAC Quick Reference Guide
## UrbanHive Property Management System

---

## Role Permissions Summary

### 🔴 Admin
**Can do everything**
- Manage users, roles, permissions
- Access all audit logs
- Change system settings
- All property, finance, lease operations

**Restrictions:**
- Critical actions require approval from another admin

---

### 🟠 Property Manager
**Daily Operations**
- ✅ Create/edit properties, leases, tenants
- ✅ Manage maintenance requests
- ✅ Send communications
- ✅ View financial records (read-only)

**Restrictions:**
- ❌ Cannot delete financial records
- ❌ Cannot approve payouts
- ❌ Cannot change system settings
- ❌ Cannot manage users

---

### 🟡 Finance Officer
**Financial Management**
- ✅ Full access to financial records
- ✅ Create, edit, delete receipts (with approval)
- ✅ Reverse transactions (with approval)
- ✅ Approve refunds and payouts
- ✅ Export financial data

**Restrictions:**
- ❌ Cannot edit properties or leases
- ❌ Cannot manage users
- ❌ Cannot change system settings

---

### 🟢 Clerk
**Basic Support**
- ✅ View properties, leases, tenants
- ✅ Create maintenance requests
- ✅ Upload documents
- ✅ Send emails

**Restrictions:**
- ❌ Cannot edit financial records
- ❌ Cannot delete anything
- ❌ Cannot approve requests
- ❌ Cannot export data

---

### 🔵 Read-Only User
**View Only**
- ✅ View properties, leases, tenants
- ✅ View basic reports
- ✅ View documents

**Restrictions:**
- ❌ Cannot create/edit/delete anything
- ❌ Cannot view financial details
- ❌ Cannot export data

---

## Actions Requiring Approval

### 🚨 CRITICAL (2 Approvals Required)

- Delete user account
- Delete role
- Change system settings
- Export sensitive data
- **Delete financial record**
- **Reverse transaction**

### ⚠️ HIGH (1 Approval Required)

- Reset password
- Assign role
- Modify permissions
- Deactivate account
- Adjust payment schedule
- Approve large payout
- Terminate lease
- Modify lease terms

### ℹ️ MEDIUM (Conditional Approval)

- Publish property (approval by senior PM)
- Approve maintenance costs above threshold

---

## Quick Permission Checks

### In Python Code

```python
from core.rbac.permission_enforcement import PermissionChecker, require_permission
from core.rbac.role_definitions import PermissionRegistry

# Check permission
user = request.user
can_edit = PermissionChecker.check_permission(
    user, 
    PermissionRegistry.PROPERTY_EDIT, 
    raise_exception=False
)

# Use decorator
@require_permission(PermissionRegistry.FINANCE_EDIT_RECEIPT)
def edit_receipt(request, receipt_id):
    # Only finance officers and admins can access
    pass
```

### In Django Views

```python
from django.contrib.auth.decorators import login_required
from core.rbac.permission_enforcement import require_permission, require_approval
from core.rbac.role_definitions import PermissionRegistry

@login_required
@require_permission(PermissionRegistry.PROPERTY_EDIT)
def update_property(request, property_id):
    # Implementation
    pass

@login_required
@require_approval("finance.delete_receipt")
@require_permission(PermissionRegistry.FINANCE_DELETE_RECEIPT)
def delete_receipt(request, receipt_id):
    # Requires both permission AND approval
    pass
```

### In DRF ViewSets

```python
from rest_framework import viewsets
from rest_framework.decorators import action
from core.rbac.permission_enforcement import PermissionChecker
from core.rbac.role_definitions import PermissionRegistry

class PropertyViewSet(viewsets.ModelViewSet):
    
    def create(self, request, *args, **kwargs):
        # Check permission
        PermissionChecker.check_permission(
            request.user,
            PermissionRegistry.PROPERTY_CREATE,
            raise_exception=True
        )
        return super().create(request, *args, **kwargs)
    
    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        # This requires approval
        # Check approval status first
        pass
```

---

## Common Scenarios

### Scenario 1: Assign Role to User

```python
from integration_layer.core.models.user import User, Role, UserRole
from core.rbac.permission_enforcement import PermissionAuditLogger

# Admin assigns Property Manager role to user
admin = request.user
target_user = User.objects.get(email="newpm@company.com")
pm_role = Role.objects.get(name="Property Manager")

# Create assignment
UserRole.objects.create(
    user=target_user,
    role=pm_role,
    assigned_by=admin
)

# Log the assignment
PermissionAuditLogger.log_role_assignment(
    admin, target_user, "Property Manager"
)
```

### Scenario 2: Request Approval for Critical Action

```python
from core.rbac.governance_framework import ApprovalWorkflowManager

workflow_manager = ApprovalWorkflowManager()

# Create approval request
request = workflow_manager.create_approval_request(
    action="finance.delete_receipt",
    requested_by=request.user.email,
    reason="Duplicate entry, incorrect amount posted",
    metadata={"receipt_id": receipt.id}
)

# Return pending status to user
return Response({
    "status": "pending_approval",
    "approval_request_id": request.id,
    "message": "Request submitted for approval"
}, status=202)
```

### Scenario 3: Approve a Request

```python
from core.rbac.governance_framework import ApprovalWorkflowManager

workflow_manager = ApprovalWorkflowManager()
approver = request.user
approver_role = "Finance Officer"

# Approve request
success, message = workflow_manager.approve_request(
    request_id=approval_request_id,
    approver=approver.email,
    approver_role=approver_role,
    comments="Verified duplicate. Approved."
)

if success:
    # Check if fully approved
    if "fully approved" in message.lower():
        # Execute the action
        pass
```

### Scenario 4: Check Unauthorized Attempt

```python
from core.rbac.permission_enforcement import PermissionChecker
from rest_framework.exceptions import PermissionDenied

try:
    PermissionChecker.check_permission(
        user,
        PermissionRegistry.USER_CREATE,
        raise_exception=True
    )
    # Permission granted, proceed
    
except PermissionDenied as e:
    # Permission denied, already logged
    # Return error to user
    return Response({
        "error": "Permission denied",
        "message": str(e)
    }, status=403)
```

---

## Audit Log Queries

### View Recent Unauthorized Attempts

```python
from core.rbac.audit_models import RBACPermissionAuditLog, RBACPermissionType

# Get unauthorized attempts in last 24 hours
from datetime import datetime, timedelta

unauthorized = RBACPermissionAuditLog.objects.filter(
    event_type=RBACPermissionType.UNAUTHORIZED_ATTEMPT,
    timestamp__gte=datetime.now() - timedelta(days=1)
).order_by('-timestamp')

for log in unauthorized:
    print(f"{log.timestamp} - {log.user_email} attempted {log.permission}")
```

### View User's Access History

```python
# Get all access attempts for a user
user_logs = RBACPermissionAuditLog.objects.filter(
    user_email="user@company.com"
).order_by('-timestamp')[:100]

for log in user_logs:
    print(f"{log.timestamp} - {log.event_type} - {log.status}")
```

### View Approval Requests

```python
from core.rbac.audit_models import RBACApprovalAuditLog

# Get pending approval requests
pending_approvals = RBACApprovalAuditLog.objects.filter(
    status="pending"
).order_by('timestamp')

for approval in pending_approvals:
    print(f"Action: {approval.action}")
    print(f"Requested by: {approval.requested_by_email}")
    print(f"Reason: {approval.request_reason}")
```

---

## Security Alerts

### Check for Suspicious Activity

```python
from core.rbac.audit_models import RBACSecurityAlert

# Get unresolved high-priority alerts
alerts = RBACSecurityAlert.objects.filter(
    is_resolved=False,
    severity__in=["high", "critical"]
).order_by('-timestamp')

for alert in alerts:
    print(f"{alert.severity.upper()}: {alert.alert_type}")
    print(f"User: {alert.user_email}")
    print(f"Description: {alert.description}")
    if alert.requires_manual_review:
        print("⚠️ Requires manual review")
```

---

## Testing

### Run All RBAC Tests

```bash
# Run pytest
pytest tests/test_rbac_validation.py -v

# Run validation scenarios
python scripts/execute_rbac_validation.py
```

### Test Specific Role

```bash
# Test Property Manager permissions
pytest tests/test_rbac_validation.py::TestPropertyManagerPermissions -v
```

---

## Troubleshooting

### User Cannot Access Feature

**Steps:**
1. Check user's roles: `user.user_roles.all()`
2. Check role's permissions: `role.permissions.all()`
3. Check audit logs for denial reason
4. Verify user account is active

### Approval Not Working

**Steps:**
1. Check if policy exists for action
2. Verify approver has correct role
3. Check approval request status
4. Verify request hasn't expired

### Permission Check Failing

**Steps:**
1. Verify permission exists in database
2. Check permission is assigned to role
3. Check user has role assigned
4. Review audit logs for details

---

## Best Practices

### ✅ DO

- Always use permission decorators on views
- Log all access attempts
- Require approval for high-risk actions
- Review audit logs regularly
- Test permission changes thoroughly
- Document custom permissions

### ❌ DON'T

- Hardcode user checks in views
- Skip permission checks for "internal" functions
- Delete audit logs
- Allow self-approval
- Grant excessive permissions
- Ignore security alerts

---

## Support

For issues or questions:
- Review audit logs first
- Check this quick reference
- Consult full documentation: `RBAC_GOVERNANCE_FRAMEWORK.md`
- Contact security team for access issues

---

**Last Updated:** December 19, 2025  
**Version:** 1.0















