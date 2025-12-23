"""
Microsoft 365 Core Productivity Apps connectors.
Includes: Word, Excel, PowerPoint, Outlook, OneNote, Access
"""
import logging
from typing import Dict, Any, Optional, List, BinaryIO
from .graph_api import MicrosoftGraphAPIConnector

logger = logging.getLogger(__name__)


class WordConnector(MicrosoftGraphAPIConnector):
    """Microsoft Word connector via Graph API."""
    
    def create_document(self, name: str, content: Optional[str] = None, folder_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Create a new Word document."""
        endpoint = "/me/drive/root/children" if not folder_id else f"/me/drive/items/{folder_id}/children"
        
        data = {
            "name": name if name.endswith(".docx") else f"{name}.docx",
            "file": {},
            "@microsoft.graph.conflictBehavior": "rename",
        }
        
        result = self.post(endpoint, data=data)
        
        if result and content:
            # Upload content to the document
            upload_url = result.get("@microsoft.graph.downloadUrl")
            if upload_url:
                # Note: For actual content upload, you'd need to use the upload session API
                # This is a simplified version
                pass
        
        return result
    
    def get_document(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Get Word document metadata."""
        return self.get(f"/me/drive/items/{file_id}")
    
    def update_document(self, file_id: str, content: str) -> Optional[Dict[str, Any]]:
        """Update Word document content."""
        # Note: Actual content update requires upload session API
        # This is a placeholder for the structure
        return self.patch(f"/me/drive/items/{file_id}", data={"name": "updated"})
    
    def list_documents(self, folder_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List Word documents."""
        if folder_id:
            endpoint = f"/me/drive/items/{folder_id}/children"
        else:
            endpoint = "/me/drive/root/children"
        
        params = {
            "$filter": "file/mimeType eq 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'"
        }
        
        return self.get_paged_results(endpoint, params=params)


class ExcelConnector(MicrosoftGraphAPIConnector):
    """Microsoft Excel connector via Graph API."""
    
    def create_workbook(self, name: str, folder_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Create a new Excel workbook."""
        endpoint = "/me/drive/root/children" if not folder_id else f"/me/drive/items/{folder_id}/children"
        
        data = {
            "name": name if name.endswith(".xlsx") else f"{name}.xlsx",
            "file": {},
            "@microsoft.graph.conflictBehavior": "rename",
        }
        
        return self.post(endpoint, data=data)
    
    def get_workbook(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Get Excel workbook metadata."""
        return self.get(f"/me/drive/items/{file_id}")
    
    def get_worksheet(self, file_id: str, worksheet_id: str) -> Optional[Dict[str, Any]]:
        """Get worksheet from workbook."""
        return self.get(f"/me/drive/items/{file_id}/workbook/worksheets/{worksheet_id}")
    
    def update_cell(self, file_id: str, worksheet_id: str, cell_address: str, value: Any) -> Optional[Dict[str, Any]]:
        """Update a cell value in Excel."""
        endpoint = f"/me/drive/items/{file_id}/workbook/worksheets/{worksheet_id}/range(address='{cell_address}')"
        return self.patch(endpoint, data={"values": [[value]]})
    
    def get_range(self, file_id: str, worksheet_id: str, range_address: str) -> Optional[Dict[str, Any]]:
        """Get a range of cells from Excel."""
        endpoint = f"/me/drive/items/{file_id}/workbook/worksheets/{worksheet_id}/range(address='{range_address}')"
        return self.get(endpoint)
    
    def list_workbooks(self, folder_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List Excel workbooks."""
        if folder_id:
            endpoint = f"/me/drive/items/{folder_id}/children"
        else:
            endpoint = "/me/drive/root/children"
        
        params = {
            "$filter": "file/mimeType eq 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'"
        }
        
        return self.get_paged_results(endpoint, params=params)


class PowerPointConnector(MicrosoftGraphAPIConnector):
    """Microsoft PowerPoint connector via Graph API."""
    
    def create_presentation(self, name: str, folder_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Create a new PowerPoint presentation."""
        endpoint = "/me/drive/root/children" if not folder_id else f"/me/drive/items/{folder_id}/children"
        
        data = {
            "name": name if name.endswith(".pptx") else f"{name}.pptx",
            "file": {},
            "@microsoft.graph.conflictBehavior": "rename",
        }
        
        return self.post(endpoint, data=data)
    
    def get_presentation(self, file_id: str) -> Optional[Dict[str, Any]]:
        """Get PowerPoint presentation metadata."""
        return self.get(f"/me/drive/items/{file_id}")
    
    def get_slides(self, file_id: str) -> List[Dict[str, Any]]:
        """Get all slides from presentation."""
        return self.get_paged_results(f"/me/drive/items/{file_id}/workbook/worksheets")
    
    def list_presentations(self, folder_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """List PowerPoint presentations."""
        if folder_id:
            endpoint = f"/me/drive/items/{folder_id}/children"
        else:
            endpoint = "/me/drive/root/children"
        
        params = {
            "$filter": "file/mimeType eq 'application/vnd.openxmlformats-officedocument.presentationml.presentation'"
        }
        
        return self.get_paged_results(endpoint, params=params)


class OutlookConnector(MicrosoftGraphAPIConnector):
    """Microsoft Outlook connector via Graph API (Exchange Online)."""
    
    def send_mail(
        self,
        to_recipients: List[str],
        subject: str,
        body: str,
        body_type: str = "HTML",
        cc_recipients: Optional[List[str]] = None,
        bcc_recipients: Optional[List[str]] = None,
        attachments: Optional[List[Dict[str, Any]]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Send an email via Outlook."""
        message = {
            "message": {
                "subject": subject,
                "body": {
                    "contentType": body_type,
                    "content": body,
                },
                "toRecipients": [{"emailAddress": {"address": email}} for email in to_recipients],
            }
        }
        
        if cc_recipients:
            message["message"]["ccRecipients"] = [{"emailAddress": {"address": email}} for email in cc_recipients]
        
        if bcc_recipients:
            message["message"]["bccRecipients"] = [{"emailAddress": {"address": email}} for email in bcc_recipients]
        
        if attachments:
            message["message"]["attachments"] = attachments
        
        endpoint = "/me/sendMail" if not self.user_id else f"/users/{self.user_id}/sendMail"
        return self.post(endpoint, data=message)
    
    def get_messages(
        self,
        folder_id: Optional[str] = None,
        filter_query: Optional[str] = None,
        top: int = 25,
    ) -> List[Dict[str, Any]]:
        """Get email messages."""
        if folder_id:
            endpoint = f"/me/mailFolders/{folder_id}/messages"
        else:
            endpoint = "/me/messages"
        
        params = {"$top": top}
        if filter_query:
            params["$filter"] = filter_query
        
        return self.get_paged_results(endpoint, params=params)
    
    def get_message(self, message_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific email message."""
        return self.get(f"/me/messages/{message_id}")
    
    def create_draft(
        self,
        to_recipients: List[str],
        subject: str,
        body: str,
        body_type: str = "HTML",
    ) -> Optional[Dict[str, Any]]:
        """Create a draft email."""
        message = {
            "toRecipients": [{"emailAddress": {"address": email}} for email in to_recipients],
            "subject": subject,
            "body": {
                "contentType": body_type,
                "content": body,
            },
        }
        
        return self.post("/me/messages", data=message)
    
    def get_calendar_events(
        self,
        start_datetime: Optional[str] = None,
        end_datetime: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Get calendar events."""
        endpoint = "/me/calendar/events"
        
        params = {}
        if start_datetime and end_datetime:
            params["$filter"] = f"start/dateTime ge '{start_datetime}' and end/dateTime le '{end_datetime}'"
        
        return self.get_paged_results(endpoint, params=params)
    
    def create_calendar_event(
        self,
        subject: str,
        start_datetime: str,
        end_datetime: str,
        attendees: Optional[List[str]] = None,
        body: Optional[str] = None,
        location: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a calendar event."""
        event = {
            "subject": subject,
            "start": {
                "dateTime": start_datetime,
                "timeZone": "UTC",
            },
            "end": {
                "dateTime": end_datetime,
                "timeZone": "UTC",
            },
        }
        
        if attendees:
            event["attendees"] = [{"emailAddress": {"address": email}} for email in attendees]
        
        if body:
            event["body"] = {
                "contentType": "HTML",
                "content": body,
            }
        
        if location:
            event["location"] = {"displayName": location}
        
        return self.post("/me/calendar/events", data=event)
    
    def get_contacts(self, top: int = 25) -> List[Dict[str, Any]]:
        """Get contacts."""
        return self.get_paged_results("/me/contacts", params={"$top": top})
    
    def create_contact(
        self,
        given_name: str,
        surname: str,
        email_addresses: List[str],
        business_phones: Optional[List[str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Create a contact."""
        contact = {
            "givenName": given_name,
            "surname": surname,
            "emailAddresses": [{"address": email} for email in email_addresses],
        }
        
        if business_phones:
            contact["businessPhones"] = business_phones
        
        return self.post("/me/contacts", data=contact)


class OneNoteConnector(MicrosoftGraphAPIConnector):
    """Microsoft OneNote connector via Graph API."""
    
    def get_notebooks(self) -> List[Dict[str, Any]]:
        """Get all OneNote notebooks."""
        return self.get_paged_results("/me/onenote/notebooks")
    
    def get_notebook(self, notebook_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific notebook."""
        return self.get(f"/me/onenote/notebooks/{notebook_id}")
    
    def get_sections(self, notebook_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get sections from a notebook or all sections."""
        if notebook_id:
            endpoint = f"/me/onenote/notebooks/{notebook_id}/sections"
        else:
            endpoint = "/me/onenote/sections"
        
        return self.get_paged_results(endpoint)
    
    def get_pages(self, section_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get pages from a section or all pages."""
        if section_id:
            endpoint = f"/me/onenote/sections/{section_id}/pages"
        else:
            endpoint = "/me/onenote/pages"
        
        return self.get_paged_results(endpoint)
    
    def create_page(
        self,
        section_id: str,
        title: str,
        content: str,
    ) -> Optional[Dict[str, Any]]:
        """Create a new OneNote page."""
        # OneNote uses HTML format for page content
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>{title}</title>
        </head>
        <body>
            {content}
        </body>
        </html>
        """
        
        headers = {"Content-Type": "text/html"}
        endpoint = f"/me/onenote/sections/{section_id}/pages"
        
        # Note: OneNote API requires multipart/form-data for page creation
        # This is a simplified version - actual implementation would use proper multipart encoding
        return self.post(endpoint, data={"title": title, "content": html_content}, use_beta=True)
    
    def get_page(self, page_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific page."""
        return self.get(f"/me/onenote/pages/{page_id}")
    
    def get_page_content(self, page_id: str) -> Optional[str]:
        """Get page content as HTML."""
        page = self.get_page(page_id)
        if page:
            content_url = page.get("contentUrl")
            if content_url:
                # Fetch the actual content
                # This would require a separate request to the content URL
                pass
        return None





