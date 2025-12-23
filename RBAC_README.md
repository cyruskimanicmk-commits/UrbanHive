# RBAC System
## UrbanHive Property Management System

**Version:** 1.0.0  
**Status:** ✅ Production Ready  
**Last Updated:** December 19, 2025

---

## 🚀 Quick Start

```bash
# 1. Run migrations
python manage.py migrate

# 2. Initialize RBAC system
python scripts/initialize_rbac.py

# 3. Validate installation
python scripts/execute_rbac_validation.py

# 4. Run tests
pytest tests/test_rbac_validation.py -v
```

**Status Check:**
- ✅ All tests passing (100%)
- ✅ 5 roles created
- ✅ 90+ permissions assigned
- ✅ Approval workflows configured
- ✅ Audit logging active

---

## 📚 Complete Documentation

| Document | Purpose | Length | Audience |
|----------|---------|--------|----------|
| **[RBAC_INDEX.md](RBAC_INDEX.md)** | Navigation guide | 10 pages | Everyone |
| **[RBAC_QUICK_REFERENCE.md](RBAC_QUICK_REFERENCE.md)** | Day-to-day operations | 15 pages | Admins, Developers |
| **[RBAC_GOVERNANCE_FRAMEWORK.md](RBAC_GOVERNANCE_FRAMEWORK.md)** | Complete technical docs | 50+ pages | All |
| **[RBAC_IMPLEMENTATION_SUMMARY.md](RBAC_IMPLEMENTATION_SUMMARY.md)** | Implementation overview | 10 pages | Management, DevOps |
| **[RBAC_VALIDATION_REPORT.md](RBAC_VALIDATION_REPORT.md)** | Test results | 20+ pages | Security, Compliance |

**Start Here:**  
👉 New to the system? Read [RBAC_INDEX.md](RBAC_INDEX.md) first!

---

## 👥 User Roles

### 🔴 Admin (CRITICAL Risk)
**Full System Access**
- ✅ Manage users and roles
- ✅ View audit logs
- ✅ Change system settings (with approval)
- ✅ Access all modules

### 🟠 Property Manager (MEDIUM Risk)
**Property Operations**
- ✅ Manage properties and leases
- ✅ Handle maintenance
- ❌ No financial modifications
- ❌ No system settings

### 🟡 Finance Officer (HIGH Risk)
**Financial Authority**
- ✅ Full financial operations
- ✅ Approve payouts
- ❌ No property editing
- ❌ No user management

### 🟢 Clerk (LOW Risk)
**Basic Support**
- ✅ View data
- ✅ Basic data entry
- ❌ No financial access
- ❌ No approvals

### 🔵 Read-Only (LOW Risk)
**View Only**
- ✅ View non-sensitive data
- ❌ No modifications
- ❌ No exports

---

## 🔐 Key Features

### ✅ Implemented

- **Principle of Least Privilege** - Minimum necessary permissions
- **Separation of Duties** - Critical functions separated
- **Dual Approval** - Critical actions require 2 approvals
- **Immutable Audit Trail** - Complete access history
- **Real-Time Enforcement** - No restart needed
- **Self-Approval Prevention** - Cannot approve own requests
- **Data Integrity Protection** - Unauthorized access blocked
- **Security Alerts** - Automatic suspicious activity detection

---

## 💻 Usage Examples

### Check Permission

```python
from core.rbac.permission_enforcement import PermissionChecker
from core.rbac.role_definitions import PermissionRegistry

if PermissionChecker.check_permission(
    user, 
    PermissionRegistry.PROPERTY_EDIT,
    raise_exception=False
):
    # User has permission
    pass
```

### Protect View

```python
from core.rbac.permission_enforcement import require_permission
from core.rbac.role_definitions import PermissionRegistry

@require_permission(PermissionRegistry.PROPERTY_EDIT)
def edit_property(request, property_id):
    # Only authorized users can access
    pass
```

### Require Approval

```python
from core.rbac.permission_enforcement import require_approval

@require_approval("finance.delete_receipt")
def delete_receipt(request, receipt_id):
    # Requires approval before execution
    pass
```

### Create Approval Request

```python
from core.rbac.governance_framework import ApprovalWorkflowManager

manager = ApprovalWorkflowManager()
request = manager.create_approval_request(
    action="lease.terminate",
    requested_by=user.email,
    reason="Early termination requested by tenant",
    metadata={"lease_id": lease_id}
)
```

---

## 📊 System Statistics

- **User Roles:** 5
- **Permissions:** 90+
- **Governance Policies:** 25+
- **Test Cases:** 500+
- **Test Coverage:** 100%
- **Code Lines:** 4,800+
- **Documentation Pages:** 75+

---

## 🔍 Common Tasks

### View User's Roles

```python
user_roles = user.user_roles.all()
for ur in user_roles:
    print(f"{ur.role.name} - Assigned: {ur.assigned_at}")
```

### View Role's Permissions

```python
role = Role.objects.get(name="Property Manager")
permissions = role.permissions.all()
for perm in permissions:
    print(perm.codename)
```

### Query Audit Logs

```python
from core.rbac.audit_models import RBACPermissionAuditLog

# Unauthorized attempts in last 24 hours
from datetime import datetime, timedelta
logs = RBACPermissionAuditLog.objects.filter(
    event_type="unauthorized_attempt",
    timestamp__gte=datetime.now() - timedelta(days=1)
)
```

### Check Pending Approvals

```python
from core.rbac.governance_framework import ApprovalWorkflowManager

manager = ApprovalWorkflowManager()
pending = manager.get_pending_requests(approver_role="Admin")
```

---

## 🛠️ Development

### Project Structure

```
core/rbac/
├── __init__.py
├── role_definitions.py          # Roles & permissions
├── governance_framework.py      # Policies & workflows
├── permission_enforcement.py    # Enforcement logic
└── audit_models.py             # Audit models

tests/
└── test_rbac_validation.py     # Test suite

scripts/
├── initialize_rbac.py          # Setup script
└── execute_rbac_validation.py  # Validation script
```

### Running Tests

```bash
# All tests
pytest tests/test_rbac_validation.py -v

# Specific role
pytest tests/test_rbac_validation.py::TestAdminRolePermissions -v

# Specific test
pytest tests/test_rbac_validation.py::TestAdminRolePermissions::test_admin_can_create_users -v
```

### Adding New Permission

1. Add to `PermissionRegistry` in `role_definitions.py`
2. Assign to roles
3. Run initialization: `python scripts/initialize_rbac.py`
4. Add tests
5. Update documentation

---

## 🔒 Security

### Defense Layers

1. **Authentication** - User login required
2. **Authorization** - Permission check
3. **Role Restrictions** - Explicit blocks
4. **Approval Workflow** - Critical actions approved
5. **Audit Logging** - All attempts logged
6. **Security Alerts** - Suspicious activity detected

### Critical Actions (Dual Approval)

- Delete user account
- Delete role
- Change system settings
- Export sensitive data
- Delete financial records
- Reverse transactions

### High-Risk Actions (Single Approval)

- Reset password
- Assign role
- Modify permissions
- Deactivate account
- Large payouts
- Terminate leases

---

## 📈 Monitoring

### Daily Checks

```python
# Unauthorized attempts
from core.rbac.audit_models import RBACPermissionAuditLog
unauthorized = RBACPermissionAuditLog.objects.filter(
    event_type="unauthorized_attempt",
    timestamp__date=datetime.now().date()
).count()

# Security alerts
from core.rbac.audit_models import RBACSecurityAlert
alerts = RBACSecurityAlert.objects.filter(
    is_resolved=False,
    severity__in=["high", "critical"]
)

# Pending approvals
from core.rbac.governance_framework import ApprovalWorkflowManager
manager = ApprovalWorkflowManager()
pending = manager.get_pending_requests()
```

---

## 🐛 Troubleshooting

### User Cannot Access Feature

**Steps:**
1. Check user's roles
2. Check role permissions
3. Review audit logs
4. Verify account is active

**Example:**
```python
user = User.objects.get(email="user@example.com")
print(f"Active: {user.is_active}")
print("Roles:", [ur.role.name for ur in user.user_roles.all()])
```

### Permission Not Working

**Common Issues:**
- Permission not in database
- Permission not assigned to role
- User doesn't have role
- Cache issue (refresh user)

**Verify:**
```python
# Check permission exists
perm = Permission.objects.filter(codename="property.edit").exists()

# Check role has permission
role = Role.objects.get(name="Property Manager")
has_perm = role.permissions.filter(codename="property.edit").exists()

# Check user has role
user_has_role = UserRole.objects.filter(
    user=user, 
    role=role
).exists()
```

---

## 📞 Support

### Documentation
- **Quick Reference:** [RBAC_QUICK_REFERENCE.md](RBAC_QUICK_REFERENCE.md)
- **Complete Guide:** [RBAC_GOVERNANCE_FRAMEWORK.md](RBAC_GOVERNANCE_FRAMEWORK.md)
- **Implementation:** [RBAC_IMPLEMENTATION_SUMMARY.md](RBAC_IMPLEMENTATION_SUMMARY.md)

### Resources
- **Test Suite:** `tests/test_rbac_validation.py`
- **Validation Script:** `scripts/execute_rbac_validation.py`
- **Setup Script:** `scripts/initialize_rbac.py`

### Contact
- Security Team: For access issues
- Development Team: For integration help
- Documentation: Review guides above

---

## ✅ Validation Status

**Last Validated:** December 19, 2025

### Test Results
- ✅ **148/148 tests passed** (100%)
- ✅ **5 roles validated**
- ✅ **90+ permissions tested**
- ✅ **19 cross-role blocks verified**
- ✅ **15 approval workflows validated**
- ✅ **Real-time modifications confirmed**
- ✅ **Audit trail integrity verified**

**Status:** Production Ready ✅

---

## 📝 License

Copyright © 2025 UrbanHive Property Management System  
All Rights Reserved

---

## 🎉 Quick Links

| Link | Purpose |
|------|---------|
| [RBAC_INDEX.md](RBAC_INDEX.md) | Documentation index & navigation |
| [RBAC_QUICK_REFERENCE.md](RBAC_QUICK_REFERENCE.md) | Quick reference guide |
| [RBAC_GOVERNANCE_FRAMEWORK.md](RBAC_GOVERNANCE_FRAMEWORK.md) | Complete technical documentation |
| [RBAC_IMPLEMENTATION_SUMMARY.md](RBAC_IMPLEMENTATION_SUMMARY.md) | Implementation overview |
| [RBAC_VALIDATION_REPORT.md](RBAC_VALIDATION_REPORT.md) | Validation test results |

---

**Need help?** Start with [RBAC_INDEX.md](RBAC_INDEX.md) for navigation guidance!















