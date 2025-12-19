"""
Google Workspace connector for all Google Workspace services.

Supports:
- Core services: Gmail, Calendar, Chat, Cloud Search, Contacts, Drive, Groups
- Creation tools: Docs, Sheets, Slides, Forms, Sites, Tasks, Keep, Vids
- Collaboration: Meet, Voice, SIP Link
- Governance: Vault, Workspace Migrate, AppSheet, Studio, NotebookLM
"""
import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from django.conf import settings
from django.utils import timezone
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from core.models.oauth import OAuthToken, OAuthProvider

logger = logging.getLogger(__name__)


class GoogleWorkspaceConnector:
    """Base connector for Google Workspace services."""
    
    SCOPES = [
        # Gmail
        'https://www.googleapis.com/auth/gmail.readonly',
        'https://www.googleapis.com/auth/gmail.send',
        'https://www.googleapis.com/auth/gmail.modify',
        # Calendar
        'https://www.googleapis.com/auth/calendar',
        'https://www.googleapis.com/auth/calendar.events',
        # Chat
        'https://www.googleapis.com/auth/chat.messages',
        'https://www.googleapis.com/auth/chat.spaces',
        # Cloud Search
        'https://www.googleapis.com/auth/cloud_search',
        # Contacts
        'https://www.googleapis.com/auth/contacts',
        'https://www.googleapis.com/auth/contacts.readonly',
        # Drive
        'https://www.googleapis.com/auth/drive',
        'https://www.googleapis.com/auth/drive.file',
        'https://www.googleapis.com/auth/drive.readonly',
        # Groups
        'https://www.googleapis.com/auth/admin.directory.group',
        'https://www.googleapis.com/auth/admin.directory.group.member',
        # Docs, Sheets, Slides
        'https://www.googleapis.com/auth/documents',
        'https://www.googleapis.com/auth/spreadsheets',
        'https://www.googleapis.com/auth/presentations',
        # Forms
        'https://www.googleapis.com/auth/forms',
        'https://www.googleapis.com/auth/forms.responses.readonly',
        # Sites
        'https://www.googleapis.com/auth/sites',
        'https://www.googleapis.com/auth/sites.readonly',
        # Tasks
        'https://www.googleapis.com/auth/tasks',
        # Keep
        'https://www.googleapis.com/auth/keep',
        # Meet
        'https://www.googleapis.com/auth/meetings.space.created',
        'https://www.googleapis.com/auth/meetings.space.readonly',
        # Admin SDK (for Groups, Vault, etc.)
        'https://www.googleapis.com/auth/admin.directory.user',
        'https://www.googleapis.com/auth/admin.directory.domain.readonly',
        # Vault
        'https://www.googleapis.com/auth/ediscovery',
        # AppSheet
        'https://www.googleapis.com/auth/appsheet',
    ]
    
    def __init__(self, user_id: Optional[str] = None):
        """Initialize Google Workspace connector."""
        self.user_id = user_id
        self.credentials = self._get_credentials()
        self._services = {}
    
    def _get_credentials(self) -> Optional[Credentials]:
        """Get OAuth credentials for Google Workspace."""
        try:
            token = OAuthToken.objects.filter(
                provider=OAuthProvider.GOOGLE_WORKSPACE,
                user_id=self.user_id
            ).first()
            
            if not token:
                logger.warning(f"No OAuth token found for user {self.user_id}")
                return None
            
            credentials = Credentials(
                token=token.access_token,
                refresh_token=token.refresh_token,
                token_uri='https://oauth2.googleapis.com/token',
                client_id=getattr(settings, 'GOOGLE_WORKSPACE_CLIENT_ID', None),
                client_secret=getattr(settings, 'GOOGLE_WORKSPACE_CLIENT_SECRET', None),
                scopes=self.SCOPES
            )
            
            # Refresh if expired
            if credentials.expired and credentials.refresh_token:
                credentials.refresh(Request())
                # Update token in database
                token.access_token = credentials.token
                if credentials.expires_at:
                    token.expires_at = datetime.fromtimestamp(credentials.expires_at, tz=timezone.utc)
                token.save()
            
            return credentials
        except Exception as exc:
            logger.error(f"Error getting Google Workspace credentials: {exc}")
            return None
    
    def _get_service(self, service_name: str, version: str):
        """Get or create a Google API service client."""
        if service_name not in self._services:
            if not self.credentials:
                raise ValueError("No valid credentials available")
            self._services[service_name] = build(service_name, version, credentials=self.credentials)
        return self._services[service_name]
    
    # ==================== Gmail ====================
    
    def send_email(self, to: str, subject: str, body: str, html_body: Optional[str] = None) -> Dict[str, Any]:
        """Send email via Gmail API."""
        try:
            service = self._get_service('gmail', 'v1')
            message = self._create_message(to, subject, body, html_body)
            result = service.users().messages().send(userId='me', body=message).execute()
            return {'success': True, 'message_id': result.get('id')}
        except HttpError as e:
            logger.error(f"Error sending email: {e}")
            return {'success': False, 'error': str(e)}
    
    def _create_message(self, to: str, subject: str, body: str, html_body: Optional[str] = None):
        """Create email message."""
        import base64
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        message = MIMEMultipart('alternative')
        message['to'] = to
        message['subject'] = subject
        
        if html_body:
            message.attach(MIMEText(body, 'plain'))
            message.attach(MIMEText(html_body, 'html'))
        else:
            message.attach(MIMEText(body, 'plain'))
        
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
        return {'raw': raw_message}
    
    def get_messages(self, query: Optional[str] = None, max_results: int = 10) -> List[Dict[str, Any]]:
        """Get Gmail messages."""
        try:
            service = self._get_service('gmail', 'v1')
            results = service.users().messages().list(
                userId='me',
                q=query,
                maxResults=max_results
            ).execute()
            
            messages = []
            for msg in results.get('messages', []):
                message = service.users().messages().get(userId='me', id=msg['id']).execute()
                messages.append({
                    'id': message['id'],
                    'thread_id': message['threadId'],
                    'snippet': message.get('snippet', ''),
                    'payload': message.get('payload', {})
                })
            return messages
        except HttpError as e:
            logger.error(f"Error getting messages: {e}")
            return []
    
    # ==================== Calendar ====================
    
    def create_event(self, summary: str, start: datetime, end: datetime, 
                    attendees: Optional[List[str]] = None, description: Optional[str] = None) -> Dict[str, Any]:
        """Create calendar event."""
        try:
            service = self._get_service('calendar', 'v3')
            event = {
                'summary': summary,
                'start': {'dateTime': start.isoformat(), 'timeZone': 'UTC'},
                'end': {'dateTime': end.isoformat(), 'timeZone': 'UTC'},
            }
            if description:
                event['description'] = description
            if attendees:
                event['attendees'] = [{'email': email} for email in attendees]
            
            result = service.events().insert(calendarId='primary', body=event).execute()
            return {'success': True, 'event_id': result.get('id'), 'event': result}
        except HttpError as e:
            logger.error(f"Error creating calendar event: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_events(self, time_min: Optional[datetime] = None, time_max: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """Get calendar events."""
        try:
            service = self._get_service('calendar', 'v3')
            time_min = time_min or timezone.now()
            time_max = time_max or time_min + timedelta(days=7)
            
            events_result = service.events().list(
                calendarId='primary',
                timeMin=time_min.isoformat(),
                timeMax=time_max.isoformat(),
                singleEvents=True,
                orderBy='startTime'
            ).execute()
            
            return events_result.get('items', [])
        except HttpError as e:
            logger.error(f"Error getting calendar events: {e}")
            return []
    
    # ==================== Google Chat ====================
    
    def send_chat_message(self, space_id: str, message_text: str) -> Dict[str, Any]:
        """Send message to Google Chat space."""
        try:
            service = self._get_service('chat', 'v1')
            message = {'text': message_text}
            result = service.spaces().messages().create(
                parent=space_id,
                body=message
            ).execute()
            return {'success': True, 'message_id': result.get('name')}
        except HttpError as e:
            logger.error(f"Error sending chat message: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_spaces(self) -> List[Dict[str, Any]]:
        """Get Google Chat spaces."""
        try:
            service = self._get_service('chat', 'v1')
            result = service.spaces().list().execute()
            return result.get('spaces', [])
        except HttpError as e:
            logger.error(f"Error getting chat spaces: {e}")
            return []
    
    # ==================== Google Drive ====================
    
    def upload_file(self, file_path: str, file_name: str, folder_id: Optional[str] = None) -> Dict[str, Any]:
        """Upload file to Google Drive."""
        try:
            from googleapiclient.http import MediaFileUpload
            service = self._get_service('drive', 'v3')
            
            file_metadata = {'name': file_name}
            if folder_id:
                file_metadata['parents'] = [folder_id]
            
            media = MediaFileUpload(file_path, resumable=True)
            file = service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, name, webViewLink'
            ).execute()
            
            return {'success': True, 'file_id': file.get('id'), 'file': file}
        except HttpError as e:
            logger.error(f"Error uploading file: {e}")
            return {'success': False, 'error': str(e)}
    
    def create_folder(self, folder_name: str, parent_folder_id: Optional[str] = None) -> Dict[str, Any]:
        """Create folder in Google Drive."""
        try:
            service = self._get_service('drive', 'v3')
            file_metadata = {
                'name': folder_name,
                'mimeType': 'application/vnd.google-apps.folder'
            }
            if parent_folder_id:
                file_metadata['parents'] = [parent_folder_id]
            
            folder = service.files().create(body=file_metadata, fields='id, name').execute()
            return {'success': True, 'folder_id': folder.get('id'), 'folder': folder}
        except HttpError as e:
            logger.error(f"Error creating folder: {e}")
            return {'success': False, 'error': str(e)}
    
    def list_files(self, folder_id: Optional[str] = None, query: Optional[str] = None) -> List[Dict[str, Any]]:
        """List files in Google Drive."""
        try:
            service = self._get_service('drive', 'v3')
            q = f"'{folder_id}' in parents" if folder_id else None
            if query:
                q = f"{q} and {query}" if q else query
            
            results = service.files().list(q=q, fields='files(id, name, mimeType, modifiedTime)').execute()
            return results.get('files', [])
        except HttpError as e:
            logger.error(f"Error listing files: {e}")
            return []
    
    # ==================== Google Contacts ====================
    
    def create_contact(self, name: str, email: Optional[str] = None, phone: Optional[str] = None) -> Dict[str, Any]:
        """Create contact in Google Contacts."""
        try:
            service = self._get_service('people', 'v1')
            contact = {
                'names': [{'givenName': name}],
            }
            if email:
                contact['emailAddresses'] = [{'value': email}]
            if phone:
                contact['phoneNumbers'] = [{'value': phone}]
            
            result = service.people().createContact(body=contact).execute()
            return {'success': True, 'contact_id': result.get('resourceName'), 'contact': result}
        except HttpError as e:
            logger.error(f"Error creating contact: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_contacts(self, query: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get Google Contacts."""
        try:
            service = self._get_service('people', 'v1')
            results = service.people().searchContacts(
                query=query,
                readMask='names,emailAddresses,phoneNumbers'
            ).execute()
            return results.get('results', [])
        except HttpError as e:
            logger.error(f"Error getting contacts: {e}")
            return []
    
    # ==================== Google Groups ====================
    
    def create_group(self, email: str, name: str, description: Optional[str] = None) -> Dict[str, Any]:
        """Create Google Group (requires admin privileges)."""
        try:
            service = self._get_service('admin', 'directory_v1')
            group = {
                'email': email,
                'name': name,
            }
            if description:
                group['description'] = description
            
            result = service.groups().insert(body=group).execute()
            return {'success': True, 'group_id': result.get('id'), 'group': result}
        except HttpError as e:
            logger.error(f"Error creating group: {e}")
            return {'success': False, 'error': str(e)}
    
    def add_group_member(self, group_email: str, member_email: str, role: str = 'MEMBER') -> Dict[str, Any]:
        """Add member to Google Group."""
        try:
            service = self._get_service('admin', 'directory_v1')
            member = {
                'email': member_email,
                'role': role
            }
            result = service.members().insert(groupKey=group_email, body=member).execute()
            return {'success': True, 'member': result}
        except HttpError as e:
            logger.error(f"Error adding group member: {e}")
            return {'success': False, 'error': str(e)}
    
    # ==================== Google Docs ====================
    
    def create_document(self, title: str) -> Dict[str, Any]:
        """Create Google Doc."""
        try:
            service = self._get_service('docs', 'v1')
            document = {'title': title}
            result = service.documents().create(body=document).execute()
            return {'success': True, 'document_id': result.get('documentId'), 'document': result}
        except HttpError as e:
            logger.error(f"Error creating document: {e}")
            return {'success': False, 'error': str(e)}
    
    def update_document(self, document_id: str, content: str) -> Dict[str, Any]:
        """Update Google Doc content."""
        try:
            service = self._get_service('docs', 'v1')
            requests = [{
                'insertText': {
                    'location': {'index': 1},
                    'text': content
                }
            }]
            result = service.documents().batchUpdate(
                documentId=document_id,
                body={'requests': requests}
            ).execute()
            return {'success': True, 'result': result}
        except HttpError as e:
            logger.error(f"Error updating document: {e}")
            return {'success': False, 'error': str(e)}
    
    # ==================== Google Sheets ====================
    
    def create_spreadsheet(self, title: str) -> Dict[str, Any]:
        """Create Google Sheet."""
        try:
            service = self._get_service('sheets', 'v4')
            spreadsheet = {'properties': {'title': title}}
            result = service.spreadsheets().create(body=spreadsheet).execute()
            return {'success': True, 'spreadsheet_id': result.get('spreadsheetId'), 'spreadsheet': result}
        except HttpError as e:
            logger.error(f"Error creating spreadsheet: {e}")
            return {'success': False, 'error': str(e)}
    
    def update_sheet(self, spreadsheet_id: str, range_name: str, values: List[List[Any]]) -> Dict[str, Any]:
        """Update Google Sheet cells."""
        try:
            service = self._get_service('sheets', 'v4')
            body = {'values': values}
            result = service.spreadsheets().values().update(
                spreadsheetId=spreadsheet_id,
                range=range_name,
                valueInputOption='RAW',
                body=body
            ).execute()
            return {'success': True, 'updated_cells': result.get('updatedCells')}
        except HttpError as e:
            logger.error(f"Error updating sheet: {e}")
            return {'success': False, 'error': str(e)}
    
    # ==================== Google Slides ====================
    
    def create_presentation(self, title: str) -> Dict[str, Any]:
        """Create Google Slides presentation."""
        try:
            service = self._get_service('slides', 'v1')
            presentation = {'title': title}
            result = service.presentations().create(body=presentation).execute()
            return {'success': True, 'presentation_id': result.get('presentationId'), 'presentation': result}
        except HttpError as e:
            logger.error(f"Error creating presentation: {e}")
            return {'success': False, 'error': str(e)}
    
    # ==================== Google Forms ====================
    
    def create_form(self, title: str, description: Optional[str] = None) -> Dict[str, Any]:
        """Create Google Form."""
        try:
            service = self._get_service('forms', 'v1')
            form = {
                'info': {
                    'title': title,
                }
            }
            if description:
                form['info']['description'] = description
            
            result = service.forms().create(body=form).execute()
            return {'success': True, 'form_id': result.get('formId'), 'form': result}
        except HttpError as e:
            logger.error(f"Error creating form: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_form_responses(self, form_id: str) -> List[Dict[str, Any]]:
        """Get Google Form responses."""
        try:
            service = self._get_service('forms', 'v1')
            result = service.forms().responses().list(formId=form_id).execute()
            return result.get('responses', [])
        except HttpError as e:
            logger.error(f"Error getting form responses: {e}")
            return []
    
    # ==================== Google Sites ====================
    
    def create_site(self, title: str, site_type: str = 'WEB_PAGE') -> Dict[str, Any]:
        """Create Google Site."""
        try:
            service = self._get_service('sites', 'v1')
            site = {
                'title': title,
                'siteType': site_type
            }
            result = service.sites().create(body=site).execute()
            return {'success': True, 'site_id': result.get('name'), 'site': result}
        except HttpError as e:
            logger.error(f"Error creating site: {e}")
            return {'success': False, 'error': str(e)}
    
    # ==================== Google Tasks ====================
    
    def create_task(self, title: str, tasklist_id: str = '@default', 
                   notes: Optional[str] = None, due: Optional[datetime] = None) -> Dict[str, Any]:
        """Create Google Task."""
        try:
            service = self._get_service('tasks', 'v1')
            task = {'title': title}
            if notes:
                task['notes'] = notes
            if due:
                task['due'] = due.isoformat()
            
            result = service.tasks().insert(tasklist=tasklist_id, body=task).execute()
            return {'success': True, 'task_id': result.get('id'), 'task': result}
        except HttpError as e:
            logger.error(f"Error creating task: {e}")
            return {'success': False, 'error': str(e)}
    
    def get_tasks(self, tasklist_id: str = '@default') -> List[Dict[str, Any]]:
        """Get Google Tasks."""
        try:
            service = self._get_service('tasks', 'v1')
            result = service.tasks().list(tasklist=tasklist_id).execute()
            return result.get('items', [])
        except HttpError as e:
            logger.error(f"Error getting tasks: {e}")
            return []
    
    # ==================== Google Keep ====================
    
    def create_note(self, title: str, content: Optional[str] = None) -> Dict[str, Any]:
        """Create Google Keep note (via Keep API if available)."""
        # Note: Google Keep API is limited, may require unofficial API or web scraping
        # This is a placeholder for the structure
        try:
            # Implementation would depend on available Keep API access
            return {'success': False, 'error': 'Google Keep API access limited'}
        except Exception as e:
            logger.error(f"Error creating Keep note: {e}")
            return {'success': False, 'error': str(e)}
    
    # ==================== Google Meet ====================
    
    def create_meeting(self, summary: str, start_time: datetime, duration_minutes: int = 60) -> Dict[str, Any]:
        """Create Google Meet meeting via Calendar."""
        try:
            end_time = start_time + timedelta(minutes=duration_minutes)
            event = self.create_event(
                summary=summary,
                start=start_time,
                end=end_time
            )
            if event.get('success'):
                # Add Meet link to event
                service = self._get_service('calendar', 'v3')
                event_id = event['event_id']
                event_obj = service.events().get(calendarId='primary', eventId=event_id).execute()
                event_obj['conferenceData'] = {
                    'createRequest': {
                        'requestId': f"meet-{event_id}",
                        'conferenceSolutionKey': {'type': 'hangoutsMeet'}
                    }
                }
                updated = service.events().patch(
                    calendarId='primary',
                    eventId=event_id,
                    body=event_obj,
                    conferenceDataVersion=1
                ).execute()
                return {
                    'success': True,
                    'meeting_id': updated.get('id'),
                    'meet_link': updated.get('hangoutLink'),
                    'event': updated
                }
            return event
        except HttpError as e:
            logger.error(f"Error creating meeting: {e}")
            return {'success': False, 'error': str(e)}
    
    # ==================== Google Cloud Search ====================
    
    def search(self, query: str, data_source: Optional[str] = None) -> List[Dict[str, Any]]:
        """Search across Google Workspace using Cloud Search."""
        try:
            service = self._get_service('cloudsearch', 'v1')
            request = {
                'query': query,
            }
            if data_source:
                request['dataSourceRestrictions'] = [{
                    'source': {'name': data_source}
                }]
            
            result = service.query().search(body=request).execute()
            return result.get('results', [])
        except HttpError as e:
            logger.error(f"Error performing cloud search: {e}")
            return []
    
    # ==================== Google Vault ====================
    
    def create_export(self, matter_id: str, export_name: str, search_query: str) -> Dict[str, Any]:
        """Create Google Vault export (requires admin privileges)."""
        try:
            service = self._get_service('vault', 'v1')
            export = {
                'name': export_name,
                'query': {
                    'searchMethod': 'ACCOUNT',
                    'accountInfo': {
                        'emails': []
                    }
                }
            }
            result = service.matters().exports().create(matterId=matter_id, body=export).execute()
            return {'success': True, 'export_id': result.get('id'), 'export': result}
        except HttpError as e:
            logger.error(f"Error creating vault export: {e}")
            return {'success': False, 'error': str(e)}
    
    # ==================== AppSheet ====================
    
    def create_appsheet_app(self, name: str, data_source: Dict[str, Any]) -> Dict[str, Any]:
        """Create AppSheet app (requires AppSheet API access)."""
        # Note: AppSheet API may have specific requirements
        try:
            # Placeholder for AppSheet integration
            return {'success': False, 'error': 'AppSheet API integration requires specific setup'}
        except Exception as e:
            logger.error(f"Error creating AppSheet app: {e}")
            return {'success': False, 'error': str(e)}
    
    # ==================== Google Workspace Studio ====================
    
    def create_studio_project(self, name: str) -> Dict[str, Any]:
        """Create Google Workspace Studio project."""
        # Note: Workspace Studio API may have specific requirements
        try:
            # Placeholder for Studio integration
            return {'success': False, 'error': 'Workspace Studio API integration requires specific setup'}
        except Exception as e:
            logger.error(f"Error creating Studio project: {e}")
            return {'success': False, 'error': str(e)}
    
    # ==================== NotebookLM ====================
    
    def create_notebook(self, name: str, sources: List[str]) -> Dict[str, Any]:
        """Create NotebookLM notebook."""
        # Note: NotebookLM API may have specific requirements
        try:
            # Placeholder for NotebookLM integration
            return {'success': False, 'error': 'NotebookLM API integration requires specific setup'}
        except Exception as e:
            logger.error(f"Error creating NotebookLM notebook: {e}")
            return {'success': False, 'error': str(e)}
    
    # ==================== Google Voice & SIP Link ====================
    
    def get_voice_settings(self) -> Dict[str, Any]:
        """Get Google Voice settings (requires admin privileges)."""
        try:
            # Google Voice settings are typically managed via Admin SDK
            service = self._get_service('admin', 'directory_v1')
            # Placeholder - Voice API may require specific endpoints
            return {'success': False, 'error': 'Google Voice API requires specific admin setup'}
        except Exception as e:
            logger.error(f"Error getting voice settings: {e}")
            return {'success': False, 'error': str(e)}
    
    def configure_sip_link(self, domain: str, settings: Dict[str, Any]) -> Dict[str, Any]:
        """Configure Google SIP Link (requires admin privileges)."""
        try:
            # SIP Link configuration via Admin SDK
            return {'success': False, 'error': 'SIP Link configuration requires admin setup'}
        except Exception as e:
            logger.error(f"Error configuring SIP Link: {e}")
            return {'success': False, 'error': str(e)}

