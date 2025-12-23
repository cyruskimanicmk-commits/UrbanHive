"""
Comprehensive Role Definitions and Permission Matrix for UrbanHive Property Management System.

This module defines all roles, their permissions, and the principle of least privilege
for each user type in the system.
"""
from typing import Dict, List, Set
from dataclasses import dataclass, field


@dataclass
class RoleDefinition:
    """Role definition with permissions and constraints."""
    
    name: str
    description: str
    permissions: Set[str] = field(default_factory=set)
    restricted_actions: Set[str] = field(default_factory=set)
    requires_approval_for: Set[str] = field(default_factory=set)
    data_scope_restrictions: Dict[str, List[str]] = field(default_factory=dict)
    risk_level: str = "low"  # low, medium, high, critical
    
    def has_permission(self, permission: str) -> bool:
        """Check if role has a specific permission."""
        return permission in self.permissions
    
    def is_restricted(self, action: str) -> bool:
        """Check if action is explicitly restricted."""
        return action in self.restricted_actions
    
    def needs_approval(self, action: str) -> bool:
        """Check if action requires approval."""
        return action in self.requires_approval_for


# ============================================================================
# PERMISSION CODENAMES - Comprehensive Permission Registry
# ============================================================================

class PermissionRegistry:
    """Central registry of all system permissions organized by module."""
    
    # User Management
    USER_VIEW = "user.view"
    USER_CREATE = "user.create"
    USER_EDIT = "user.edit"
    USER_DELETE = "user.delete"
    USER_ACTIVATE = "user.activate"
    USER_DEACTIVATE = "user.deactivate"
    USER_RESET_PASSWORD = "user.reset_password"
    USER_ASSIGN_ROLE = "user.assign_role"
    USER_REVOKE_ROLE = "user.revoke_role"
    USER_VIEW_AUDIT = "user.view_audit"
    
    # Role Management
    ROLE_VIEW = "role.view"
    ROLE_CREATE = "role.create"
    ROLE_EDIT = "role.edit"
    ROLE_DELETE = "role.delete"
    ROLE_ASSIGN_PERMISSION = "role.assign_permission"
    ROLE_REVOKE_PERMISSION = "role.revoke_permission"
    
    # Property Management
    PROPERTY_VIEW = "property.view"
    PROPERTY_CREATE = "property.create"
    PROPERTY_EDIT = "property.edit"
    PROPERTY_DELETE = "property.delete"
    PROPERTY_APPROVE = "property.approve"
    PROPERTY_PUBLISH = "property.publish"
    PROPERTY_ARCHIVE = "property.archive"
    
    # Financial Management
    FINANCE_VIEW_RECORDS = "finance.view_records"
    FINANCE_CREATE_RECEIPT = "finance.create_receipt"
    FINANCE_EDIT_RECEIPT = "finance.edit_receipt"
    FINANCE_DELETE_RECEIPT = "finance.delete_receipt"
    FINANCE_REVERSE_RECEIPT = "finance.reverse_receipt"
    FINANCE_APPROVE_REFUND = "finance.approve_refund"
    FINANCE_MARK_CLEARED = "finance.mark_cleared"
    FINANCE_ADJUST_PAYMENT = "finance.adjust_payment"
    FINANCE_VIEW_REPORTS = "finance.view_reports"
    FINANCE_EXPORT_DATA = "finance.export_data"
    FINANCE_VIEW_AUDIT = "finance.view_audit"
    FINANCE_APPROVE_PAYOUT = "finance.approve_payout"
    
    # Lease Management
    LEASE_VIEW = "lease.view"
    LEASE_CREATE = "lease.create"
    LEASE_EDIT = "lease.edit"
    LEASE_DELETE = "lease.delete"
    LEASE_APPROVE = "lease.approve"
    LEASE_TERMINATE = "lease.terminate"
    LEASE_MODIFY_TERMS = "lease.modify_terms"
    
    # Tenant Management
    TENANT_VIEW = "tenant.view"
    TENANT_CREATE = "tenant.create"
    TENANT_EDIT = "tenant.edit"
    TENANT_DELETE = "tenant.delete"
    TENANT_VIEW_FINANCIAL = "tenant.view_financial"
    
    # Maintenance
    MAINTENANCE_VIEW = "maintenance.view"
    MAINTENANCE_CREATE = "maintenance.create"
    MAINTENANCE_ASSIGN = "maintenance.assign"
    MAINTENANCE_CLOSE = "maintenance.close"
    MAINTENANCE_APPROVE_COST = "maintenance.approve_cost"
    
    # Reports & Analytics
    REPORT_VIEW_BASIC = "report.view_basic"
    REPORT_VIEW_FINANCIAL = "report.view_financial"
    REPORT_VIEW_ADVANCED = "report.view_advanced"
    REPORT_EXPORT = "report.export"
    REPORT_CREATE_CUSTOM = "report.create_custom"
    
    # System Administration
    SYSTEM_VIEW_SETTINGS = "system.view_settings"
    SYSTEM_EDIT_SETTINGS = "system.edit_settings"
    SYSTEM_VIEW_AUDIT_LOG = "system.view_audit_log"
    SYSTEM_EXPORT_AUDIT = "system.export_audit"
    SYSTEM_MANAGE_INTEGRATIONS = "system.manage_integrations"
    SYSTEM_VIEW_SYSTEM_HEALTH = "system.view_system_health"
    
    # Approval Workflows
    APPROVAL_VIEW = "approval.view"
    APPROVAL_SUBMIT = "approval.submit"
    APPROVAL_APPROVE = "approval.approve"
    APPROVAL_REJECT = "approval.reject"
    APPROVAL_OVERRIDE = "approval.override"
    
    # Document Management
    DOCUMENT_VIEW = "document.view"
    DOCUMENT_UPLOAD = "document.upload"
    DOCUMENT_EDIT = "document.edit"
    DOCUMENT_DELETE = "document.delete"
    DOCUMENT_APPROVE = "document.approve"
    
    # Lead Management
    LEAD_VIEW = "lead.view"
    LEAD_CREATE = "lead.create"
    LEAD_EDIT = "lead.edit"
    LEAD_ASSIGN = "lead.assign"
    LEAD_CONVERT = "lead.convert"
    
    # Communication
    COMM_SEND_EMAIL = "comm.send_email"
    COMM_SEND_SMS = "comm.send_sms"
    COMM_VIEW_HISTORY = "comm.view_history"
    
    # Data Export
    DATA_EXPORT_BASIC = "data.export_basic"
    DATA_EXPORT_SENSITIVE = "data.export_sensitive"
    DATA_EXPORT_BULK = "data.export_bulk"


# ============================================================================
# ROLE DEFINITIONS
# ============================================================================

def get_admin_role() -> RoleDefinition:
    """
    Administrator Role - Full system access and user management.
    
    Can:
    - Create, edit, delete users
    - Assign and revoke roles
    - Modify permissions
    - View all audit logs
    - Change system settings
    - Manage all modules
    - Approve critical operations
    
    Restrictions:
    - Certain critical actions still require approval from another admin (dual control)
    - Cannot delete own account
    - Cannot revoke own admin role
    """
    return RoleDefinition(
        name="Admin",
        description="Full system administrator with complete access to all modules and functions",
        permissions={
            # User Management
            PermissionRegistry.USER_VIEW,
            PermissionRegistry.USER_CREATE,
            PermissionRegistry.USER_EDIT,
            PermissionRegistry.USER_DELETE,
            PermissionRegistry.USER_ACTIVATE,
            PermissionRegistry.USER_DEACTIVATE,
            PermissionRegistry.USER_ASSIGN_ROLE,
            PermissionRegistry.USER_REVOKE_ROLE,
            PermissionRegistry.USER_VIEW_AUDIT,
            
            # Role Management
            PermissionRegistry.ROLE_VIEW,
            PermissionRegistry.ROLE_CREATE,
            PermissionRegistry.ROLE_EDIT,
            PermissionRegistry.ROLE_DELETE,
            PermissionRegistry.ROLE_ASSIGN_PERMISSION,
            PermissionRegistry.ROLE_REVOKE_PERMISSION,
            
            # All Property Permissions
            PermissionRegistry.PROPERTY_VIEW,
            PermissionRegistry.PROPERTY_CREATE,
            PermissionRegistry.PROPERTY_EDIT,
            PermissionRegistry.PROPERTY_DELETE,
            PermissionRegistry.PROPERTY_APPROVE,
            PermissionRegistry.PROPERTY_PUBLISH,
            PermissionRegistry.PROPERTY_ARCHIVE,
            
            # All Financial Permissions
            PermissionRegistry.FINANCE_VIEW_RECORDS,
            PermissionRegistry.FINANCE_VIEW_REPORTS,
            PermissionRegistry.FINANCE_VIEW_AUDIT,
            PermissionRegistry.FINANCE_EXPORT_DATA,
            
            # All Lease Permissions
            PermissionRegistry.LEASE_VIEW,
            PermissionRegistry.LEASE_APPROVE,
            
            # System Administration
            PermissionRegistry.SYSTEM_VIEW_SETTINGS,
            PermissionRegistry.SYSTEM_EDIT_SETTINGS,
            PermissionRegistry.SYSTEM_VIEW_AUDIT_LOG,
            PermissionRegistry.SYSTEM_EXPORT_AUDIT,
            PermissionRegistry.SYSTEM_MANAGE_INTEGRATIONS,
            PermissionRegistry.SYSTEM_VIEW_SYSTEM_HEALTH,
            
            # Approvals
            PermissionRegistry.APPROVAL_VIEW,
            PermissionRegistry.APPROVAL_APPROVE,
            PermissionRegistry.APPROVAL_REJECT,
            PermissionRegistry.APPROVAL_OVERRIDE,
            
            # Reports
            PermissionRegistry.REPORT_VIEW_ADVANCED,
            PermissionRegistry.REPORT_VIEW_FINANCIAL,
            PermissionRegistry.REPORT_EXPORT,
            PermissionRegistry.REPORT_CREATE_CUSTOM,
            
            # Data Export
            PermissionRegistry.DATA_EXPORT_SENSITIVE,
            PermissionRegistry.DATA_EXPORT_BULK,
        },
        restricted_actions={
            "delete_own_account",
            "revoke_own_admin_role",
        },
        requires_approval_for={
            "user.reset_password",  # Password resets require another admin approval
            "user.delete",  # User deletion requires approval
            "role.delete",  # Role deletion requires approval
            "system.edit_settings",  # Critical system changes require approval
        },
        risk_level="critical"
    )


def get_property_manager_role() -> RoleDefinition:
    """
    Property Manager Role - Manages properties, leases, and tenants.
    
    Can:
    - View, create, edit properties
    - Manage leases and tenants
    - Approve maintenance requests
    - View financial reports (limited)
    - Manage documents
    
    Cannot:
    - Delete financial records
    - Change system settings
    - Create or delete users
    - Access audit logs
    - Approve payouts
    """
    return RoleDefinition(
        name="Property Manager",
        description="Manages day-to-day property operations, leases, and tenant relationships",
        permissions={
            # Property Management
            PermissionRegistry.PROPERTY_VIEW,
            PermissionRegistry.PROPERTY_CREATE,
            PermissionRegistry.PROPERTY_EDIT,
            
            # Lease Management
            PermissionRegistry.LEASE_VIEW,
            PermissionRegistry.LEASE_CREATE,
            PermissionRegistry.LEASE_EDIT,
            
            # Tenant Management
            PermissionRegistry.TENANT_VIEW,
            PermissionRegistry.TENANT_CREATE,
            PermissionRegistry.TENANT_EDIT,
            PermissionRegistry.TENANT_VIEW_FINANCIAL,
            
            # Maintenance
            PermissionRegistry.MAINTENANCE_VIEW,
            PermissionRegistry.MAINTENANCE_CREATE,
            PermissionRegistry.MAINTENANCE_ASSIGN,
            PermissionRegistry.MAINTENANCE_CLOSE,
            
            # Documents
            PermissionRegistry.DOCUMENT_VIEW,
            PermissionRegistry.DOCUMENT_UPLOAD,
            PermissionRegistry.DOCUMENT_EDIT,
            
            # Reports (Limited)
            PermissionRegistry.REPORT_VIEW_BASIC,
            PermissionRegistry.FINANCE_VIEW_RECORDS,
            
            # Communication
            PermissionRegistry.COMM_SEND_EMAIL,
            PermissionRegistry.COMM_SEND_SMS,
            PermissionRegistry.COMM_VIEW_HISTORY,
            
            # Approvals
            PermissionRegistry.APPROVAL_VIEW,
            PermissionRegistry.APPROVAL_SUBMIT,
        },
        restricted_actions={
            "finance.delete_receipt",
            "finance.reverse_receipt",
            "finance.adjust_payment",
            "user.create",
            "user.delete",
            "system.edit_settings",
            "system.view_audit_log",
            "property.delete",
            "lease.delete",
            "data.export_sensitive",
        },
        requires_approval_for={
            "lease.modify_terms",
            "lease.terminate",
            "maintenance.approve_cost",
            "property.publish",
        },
        risk_level="medium"
    )


def get_finance_officer_role() -> RoleDefinition:
    """
    Finance Officer Role - Full financial management authority.
    
    Can:
    - View all financial records
    - Create, edit, delete receipts
    - Reverse transactions
    - Approve refunds
    - Mark payments as cleared
    - Adjust payment schedules
    - Export financial data
    - View financial audit logs
    - Approve payouts
    
    Cannot:
    - Change system settings
    - Create or manage users
    - Delete properties or leases
    - Access non-financial audit logs
    """
    return RoleDefinition(
        name="Finance Officer",
        description="Full financial management authority including receipts, refunds, and payment processing",
        permissions={
            # Financial Management (Full Access)
            PermissionRegistry.FINANCE_VIEW_RECORDS,
            PermissionRegistry.FINANCE_CREATE_RECEIPT,
            PermissionRegistry.FINANCE_EDIT_RECEIPT,
            PermissionRegistry.FINANCE_DELETE_RECEIPT,
            PermissionRegistry.FINANCE_REVERSE_RECEIPT,
            PermissionRegistry.FINANCE_APPROVE_REFUND,
            PermissionRegistry.FINANCE_MARK_CLEARED,
            PermissionRegistry.FINANCE_ADJUST_PAYMENT,
            PermissionRegistry.FINANCE_VIEW_REPORTS,
            PermissionRegistry.FINANCE_EXPORT_DATA,
            PermissionRegistry.FINANCE_VIEW_AUDIT,
            PermissionRegistry.FINANCE_APPROVE_PAYOUT,
            
            # Property (Read Only)
            PermissionRegistry.PROPERTY_VIEW,
            
            # Lease (Read Only)
            PermissionRegistry.LEASE_VIEW,
            
            # Tenant Financial Info
            PermissionRegistry.TENANT_VIEW,
            PermissionRegistry.TENANT_VIEW_FINANCIAL,
            
            # Reports
            PermissionRegistry.REPORT_VIEW_FINANCIAL,
            PermissionRegistry.REPORT_VIEW_ADVANCED,
            PermissionRegistry.REPORT_EXPORT,
            
            # Approvals
            PermissionRegistry.APPROVAL_VIEW,
            PermissionRegistry.APPROVAL_APPROVE,
            PermissionRegistry.APPROVAL_REJECT,
            
            # Data Export
            PermissionRegistry.DATA_EXPORT_SENSITIVE,
        },
        restricted_actions={
            "user.create",
            "user.delete",
            "user.assign_role",
            "system.edit_settings",
            "property.delete",
            "property.edit",
            "lease.delete",
            "lease.edit",
            "system.view_audit_log",  # Can only view financial audit
        },
        requires_approval_for={
            "finance.delete_receipt",  # Deletion requires dual approval
            "finance.reverse_receipt",  # Reversal requires approval
            "finance.approve_payout",  # Large payouts require approval
            "data.export_sensitive",  # Sensitive data export requires approval
        },
        risk_level="high"
    )


def get_clerk_role() -> RoleDefinition:
    """
    Clerk Role - Basic administrative support.
    
    Can:
    - View properties, leases, tenants
    - Create and log maintenance requests
    - Upload documents
    - View basic reports
    - Send communications
    - Submit approval requests
    
    Cannot:
    - Edit financial records
    - Delete any records
    - Approve requests
    - Access audit logs
    - Change system settings
    - Export sensitive data
    """
    return RoleDefinition(
        name="Clerk",
        description="Basic administrative support with limited data entry and viewing capabilities",
        permissions={
            # Property (Read Only)
            PermissionRegistry.PROPERTY_VIEW,
            
            # Lease (Read Only)
            PermissionRegistry.LEASE_VIEW,
            
            # Tenant (Limited)
            PermissionRegistry.TENANT_VIEW,
            PermissionRegistry.TENANT_CREATE,
            
            # Maintenance
            PermissionRegistry.MAINTENANCE_VIEW,
            PermissionRegistry.MAINTENANCE_CREATE,
            
            # Documents
            PermissionRegistry.DOCUMENT_VIEW,
            PermissionRegistry.DOCUMENT_UPLOAD,
            
            # Communication
            PermissionRegistry.COMM_SEND_EMAIL,
            PermissionRegistry.COMM_VIEW_HISTORY,
            
            # Reports (Basic Only)
            PermissionRegistry.REPORT_VIEW_BASIC,
            
            # Leads
            PermissionRegistry.LEAD_VIEW,
            PermissionRegistry.LEAD_CREATE,
            
            # Approvals (Submit Only)
            PermissionRegistry.APPROVAL_VIEW,
            PermissionRegistry.APPROVAL_SUBMIT,
            
            # Data Export (Basic Only)
            PermissionRegistry.DATA_EXPORT_BASIC,
        },
        restricted_actions={
            "finance.create_receipt",
            "finance.edit_receipt",
            "finance.delete_receipt",
            "finance.view_audit",
            "property.edit",
            "property.delete",
            "lease.edit",
            "lease.delete",
            "tenant.delete",
            "tenant.view_financial",
            "document.delete",
            "system.view_settings",
            "system.view_audit_log",
            "approval.approve",
            "data.export_sensitive",
            "user.create",
            "user.edit",
        },
        requires_approval_for={
            "document.upload",  # Document uploads may require review
        },
        risk_level="low"
    )


def get_readonly_user_role() -> RoleDefinition:
    """
    Read-Only User Role - View-only access for reporting and auditing.
    
    Can:
    - View all non-sensitive data
    - View basic reports
    - View communication history
    
    Cannot:
    - Create, edit, or delete anything
    - View financial details
    - View audit logs
    - Export data
    - Submit approvals
    - Access system settings
    """
    return RoleDefinition(
        name="Read-Only User",
        description="View-only access to non-sensitive data for reporting and reference purposes",
        permissions={
            # Property (Read Only)
            PermissionRegistry.PROPERTY_VIEW,
            
            # Lease (Read Only)
            PermissionRegistry.LEASE_VIEW,
            
            # Tenant (View Only, No Financial)
            PermissionRegistry.TENANT_VIEW,
            
            # Maintenance (View Only)
            PermissionRegistry.MAINTENANCE_VIEW,
            
            # Documents (View Only)
            PermissionRegistry.DOCUMENT_VIEW,
            
            # Communication (View Only)
            PermissionRegistry.COMM_VIEW_HISTORY,
            
            # Reports (Basic Only)
            PermissionRegistry.REPORT_VIEW_BASIC,
            
            # Leads (View Only)
            PermissionRegistry.LEAD_VIEW,
        },
        restricted_actions={
            # Essentially everything except viewing
            "*.create",
            "*.edit",
            "*.delete",
            "*.approve",
            "*.export",
            "finance.*",
            "system.*",
            "user.*",
            "role.*",
            "approval.submit",
            "comm.send_email",
            "comm.send_sms",
        },
        requires_approval_for={},
        risk_level="low"
    )


# ============================================================================
# ROLE REGISTRY
# ============================================================================

class RoleRegistry:
    """Central registry of all system roles."""
    
    ADMIN = "Admin"
    PROPERTY_MANAGER = "Property Manager"
    FINANCE_OFFICER = "Finance Officer"
    CLERK = "Clerk"
    READONLY_USER = "Read-Only User"
    
    @classmethod
    def get_all_roles(cls) -> Dict[str, RoleDefinition]:
        """Get all role definitions."""
        return {
            cls.ADMIN: get_admin_role(),
            cls.PROPERTY_MANAGER: get_property_manager_role(),
            cls.FINANCE_OFFICER: get_finance_officer_role(),
            cls.CLERK: get_clerk_role(),
            cls.READONLY_USER: get_readonly_user_role(),
        }
    
    @classmethod
    def get_role(cls, role_name: str) -> RoleDefinition:
        """Get a specific role definition."""
        roles = cls.get_all_roles()
        if role_name not in roles:
            raise ValueError(f"Role '{role_name}' not found")
        return roles[role_name]
    
    @classmethod
    def get_all_permissions(cls) -> Set[str]:
        """Get all permissions across all roles."""
        all_permissions = set()
        for role in cls.get_all_roles().values():
            all_permissions.update(role.permissions)
        return all_permissions


# ============================================================================
# PERMISSION MATRIX GENERATOR
# ============================================================================

def generate_permission_matrix() -> Dict[str, Dict[str, bool]]:
    """
    Generate a permission matrix showing which roles have which permissions.
    
    Returns:
        Dict mapping permission -> role -> has_permission
    """
    matrix = {}
    roles = RoleRegistry.get_all_roles()
    all_permissions = RoleRegistry.get_all_permissions()
    
    for permission in sorted(all_permissions):
        matrix[permission] = {}
        for role_name, role_def in roles.items():
            matrix[permission][role_name] = role_def.has_permission(permission)
    
    return matrix


def print_permission_matrix():
    """Print the permission matrix in a readable format."""
    matrix = generate_permission_matrix()
    roles = list(RoleRegistry.get_all_roles().keys())
    
    print("\n" + "=" * 120)
    print("PERMISSION MATRIX - UrbanHive Property Management System")
    print("=" * 120)
    print(f"\n{'Permission':<50} {' '.join([r[:15].ljust(15) for r in roles])}")
    print("-" * 120)
    
    for permission in sorted(matrix.keys()):
        row = f"{permission:<50}"
        for role in roles:
            has_perm = matrix[permission][role]
            row += f" {'✓':<15}" if has_perm else f" {'✗':<15}"
        print(row)
    
    print("=" * 120 + "\n")





