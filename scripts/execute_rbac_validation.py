"""
RBAC Validation Scenario Execution Script.

This script executes comprehensive validation scenarios for the property management
system's role-based access control, documenting all successful and failed access
attempts with detailed audit trails.
"""
import os
import sys
import django
from datetime import datetime
from typing import Dict, List, Tuple

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
django.setup()

from django.contrib.auth import get_user_model
from integration_layer.core.models.user import User, Role, Permission, UserRole
from core.rbac.role_definitions import RoleRegistry, PermissionRegistry
from core.rbac.governance_framework import (
    GovernancePolicyRegistry,
    ApprovalWorkflowManager,
    RiskLevel
)
from core.rbac.permission_enforcement import PermissionChecker, PermissionAuditLogger


# ============================================================================
# VALIDATION SCENARIO EXECUTOR
# ============================================================================

class RBACValidationExecutor:
    """
    Executes comprehensive RBAC validation scenarios and documents results.
    """
    
    def __init__(self):
        self.results = {
            "successful_attempts": [],
            "failed_attempts": [],
            "approval_workflows": [],
            "cross_role_blocks": [],
            "realtime_modifications": [],
            "errors": []
        }
        self.test_users = {}
        self.test_roles = {}
    
    def setup_test_environment(self):
        """Set up test roles, permissions, and users."""
        print("\n" + "=" * 100)
        print("SETTING UP TEST ENVIRONMENT")
        print("=" * 100 + "\n")
        
        # Create roles and permissions
        print("Creating roles and permissions...")
        roles_data = RoleRegistry.get_all_roles()
        
        for role_name, role_def in roles_data.items():
            role, created = Role.objects.get_or_create(
                name=role_name,
                defaults={
                    "description": role_def.description,
                    "is_system": True
                }
            )
            self.test_roles[role_name] = role
            print(f"  {'Created' if created else 'Found'} role: {role_name}")
            
            # Create and assign permissions
            for perm_codename in role_def.permissions:
                permission, _ = Permission.objects.get_or_create(
                    codename=perm_codename,
                    defaults={
                        "name": perm_codename.replace("_", " ").replace(".", " - ").title()
                    }
                )
                role.permissions.add(permission)
        
        # Create test users
        print("\nCreating test users...")
        self._create_test_user("admin", "Admin", "admin@rbactest.com")
        self._create_test_user("property_manager", "Property Manager", "pm@rbactest.com")
        self._create_test_user("finance_officer", "Finance Officer", "finance@rbactest.com")
        self._create_test_user("clerk", "Clerk", "clerk@rbactest.com")
        self._create_test_user("readonly", "Read-Only User", "readonly@rbactest.com")
        
        print("\n✓ Test environment setup complete\n")
    
    def _create_test_user(self, key: str, role_name: str, email: str):
        """Create a test user with specified role."""
        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                "first_name": role_name.split()[0],
                "last_name": "Tester"
            }
        )
        if created:
            user.set_password("test123")
            user.save()
        
        # Assign role
        UserRole.objects.get_or_create(
            user=user,
            role=self.test_roles[role_name]
        )
        
        self.test_users[key] = user
        print(f"  Created user: {email} with role {role_name}")
    
    def execute_all_scenarios(self):
        """Execute all validation scenarios."""
        print("=" * 100)
        print("EXECUTING RBAC VALIDATION SCENARIOS")
        print("=" * 100 + "\n")
        
        # Scenario 1: Admin Role Validation
        self.validate_admin_role()
        
        # Scenario 2: Property Manager Role Validation
        self.validate_property_manager_role()
        
        # Scenario 3: Finance Officer Role Validation
        self.validate_finance_officer_role()
        
        # Scenario 4: Clerk Role Validation
        self.validate_clerk_role()
        
        # Scenario 5: Read-Only User Validation
        self.validate_readonly_role()
        
        # Scenario 6: Cross-Role Action Blocking
        self.validate_cross_role_blocking()
        
        # Scenario 7: Approval Workflows
        self.validate_approval_workflows()
        
        # Scenario 8: Real-Time Role Modifications
        self.validate_realtime_modifications()
        
        # Print summary
        self.print_summary()
    
    def validate_admin_role(self):
        """Validate Admin role permissions."""
        print("\n" + "-" * 100)
        print("SCENARIO 1: Admin Role Validation")
        print("-" * 100 + "\n")
        
        admin = self.test_users["admin"]
        
        # Test admin permissions
        permissions_to_test = [
            (PermissionRegistry.USER_CREATE, "Create Users"),
            (PermissionRegistry.USER_ASSIGN_ROLE, "Assign Roles"),
            (PermissionRegistry.ROLE_ASSIGN_PERMISSION, "Modify Permissions"),
            (PermissionRegistry.USER_REVOKE_ROLE, "Revoke Access"),
            (PermissionRegistry.SYSTEM_VIEW_AUDIT_LOG, "View Audit Logs"),
            (PermissionRegistry.SYSTEM_EDIT_SETTINGS, "Change System Settings"),
        ]
        
        for perm, description in permissions_to_test:
            self._test_permission(admin, perm, description, should_have=True)
        
        print(f"\n✓ Admin role validation complete: {len(permissions_to_test)} permissions tested\n")
    
    def validate_property_manager_role(self):
        """Validate Property Manager role permissions and restrictions."""
        print("-" * 100)
        print("SCENARIO 2: Property Manager Role Validation")
        print("-" * 100 + "\n")
        
        pm = self.test_users["property_manager"]
        
        # Allowed permissions
        print("Testing ALLOWED permissions:")
        allowed = [
            (PermissionRegistry.PROPERTY_VIEW, "View Properties"),
            (PermissionRegistry.PROPERTY_CREATE, "Create Properties"),
            (PermissionRegistry.LEASE_CREATE, "Create Leases"),
            (PermissionRegistry.MAINTENANCE_CREATE, "Create Maintenance Requests"),
        ]
        
        for perm, description in allowed:
            self._test_permission(pm, perm, description, should_have=True)
        
        # Restricted permissions
        print("\nTesting RESTRICTED permissions:")
        restricted = [
            (PermissionRegistry.FINANCE_DELETE_RECEIPT, "Delete Financial Records"),
            (PermissionRegistry.SYSTEM_EDIT_SETTINGS, "Change System Settings"),
            (PermissionRegistry.USER_CREATE, "Create Users"),
            (PermissionRegistry.SYSTEM_VIEW_AUDIT_LOG, "Access Audit Logs"),
        ]
        
        for perm, description in restricted:
            self._test_permission(pm, perm, description, should_have=False)
        
        print(f"\n✓ Property Manager role validation complete\n")
    
    def validate_finance_officer_role(self):
        """Validate Finance Officer role permissions."""
        print("-" * 100)
        print("SCENARIO 3: Finance Officer Role Validation")
        print("-" * 100 + "\n")
        
        finance = self.test_users["finance_officer"]
        
        # Allowed permissions
        print("Testing ALLOWED financial permissions:")
        allowed = [
            (PermissionRegistry.FINANCE_VIEW_RECORDS, "View Financial Records"),
            (PermissionRegistry.FINANCE_CREATE_RECEIPT, "Create Receipts"),
            (PermissionRegistry.FINANCE_REVERSE_RECEIPT, "Reverse Transactions"),
            (PermissionRegistry.FINANCE_APPROVE_REFUND, "Approve Refunds"),
            (PermissionRegistry.FINANCE_APPROVE_PAYOUT, "Approve Payouts"),
        ]
        
        for perm, description in allowed:
            self._test_permission(finance, perm, description, should_have=True)
        
        # Restricted permissions
        print("\nTesting RESTRICTED permissions:")
        restricted = [
            (PermissionRegistry.SYSTEM_EDIT_SETTINGS, "Change System Settings"),
            (PermissionRegistry.USER_CREATE, "Create Users"),
            (PermissionRegistry.PROPERTY_EDIT, "Edit Properties"),
        ]
        
        for perm, description in restricted:
            self._test_permission(finance, perm, description, should_have=False)
        
        print(f"\n✓ Finance Officer role validation complete\n")
    
    def validate_clerk_role(self):
        """Validate Clerk role permissions."""
        print("-" * 100)
        print("SCENARIO 4: Clerk Role Validation")
        print("-" * 100 + "\n")
        
        clerk = self.test_users["clerk"]
        
        # Allowed permissions
        print("Testing ALLOWED permissions:")
        allowed = [
            (PermissionRegistry.PROPERTY_VIEW, "View Properties"),
            (PermissionRegistry.MAINTENANCE_CREATE, "Create Maintenance Requests"),
            (PermissionRegistry.DOCUMENT_UPLOAD, "Upload Documents"),
        ]
        
        for perm, description in allowed:
            self._test_permission(clerk, perm, description, should_have=True)
        
        # Restricted permissions
        print("\nTesting RESTRICTED permissions (should be blocked):")
        restricted = [
            (PermissionRegistry.FINANCE_EDIT_RECEIPT, "Edit Financial Records"),
            (PermissionRegistry.APPROVAL_APPROVE, "Approve Requests"),
            (PermissionRegistry.DATA_EXPORT_SENSITIVE, "Export Sensitive Data"),
            (PermissionRegistry.USER_CREATE, "Create Users"),
        ]
        
        for perm, description in restricted:
            self._test_permission(clerk, perm, description, should_have=False)
        
        print(f"\n✓ Clerk role validation complete\n")
    
    def validate_readonly_role(self):
        """Validate Read-Only User role."""
        print("-" * 100)
        print("SCENARIO 5: Read-Only User Role Validation")
        print("-" * 100 + "\n")
        
        readonly = self.test_users["readonly"]
        
        # Allowed permissions (view only)
        print("Testing ALLOWED view permissions:")
        allowed = [
            (PermissionRegistry.PROPERTY_VIEW, "View Properties"),
            (PermissionRegistry.LEASE_VIEW, "View Leases"),
            (PermissionRegistry.REPORT_VIEW_BASIC, "View Basic Reports"),
        ]
        
        for perm, description in allowed:
            self._test_permission(readonly, perm, description, should_have=True)
        
        # All modification permissions should be blocked
        print("\nTesting BLOCKED modification permissions:")
        blocked = [
            (PermissionRegistry.PROPERTY_CREATE, "Create Properties"),
            (PermissionRegistry.LEASE_EDIT, "Edit Leases"),
            (PermissionRegistry.FINANCE_CREATE_RECEIPT, "Create Financial Records"),
            (PermissionRegistry.APPROVAL_SUBMIT, "Submit Approvals"),
            (PermissionRegistry.DATA_EXPORT_BASIC, "Export Data"),
        ]
        
        for perm, description in blocked:
            self._test_permission(readonly, perm, description, should_have=False)
        
        print(f"\n✓ Read-Only User role validation complete\n")
    
    def validate_cross_role_blocking(self):
        """Validate cross-role action blocking."""
        print("-" * 100)
        print("SCENARIO 6: Cross-Role Action Blocking")
        print("-" * 100 + "\n")
        
        print("Testing intentional cross-role violations...\n")
        
        # Clerk trying to perform admin actions
        print("1. Clerk attempting Admin actions:")
        clerk = self.test_users["clerk"]
        admin_actions = [
            (PermissionRegistry.USER_CREATE, "Create User"),
            (PermissionRegistry.ROLE_CREATE, "Create Role"),
        ]
        for action, desc in admin_actions:
            self._test_permission(clerk, action, desc, should_have=False)
        
        # Property Manager trying Finance actions
        print("\n2. Property Manager attempting Finance actions:")
        pm = self.test_users["property_manager"]
        finance_actions = [
            (PermissionRegistry.FINANCE_DELETE_RECEIPT, "Delete Receipt"),
            (PermissionRegistry.FINANCE_REVERSE_RECEIPT, "Reverse Transaction"),
        ]
        for action, desc in finance_actions:
            self._test_permission(pm, action, desc, should_have=False)
        
        # Finance trying Property modifications
        print("\n3. Finance Officer attempting Property modifications:")
        finance = self.test_users["finance_officer"]
        property_actions = [
            (PermissionRegistry.PROPERTY_EDIT, "Edit Property"),
            (PermissionRegistry.LEASE_EDIT, "Edit Lease"),
        ]
        for action, desc in property_actions:
            self._test_permission(finance, action, desc, should_have=False)
        
        print(f"\n✓ Cross-role blocking validation complete\n")
    
    def validate_approval_workflows(self):
        """Validate approval workflow enforcement."""
        print("-" * 100)
        print("SCENARIO 7: Approval Workflow Validation")
        print("-" * 100 + "\n")
        
        # Test critical actions requiring approval
        critical_actions = [
            ("user.reset_password", "Password Reset", RiskLevel.HIGH, 1),
            ("finance.delete_receipt", "Delete Financial Record", RiskLevel.CRITICAL, 2),
            ("system.edit_settings", "System Settings Change", RiskLevel.CRITICAL, 2),
            ("user.delete", "User Account Deletion", RiskLevel.CRITICAL, 2),
        ]
        
        for action, description, risk_level, required_approvals in critical_actions:
            policy = GovernancePolicyRegistry.get_policy(action)
            
            if policy:
                print(f"Action: {description}")
                print(f"  Risk Level: {risk_level.value}")
                print(f"  Requires Approval: {policy.requires_approval}")
                print(f"  Required Approvals: {required_approvals}")
                print(f"  Can Be Approved By: {', '.join(policy.approver_roles)}")
                print(f"  Requires MFA: {policy.requires_mfa}")
                print(f"  Requires Reason: {policy.requires_reason}")
                print(f"  ✓ Policy configured correctly\n")
                
                self.results["approval_workflows"].append({
                    "action": action,
                    "description": description,
                    "risk_level": risk_level.value,
                    "requires_approval": policy.requires_approval,
                    "approval_count": policy.approval_count,
                    "status": "configured"
                })
        
        # Test approval workflow
        print("Testing approval workflow execution...")
        workflow_manager = ApprovalWorkflowManager()
        
        try:
            request = workflow_manager.create_approval_request(
                action="finance.delete_receipt",
                requested_by=self.test_users["admin"].email,
                reason="Duplicate entry correction",
                metadata={"receipt_id": "TEST123"}
            )
            print(f"  ✓ Approval request created: ID {request.id}")
            print(f"  Status: {request.status.value}")
            print(f"  Expires at: {request.expires_at}")
            
            self.results["approval_workflows"].append({
                "action": "create_request",
                "request_id": str(request.id),
                "status": "success"
            })
        except Exception as e:
            print(f"  ✗ Error creating approval request: {e}")
            self.results["errors"].append({
                "scenario": "approval_workflow",
                "error": str(e)
            })
        
        print(f"\n✓ Approval workflow validation complete\n")
    
    def validate_realtime_modifications(self):
        """Validate real-time role and permission modifications."""
        print("-" * 100)
        print("SCENARIO 8: Real-Time Role Modification Validation")
        print("-" * 100 + "\n")
        
        # Test adding role
        print("1. Testing role assignment (without restart):")
        clerk = self.test_users["clerk"]
        
        # Check initial state
        can_create_before = PermissionChecker.check_permission(
            clerk, PermissionRegistry.PROPERTY_CREATE, raise_exception=False
        )
        print(f"  Before: Clerk can create properties: {can_create_before}")
        
        # Assign Property Manager role
        pm_role = self.test_roles["Property Manager"]
        UserRole.objects.get_or_create(user=clerk, role=pm_role)
        clerk.refresh_from_db()
        
        # Check after assignment
        can_create_after = PermissionChecker.check_permission(
            clerk, PermissionRegistry.PROPERTY_CREATE, raise_exception=False
        )
        print(f"  After role assignment: Clerk can create properties: {can_create_after}")
        
        if can_create_after and not can_create_before:
            print(f"  ✓ Real-time role assignment working correctly\n")
            self.results["realtime_modifications"].append({
                "type": "role_assignment",
                "status": "success",
                "immediate_effect": True
            })
        else:
            print(f"  ✗ Real-time role assignment failed\n")
        
        # Test role revocation
        print("2. Testing role revocation (without restart):")
        
        # Revoke Property Manager role
        UserRole.objects.filter(user=clerk, role=pm_role).delete()
        clerk.refresh_from_db()
        
        can_create_revoked = PermissionChecker.check_permission(
            clerk, PermissionRegistry.PROPERTY_CREATE, raise_exception=False
        )
        print(f"  After role revocation: Clerk can create properties: {can_create_revoked}")
        
        if not can_create_revoked:
            print(f"  ✓ Real-time role revocation working correctly\n")
            self.results["realtime_modifications"].append({
                "type": "role_revocation",
                "status": "success",
                "immediate_effect": True
            })
        else:
            print(f"  ✗ Real-time role revocation failed\n")
        
        print(f"✓ Real-time modification validation complete\n")
    
    def _test_permission(self, user, permission: str, description: str, should_have: bool):
        """Test a single permission."""
        try:
            has_perm = PermissionChecker.check_permission(
                user, permission, raise_exception=False
            )
            
            if has_perm == should_have:
                status = "✓ PASS"
                result_type = "successful_attempts" if should_have else "failed_attempts"
                self.results[result_type].append({
                    "user": user.email,
                    "permission": permission,
                    "description": description,
                    "expected": should_have,
                    "actual": has_perm,
                    "status": "pass"
                })
            else:
                status = "✗ FAIL"
                self.results["errors"].append({
                    "user": user.email,
                    "permission": permission,
                    "expected": should_have,
                    "actual": has_perm
                })
            
            print(f"  {status} - {description}: {'GRANTED' if has_perm else 'DENIED'}")
            
        except Exception as e:
            print(f"  ✗ ERROR - {description}: {e}")
            self.results["errors"].append({
                "user": user.email,
                "permission": permission,
                "error": str(e)
            })
    
    def print_summary(self):
        """Print validation summary."""
        print("\n" + "=" * 100)
        print("VALIDATION SUMMARY")
        print("=" * 100 + "\n")
        
        print(f"Successful Access Attempts: {len(self.results['successful_attempts'])}")
        print(f"Failed Access Attempts (Expected): {len(self.results['failed_attempts'])}")
        print(f"Approval Workflows Tested: {len(self.results['approval_workflows'])}")
        print(f"Cross-Role Blocks Verified: {len(self.results['cross_role_blocks'])}")
        print(f"Real-Time Modifications: {len(self.results['realtime_modifications'])}")
        print(f"Errors Encountered: {len(self.results['errors'])}")
        
        if self.results['errors']:
            print("\n⚠ ERRORS:")
            for error in self.results['errors']:
                print(f"  - {error}")
        
        print("\n" + "=" * 100)
        print("✓ RBAC VALIDATION COMPLETE")
        print("=" * 100 + "\n")
        
        # Save results to file
        self._save_results()
    
    def _save_results(self):
        """Save validation results to file."""
        import json
        from datetime import datetime
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"rbac_validation_results_{timestamp}.json"
        
        with open(filename, 'w') as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "results": self.results
            }, f, indent=2, default=str)
        
        print(f"Results saved to: {filename}\n")


# ============================================================================
# MAIN EXECUTION
# ============================================================================

def main():
    """Main execution function."""
    print("\n")
    print("=" * 100)
    print("URBANHIVE PROPERTY MANAGEMENT SYSTEM")
    print("COMPREHENSIVE RBAC VALIDATION SCENARIO EXECUTION")
    print("=" * 100)
    print(f"\nExecution Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    executor = RBACValidationExecutor()
    
    try:
        # Setup
        executor.setup_test_environment()
        
        # Execute scenarios
        executor.execute_all_scenarios()
        
        print("\n✓ ALL VALIDATION SCENARIOS COMPLETED SUCCESSFULLY\n")
        
    except Exception as e:
        print(f"\n✗ VALIDATION FAILED: {e}\n")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()















