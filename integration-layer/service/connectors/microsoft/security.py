"""
Microsoft 365 Security and Compliance connectors.
Includes: Defender, Purview, Entra ID, Intune, Backup, Archive, Defender for Cloud Apps
"""
import logging
from typing import Dict, Any, Optional, List
from .graph_api import MicrosoftGraphAPIConnector

logger = logging.getLogger(__name__)


class DefenderConnector(MicrosoftGraphAPIConnector):
    """Microsoft Defender connector via Graph API."""
    
    def get_security_alerts(
        self,
        filter_by: Optional[str] = None,
        top: int = 25,
    ) -> List[Dict[str, Any]]:
        """Get security alerts from Microsoft Defender."""
        endpoint = "/security/alerts"
        params = {"$top": top}
        
        if filter_by:
            params["$filter"] = filter_by
        
        return self.get_paged_results(endpoint, params=params, use_beta=True)
    
    def get_security_alert(self, alert_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific security alert."""
        return self.get(f"/security/alerts/{alert_id}", use_beta=True)
    
    def update_alert_status(
        self,
        alert_id: str,
        status: str,  # newAlert, inProgress, resolved
        assigned_to: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Update security alert status."""
        data = {
            "status": status,
        }
        
        if assigned_to:
            data["assignedTo"] = assigned_to
        
        return self.patch(f"/security/alerts/{alert_id}", data=data, use_beta=True)
    
    def get_secure_score(self) -> Optional[Dict[str, Any]]:
        """Get secure score."""
        return self.get("/security/secureScores", use_beta=True)
    
    def get_threat_intelligence(
        self,
        filter_by: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Get threat intelligence indicators."""
        endpoint = "/security/tiIndicators"
        params = {}
        
        if filter_by:
            params["$filter"] = filter_by
        
        return self.get_paged_results(endpoint, params=params, use_beta=True)
    
    def create_threat_indicator(
        self,
        indicator_type: str,
        value: str,
        action: str = "block",  # block, allow, audit
    ) -> Optional[Dict[str, Any]]:
        """Create a threat intelligence indicator."""
        data = {
            "@odata.type": "#microsoft.graph.tiIndicator",
            "indicatorType": indicator_type,
            "value": value,
            "action": action,
        }
        
        return self.post("/security/tiIndicators", data=data, use_beta=True)


class PurviewConnector(MicrosoftGraphAPIConnector):
    """Microsoft Purview connector via Graph API."""
    
    def get_data_classification_labels(self) -> List[Dict[str, Any]]:
        """Get sensitivity labels from Purview."""
        endpoint = "/security/informationProtection/sensitivityLabels"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def get_label_policies(self) -> List[Dict[str, Any]]:
        """Get label policies."""
        endpoint = "/security/informationProtection/labelPolicySettings"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def apply_label_to_file(
        self,
        file_id: str,
        label_id: str,
    ) -> Optional[Dict[str, Any]]:
        """Apply a sensitivity label to a file."""
        data = {
            "sensitivityLabelId": label_id,
        }
        
        return self.patch(f"/me/drive/items/{file_id}", data=data)
    
    def get_data_loss_prevention_policies(self) -> List[Dict[str, Any]]:
        """Get DLP policies."""
        # Note: DLP policies may require specific admin permissions
        endpoint = "/security/dataLossPreventionPolicies"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def get_retention_labels(self) -> List[Dict[str, Any]]:
        """Get retention labels."""
        endpoint = "/security/retentionLabels"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def get_retention_policies(self) -> List[Dict[str, Any]]:
        """Get retention policies."""
        endpoint = "/security/retentionPolicies"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def get_audit_logs(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Get audit logs."""
        endpoint = "/auditLogs/directoryAudits"
        params = {}
        
        if start_date and end_date:
            params["$filter"] = f"activityDateTime ge {start_date} and activityDateTime le {end_date}"
        
        return self.get_paged_results(endpoint, params=params)


class EntraIDConnector(MicrosoftGraphAPIConnector):
    """Microsoft Entra ID (Azure AD) connector via Graph API."""
    
    def get_users(
        self,
        filter_by: Optional[str] = None,
        top: int = 25,
    ) -> List[Dict[str, Any]]:
        """Get users from Entra ID."""
        endpoint = "/users"
        params = {"$top": top}
        
        if filter_by:
            params["$filter"] = filter_by
        
        return self.get_paged_results(endpoint, params=params)
    
    def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific user."""
        return self.get(f"/users/{user_id}")
    
    def create_user(
        self,
        display_name: str,
        user_principal_name: str,
        mail_nickname: str,
        password: str,
        account_enabled: bool = True,
    ) -> Optional[Dict[str, Any]]:
        """Create a user in Entra ID."""
        data = {
            "displayName": display_name,
            "userPrincipalName": user_principal_name,
            "mailNickname": mail_nickname,
            "passwordProfile": {
                "password": password,
                "forceChangePasswordNextSignIn": True,
            },
            "accountEnabled": account_enabled,
        }
        
        return self.post("/users", data=data)
    
    def update_user(
        self,
        user_id: str,
        updates: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """Update a user."""
        return self.patch(f"/users/{user_id}", data=updates)
    
    def delete_user(self, user_id: str) -> bool:
        """Delete a user."""
        return self.delete(f"/users/{user_id}")
    
    def get_groups(
        self,
        filter_by: Optional[str] = None,
        top: int = 25,
    ) -> List[Dict[str, Any]]:
        """Get groups from Entra ID."""
        endpoint = "/groups"
        params = {"$top": top}
        
        if filter_by:
            params["$filter"] = filter_by
        
        return self.get_paged_results(endpoint, params=params)
    
    def get_group(self, group_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific group."""
        return self.get(f"/groups/{group_id}")
    
    def create_group(
        self,
        display_name: str,
        mail_nickname: str,
        group_type: str = "Unified",  # Unified, Security
        description: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a group in Entra ID."""
        data = {
            "displayName": display_name,
            "mailNickname": mail_nickname,
            "groupTypes": [group_type],
            "mailEnabled": group_type == "Unified",
            "securityEnabled": group_type == "Security",
        }
        
        if description:
            data["description"] = description
        
        return self.post("/groups", data=data)
    
    def add_group_member(
        self,
        group_id: str,
        user_id: str,
    ) -> Optional[Dict[str, Any]]:
        """Add a member to a group."""
        data = {
            "@odata.id": f"https://graph.microsoft.com/v1.0/users/{user_id}"
        }
        
        endpoint = f"/groups/{group_id}/members/$ref"
        return self.post(endpoint, data=data)
    
    def get_group_members(self, group_id: str) -> List[Dict[str, Any]]:
        """Get members of a group."""
        endpoint = f"/groups/{group_id}/members"
        return self.get_paged_results(endpoint)
    
    def get_applications(self) -> List[Dict[str, Any]]:
        """Get applications registered in Entra ID."""
        endpoint = "/applications"
        return self.get_paged_results(endpoint)
    
    def get_service_principals(self) -> List[Dict[str, Any]]:
        """Get service principals."""
        endpoint = "/servicePrincipals"
        return self.get_paged_results(endpoint)
    
    def get_conditional_access_policies(self) -> List[Dict[str, Any]]:
        """Get conditional access policies."""
        endpoint = "/identity/conditionalAccess/policies"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def get_sign_in_logs(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Get sign-in logs."""
        endpoint = "/auditLogs/signIns"
        params = {}
        
        if start_date and end_date:
            params["$filter"] = f"createdDateTime ge {start_date} and createdDateTime le {end_date}"
        
        return self.get_paged_results(endpoint, params=params)


class IntuneConnector(MicrosoftGraphAPIConnector):
    """Microsoft Intune connector via Graph API."""
    
    def get_devices(
        self,
        filter_by: Optional[str] = None,
        top: int = 25,
    ) -> List[Dict[str, Any]]:
        """Get managed devices from Intune."""
        endpoint = "/deviceManagement/managedDevices"
        params = {"$top": top}
        
        if filter_by:
            params["$filter"] = filter_by
        
        return self.get_paged_results(endpoint, params=params, use_beta=True)
    
    def get_device(self, device_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific device."""
        return self.get(f"/deviceManagement/managedDevices/{device_id}", use_beta=True)
    
    def get_device_compliance_policies(self) -> List[Dict[str, Any]]:
        """Get device compliance policies."""
        endpoint = "/deviceManagement/deviceCompliancePolicies"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def get_device_configuration_policies(self) -> List[Dict[str, Any]]:
        """Get device configuration policies."""
        endpoint = "/deviceManagement/deviceConfigurations"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def get_apps(self) -> List[Dict[str, Any]]:
        """Get mobile apps managed by Intune."""
        endpoint = "/deviceManagement/mobileApps"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def get_app_protection_policies(self) -> List[Dict[str, Any]]:
        """Get app protection policies."""
        endpoint = "/deviceManagement/mobileAppManagementPolicies"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def retire_device(self, device_id: str) -> bool:
        """Retire a device."""
        endpoint = f"/deviceManagement/managedDevices/{device_id}/retire"
        result = self.post(endpoint, data={}, use_beta=True)
        return result is not None
    
    def wipe_device(self, device_id: str, keep_enrollment_data: bool = False) -> bool:
        """Wipe a device."""
        data = {
            "keepEnrollmentData": keep_enrollment_data,
        }
        endpoint = f"/deviceManagement/managedDevices/{device_id}/wipe"
        result = self.post(endpoint, data=data, use_beta=True)
        return result is not None
    
    def get_device_compliance_status(self, device_id: str) -> Optional[Dict[str, Any]]:
        """Get device compliance status."""
        endpoint = f"/deviceManagement/managedDevices/{device_id}/deviceCompliancePolicyStates"
        return self.get(endpoint, use_beta=True)





