"""
Initialize RBAC System - One-Time Setup Script

This script initializes the complete RBAC system including:
- Creating all roles
- Creating all permissions
- Assigning permissions to roles
- Setting up governance policies
- Generating documentation

Run this script once after deployment.
"""
import os
import sys
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
django.setup()

from django.db import transaction
from integration_layer.core.models.user import Role, Permission
from core.rbac.role_definitions import RoleRegistry, PermissionRegistry, print_permission_matrix
from core.rbac.governance_framework import print_governance_policies


def create_permissions():
    """Create all permissions in the database."""
    print("\n" + "=" * 100)
    print("CREATING PERMISSIONS")
    print("=" * 100 + "\n")
    
    permissions_created = 0
    permissions_existing = 0
    
    # Get all permission constants from PermissionRegistry
    for attr_name in dir(PermissionRegistry):
        if attr_name.startswith('_') or attr_name.islower():
            continue
        
        permission_codename = getattr(PermissionRegistry, attr_name)
        if not isinstance(permission_codename, str):
            continue
        
        # Create permission
        permission, created = Permission.objects.get_or_create(
            codename=permission_codename,
            defaults={
                "name": permission_codename.replace(".", " - ").replace("_", " ").title()
            }
        )
        
        if created:
            permissions_created += 1
            print(f"  ✓ Created permission: {permission_codename}")
        else:
            permissions_existing += 1
    
    print(f"\n✓ Permissions created: {permissions_created}")
    print(f"✓ Permissions already existing: {permissions_existing}")
    print(f"✓ Total permissions: {permissions_created + permissions_existing}\n")
    
    return permissions_created + permissions_existing


def create_roles():
    """Create all roles and assign permissions."""
    print("\n" + "=" * 100)
    print("CREATING ROLES AND ASSIGNING PERMISSIONS")
    print("=" * 100 + "\n")
    
    roles_data = RoleRegistry.get_all_roles()
    roles_created = 0
    roles_existing = 0
    
    for role_name, role_def in roles_data.items():
        print(f"\nProcessing role: {role_name}")
        print(f"  Description: {role_def.description}")
        print(f"  Risk Level: {role_def.risk_level}")
        print(f"  Permissions: {len(role_def.permissions)}")
        
        # Create or update role
        role, created = Role.objects.get_or_create(
            name=role_name,
            defaults={
                "description": role_def.description,
                "is_system": True
            }
        )
        
        if created:
            roles_created += 1
            print(f"  ✓ Created role: {role_name}")
        else:
            roles_existing += 1
            print(f"  ✓ Found existing role: {role_name}")
        
        # Assign permissions
        permissions_assigned = 0
        for perm_codename in role_def.permissions:
            try:
                permission = Permission.objects.get(codename=perm_codename)
                role.permissions.add(permission)
                permissions_assigned += 1
            except Permission.DoesNotExist:
                print(f"  ⚠ Warning: Permission not found: {perm_codename}")
        
        print(f"  ✓ Assigned {permissions_assigned} permissions")
    
    print(f"\n✓ Roles created: {roles_created}")
    print(f"✓ Roles already existing: {roles_existing}")
    print(f"✓ Total roles: {roles_created + roles_existing}\n")
    
    return roles_created + roles_existing


def print_summary():
    """Print summary of RBAC setup."""
    print("\n" + "=" * 100)
    print("RBAC SYSTEM SUMMARY")
    print("=" * 100 + "\n")
    
    total_roles = Role.objects.count()
    total_permissions = Permission.objects.count()
    
    print(f"Total Roles: {total_roles}")
    print(f"Total Permissions: {total_permissions}")
    print()
    
    # Print role breakdown
    print("Role Breakdown:")
    for role in Role.objects.all():
        perm_count = role.permissions.count()
        print(f"  - {role.name}: {perm_count} permissions")
    
    print()


def generate_reports():
    """Generate permission matrix and governance policy reports."""
    print("\n" + "=" * 100)
    print("GENERATING REPORTS")
    print("=" * 100 + "\n")
    
    print("1. Permission Matrix")
    print_permission_matrix()
    
    print("\n2. Governance Policies")
    print_governance_policies()


def verify_setup():
    """Verify RBAC setup is correct."""
    print("\n" + "=" * 100)
    print("VERIFYING SETUP")
    print("=" * 100 + "\n")
    
    errors = []
    warnings = []
    
    # Check all roles exist
    roles_data = RoleRegistry.get_all_roles()
    for role_name in roles_data.keys():
        try:
            role = Role.objects.get(name=role_name)
            print(f"  ✓ Role exists: {role_name}")
        except Role.DoesNotExist:
            errors.append(f"Role not found: {role_name}")
            print(f"  ✗ Role missing: {role_name}")
    
    # Check permissions assigned correctly
    for role_name, role_def in roles_data.items():
        try:
            role = Role.objects.get(name=role_name)
            assigned_permissions = set(role.permissions.values_list('codename', flat=True))
            expected_permissions = role_def.permissions
            
            missing = expected_permissions - assigned_permissions
            extra = assigned_permissions - expected_permissions
            
            if missing:
                warnings.append(f"{role_name} missing permissions: {missing}")
                print(f"  ⚠ {role_name} missing {len(missing)} permissions")
            
            if extra:
                warnings.append(f"{role_name} has extra permissions: {extra}")
                print(f"  ⚠ {role_name} has {len(extra)} extra permissions")
            
            if not missing and not extra:
                print(f"  ✓ {role_name} permissions correct")
        
        except Role.DoesNotExist:
            continue
    
    print()
    
    if errors:
        print("❌ ERRORS FOUND:")
        for error in errors:
            print(f"  - {error}")
        return False
    
    if warnings:
        print("⚠ WARNINGS:")
        for warning in warnings:
            print(f"  - {warning}")
    
    if not errors and not warnings:
        print("✅ ALL CHECKS PASSED")
        return True
    
    return len(errors) == 0


@transaction.atomic
def main():
    """Main initialization function."""
    print("\n")
    print("=" * 100)
    print("URBANHIVE PROPERTY MANAGEMENT SYSTEM")
    print("RBAC SYSTEM INITIALIZATION")
    print("=" * 100)
    print()
    
    try:
        # Create permissions
        perm_count = create_permissions()
        
        # Create roles
        role_count = create_roles()
        
        # Print summary
        print_summary()
        
        # Verify setup
        verification_passed = verify_setup()
        
        if verification_passed:
            print("\n" + "=" * 100)
            print("✅ RBAC SYSTEM INITIALIZATION COMPLETE")
            print("=" * 100)
            print()
            print(f"  Permissions: {perm_count}")
            print(f"  Roles: {role_count}")
            print()
            print("Next Steps:")
            print("  1. Run validation: python scripts/execute_rbac_validation.py")
            print("  2. Review documentation: RBAC_GOVERNANCE_FRAMEWORK.md")
            print("  3. Assign roles to users")
            print("  4. Configure approval workflow notifications")
            print()
        else:
            print("\n❌ INITIALIZATION COMPLETED WITH ERRORS")
            print("Please review errors above and fix before proceeding.")
            sys.exit(1)
        
    except Exception as e:
        print(f"\n❌ INITIALIZATION FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()















