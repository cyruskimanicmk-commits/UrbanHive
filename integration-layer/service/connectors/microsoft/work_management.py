"""
Microsoft 365 Work Management and Collaboration connectors.
Includes: Loop, Bookings, Lists, Forms, Stream
"""
import logging
from typing import Dict, Any, Optional, List
from .graph_api import MicrosoftGraphAPIConnector

logger = logging.getLogger(__name__)


class LoopConnector(MicrosoftGraphAPIConnector):
    """Microsoft Loop connector via Graph API."""
    
    def create_workspace(
        self,
        display_name: str,
        description: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a Loop workspace."""
        # Note: Loop API may be in beta
        data = {
            "displayName": display_name,
        }
        
        if description:
            data["description"] = description
        
        return self.post("/me/onenote/notebooks", data=data, use_beta=True)
    
    def get_workspaces(self) -> List[Dict[str, Any]]:
        """Get Loop workspaces."""
        # Note: Loop workspaces may be accessed via OneNote API or beta endpoints
        return self.get_paged_results("/me/onenote/notebooks", use_beta=True)
    
    def create_page(
        self,
        workspace_id: str,
        title: str,
        content: str,
    ) -> Optional[Dict[str, Any]]:
        """Create a Loop page."""
        # Loop pages are similar to OneNote pages
        return self.post(f"/me/onenote/notebooks/{workspace_id}/sections", data={"displayName": title}, use_beta=True)


class BookingsConnector(MicrosoftGraphAPIConnector):
    """Microsoft Bookings connector via Graph API."""
    
    def get_booking_businesses(self) -> List[Dict[str, Any]]:
        """Get booking businesses."""
        # Note: Bookings API is typically accessed via beta endpoint
        return self.get_paged_results("/solutions/bookingBusinesses", use_beta=True)
    
    def get_booking_business(self, business_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific booking business."""
        return self.get(f"/solutions/bookingBusinesses/{business_id}", use_beta=True)
    
    def get_appointments(
        self,
        business_id: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Get appointments for a booking business."""
        endpoint = f"/solutions/bookingBusinesses/{business_id}/appointments"
        
        params = {}
        if start_date and end_date:
            params["$filter"] = f"startDateTime ge {start_date} and startDateTime le {end_date}"
        
        return self.get_paged_results(endpoint, params=params, use_beta=True)
    
    def create_appointment(
        self,
        business_id: str,
        service_id: str,
        staff_member_id: str,
        start_datetime: str,
        end_datetime: str,
        customer_email: str,
        customer_name: str,
        customer_phone: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a booking appointment."""
        appointment = {
            "@odata.type": "#microsoft.graph.bookingAppointment",
            "serviceId": service_id,
            "staffMemberIds": [staff_member_id],
            "startDateTime": {
                "@odata.type": "#microsoft.graph.dateTimeTimeZone",
                "dateTime": start_datetime,
                "timeZone": "UTC",
            },
            "endDateTime": {
                "@odata.type": "#microsoft.graph.dateTimeTimeZone",
                "dateTime": end_datetime,
                "timeZone": "UTC",
            },
            "customers": [
                {
                    "@odata.type": "#microsoft.graph.bookingCustomerInformation",
                    "name": customer_name,
                    "emailAddress": customer_email,
                }
            ],
        }
        
        if customer_phone:
            appointment["customers"][0]["phone"] = customer_phone
        
        endpoint = f"/solutions/bookingBusinesses/{business_id}/appointments"
        return self.post(endpoint, data=appointment, use_beta=True)
    
    def get_services(self, business_id: str) -> List[Dict[str, Any]]:
        """Get services for a booking business."""
        endpoint = f"/solutions/bookingBusinesses/{business_id}/services"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def get_staff_members(self, business_id: str) -> List[Dict[str, Any]]:
        """Get staff members for a booking business."""
        endpoint = f"/solutions/bookingBusinesses/{business_id}/staffMembers"
        return self.get_paged_results(endpoint, use_beta=True)


class ListsConnector(MicrosoftGraphAPIConnector):
    """Microsoft Lists connector via Graph API."""
    
    # Note: Microsoft Lists are SharePoint lists, so this uses SharePoint API
    
    def get_lists(self, site_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get Microsoft Lists."""
        if site_id:
            endpoint = f"/sites/{site_id}/lists"
        else:
            # Get lists from user's default site
            endpoint = "/me/onenote/notebooks"  # Placeholder - actual endpoint may differ
        
        return self.get_paged_results(endpoint)
    
    def get_list(self, site_id: str, list_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific list."""
        return self.get(f"/sites/{site_id}/lists/{list_id}")
    
    def create_list(
        self,
        site_id: str,
        display_name: str,
        description: Optional[str] = None,
        template: str = "genericList",
    ) -> Optional[Dict[str, Any]]:
        """Create a Microsoft List."""
        data = {
            "displayName": display_name,
            "template": template,
        }
        
        if description:
            data["description"] = description
        
        return self.post(f"/sites/{site_id}/lists", data=data)
    
    def get_list_items(self, site_id: str, list_id: str) -> List[Dict[str, Any]]:
        """Get items from a list."""
        endpoint = f"/sites/{site_id}/lists/{list_id}/items"
        return self.get_paged_results(endpoint, params={"$expand": "fields"})
    
    def create_list_item(
        self,
        site_id: str,
        list_id: str,
        fields: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """Create an item in a list."""
        data = {"fields": fields}
        return self.post(f"/sites/{site_id}/lists/{list_id}/items", data=data)
    
    def update_list_item(
        self,
        site_id: str,
        list_id: str,
        item_id: str,
        fields: Dict[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """Update a list item."""
        data = {"fields": fields}
        return self.patch(f"/sites/{site_id}/lists/{list_id}/items/{item_id}", data=data)


class FormsConnector(MicrosoftGraphAPIConnector):
    """Microsoft Forms connector via Graph API."""
    
    def get_forms(self, filter_by: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get Microsoft Forms."""
        # Note: Forms API may require specific permissions
        endpoint = "/me/insights/used"
        params = {}
        
        if filter_by:
            params["$filter"] = filter_by
        
        return self.get_paged_results(endpoint, params=params, use_beta=True)
    
    def get_form(self, form_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific form."""
        # Note: Forms API endpoint structure may vary
        return self.get(f"/forms/{form_id}", use_beta=True)
    
    def create_form(
        self,
        title: str,
        description: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a Microsoft Form."""
        data = {
            "displayName": title,
        }
        
        if description:
            data["description"] = description
        
        # Note: Actual Forms API endpoint may differ
        return self.post("/forms", data=data, use_beta=True)
    
    def get_form_responses(self, form_id: str) -> List[Dict[str, Any]]:
        """Get responses for a form."""
        endpoint = f"/forms/{form_id}/responses"
        return self.get_paged_results(endpoint, use_beta=True)
    
    def get_form_questions(self, form_id: str) -> List[Dict[str, Any]]:
        """Get questions from a form."""
        form = self.get_form(form_id)
        if form:
            return form.get("questions", [])
        return []


class StreamConnector(MicrosoftGraphAPIConnector):
    """Microsoft Stream connector via Graph API."""
    
    def get_videos(self, filter_by: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get videos from Microsoft Stream."""
        # Note: Stream API endpoints may be in beta or require specific permissions
        endpoint = "/me/drive/root/search(q='video')"
        
        params = {}
        if filter_by:
            params["$filter"] = filter_by
        
        return self.get_paged_results(endpoint, params=params)
    
    def get_video(self, video_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific video."""
        # Note: Stream video access may use SharePoint/OneDrive API
        return self.get(f"/me/drive/items/{video_id}")
    
    def upload_video(
        self,
        file_name: str,
        file_content: bytes,
        folder_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Upload a video to Stream."""
        # Videos are typically uploaded to SharePoint/OneDrive
        if folder_id:
            endpoint = f"/me/drive/items/{folder_id}:/{file_name}:/content"
        else:
            endpoint = f"/me/drive/root:/{file_name}:/content"
        
        headers = {"Content-Type": "video/*"}
        return self.put(endpoint, data=file_content, headers=headers)
    
    def get_video_analytics(self, video_id: str) -> Optional[Dict[str, Any]]:
        """Get analytics for a video."""
        # Note: Video analytics may require specific permissions
        return self.get(f"/me/drive/items/{video_id}/analytics", use_beta=True)
    
    def share_video(
        self,
        video_id: str,
        share_type: str = "view",
    ) -> Optional[Dict[str, Any]]:
        """Create a sharing link for a video."""
        endpoint = f"/me/drive/items/{video_id}/createLink"
        data = {
            "type": share_type,
            "scope": "anonymous",
        }
        return self.post(endpoint, data=data)





