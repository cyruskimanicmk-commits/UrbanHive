"""
Governance-Driven Access Control Framework for UrbanHive.

This module implements mandatory approval workflows for sensitive RBAC operations,
policy rulesets categorized by risk level, and enforcement of the principle of
least privilege with complete auditability.
"""
import uuid
from typing import Dict, List, Optional, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime


class RiskLevel(Enum):
    """Risk levels for system actions."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ApprovalStatus(Enum):
    """Status of approval requests."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class ActionCategory(Enum):
    """Categories of system actions."""
    USER_MANAGEMENT = "user_management"
    ROLE_MANAGEMENT = "role_management"
    FINANCIAL = "financial"
    DATA_EXPORT = "data_export"
    SYSTEM_CONFIG = "system_config"
    LEASE_MODIFICATION = "lease_modification"
    PROPERTY_MODIFICATION = "property_modification"


@dataclass
class PolicyRule:
    """
    Policy rule defining access control requirements for a specific action.
    """
    action: str
    description: str
    risk_level: RiskLevel
    category: ActionCategory
    requires_approval: bool = False
    approval_count: int = 1  # Number of approvals required
    approver_roles: Set[str] = field(default_factory=set)
    requires_mfa: bool = False
    requires_reason: bool = False
    max_approval_time_hours: int = 24
    notification_recipients: Set[str] = field(default_factory=set)
    audit_level: str = "standard"  # standard, detailed, comprehensive
    
    def __post_init__(self):
        # Automatically set approval requirements based on risk level
        if self.risk_level in [RiskLevel.HIGH, RiskLevel.CRITICAL]:
            self.requires_approval = True
            self.requires_reason = True
            self.audit_level = "comprehensive"
        
        if self.risk_level == RiskLevel.CRITICAL:
            self.requires_mfa = True
            self.approval_count = 2  # Dual control for critical actions


@dataclass
class ApprovalRequest:
    """
    Approval request for a sensitive operation.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    action: str = ""
    requested_by: str = ""
    requested_at: datetime = field(default_factory=datetime.now)
    reason: str = ""
    status: ApprovalStatus = ApprovalStatus.PENDING
    approvals: List[Dict] = field(default_factory=list)
    rejections: List[Dict] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)
    expires_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    def add_approval(self, approver: str, comments: str = ""):
        """Add an approval."""
        self.approvals.append({
            "approver": approver,
            "approved_at": datetime.now().isoformat(),
            "comments": comments
        })
    
    def add_rejection(self, rejector: str, reason: str):
        """Add a rejection."""
        self.rejections.append({
            "rejector": rejector,
            "rejected_at": datetime.now().isoformat(),
            "reason": reason
        })
        self.status = ApprovalStatus.REJECTED
        self.completed_at = datetime.now()
    
    def is_approved(self, required_approvals: int) -> bool:
        """Check if request has enough approvals."""
        return len(self.approvals) >= required_approvals
    
    def is_expired(self) -> bool:
        """Check if request has expired."""
        if self.expires_at and datetime.now() > self.expires_at:
            self.status = ApprovalStatus.EXPIRED
            return True
        return False


# ============================================================================
# GOVERNANCE POLICY REGISTRY
# ============================================================================

class GovernancePolicyRegistry:
    """
    Central registry of governance policies categorized by risk level.
    """
    
    @staticmethod
    def get_all_policies() -> Dict[str, PolicyRule]:
        """Get all governance policies."""
        
        policies = {}
        
        # =====================================================================
        # CRITICAL RISK ACTIONS - Require dual approval, MFA, comprehensive audit
        # =====================================================================
        
        # User Account Deletion
        policies["user.delete"] = PolicyRule(
            action="user.delete",
            description="Delete user account from system",
            risk_level=RiskLevel.CRITICAL,
            category=ActionCategory.USER_MANAGEMENT,
            approval_count=2,
            approver_roles={"Admin"},
            requires_mfa=True,
            requires_reason=True,
            notification_recipients={"security_team", "admin_group"}
        )
        
        # Role Deletion
        policies["role.delete"] = PolicyRule(
            action="role.delete",
            description="Delete a role from the system",
            risk_level=RiskLevel.CRITICAL,
            category=ActionCategory.ROLE_MANAGEMENT,
            approval_count=2,
            approver_roles={"Admin"},
            requires_mfa=True,
            notification_recipients={"admin_group"}
        )
        
        # System Settings Modification
        policies["system.edit_settings"] = PolicyRule(
            action="system.edit_settings",
            description="Modify critical system settings",
            risk_level=RiskLevel.CRITICAL,
            category=ActionCategory.SYSTEM_CONFIG,
            approval_count=2,
            approver_roles={"Admin"},
            requires_mfa=True,
            notification_recipients={"admin_group", "operations_team"}
        )
        
        # Bulk Data Export with Sensitive Information
        policies["data.export_sensitive"] = PolicyRule(
            action="data.export_sensitive",
            description="Export sensitive data including financial records and PII",
            risk_level=RiskLevel.CRITICAL,
            category=ActionCategory.DATA_EXPORT,
            approval_count=2,
            approver_roles={"Admin", "Finance Officer"},
            requires_mfa=True,
            max_approval_time_hours=12,
            notification_recipients={"compliance_team", "admin_group"}
        )
        
        # Financial Record Deletion
        policies["finance.delete_receipt"] = PolicyRule(
            action="finance.delete_receipt",
            description="Delete financial receipt record",
            risk_level=RiskLevel.CRITICAL,
            category=ActionCategory.FINANCIAL,
            approval_count=2,
            approver_roles={"Finance Officer", "Admin"},
            requires_mfa=True,
            notification_recipients={"finance_team", "audit_team"}
        )
        
        # Transaction Reversal
        policies["finance.reverse_receipt"] = PolicyRule(
            action="finance.reverse_receipt",
            description="Reverse a financial transaction",
            risk_level=RiskLevel.CRITICAL,
            category=ActionCategory.FINANCIAL,
            approval_count=2,
            approver_roles={"Finance Officer", "Admin"},
            requires_mfa=True,
            notification_recipients={"finance_team", "audit_team"}
        )
        
        # =====================================================================
        # HIGH RISK ACTIONS - Require single approval, detailed audit
        # =====================================================================
        
        # Password Reset
        policies["user.reset_password"] = PolicyRule(
            action="user.reset_password",
            description="Reset user password",
            risk_level=RiskLevel.HIGH,
            category=ActionCategory.USER_MANAGEMENT,
            approval_count=1,
            approver_roles={"Admin"},
            requires_reason=True,
            max_approval_time_hours=4,
            notification_recipients={"security_team"}
        )
        
        # Role Assignment
        policies["user.assign_role"] = PolicyRule(
            action="user.assign_role",
            description="Assign role to user",
            risk_level=RiskLevel.HIGH,
            category=ActionCategory.USER_MANAGEMENT,
            approval_count=1,
            approver_roles={"Admin"},
            requires_reason=True,
            notification_recipients={"admin_group"}
        )
        
        # Permission Elevation
        policies["role.assign_permission"] = PolicyRule(
            action="role.assign_permission",
            description="Add permission to role",
            risk_level=RiskLevel.HIGH,
            category=ActionCategory.ROLE_MANAGEMENT,
            approval_count=1,
            approver_roles={"Admin"},
            requires_reason=True,
            notification_recipients={"admin_group"}
        )
        
        # Account Deactivation
        policies["user.deactivate"] = PolicyRule(
            action="user.deactivate",
            description="Deactivate user account",
            risk_level=RiskLevel.HIGH,
            category=ActionCategory.USER_MANAGEMENT,
            approval_count=1,
            approver_roles={"Admin"},
            requires_reason=True,
            notification_recipients={"hr_team", "admin_group"}
        )
        
        # Financial Adjustment
        policies["finance.adjust_payment"] = PolicyRule(
            action="finance.adjust_payment",
            description="Adjust payment schedule or amount",
            risk_level=RiskLevel.HIGH,
            category=ActionCategory.FINANCIAL,
            approval_count=1,
            approver_roles={"Finance Officer", "Admin"},
            requires_reason=True,
            notification_recipients={"finance_team"}
        )
        
        # Payout Approval (Large Amounts)
        policies["finance.approve_payout"] = PolicyRule(
            action="finance.approve_payout",
            description="Approve vendor or refund payout",
            risk_level=RiskLevel.HIGH,
            category=ActionCategory.FINANCIAL,
            approval_count=1,
            approver_roles={"Finance Officer", "Admin"},
            requires_reason=True,
            notification_recipients={"finance_team"}
        )
        
        # Lease Termination
        policies["lease.terminate"] = PolicyRule(
            action="lease.terminate",
            description="Terminate lease agreement",
            risk_level=RiskLevel.HIGH,
            category=ActionCategory.LEASE_MODIFICATION,
            approval_count=1,
            approver_roles={"Property Manager", "Admin"},
            requires_reason=True,
            notification_recipients={"legal_team", "operations_team"}
        )
        
        # Lease Terms Modification
        policies["lease.modify_terms"] = PolicyRule(
            action="lease.modify_terms",
            description="Modify lease terms after signing",
            risk_level=RiskLevel.HIGH,
            category=ActionCategory.LEASE_MODIFICATION,
            approval_count=1,
            approver_roles={"Property Manager", "Admin"},
            requires_reason=True,
            notification_recipients={"legal_team"}
        )
        
        # =====================================================================
        # MEDIUM RISK ACTIONS - Require approval for certain conditions
        # =====================================================================
        
        # Property Publishing
        policies["property.publish"] = PolicyRule(
            action="property.publish",
            description="Publish property listing to public",
            risk_level=RiskLevel.MEDIUM,
            category=ActionCategory.PROPERTY_MODIFICATION,
            approval_count=1,
            approver_roles={"Property Manager", "Admin"},
            requires_reason=False,
            notification_recipients={"marketing_team"}
        )
        
        # Maintenance Cost Approval
        policies["maintenance.approve_cost"] = PolicyRule(
            action="maintenance.approve_cost",
            description="Approve maintenance costs above threshold",
            risk_level=RiskLevel.MEDIUM,
            category=ActionCategory.FINANCIAL,
            approval_count=1,
            approver_roles={"Property Manager", "Finance Officer"},
            requires_reason=True,
            notification_recipients={"finance_team"}
        )
        
        # Report Export
        policies["report.export"] = PolicyRule(
            action="report.export",
            description="Export system reports",
            risk_level=RiskLevel.MEDIUM,
            category=ActionCategory.DATA_EXPORT,
            approval_count=0,  # No approval required, but logged
            requires_reason=False,
            notification_recipients={"audit_team"}
        )
        
        # =====================================================================
        # LOW RISK ACTIONS - No approval required, standard audit
        # =====================================================================
        
        # These are tracked but don't require approval
        policies["document.upload"] = PolicyRule(
            action="document.upload",
            description="Upload document to system",
            risk_level=RiskLevel.LOW,
            category=ActionCategory.PROPERTY_MODIFICATION,
            requires_approval=False,
            audit_level="standard"
        )
        
        return policies
    
    @staticmethod
    def get_policy(action: str) -> Optional[PolicyRule]:
        """Get policy for a specific action."""
        policies = GovernancePolicyRegistry.get_all_policies()
        return policies.get(action)
    
    @staticmethod
    def requires_approval(action: str) -> bool:
        """Check if action requires approval."""
        policy = GovernancePolicyRegistry.get_policy(action)
        if policy:
            return policy.requires_approval
        # Default: high-risk actions require approval
        return False
    
    @staticmethod
    def get_required_approvers(action: str) -> Set[str]:
        """Get roles that can approve this action."""
        policy = GovernancePolicyRegistry.get_policy(action)
        if policy:
            return policy.approver_roles
        return set()
    
    @staticmethod
    def get_approval_count(action: str) -> int:
        """Get number of approvals required."""
        policy = GovernancePolicyRegistry.get_policy(action)
        if policy:
            return policy.approval_count
        return 1


# ============================================================================
# APPROVAL WORKFLOW MANAGER
# ============================================================================

class ApprovalWorkflowManager:
    """
    Manages approval workflows for sensitive operations.
    """
    
    def __init__(self):
        self.pending_requests: Dict[str, ApprovalRequest] = {}
    
    def create_approval_request(
        self,
        action: str,
        requested_by: str,
        reason: str,
        metadata: Optional[Dict] = None
    ) -> ApprovalRequest:
        """
        Create a new approval request.
        """
        policy = GovernancePolicyRegistry.get_policy(action)
        
        if not policy or not policy.requires_approval:
            raise ValueError(f"Action '{action}' does not require approval")
        
        # Create request
        request = ApprovalRequest(
            action=action,
            requested_by=requested_by,
            reason=reason,
            metadata=metadata or {}
        )
        
        # Set expiration
        from datetime import timedelta
        request.expires_at = datetime.now() + timedelta(hours=policy.max_approval_time_hours)
        
        # Store request
        self.pending_requests[request.id] = request
        
        # Send notifications
        self._send_notifications(request, policy)
        
        return request
    
    def approve_request(
        self,
        request_id: str,
        approver: str,
        approver_role: str,
        comments: str = ""
    ) -> Tuple[bool, str]:
        """
        Approve a request.
        
        Returns:
            (success, message)
        """
        request = self.pending_requests.get(request_id)
        
        if not request:
            return False, "Request not found"
        
        if request.is_expired():
            return False, "Request has expired"
        
        if request.status != ApprovalStatus.PENDING:
            return False, f"Request is already {request.status.value}"
        
        # Check if approver has required role
        policy = GovernancePolicyRegistry.get_policy(request.action)
        if policy and approver_role not in policy.approver_roles:
            return False, f"Role '{approver_role}' cannot approve this action"
        
        # Check if approver is same as requester (prevent self-approval)
        if approver == request.requested_by:
            return False, "Cannot approve your own request"
        
        # Add approval
        request.add_approval(approver, comments)
        
        # Check if fully approved
        if policy and request.is_approved(policy.approval_count):
            request.status = ApprovalStatus.APPROVED
            request.completed_at = datetime.now()
            return True, "Request fully approved and can be executed"
        
        return True, f"Approval recorded. {policy.approval_count - len(request.approvals)} more approval(s) needed"
    
    def reject_request(
        self,
        request_id: str,
        rejector: str,
        rejector_role: str,
        reason: str
    ) -> Tuple[bool, str]:
        """
        Reject a request.
        """
        request = self.pending_requests.get(request_id)
        
        if not request:
            return False, "Request not found"
        
        if request.status != ApprovalStatus.PENDING:
            return False, f"Request is already {request.status.value}"
        
        # Check if rejector has required role
        policy = GovernancePolicyRegistry.get_policy(request.action)
        if policy and rejector_role not in policy.approver_roles:
            return False, f"Role '{rejector_role}' cannot reject this action"
        
        # Add rejection
        request.add_rejection(rejector, reason)
        
        # Send notifications
        self._send_rejection_notification(request, rejector, reason)
        
        return True, "Request rejected"
    
    def get_pending_requests(self, approver_role: Optional[str] = None) -> List[ApprovalRequest]:
        """
        Get all pending requests, optionally filtered by approver role.
        """
        pending = [r for r in self.pending_requests.values() if r.status == ApprovalStatus.PENDING]
        
        if approver_role:
            # Filter by requests this role can approve
            filtered = []
            for request in pending:
                policy = GovernancePolicyRegistry.get_policy(request.action)
                if policy and approver_role in policy.approver_roles:
                    filtered.append(request)
            return filtered
        
        return pending
    
    def _send_notifications(self, request: ApprovalRequest, policy: PolicyRule):
        """Send notifications for new approval request."""
        # In production, this would send emails/notifications
        print(f"\n[NOTIFICATION] New approval request created:")
        print(f"  Action: {request.action}")
        print(f"  Requested by: {request.requested_by}")
        print(f"  Reason: {request.reason}")
        print(f"  Required approvals: {policy.approval_count}")
        print(f"  Can be approved by: {', '.join(policy.approver_roles)}")
        print(f"  Expires at: {request.expires_at}")
    
    def _send_rejection_notification(self, request: ApprovalRequest, rejector: str, reason: str):
        """Send notification for rejected request."""
        print(f"\n[NOTIFICATION] Approval request rejected:")
        print(f"  Action: {request.action}")
        print(f"  Rejected by: {rejector}")
        print(f"  Reason: {reason}")
        print(f"  Original requester: {request.requested_by}")


# ============================================================================
# LEAST PRIVILEGE ENFORCER
# ============================================================================

class LeastPrivilegeEnforcer:
    """
    Enforces the principle of least privilege by validating that users
    only have the minimum necessary permissions for their assigned duties.
    """
    
    @staticmethod
    def validate_role_permissions(role_name: str, assigned_permissions: Set[str]) -> Dict[str, any]:
        """
        Validate that assigned permissions align with role definition.
        
        Returns:
            {
                "is_valid": bool,
                "excessive_permissions": Set[str],
                "missing_core_permissions": Set[str],
                "recommendations": List[str]
            }
        """
        from core.rbac.role_definitions import RoleRegistry
        
        role_def = RoleRegistry.get_role(role_name)
        expected_permissions = role_def.permissions
        
        excessive = assigned_permissions - expected_permissions
        missing = expected_permissions - assigned_permissions
        
        recommendations = []
        
        if excessive:
            recommendations.append(
                f"Remove {len(excessive)} excessive permission(s) that exceed role requirements"
            )
        
        if missing:
            recommendations.append(
                f"Add {len(missing)} missing core permission(s) required for role function"
            )
        
        is_valid = len(excessive) == 0 and len(missing) == 0
        
        return {
            "is_valid": is_valid,
            "excessive_permissions": excessive,
            "missing_core_permissions": missing,
            "recommendations": recommendations
        }
    
    @staticmethod
    def audit_user_permissions(user_roles: List[str], user_permissions: Set[str]) -> Dict:
        """
        Audit user's combined permissions from all roles.
        """
        from core.rbac.role_definitions import RoleRegistry
        
        expected_permissions = set()
        for role_name in user_roles:
            role_def = RoleRegistry.get_role(role_name)
            expected_permissions.update(role_def.permissions)
        
        excessive = user_permissions - expected_permissions
        missing = expected_permissions - user_permissions
        
        return {
            "total_permissions": len(user_permissions),
            "expected_permissions": len(expected_permissions),
            "excessive_permissions": list(excessive),
            "missing_permissions": list(missing),
            "compliance_score": 100 - (len(excessive) / len(expected_permissions) * 100) if expected_permissions else 100
        }


# ============================================================================
# GOVERNANCE POLICY MANAGER
# ============================================================================

def print_governance_policies():
    """Print all governance policies in a readable format."""
    policies = GovernancePolicyRegistry.get_all_policies()
    
    print("\n" + "=" * 120)
    print("GOVERNANCE POLICY FRAMEWORK - UrbanHive Property Management System")
    print("=" * 120)
    
    # Group by risk level
    by_risk = {
        RiskLevel.CRITICAL: [],
        RiskLevel.HIGH: [],
        RiskLevel.MEDIUM: [],
        RiskLevel.LOW: []
    }
    
    for policy in policies.values():
        by_risk[policy.risk_level].append(policy)
    
    for risk_level in [RiskLevel.CRITICAL, RiskLevel.HIGH, RiskLevel.MEDIUM, RiskLevel.LOW]:
        policies_at_level = by_risk[risk_level]
        if not policies_at_level:
            continue
        
        print(f"\n{'=' * 120}")
        print(f"{risk_level.value.upper()} RISK ACTIONS ({len(policies_at_level)} policies)")
        print(f"{'=' * 120}")
        
        for policy in sorted(policies_at_level, key=lambda p: p.action):
            print(f"\nAction: {policy.action}")
            print(f"  Description: {policy.description}")
            print(f"  Category: {policy.category.value}")
            print(f"  Requires Approval: {policy.requires_approval}")
            if policy.requires_approval:
                print(f"  Approvals Required: {policy.approval_count}")
                print(f"  Can Be Approved By: {', '.join(policy.approver_roles)}")
                print(f"  Max Approval Time: {policy.max_approval_time_hours} hours")
            print(f"  Requires MFA: {policy.requires_mfa}")
            print(f"  Requires Reason: {policy.requires_reason}")
            print(f"  Audit Level: {policy.audit_level}")
            if policy.notification_recipients:
                print(f"  Notifications Sent To: {', '.join(policy.notification_recipients)}")
    
    print("\n" + "=" * 120 + "\n")





