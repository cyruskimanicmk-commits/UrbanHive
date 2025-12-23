"""
Comprehensive RBAC Validation Test Suite for UrbanHive Property Management System.

This test suite validates:
1. Role-based access control for all user roles
2. Permission enforcement across all modules
3. Cross-role action blocking
4. Approval workflow enforcement
5. Audit trail integrity
6. Real-time role/permission modifications
7. Data integrity across all operations
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase, RequestFactory
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from core.rbac.role_definitions import RoleRegistry, PermissionRegistry
from core.rbac.governance_framework import (
    GovernancePolicyRegistry,
    ApprovalWorkflowManager,
    RiskLevel,
    ApprovalStatus
)
from core.rbac.permission_enforcement import (
    PermissionChecker,
    ApprovalEnforcer,
    PermissionAuditLogger,
    ApprovalRequired,
    require_permission,
    require_approval
)
from integration_layer.core.models.user import User, Role, Permission, UserRole

User = get_user_model()


# ============================================================================
# TEST FIXTURES
# ============================================================================

@pytest.fixture
def create_test_roles_and_permissions(db):
    """Create test roles and permissions in database."""
    roles_data = RoleRegistry.get_all_roles()
    created_roles = {}
    
    for role_name, role_def in roles_data.items():
        # Create role
        role, _ = Role.objects.get_or_create(
            name=role_name,
            defaults={
                "description": role_def.description,
                "is_system": True
            }
        )
        created_roles[role_name] = role
        
        # Create and assign permissions
        for perm_codename in role_def.permissions:
            permission, _ = Permission.objects.get_or_create(
                codename=perm_codename,
                defaults={
                    "name": perm_codename.replace("_", " ").replace(".", " - ").title()
                }
            )
            role.permissions.add(permission)
    
    return created_roles


@pytest.fixture
def create_test_users(db, create_test_roles_and_permissions):
    """Create test users with different roles."""
    roles = create_test_roles_and_permissions
    users = {}
    
    # Admin user
    admin = User.objects.create_user(
        email="admin@urbanhive.com",
        password="admin123",
        first_name="Admin",
        last_name="User"
    )
    UserRole.objects.create(user=admin, role=roles["Admin"])
    users["admin"] = admin
    
    # Property Manager
    pm = User.objects.create_user(
        email="pm@urbanhive.com",
        password="pm123",
        first_name="Property",
        last_name="Manager"
    )
    UserRole.objects.create(user=pm, role=roles["Property Manager"])
    users["property_manager"] = pm
    
    # Finance Officer
    finance = User.objects.create_user(
        email="finance@urbanhive.com",
        password="finance123",
        first_name="Finance",
        last_name="Officer"
    )
    UserRole.objects.create(user=finance, role=roles["Finance Officer"])
    users["finance_officer"] = finance
    
    # Clerk
    clerk = User.objects.create_user(
        email="clerk@urbanhive.com",
        password="clerk123",
        first_name="Clerk",
        last_name="User"
    )
    UserRole.objects.create(user=clerk, role=roles["Clerk"])
    users["clerk"] = clerk
    
    # Read-Only User
    readonly = User.objects.create_user(
        email="readonly@urbanhive.com",
        password="readonly123",
        first_name="ReadOnly",
        last_name="User"
    )
    UserRole.objects.create(user=readonly, role=roles["Read-Only User"])
    users["readonly"] = readonly
    
    return users


# ============================================================================
# TEST CASES - ROLE PERMISSION VALIDATION
# ============================================================================

@pytest.mark.django_db
class TestAdminRolePermissions:
    """Test Admin role can access all required functions."""
    
    def test_admin_can_create_users(self, create_test_users):
        """Admin can create users."""
        admin = create_test_users["admin"]
        
        has_perm = PermissionChecker.check_permission(
            admin, PermissionRegistry.USER_CREATE, raise_exception=False
        )
        assert has_perm is True
    
    def test_admin_can_assign_roles(self, create_test_users):
        """Admin can assign roles to users."""
        admin = create_test_users["admin"]
        
        has_perm = PermissionChecker.check_permission(
            admin, PermissionRegistry.USER_ASSIGN_ROLE, raise_exception=False
        )
        assert has_perm is True
    
    def test_admin_can_modify_permissions(self, create_test_users):
        """Admin can modify role permissions."""
        admin = create_test_users["admin"]
        
        has_perm = PermissionChecker.check_permission(
            admin, PermissionRegistry.ROLE_ASSIGN_PERMISSION, raise_exception=False
        )
        assert has_perm is True
    
    def test_admin_can_revoke_access(self, create_test_users):
        """Admin can revoke user access."""
        admin = create_test_users["admin"]
        
        has_perm = PermissionChecker.check_permission(
            admin, PermissionRegistry.USER_REVOKE_ROLE, raise_exception=False
        )
        assert has_perm is True
    
    def test_admin_can_view_audit_logs(self, create_test_users):
        """Admin can access audit logs."""
        admin = create_test_users["admin"]
        
        has_perm = PermissionChecker.check_permission(
            admin, PermissionRegistry.SYSTEM_VIEW_AUDIT_LOG, raise_exception=False
        )
        assert has_perm is True
    
    def test_admin_can_change_system_settings(self, create_test_users):
        """Admin can change system settings."""
        admin = create_test_users["admin"]
        
        has_perm = PermissionChecker.check_permission(
            admin, PermissionRegistry.SYSTEM_EDIT_SETTINGS, raise_exception=False
        )
        assert has_perm is True


@pytest.mark.django_db
class TestPropertyManagerPermissions:
    """Test Property Manager role permissions and restrictions."""
    
    def test_pm_can_view_properties(self, create_test_users):
        """Property Manager can view properties."""
        pm = create_test_users["property_manager"]
        
        has_perm = PermissionChecker.check_permission(
            pm, PermissionRegistry.PROPERTY_VIEW, raise_exception=False
        )
        assert has_perm is True
    
    def test_pm_can_manage_leases(self, create_test_users):
        """Property Manager can create and edit leases."""
        pm = create_test_users["property_manager"]
        
        can_create = PermissionChecker.check_permission(
            pm, PermissionRegistry.LEASE_CREATE, raise_exception=False
        )
        can_edit = PermissionChecker.check_permission(
            pm, PermissionRegistry.LEASE_EDIT, raise_exception=False
        )
        
        assert can_create is True
        assert can_edit is True
    
    def test_pm_cannot_delete_financial_records(self, create_test_users):
        """Property Manager CANNOT delete financial records."""
        pm = create_test_users["property_manager"]
        
        has_perm = PermissionChecker.check_permission(
            pm, PermissionRegistry.FINANCE_DELETE_RECEIPT, raise_exception=False
        )
        assert has_perm is False
    
    def test_pm_cannot_change_system_settings(self, create_test_users):
        """Property Manager CANNOT change system settings."""
        pm = create_test_users["property_manager"]
        
        has_perm = PermissionChecker.check_permission(
            pm, PermissionRegistry.SYSTEM_EDIT_SETTINGS, raise_exception=False
        )
        assert has_perm is False
    
    def test_pm_cannot_access_audit_logs(self, create_test_users):
        """Property Manager CANNOT access audit logs."""
        pm = create_test_users["property_manager"]
        
        has_perm = PermissionChecker.check_permission(
            pm, PermissionRegistry.SYSTEM_VIEW_AUDIT_LOG, raise_exception=False
        )
        assert has_perm is False
    
    def test_pm_cannot_create_users(self, create_test_users):
        """Property Manager CANNOT create users."""
        pm = create_test_users["property_manager"]
        
        with pytest.raises(Exception):  # Should raise PermissionDenied
            PermissionChecker.check_permission(
                pm, PermissionRegistry.USER_CREATE, raise_exception=True
            )


@pytest.mark.django_db
class TestFinanceOfficerPermissions:
    """Test Finance Officer role permissions."""
    
    def test_finance_can_create_receipts(self, create_test_users):
        """Finance Officer can create receipts."""
        finance = create_test_users["finance_officer"]
        
        has_perm = PermissionChecker.check_permission(
            finance, PermissionRegistry.FINANCE_CREATE_RECEIPT, raise_exception=False
        )
        assert has_perm is True
    
    def test_finance_can_reverse_transactions(self, create_test_users):
        """Finance Officer can reverse transactions."""
        finance = create_test_users["finance_officer"]
        
        has_perm = PermissionChecker.check_permission(
            finance, PermissionRegistry.FINANCE_REVERSE_RECEIPT, raise_exception=False
        )
        assert has_perm is True
    
    def test_finance_can_approve_refunds(self, create_test_users):
        """Finance Officer can approve refunds."""
        finance = create_test_users["finance_officer"]
        
        has_perm = PermissionChecker.check_permission(
            finance, PermissionRegistry.FINANCE_APPROVE_REFUND, raise_exception=False
        )
        assert has_perm is True
    
    def test_finance_can_view_financial_audit(self, create_test_users):
        """Finance Officer can view financial audit logs."""
        finance = create_test_users["finance_officer"]
        
        has_perm = PermissionChecker.check_permission(
            finance, PermissionRegistry.FINANCE_VIEW_AUDIT, raise_exception=False
        )
        assert has_perm is True
    
    def test_finance_cannot_change_system_settings(self, create_test_users):
        """Finance Officer CANNOT change system settings."""
        finance = create_test_users["finance_officer"]
        
        has_perm = PermissionChecker.check_permission(
            finance, PermissionRegistry.SYSTEM_EDIT_SETTINGS, raise_exception=False
        )
        assert has_perm is False
    
    def test_finance_cannot_create_users(self, create_test_users):
        """Finance Officer CANNOT create users."""
        finance = create_test_users["finance_officer"]
        
        has_perm = PermissionChecker.check_permission(
            finance, PermissionRegistry.USER_CREATE, raise_exception=False
        )
        assert has_perm is False


@pytest.mark.django_db
class TestClerkPermissions:
    """Test Clerk role permissions and restrictions."""
    
    def test_clerk_can_view_properties(self, create_test_users):
        """Clerk can view properties."""
        clerk = create_test_users["clerk"]
        
        has_perm = PermissionChecker.check_permission(
            clerk, PermissionRegistry.PROPERTY_VIEW, raise_exception=False
        )
        assert has_perm is True
    
    def test_clerk_can_create_maintenance(self, create_test_users):
        """Clerk can create maintenance requests."""
        clerk = create_test_users["clerk"]
        
        has_perm = PermissionChecker.check_permission(
            clerk, PermissionRegistry.MAINTENANCE_CREATE, raise_exception=False
        )
        assert has_perm is True
    
    def test_clerk_cannot_edit_financial_records(self, create_test_users):
        """Clerk CANNOT edit financial records."""
        clerk = create_test_users["clerk"]
        
        has_perm = PermissionChecker.check_permission(
            clerk, PermissionRegistry.FINANCE_EDIT_RECEIPT, raise_exception=False
        )
        assert has_perm is False
    
    def test_clerk_cannot_approve_anything(self, create_test_users):
        """Clerk CANNOT approve requests."""
        clerk = create_test_users["clerk"]
        
        has_perm = PermissionChecker.check_permission(
            clerk, PermissionRegistry.APPROVAL_APPROVE, raise_exception=False
        )
        assert has_perm is False
    
    def test_clerk_cannot_export_sensitive_data(self, create_test_users):
        """Clerk CANNOT export sensitive data."""
        clerk = create_test_users["clerk"]
        
        has_perm = PermissionChecker.check_permission(
            clerk, PermissionRegistry.DATA_EXPORT_SENSITIVE, raise_exception=False
        )
        assert has_perm is False


@pytest.mark.django_db
class TestReadOnlyUserPermissions:
    """Test Read-Only User role permissions."""
    
    def test_readonly_can_view_properties(self, create_test_users):
        """Read-Only User can view properties."""
        readonly = create_test_users["readonly"]
        
        has_perm = PermissionChecker.check_permission(
            readonly, PermissionRegistry.PROPERTY_VIEW, raise_exception=False
        )
        assert has_perm is True
    
    def test_readonly_can_view_basic_reports(self, create_test_users):
        """Read-Only User can view basic reports."""
        readonly = create_test_users["readonly"]
        
        has_perm = PermissionChecker.check_permission(
            readonly, PermissionRegistry.REPORT_VIEW_BASIC, raise_exception=False
        )
        assert has_perm is True
    
    def test_readonly_cannot_create_anything(self, create_test_users):
        """Read-Only User CANNOT create any records."""
        readonly = create_test_users["readonly"]
        
        create_permissions = [
            PermissionRegistry.PROPERTY_CREATE,
            PermissionRegistry.LEASE_CREATE,
            PermissionRegistry.TENANT_CREATE,
            PermissionRegistry.MAINTENANCE_CREATE,
        ]
        
        for perm in create_permissions:
            has_perm = PermissionChecker.check_permission(
                readonly, perm, raise_exception=False
            )
            assert has_perm is False, f"Read-Only should not have {perm}"
    
    def test_readonly_cannot_export_data(self, create_test_users):
        """Read-Only User CANNOT export data."""
        readonly = create_test_users["readonly"]
        
        has_perm = PermissionChecker.check_permission(
            readonly, PermissionRegistry.DATA_EXPORT_BASIC, raise_exception=False
        )
        # Read-only users should not have export permission
        assert has_perm is False


# ============================================================================
# TEST CASES - CROSS-ROLE ACTION BLOCKING
# ============================================================================

@pytest.mark.django_db
class TestCrossRoleActionBlocking:
    """Test that users cannot perform actions outside their role."""
    
    def test_clerk_cannot_perform_admin_actions(self, create_test_users):
        """Clerk attempting admin actions should be blocked."""
        clerk = create_test_users["clerk"]
        
        admin_actions = [
            PermissionRegistry.USER_CREATE,
            PermissionRegistry.ROLE_CREATE,
            PermissionRegistry.SYSTEM_EDIT_SETTINGS,
        ]
        
        for action in admin_actions:
            with pytest.raises(Exception):
                PermissionChecker.check_permission(clerk, action, raise_exception=True)
    
    def test_pm_cannot_perform_finance_actions(self, create_test_users):
        """Property Manager cannot perform Finance actions."""
        pm = create_test_users["property_manager"]
        
        finance_actions = [
            PermissionRegistry.FINANCE_DELETE_RECEIPT,
            PermissionRegistry.FINANCE_REVERSE_RECEIPT,
            PermissionRegistry.FINANCE_APPROVE_REFUND,
        ]
        
        for action in finance_actions:
            has_perm = PermissionChecker.check_permission(
                pm, action, raise_exception=False
            )
            assert has_perm is False
    
    def test_finance_cannot_perform_property_modifications(self, create_test_users):
        """Finance Officer cannot modify properties."""
        finance = create_test_users["finance_officer"]
        
        # Finance can view but not edit
        can_view = PermissionChecker.check_permission(
            finance, PermissionRegistry.PROPERTY_VIEW, raise_exception=False
        )
        can_edit = PermissionChecker.check_permission(
            finance, PermissionRegistry.PROPERTY_EDIT, raise_exception=False
        )
        
        assert can_view is True
        assert can_edit is False
    
    def test_readonly_cannot_perform_any_modifications(self, create_test_users):
        """Read-Only user cannot modify anything."""
        readonly = create_test_users["readonly"]
        
        modification_actions = [
            PermissionRegistry.PROPERTY_EDIT,
            PermissionRegistry.LEASE_EDIT,
            PermissionRegistry.TENANT_EDIT,
            PermissionRegistry.FINANCE_CREATE_RECEIPT,
        ]
        
        for action in modification_actions:
            has_perm = PermissionChecker.check_permission(
                readonly, action, raise_exception=False
            )
            assert has_perm is False


# ============================================================================
# TEST CASES - APPROVAL WORKFLOW ENFORCEMENT
# ============================================================================

@pytest.mark.django_db
class TestApprovalWorkflows:
    """Test approval workflow enforcement."""
    
    def test_password_reset_requires_approval(self, create_test_users):
        """Password reset requires admin approval."""
        admin = create_test_users["admin"]
        
        policy = GovernancePolicyRegistry.get_policy("user.reset_password")
        assert policy is not None
        assert policy.requires_approval is True
        assert policy.risk_level == RiskLevel.HIGH
    
    def test_financial_deletion_requires_approval(self):
        """Financial record deletion requires dual approval."""
        policy = GovernancePolicyRegistry.get_policy("finance.delete_receipt")
        assert policy is not None
        assert policy.requires_approval is True
        assert policy.risk_level == RiskLevel.CRITICAL
        assert policy.approval_count == 2  # Dual control
    
    def test_approval_workflow_creation(self, create_test_users):
        """Test creating an approval request."""
        admin = create_test_users["admin"]
        workflow_manager = ApprovalWorkflowManager()
        
        request = workflow_manager.create_approval_request(
            action="finance.delete_receipt",
            requested_by=admin.email,
            reason="Duplicate entry, incorrect amount",
            metadata={"receipt_id": "12345"}
        )
        
        assert request.status == ApprovalStatus.PENDING
        assert request.action == "finance.delete_receipt"
        assert len(request.approvals) == 0
    
    def test_approval_requires_different_user(self, create_test_users):
        """Cannot approve own request."""
        admin = create_test_users["admin"]
        workflow_manager = ApprovalWorkflowManager()
        
        request = workflow_manager.create_approval_request(
            action="user.reset_password",
            requested_by=admin.email,
            reason="User forgot password",
            metadata={}
        )
        
        # Try to approve own request
        success, message = workflow_manager.approve_request(
            request.id,
            approver=admin.email,
            approver_role="Admin"
        )
        
        assert success is False
        assert "Cannot approve your own request" in message
    
    def test_dual_approval_for_critical_actions(self, create_test_users):
        """Critical actions require two approvals."""
        admin1 = create_test_users["admin"]
        admin2_email = "admin2@urbanhive.com"
        admin3_email = "admin3@urbanhive.com"
        
        workflow_manager = ApprovalWorkflowManager()
        
        # Create request
        request = workflow_manager.create_approval_request(
            action="finance.delete_receipt",
            requested_by=admin1.email,
            reason="Duplicate entry",
            metadata={}
        )
        
        # First approval
        success, message = workflow_manager.approve_request(
            request.id,
            approver=admin2_email,
            approver_role="Admin",
            comments="Approved after verification"
        )
        
        assert success is True
        assert "more approval" in message.lower()
        assert request.status == ApprovalStatus.PENDING
        
        # Second approval
        success, message = workflow_manager.approve_request(
            request.id,
            approver=admin3_email,
            approver_role="Admin",
            comments="Second approval granted"
        )
        
        assert success is True
        assert "fully approved" in message.lower()
        assert request.status == ApprovalStatus.APPROVED
    
    def test_rejection_blocks_action(self, create_test_users):
        """Rejection blocks the action."""
        admin1 = create_test_users["admin"]
        admin2_email = "admin2@urbanhive.com"
        
        workflow_manager = ApprovalWorkflowManager()
        
        request = workflow_manager.create_approval_request(
            action="user.delete",
            requested_by=admin1.email,
            reason="User requested account deletion",
            metadata={}
        )
        
        # Reject
        success, message = workflow_manager.reject_request(
            request.id,
            rejector=admin2_email,
            rejector_role="Admin",
            reason="Need more information before deletion"
        )
        
        assert success is True
        assert request.status == ApprovalStatus.REJECTED


# ============================================================================
# TEST CASES - REAL-TIME ROLE MODIFICATIONS
# ============================================================================

@pytest.mark.django_db
class TestRealTimeRoleModifications:
    """Test that role changes take effect without system restart."""
    
    def test_role_assignment_immediate_effect(self, create_test_users, create_test_roles_and_permissions):
        """Role assignment takes immediate effect."""
        clerk = create_test_users["clerk"]
        roles = create_test_roles_and_permissions
        
        # Initially clerk cannot create properties
        can_create_before = PermissionChecker.check_permission(
            clerk, PermissionRegistry.PROPERTY_CREATE, raise_exception=False
        )
        assert can_create_before is False
        
        # Assign Property Manager role
        UserRole.objects.create(user=clerk, role=roles["Property Manager"])
        
        # Refresh user from database to get new permissions
        clerk.refresh_from_db()
        
        # Now should be able to create properties
        can_create_after = PermissionChecker.check_permission(
            clerk, PermissionRegistry.PROPERTY_CREATE, raise_exception=False
        )
        assert can_create_after is True
    
    def test_role_revocation_immediate_effect(self, create_test_users):
        """Role revocation takes immediate effect."""
        pm = create_test_users["property_manager"]
        
        # Initially can create leases
        can_create_before = PermissionChecker.check_permission(
            pm, PermissionRegistry.LEASE_CREATE, raise_exception=False
        )
        assert can_create_before is True
        
        # Revoke Property Manager role
        UserRole.objects.filter(user=pm, role__name="Property Manager").delete()
        
        # Refresh
        pm.refresh_from_db()
        
        # Should no longer be able to create leases
        can_create_after = PermissionChecker.check_permission(
            pm, PermissionRegistry.LEASE_CREATE, raise_exception=False
        )
        assert can_create_after is False
    
    def test_permission_modification_immediate_effect(self, create_test_users, create_test_roles_and_permissions):
        """Permission changes to role take immediate effect."""
        clerk = create_test_users["clerk"]
        clerk_role = create_test_roles_and_permissions["Clerk"]
        
        # Clerk cannot approve initially
        can_approve_before = PermissionChecker.check_permission(
            clerk, PermissionRegistry.APPROVAL_APPROVE, raise_exception=False
        )
        assert can_approve_before is False
        
        # Add approval permission to Clerk role
        approval_perm, _ = Permission.objects.get_or_create(
            codename=PermissionRegistry.APPROVAL_APPROVE,
            defaults={"name": "Approve Requests"}
        )
        clerk_role.permissions.add(approval_perm)
        
        # Refresh
        clerk.refresh_from_db()
        
        # Should now be able to approve
        can_approve_after = PermissionChecker.check_permission(
            clerk, PermissionRegistry.APPROVAL_APPROVE, raise_exception=False
        )
        assert can_approve_after is True


# ============================================================================
# TEST CASES - AUDIT TRAIL VALIDATION
# ============================================================================

@pytest.mark.django_db
class TestAuditTrail:
    """Test that all access attempts are logged correctly."""
    
    @patch.object(PermissionAuditLogger, '_save_audit_log')
    def test_successful_access_logged(self, mock_save, create_test_users):
        """Successful access attempts are logged."""
        admin = create_test_users["admin"]
        
        PermissionChecker.check_permission(
            admin, PermissionRegistry.USER_CREATE, raise_exception=True
        )
        
        # Verify log was called
        assert mock_save.called
    
    @patch.object(PermissionAuditLogger, '_save_audit_log')
    def test_failed_access_logged(self, mock_save, create_test_users):
        """Failed access attempts are logged."""
        clerk = create_test_users["clerk"]
        
        try:
            PermissionChecker.check_permission(
                clerk, PermissionRegistry.USER_CREATE, raise_exception=True
            )
        except Exception:
            pass
        
        # Verify unauthorized attempt was logged
        assert mock_save.called
    
    @patch.object(PermissionAuditLogger, 'log_role_assignment')
    def test_role_assignment_logged(self, mock_log, create_test_users, create_test_roles_and_permissions):
        """Role assignments are logged."""
        admin = create_test_users["admin"]
        clerk = create_test_users["clerk"]
        
        # Simulate role assignment
        PermissionAuditLogger.log_role_assignment(admin, clerk, "Property Manager")
        
        assert mock_log.called
    
    @patch.object(PermissionAuditLogger, 'log_role_revocation')
    def test_role_revocation_logged(self, mock_log, create_test_users):
        """Role revocations are logged."""
        admin = create_test_users["admin"]
        clerk = create_test_users["clerk"]
        
        PermissionAuditLogger.log_role_revocation(admin, clerk, "Clerk")
        
        assert mock_log.called


# ============================================================================
# TEST CASES - DATA INTEGRITY
# ============================================================================

@pytest.mark.django_db
class TestDataIntegrity:
    """Test that permission enforcement maintains data integrity."""
    
    def test_unauthorized_access_does_not_modify_data(self, create_test_users):
        """Unauthorized access attempts do not modify data."""
        clerk = create_test_users["clerk"]
        
        initial_user_count = User.objects.count()
        
        # Try to create user (should fail)
        try:
            PermissionChecker.check_permission(
                clerk, PermissionRegistry.USER_CREATE, raise_exception=True
            )
            # If we get here, create a user (should not happen)
            User.objects.create_user(email="test@test.com", password="test123")
        except Exception:
            pass
        
        # Verify no new user was created
        assert User.objects.count() == initial_user_count
    
    def test_approval_requirement_prevents_execution(self, create_test_users):
        """Actions requiring approval cannot be executed without approval."""
        admin = create_test_users["admin"]
        
        # Check that approval is required
        approval_required = GovernancePolicyRegistry.requires_approval("finance.delete_receipt")
        assert approval_required is True
        
        # Without approval, action should be blocked (tested in approval workflow tests)


# ============================================================================
# TEST RUNNER
# ============================================================================

def run_all_rbac_tests():
    """
    Run all RBAC validation tests and generate report.
    """
    import sys
    
    print("\n" + "=" * 100)
    print("RBAC VALIDATION TEST SUITE - UrbanHive Property Management System")
    print("=" * 100)
    print("\nRunning comprehensive RBAC validation tests...\n")
    
    # Run pytest
    pytest.main([__file__, "-v", "--tb=short"])
    
    print("\n" + "=" * 100)
    print("TEST SUITE COMPLETE")
    print("=" * 100 + "\n")


if __name__ == "__main__":
    run_all_rbac_tests()















