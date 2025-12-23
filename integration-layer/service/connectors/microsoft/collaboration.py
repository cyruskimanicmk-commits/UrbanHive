"""
Microsoft 365 Collaboration Tools connectors.
Includes: Teams, Exchange, OneDrive, SharePoint
"""
import logging
from typing import Dict, Any, Optional, List
from .graph_api import MicrosoftGraphAPIConnector

logger = logging.getLogger(__name__)


class TeamsConnector(MicrosoftGraphAPIConnector):
    """Microsoft Teams connector via Graph API."""
    
    def get_teams(self) -> List[Dict[str, Any]]:
        """Get all teams the user is a member of."""
        return self.get_paged_results("/me/joinedTeams")
    
    def get_team(self, team_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific team."""
        return self.get(f"/teams/{team_id}")
    
    def get_channels(self, team_id: str) -> List[Dict[str, Any]]:
        """Get channels in a team."""
        return self.get_paged_results(f"/teams/{team_id}/channels")
    
    def get_channel_messages(self, team_id: str, channel_id: str, top: int = 20) -> List[Dict[str, Any]]:
        """Get messages from a channel."""
        endpoint = f"/teams/{team_id}/channels/{channel_id}/messages"
        return self.get_paged_results(endpoint, params={"$top": top})
    
    def send_channel_message(
        self,
        team_id: str,
        channel_id: str,
        content: str,
        content_type: str = "text",
    ) -> Optional[Dict[str, Any]]:
        """Send a message to a Teams channel."""
        message = {
            "body": {
                "contentType": content_type,
                "content": content,
            }
        }
        
        endpoint = f"/teams/{team_id}/channels/{channel_id}/messages"
        return self.post(endpoint, data=message)
    
    def create_chat(
        self,
        members: List[str],
        topic: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a new chat."""
        chat = {
            "chatType": "group" if len(members) > 1 else "oneOnOne",
            "members": [
                {
                    "@odata.type": "#microsoft.graph.aadUserConversationMember",
                    "roles": ["owner"],
                    "user@odata.bind": f"https://graph.microsoft.com/v1.0/users('{member_id}')"
                }
                for member_id in members
            ],
        }
        
        if topic:
            chat["topic"] = topic
        
        return self.post("/chats", data=chat)
    
    def get_chat_messages(self, chat_id: str, top: int = 20) -> List[Dict[str, Any]]:
        """Get messages from a chat."""
        endpoint = f"/chats/{chat_id}/messages"
        return self.get_paged_results(endpoint, params={"$top": top})
    
    def send_chat_message(
        self,
        chat_id: str,
        content: str,
        content_type: str = "text",
    ) -> Optional[Dict[str, Any]]:
        """Send a message to a chat."""
        message = {
            "body": {
                "contentType": content_type,
                "content": content,
            }
        }
        
        endpoint = f"/chats/{chat_id}/messages"
        return self.post(endpoint, data=message)
    
    def create_online_meeting(
        self,
        subject: str,
        start_datetime: str,
        end_datetime: str,
        participants: Optional[List[str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create an online meeting in Teams."""
        meeting = {
            "subject": subject,
            "startDateTime": start_datetime,
            "endDateTime": end_datetime,
        }
        
        if participants:
            meeting["participants"] = [
                {
                    "@odata.type": "#microsoft.graph.meetingParticipantInfo",
                    "identity": {
                        "user": {
                            "id": participant_id
                        }
                    }
                }
                for participant_id in participants
            ]
        
        return self.post("/me/onlineMeetings", data=meeting)
    
    def get_online_meeting(self, meeting_id: str) -> Optional[Dict[str, Any]]:
        """Get an online meeting."""
        return self.get(f"/me/onlineMeetings/{meeting_id}")


class ExchangeConnector(MicrosoftGraphAPIConnector):
    """Microsoft Exchange Online connector via Graph API."""
    
    # Note: Exchange functionality is largely covered by OutlookConnector
    # This connector provides additional Exchange-specific features
    
    def get_mailbox_settings(self, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get mailbox settings."""
        endpoint = f"/users/{user_id}/mailboxSettings" if user_id else "/me/mailboxSettings"
        return self.get(endpoint)
    
    def update_mailbox_settings(
        self,
        settings: Dict[str, Any],
        user_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Update mailbox settings."""
        endpoint = f"/users/{user_id}/mailboxSettings" if user_id else "/me/mailboxSettings"
        return self.patch(endpoint, data=settings)
    
    def get_mail_folders(self, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get mail folders."""
        endpoint = f"/users/{user_id}/mailFolders" if user_id else "/me/mailFolders"
        return self.get_paged_results(endpoint)
    
    def create_mail_folder(
        self,
        display_name: str,
        parent_folder_id: Optional[str] = None,
        user_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a mail folder."""
        if parent_folder_id:
            endpoint = f"/users/{user_id}/mailFolders/{parent_folder_id}/childFolders" if user_id else f"/me/mailFolders/{parent_folder_id}/childFolders"
        else:
            endpoint = f"/users/{user_id}/mailFolders" if user_id else "/me/mailFolders"
        
        return self.post(endpoint, data={"displayName": display_name})


class OneDriveConnector(MicrosoftGraphAPIConnector):
    """Microsoft OneDrive connector via Graph API."""
    
    def get_drive(self, drive_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get drive information."""
        if drive_id:
            endpoint = f"/drives/{drive_id}"
        else:
            endpoint = "/me/drive"
        
        return self.get(endpoint)
    
    def get_root_children(self, drive_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get root folder children."""
        if drive_id:
            endpoint = f"/drives/{drive_id}/root/children"
        else:
            endpoint = "/me/drive/root/children"
        
        return self.get_paged_results(endpoint)
    
    def get_item(self, item_id: str, drive_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get a drive item."""
        if drive_id:
            endpoint = f"/drives/{drive_id}/items/{item_id}"
        else:
            endpoint = f"/me/drive/items/{item_id}"
        
        return self.get(endpoint)
    
    def upload_file(
        self,
        file_name: str,
        file_content: bytes,
        folder_id: Optional[str] = None,
        drive_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Upload a file to OneDrive."""
        if folder_id:
            if drive_id:
                endpoint = f"/drives/{drive_id}/items/{folder_id}:/{file_name}:/content"
            else:
                endpoint = f"/me/drive/items/{folder_id}:/{file_name}:/content"
        else:
            if drive_id:
                endpoint = f"/drives/{drive_id}/root:/{file_name}:/content"
            else:
                endpoint = f"/me/drive/root:/{file_name}:/content"
        
        headers = {"Content-Type": "application/octet-stream"}
        # Note: This is simplified - actual upload may require upload session for large files
        return self.put(endpoint, data=file_content, headers=headers)
    
    def create_folder(
        self,
        folder_name: str,
        parent_folder_id: Optional[str] = None,
        drive_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a folder in OneDrive."""
        if parent_folder_id:
            if drive_id:
                endpoint = f"/drives/{drive_id}/items/{parent_folder_id}/children"
            else:
                endpoint = f"/me/drive/items/{parent_folder_id}/children"
        else:
            if drive_id:
                endpoint = f"/drives/{drive_id}/root/children"
            else:
                endpoint = "/me/drive/root/children"
        
        data = {
            "name": folder_name,
            "folder": {},
            "@microsoft.graph.conflictBehavior": "rename",
        }
        
        return self.post(endpoint, data=data)
    
    def share_item(
        self,
        item_id: str,
        share_type: str = "view",  # view, edit
        drive_id: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a sharing link for an item."""
        if drive_id:
            endpoint = f"/drives/{drive_id}/items/{item_id}/createLink"
        else:
            endpoint = f"/me/drive/items/{item_id}/createLink"
        
        data = {
            "type": share_type,
            "scope": "anonymous",
        }
        
        return self.post(endpoint, data=data)
    
    def search_items(
        self,
        query: str,
        drive_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Search for items in OneDrive."""
        if drive_id:
            endpoint = f"/drives/{drive_id}/root/search(q='{query}')"
        else:
            endpoint = f"/me/drive/root/search(q='{query}')"
        
        return self.get_paged_results(endpoint)


class SharePointConnector(MicrosoftGraphAPIConnector):
    """Microsoft SharePoint connector via Graph API."""
    
    def get_sites(self, search: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get SharePoint sites."""
        if search:
            endpoint = f"/sites?search={search}"
        else:
            endpoint = "/sites?search=*"
        
        return self.get_paged_results(endpoint)
    
    def get_site(self, site_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific site."""
        return self.get(f"/sites/{site_id}")
    
    def get_site_by_hostname(self, hostname: str, site_path: str = "/") -> Optional[Dict[str, Any]]:
        """Get a site by hostname and path."""
        endpoint = f"/sites/{hostname}:{site_path}"
        return self.get(endpoint)
    
    def get_lists(self, site_id: str) -> List[Dict[str, Any]]:
        """Get lists in a site."""
        return self.get_paged_results(f"/sites/{site_id}/lists")
    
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
        """Create a list in a site."""
        data = {
            "displayName": display_name,
            "template": template,
        }
        
        if description:
            data["description"] = description
        
        return self.post(f"/sites/{site_id}/lists", data=data)
    
    def get_list_items(self, site_id: str, list_id: str, top: int = 100) -> List[Dict[str, Any]]:
        """Get items from a list."""
        endpoint = f"/sites/{site_id}/lists/{list_id}/items"
        return self.get_paged_results(endpoint, params={"$top": top, "$expand": "fields"})
    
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
    
    def get_drives(self, site_id: str) -> List[Dict[str, Any]]:
        """Get document libraries (drives) in a site."""
        return self.get_paged_results(f"/sites/{site_id}/drives")
    
    def get_drive_items(
        self,
        site_id: str,
        drive_id: str,
        item_id: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Get items from a document library."""
        if item_id:
            endpoint = f"/sites/{site_id}/drives/{drive_id}/items/{item_id}/children"
        else:
            endpoint = f"/sites/{site_id}/drives/{drive_id}/root/children"
        
        return self.get_paged_results(endpoint)





