"""
RBAC roles and permissions matrix for Social Publishing Service.
"""
from enum import Enum
from typing import Dict, List, Set


class SocialPublishingRole(Enum):
    """Enumeration of all roles in the social publishing system."""

    CONTENT_CREATOR = "ContentCreator"
    REVIEWER = "Reviewer"
    COMPLIANCE = "Compliance"
    PUBLISHER = "Publisher"
    ANALYST = "Analyst"
    ADMIN_1 = "Admin1"
    ADMIN_2 = "Admin2"


class SocialPublishingPermission(Enum):
    """Enumeration of all permissions in the social publishing system."""

    # Job management permissions
    JOB_CREATE = "social_job.create"
    JOB_READ = "social_job.read"
    JOB_UPDATE = "social_job.update"
    JOB_DELETE = "social_job.delete"

    # State transition permissions
    JOB_SUBMIT_REVIEW = "social_job.submit_review"
    JOB_REVIEW_BRAND = "social_job.review_brand"
    JOB_REVIEW_COMPLIANCE = "social_job.review_compliance"
    JOB_APPROVE = "social_job.approve"
    JOB_STEPUP_VERIFY = "social_job.stepup_verify"
    JOB_SCHEDULE = "social_job.schedule"
    JOB_PUBLISH = "social_job.publish"
    JOB_ROLLBACK = "social_job.rollback"

    # Review permissions
    REVIEW_CREATE = "review.create"
    REVIEW_READ = "review.read"
    REVIEW_UPDATE = "review.update"
    REVIEW_APPROVE = "review.approve"

    # Approval permissions
    APPROVAL_CREATE = "approval.create"
    APPROVAL_READ = "approval.read"
    APPROVAL_UPDATE = "approval.update"
    APPROVAL_APPROVE = "approval.approve"
    APPROVAL_OVERRIDE = "approval.override"

    # Media permissions
    MEDIA_UPLOAD = "media.upload"
    MEDIA_READ = "media.read"
    MEDIA_APPROVE = "media.approve"
    MEDIA_DELETE = "media.delete"

    # AI assistance permissions
    AI_TIER_1 = "ai.tier_1"  # Draft generation
    AI_TIER_2 = "ai.tier_2"  # Content suggestions
    AI_TIER_3 = "ai.tier_3"  # Restricted actions

    # Platform management permissions
    PLATFORM_CONNECT = "platform.connect"
    PLATFORM_READ = "platform.read"
    PLATFORM_UPDATE = "platform.update"
    PLATFORM_ROTATE_TOKENS = "platform.rotate_tokens"
    PLATFORM_CHANGE_SCOPES = "platform.change_scopes"

    # Audit permissions
    AUDIT_READ = "audit.read"
    AUDIT_EXPORT = "audit.export"
    AUDIT_EXPORT_HIGH_SENSITIVITY = "audit.export_high_sensitivity"

    # Administrative permissions
    ADMIN_EMERGENCY_STOP = "admin.emergency_stop"
    ADMIN_MANAGE_POLICIES = "admin.manage_policies"
    ADMIN_MANAGE_WORKFLOWS = "admin.manage_workflows"
    ADMIN_OVERRIDE_RISK = "admin.override_risk"
    ADMIN_MANAGE_USERS = "admin.manage_users"
    ADMIN_SYSTEM_CONFIG = "admin.system_config"

    # Monitoring permissions
    MONITOR_READ = "monitor.read"
    MONITOR_ALERTS = "monitor.alerts"
    MONITOR_REPORTS = "monitor.reports"


# Role-based permission matrix
ROLE_PERMISSIONS: Dict[SocialPublishingRole, Set[SocialPublishingPermission]] = {
    SocialPublishingRole.CONTENT_CREATOR: {
        # Basic job management
        SocialPublishingPermission.JOB_CREATE,
        SocialPublishingPermission.JOB_READ,
        SocialPublishingPermission.JOB_UPDATE,

        # Can submit for review
        SocialPublishingPermission.JOB_SUBMIT_REVIEW,

        # Limited AI access
        SocialPublishingPermission.AI_TIER_1,
        SocialPublishingPermission.AI_TIER_2,

        # Media upload
        SocialPublishingPermission.MEDIA_UPLOAD,
        SocialPublishingPermission.MEDIA_READ,
    },

    SocialPublishingRole.REVIEWER: {
        # Job access
        SocialPublishingPermission.JOB_READ,

        # Review permissions
        SocialPublishingPermission.JOB_REVIEW_BRAND,
        SocialPublishingPermission.REVIEW_CREATE,
        SocialPublishingPermission.REVIEW_READ,
        SocialPublishingPermission.REVIEW_UPDATE,
        SocialPublishingPermission.REVIEW_APPROVE,

        # Limited AI access for review assistance
        SocialPublishingPermission.AI_TIER_1,
        SocialPublishingPermission.AI_TIER_2,

        # Media access for review
        SocialPublishingPermission.MEDIA_READ,
    },

    SocialPublishingRole.COMPLIANCE: {
        # Job access
        SocialPublishingPermission.JOB_READ,

        # Compliance review permissions
        SocialPublishingPermission.JOB_REVIEW_COMPLIANCE,
        SocialPublishingPermission.REVIEW_CREATE,
        SocialPublishingPermission.REVIEW_READ,
        SocialPublishingPermission.REVIEW_UPDATE,
        SocialPublishingPermission.REVIEW_APPROVE,

        # Approval permissions for compliance
        SocialPublishingPermission.APPROVAL_READ,
        SocialPublishingPermission.APPROVAL_APPROVE,

        # Audit access for compliance checking
        SocialPublishingPermission.AUDIT_READ,

        # AI access for compliance analysis
        SocialPublishingPermission.AI_TIER_1,
        SocialPublishingPermission.AI_TIER_2,

        # Media access for compliance checking
        SocialPublishingPermission.MEDIA_READ,
    },

    SocialPublishingRole.PUBLISHER: {
        # Job access
        SocialPublishingPermission.JOB_READ,
        SocialPublishingPermission.JOB_UPDATE,

        # Publishing permissions
        SocialPublishingPermission.JOB_SCHEDULE,
        SocialPublishingPermission.JOB_PUBLISH,
        SocialPublishingPermission.JOB_STEPUP_VERIFY,

        # Approval permissions
        SocialPublishingPermission.APPROVAL_READ,

        # Platform read access
        SocialPublishingPermission.PLATFORM_READ,

        # Limited audit access
        SocialPublishingPermission.AUDIT_READ,
    },

    SocialPublishingRole.ANALYST: {
        # Read-only access
        SocialPublishingPermission.JOB_READ,
        SocialPublishingPermission.REVIEW_READ,
        SocialPublishingPermission.APPROVAL_READ,
        SocialPublishingPermission.MEDIA_READ,
        SocialPublishingPermission.AUDIT_READ,

        # Analytics-specific permissions
        SocialPublishingPermission.MONITOR_READ,
        SocialPublishingPermission.MONITOR_REPORTS,

        # Limited AI access for analysis
        SocialPublishingPermission.AI_TIER_1,
    },

    SocialPublishingRole.ADMIN_1: {
        # All permissions except dual-admin requirements
        SocialPublishingPermission.JOB_CREATE,
        SocialPublishingPermission.JOB_READ,
        SocialPublishingPermission.JOB_UPDATE,
        SocialPublishingPermission.JOB_DELETE,
        SocialPublishingPermission.JOB_SUBMIT_REVIEW,
        SocialPublishingPermission.JOB_REVIEW_BRAND,
        SocialPublishingPermission.JOB_REVIEW_COMPLIANCE,
        SocialPublishingPermission.JOB_APPROVE,
        SocialPublishingPermission.JOB_STEPUP_VERIFY,
        SocialPublishingPermission.JOB_SCHEDULE,
        SocialPublishingPermission.JOB_PUBLISH,
        SocialPublishingPermission.JOB_ROLLBACK,

        SocialPublishingPermission.REVIEW_CREATE,
        SocialPublishingPermission.REVIEW_READ,
        SocialPublishingPermission.REVIEW_UPDATE,
        SocialPublishingPermission.REVIEW_APPROVE,

        SocialPublishingPermission.APPROVAL_CREATE,
        SocialPublishingPermission.APPROVAL_READ,
        SocialPublishingPermission.APPROVAL_UPDATE,
        SocialPublishingPermission.APPROVAL_APPROVE,
        SocialPublishingPermission.APPROVAL_OVERRIDE,

        SocialPublishingPermission.MEDIA_UPLOAD,
        SocialPublishingPermission.MEDIA_READ,
        SocialPublishingPermission.MEDIA_APPROVE,
        SocialPublishingPermission.MEDIA_DELETE,

        SocialPublishingPermission.AI_TIER_1,
        SocialPublishingPermission.AI_TIER_2,
        SocialPublishingPermission.AI_TIER_3,

        SocialPublishingPermission.PLATFORM_CONNECT,
        SocialPublishingPermission.PLATFORM_READ,
        SocialPublishingPermission.PLATFORM_UPDATE,
        SocialPublishingPermission.PLATFORM_ROTATE_TOKENS,
        SocialPublishingPermission.PLATFORM_CHANGE_SCOPES,

        SocialPublishingPermission.AUDIT_READ,
        SocialPublishingPermission.AUDIT_EXPORT,
        SocialPublishingPermission.AUDIT_EXPORT_HIGH_SENSITIVITY,

        SocialPublishingPermission.ADMIN_EMERGENCY_STOP,
        SocialPublishingPermission.ADMIN_MANAGE_POLICIES,
        SocialPublishingPermission.ADMIN_MANAGE_WORKFLOWS,
        SocialPublishingPermission.ADMIN_OVERRIDE_RISK,
        SocialPublishingPermission.ADMIN_MANAGE_USERS,
        SocialPublishingPermission.ADMIN_SYSTEM_CONFIG,

        SocialPublishingPermission.MONITOR_READ,
        SocialPublishingPermission.MONITOR_ALERTS,
        SocialPublishingPermission.MONITOR_REPORTS,
    },

    SocialPublishingRole.ADMIN_2: {
        # Same permissions as Admin 1 - dual admin requirements handled separately
        SocialPublishingPermission.JOB_CREATE,
        SocialPublishingPermission.JOB_READ,
        SocialPublishingPermission.JOB_UPDATE,
        SocialPublishingPermission.JOB_DELETE,
        SocialPublishingPermission.JOB_SUBMIT_REVIEW,
        SocialPublishingPermission.JOB_REVIEW_BRAND,
        SocialPublishingPermission.JOB_REVIEW_COMPLIANCE,
        SocialPublishingPermission.JOB_APPROVE,
        SocialPublishingPermission.JOB_STEPUP_VERIFY,
        SocialPublishingPermission.JOB_SCHEDULE,
        SocialPublishingPermission.JOB_PUBLISH,
        SocialPublishingPermission.JOB_ROLLBACK,

        SocialPublishingPermission.REVIEW_CREATE,
        SocialPublishingPermission.REVIEW_READ,
        SocialPublishingPermission.REVIEW_UPDATE,
        SocialPublishingPermission.REVIEW_APPROVE,

        SocialPublishingPermission.APPROVAL_CREATE,
        SocialPublishingPermission.APPROVAL_READ,
        SocialPublishingPermission.APPROVAL_UPDATE,
        SocialPublishingPermission.APPROVAL_APPROVE,
        SocialPublishingPermission.APPROVAL_OVERRIDE,

        SocialPublishingPermission.MEDIA_UPLOAD,
        SocialPublishingPermission.MEDIA_READ,
        SocialPublishingPermission.MEDIA_APPROVE,
        SocialPublishingPermission.MEDIA_DELETE,

        SocialPublishingPermission.AI_TIER_1,
        SocialPublishingPermission.AI_TIER_2,
        SocialPublishingPermission.AI_TIER_3,

        SocialPublishingPermission.PLATFORM_CONNECT,
        SocialPublishingPermission.PLATFORM_READ,
        SocialPublishingPermission.PLATFORM_UPDATE,
        SocialPublishingPermission.PLATFORM_ROTATE_TOKENS,
        SocialPublishingPermission.PLATFORM_CHANGE_SCOPES,

        SocialPublishingPermission.AUDIT_READ,
        SocialPublishingPermission.AUDIT_EXPORT,
        SocialPublishingPermission.AUDIT_EXPORT_HIGH_SENSITIVITY,

        SocialPublishingPermission.ADMIN_EMERGENCY_STOP,
        SocialPublishingPermission.ADMIN_MANAGE_POLICIES,
        SocialPublishingPermission.ADMIN_MANAGE_WORKFLOWS,
        SocialPublishingPermission.ADMIN_OVERRIDE_RISK,
        SocialPublishingPermission.ADMIN_MANAGE_USERS,
        SocialPublishingPermission.ADMIN_SYSTEM_CONFIG,

        SocialPublishingPermission.MONITOR_READ,
        SocialPublishingPermission.MONITOR_ALERTS,
        SocialPublishingPermission.MONITOR_REPORTS,
    },
}


# Permissions that require dual admin approval
DUAL_ADMIN_PERMISSIONS = {
    SocialPublishingPermission.PLATFORM_CONNECT,
    SocialPublishingPermission.PLATFORM_ROTATE_TOKENS,
    SocialPublishingPermission.PLATFORM_CHANGE_SCOPES,
    SocialPublishingPermission.ADMIN_OVERRIDE_RISK,
    SocialPublishingPermission.ADMIN_EMERGENCY_STOP,
    SocialPublishingPermission.AUDIT_EXPORT_HIGH_SENSITIVITY,
}


class RBACManager:
    """Manager class for RBAC operations."""

    @staticmethod
    def has_permission(user, permission: SocialPublishingPermission,
                      resource=None) -> bool:
        """
        Check if a user has a specific permission.
        This would integrate with the actual RBAC system.
        """
        # Placeholder implementation
        # In real implementation, this would check user's roles against ROLE_PERMISSIONS

        # For dual-admin permissions, require both Admin1 and Admin2
        if permission in DUAL_ADMIN_PERMISSIONS:
            # Check if user has both Admin1 and Admin2 roles
            # This is a placeholder - actual implementation would check user roles
            return False  # Requires special handling

        # Check if user has the permission through their roles
        # This is a placeholder - actual implementation would check user roles
        return True

    @staticmethod
    def has_any_permission(user, permissions: List[SocialPublishingPermission]) -> bool:
        """Check if user has any of the specified permissions."""
        return any(RBACManager.has_permission(user, perm) for perm in permissions)

    @staticmethod
    def get_user_permissions(user) -> Set[SocialPublishingPermission]:
        """Get all permissions for a user."""
        # Placeholder - would return union of all permissions from user's roles
        return set()

    @staticmethod
    def require_dual_admin(permission: SocialPublishingPermission) -> bool:
        """Check if a permission requires dual admin approval."""
        return permission in DUAL_ADMIN_PERMISSIONS

    @staticmethod
    def can_bypass_approval(user, permission: SocialPublishingPermission) -> bool:
        """Check if user can bypass approval requirements."""
        # Admin1 and Admin2 can bypass most approvals
        return RBACManager.has_permission(user, SocialPublishingPermission.APPROVAL_OVERRIDE)
