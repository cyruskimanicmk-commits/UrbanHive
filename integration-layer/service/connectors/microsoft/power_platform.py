"""
Microsoft Power Platform connectors.
Includes: Power Apps, Power Automate, Power BI
"""
import logging
from typing import Dict, Any, Optional, List
from .graph_api import MicrosoftGraphAPIConnector

logger = logging.getLogger(__name__)


class PowerAppsConnector(MicrosoftGraphAPIConnector):
    """Microsoft Power Apps connector via Graph API."""
    
    def get_apps(self, environment_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get Power Apps."""
        # Note: Power Apps API may require specific permissions and use different endpoints
        if environment_id:
            endpoint = f"/providers/Microsoft.PowerApps/apps?$filter=environment eq '{environment_id}'"
        else:
            endpoint = "/providers/Microsoft.PowerApps/apps"
        
        return self.get_paged_results(endpoint, use_beta=True)
    
    def get_app(self, app_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific Power App."""
        endpoint = f"/providers/Microsoft.PowerApps/apps/{app_id}"
        return self.get(endpoint, use_beta=True)
    
    def create_app(
        self,
        display_name: str,
        description: Optional[str] = None,
        environment_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a Power App."""
        data = {
            "properties": {
                "displayName": display_name,
            }
        }
        
        if description:
            data["properties"]["description"] = description
        
        if environment_id:
            data["properties"]["environment"] = environment_id
        
        endpoint = "/providers/Microsoft.PowerApps/apps"
        return self.post(endpoint, data=data, use_beta=True)
    
    def get_app_permissions(self, app_id: str) -> List[Dict[str, Any]]:
        """Get permissions for a Power App."""
        endpoint = f"/providers/Microsoft.PowerApps/apps/{app_id}/permissions"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def share_app(
        self,
        app_id: str,
        user_id: str,
        role: str = "CanView",  # CanView, CanEdit, CanUse
    ) -> Optional[Dict[str, Any]]:
        """Share a Power App with a user."""
        data = {
            "principal": {
                "id": user_id,
                "type": "User",
            },
            "role": role,
        }
        
        endpoint = f"/providers/Microsoft.PowerApps/apps/{app_id}/permissions"
        return self.post(endpoint, data=data, use_beta=True)


class PowerAutomateConnector(MicrosoftGraphAPIConnector):
    """Microsoft Power Automate connector via Graph API."""
    
    def get_flows(self, environment_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get Power Automate flows."""
        # Note: Power Automate API may require specific permissions
        if environment_id:
            endpoint = f"/providers/Microsoft.ProcessSimple/flows?$filter=environment eq '{environment_id}'"
        else:
            endpoint = "/providers/Microsoft.ProcessSimple/flows"
        
        return self.get_paged_results(endpoint, use_beta=True)
    
    def get_flow(self, flow_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific flow."""
        endpoint = f"/providers/Microsoft.ProcessSimple/flows/{flow_id}"
        return self.get(endpoint, use_beta=True)
    
    def create_flow(
        self,
        display_name: str,
        definition: Dict[str, Any],
        environment_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a Power Automate flow."""
        data = {
            "properties": {
                "displayName": display_name,
                "definition": definition,
            }
        }
        
        if environment_id:
            data["properties"]["environment"] = environment_id
        
        endpoint = "/providers/Microsoft.ProcessSimple/flows"
        return self.post(endpoint, data=data, use_beta=True)
    
    def run_flow(self, flow_id: str, inputs: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """Run a Power Automate flow."""
        data = inputs or {}
        endpoint = f"/providers/Microsoft.ProcessSimple/flows/{flow_id}/run"
        return self.post(endpoint, data=data, use_beta=True)
    
    def get_flow_runs(self, flow_id: str) -> List[Dict[str, Any]]:
        """Get run history for a flow."""
        endpoint = f"/providers/Microsoft.ProcessSimple/flows/{flow_id}/runs"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def enable_flow(self, flow_id: str) -> bool:
        """Enable a flow."""
        data = {"properties": {"state": "Started"}}
        endpoint = f"/providers/Microsoft.ProcessSimple/flows/{flow_id}"
        result = self.patch(endpoint, data=data, use_beta=True)
        return result is not None
    
    def disable_flow(self, flow_id: str) -> bool:
        """Disable a flow."""
        data = {"properties": {"state": "Stopped"}}
        endpoint = f"/providers/Microsoft.ProcessSimple/flows/{flow_id}"
        result = self.patch(endpoint, data=data, use_beta=True)
        return result is not None


class PowerBIConnector(MicrosoftGraphAPIConnector):
    """Microsoft Power BI connector via Graph API."""
    
    def get_groups(self) -> List[Dict[str, Any]]:
        """Get Power BI workspaces (groups)."""
        # Note: Power BI uses groups API
        endpoint = "/groups"
        params = {"$filter": "groupTypes/any(g:g eq 'Unified')"}
        return self.get_paged_results(endpoint, params=params)
    
    def get_group(self, group_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific Power BI workspace."""
        return self.get(f"/groups/{group_id}")
    
    def get_datasets(self, group_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get Power BI datasets."""
        # Note: Power BI API may require specific endpoints
        if group_id:
            endpoint = f"/groups/{group_id}/sites/root/lists"
        else:
            endpoint = "/me/drive/root/children"
        
        return self.get_paged_results(endpoint, use_beta=True)
    
    def get_reports(self, group_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get Power BI reports."""
        # Note: Power BI reports may be accessed via SharePoint API
        if group_id:
            endpoint = f"/groups/{group_id}/sites/root/lists"
        else:
            endpoint = "/me/drive/root/children"
        
        params = {"$filter": "name eq 'Power BI Reports'"}
        return self.get_paged_results(endpoint, params=params, use_beta=True)
    
    def get_dashboards(self, group_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get Power BI dashboards."""
        # Note: Power BI dashboards may require specific API endpoints
        if group_id:
            endpoint = f"/groups/{group_id}/sites/root/lists"
        else:
            endpoint = "/me/drive/root/children"
        
        params = {"$filter": "name eq 'Power BI Dashboards'"}
        return self.get_paged_results(endpoint, params=params, use_beta=True)
    
    def refresh_dataset(self, group_id: str, dataset_id: str) -> Optional[Dict[str, Any]]:
        """Refresh a Power BI dataset."""
        # Note: Dataset refresh may require Power BI REST API (not Graph API)
        endpoint = f"/groups/{group_id}/datasets/{dataset_id}/refresh"
        return self.post(endpoint, data={}, use_beta=True)
    
    def get_dataset_refresh_history(
        self,
        group_id: str,
        dataset_id: str,
    ) -> List[Dict[str, Any]]:
        """Get refresh history for a dataset."""
        endpoint = f"/groups/{group_id}/datasets/{dataset_id}/refreshes"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def create_report(
        self,
        group_id: str,
        name: str,
        dataset_id: str,
    ) -> Optional[Dict[str, Any]]:
        """Create a Power BI report."""
        data = {
            "name": name,
            "datasetId": dataset_id,
        }
        
        endpoint = f"/groups/{group_id}/reports"
        return self.post(endpoint, data=data, use_beta=True)





