# Google Workspace Integration Setup Guide

This guide explains how to set up and use the comprehensive Google Workspace integration for UrbanHive.

## Overview

The Google Workspace integration provides full access to all Google Workspace services:

### Core Services
- **Gmail** - Send and receive emails
- **Google Calendar** - Create and manage calendar events
- **Google Chat** - Send messages and manage spaces
- **Google Cloud Search** - Search across Workspace
- **Google Contacts** - Manage contacts
- **Google Drive** - Upload, download, and manage files
- **Google Groups for Business** - Create and manage groups

### Creation Tools
- **Google Docs** - Create and edit documents
- **Google Sheets** - Create and manage spreadsheets
- **Google Slides** - Create presentations
- **Google Forms** - Create forms and collect responses
- **Google Sites** - Create websites
- **Google Tasks** - Manage tasks
- **Google Keep** - Create notes (limited API)
- **Google Vids** - Video creation (when available)

### Collaboration Tools
- **Google Meet** - Create and manage video meetings
- **Google Voice** - Voice settings (admin required)
- **Google SIP Link** - SIP configuration (admin required)

### Governance Tools
- **Google Vault** - Data retention and eDiscovery (admin required)
- **Google Workspace Migrate** - Migration tools (admin required)
- **AppSheet** - Low-code app creation
- **Google Workspace Studio** - Content creation tools
- **NotebookLM** - AI-powered notebooks (when available)

## Prerequisites

### 1. Google Cloud Project

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the following APIs:
   - Gmail API
   - Google Calendar API
   - Google Chat API
   - Google Cloud Search API
   - People API (Contacts)
   - Google Drive API
   - Admin SDK API (for Groups, Vault, etc.)
   - Google Docs API
   - Google Sheets API
   - Google Slides API
   - Google Forms API
   - Google Sites API
   - Tasks API
   - Google Meet API
   - Google Vault API (if using Vault)

### 2. OAuth 2.0 Credentials

1. Go to **APIs & Services** > **Credentials**
2. Click **Create Credentials** > **OAuth client ID**
3. Choose **Web application**
4. Configure:
   - **Name**: UrbanHive Google Workspace Integration
   - **Authorized JavaScript origins**: `https://your-domain.com`
   - **Authorized redirect URIs**: `https://your-domain.com/api/google/oauth/callback`
5. Download the credentials JSON file
6. Copy the **Client ID** and **Client Secret**

### 3. Google Workspace Admin Setup (for Admin Features)

For features requiring admin privileges (Groups, Vault, Voice, SIP Link):
1. Ensure you have Google Workspace Admin access
2. Enable domain-wide delegation if needed
3. Grant necessary scopes to service account

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

Or for the integration layer:

```bash
cd integration_layer
pip install -r requirements.txt
```

### 2. Environment Variables

Add to your `.env` file:

```env
# Google Workspace
GOOGLE_WORKSPACE_CLIENT_ID=your-client-id
GOOGLE_WORKSPACE_CLIENT_SECRET=your-client-secret
GOOGLE_WORKSPACE_REDIRECT_URI=https://your-domain.com/api/google/oauth/callback
GOOGLE_WORKSPACE_PROJECT_ID=your-google-cloud-project-id
```

### 3. Database Migration

```bash
python manage.py migrate
```

This will create the necessary OAuth token tables.

## OAuth Authentication Flow

### 1. Initiate OAuth Flow

Users need to authenticate with Google Workspace. Create an OAuth initiation endpoint:

```python
from google_auth_oauthlib.flow import Flow
from django.conf import settings

def initiate_oauth(request):
    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": settings.GOOGLE_WORKSPACE_CLIENT_ID,
                "client_secret": settings.GOOGLE_WORKSPACE_CLIENT_SECRET,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [settings.GOOGLE_WORKSPACE_REDIRECT_URI]
            }
        },
        scopes=GoogleWorkspaceConnector.SCOPES
    )
    flow.redirect_uri = settings.GOOGLE_WORKSPACE_REDIRECT_URI
    authorization_url, state = flow.authorization_url(
        access_type='offline',
        include_granted_scopes='true'
    )
    request.session['oauth_state'] = state
    return redirect(authorization_url)
```

### 2. Handle OAuth Callback

```python
def oauth_callback(request):
    state = request.session.get('oauth_state')
    flow = Flow.from_client_config(...)
    flow.redirect_uri = settings.GOOGLE_WORKSPACE_REDIRECT_URI
    flow.fetch_token(authorization_response=request.build_absolute_uri())
    
    credentials = flow.credentials
    
    # Save to database
    from core.models.oauth import OAuthToken, OAuthProvider
    from django.utils import timezone
    from datetime import datetime
    
    token, created = OAuthToken.objects.update_or_create(
        provider=OAuthProvider.GOOGLE_WORKSPACE,
        user=request.user,
        defaults={
            'access_token': credentials.token,
            'refresh_token': credentials.refresh_token,
            'expires_at': datetime.fromtimestamp(credentials.expires_at, tz=timezone.utc) if credentials.expires_at else None,
            'scope': ' '.join(credentials.scopes) if credentials.scopes else '',
        }
    )
    
    return redirect('/dashboard')
```

## API Usage Examples

### Gmail

#### Send Email

```bash
POST /api/v1/google/workspace/gmail/send/
Content-Type: application/json

{
  "to": "recipient@example.com",
  "subject": "Test Email",
  "body": "This is a test email",
  "html_body": "<p>This is a <strong>test</strong> email</p>"
}
```

#### Get Messages

```bash
GET /api/v1/google/workspace/gmail/messages/?q=from:example@domain.com&max_results=10
```

### Calendar

#### Create Event

```bash
POST /api/v1/google/workspace/calendar/events/
Content-Type: application/json

{
  "summary": "Team Meeting",
  "start": "2024-01-15T10:00:00Z",
  "end": "2024-01-15T11:00:00Z",
  "description": "Weekly team sync",
  "attendees": ["attendee1@example.com", "attendee2@example.com"]
}
```

#### List Events

```bash
GET /api/v1/google/workspace/calendar/events/?time_min=2024-01-01T00:00:00Z&time_max=2024-01-31T23:59:59Z
```

### Google Drive

#### Upload File

```bash
POST /api/v1/google/workspace/drive/upload/
Content-Type: multipart/form-data

file: [binary file data]
file_name: "document.pdf"
folder_id: "optional-folder-id"
```

#### Create Folder

```bash
POST /api/v1/google/workspace/drive/folders/
Content-Type: application/json

{
  "folder_name": "My Folder",
  "parent_folder_id": "optional-parent-id"
}
```

#### List Files

```bash
GET /api/v1/google/workspace/drive/files/?folder_id=folder-id&q=name contains 'report'
```

### Google Docs

#### Create Document

```bash
POST /api/v1/google/workspace/docs/
Content-Type: application/json

{
  "title": "My Document",
  "content": "Initial content"
}
```

#### Update Document

```bash
PATCH /api/v1/google/workspace/docs/{document_id}/
Content-Type: application/json

{
  "content": "Updated content"
}
```

### Google Sheets

#### Create Spreadsheet

```bash
POST /api/v1/google/workspace/sheets/
Content-Type: application/json

{
  "title": "My Spreadsheet"
}
```

#### Update Sheet

```bash
POST /api/v1/google/workspace/sheets/update/
Content-Type: application/json

{
  "spreadsheet_id": "spreadsheet-id",
  "range_name": "Sheet1!A1:B2",
  "values": [
    ["Name", "Email"],
    ["John Doe", "john@example.com"]
  ]
}
```

### Google Slides

#### Create Presentation

```bash
POST /api/v1/google/workspace/slides/
Content-Type: application/json

{
  "title": "My Presentation"
}
```

### Google Forms

#### Create Form

```bash
POST /api/v1/google/workspace/forms/
Content-Type: application/json

{
  "title": "Customer Survey",
  "description": "Please fill out this survey"
}
```

#### Get Form Responses

```bash
GET /api/v1/google/workspace/forms/{form_id}/responses/
```

### Google Tasks

#### Create Task

```bash
POST /api/v1/google/workspace/tasks/
Content-Type: application/json

{
  "title": "Complete project",
  "notes": "Important task",
  "due": "2024-01-20T17:00:00Z",
  "tasklist_id": "@default"
}
```

#### List Tasks

```bash
GET /api/v1/google/workspace/tasks/?tasklist_id=@default
```

### Google Meet

#### Create Meeting

```bash
POST /api/v1/google/workspace/meet/meetings/
Content-Type: application/json

{
  "summary": "Team Standup",
  "start_time": "2024-01-15T09:00:00Z",
  "duration_minutes": 30
}
```

### Google Chat

#### Send Message

```bash
POST /api/v1/google/workspace/chat/messages/
Content-Type: application/json

{
  "space_id": "spaces/AAAAxxxxxxx",
  "message_text": "Hello team!"
}
```

#### List Spaces

```bash
GET /api/v1/google/workspace/chat/spaces/
```

### Google Contacts

#### Create Contact

```bash
POST /api/v1/google/workspace/contacts/
Content-Type: application/json

{
  "name": "John Doe",
  "email": "john@example.com",
  "phone": "+1234567890"
}
```

#### List Contacts

```bash
GET /api/v1/google/workspace/contacts/?q=john
```

### Google Groups

#### Create Group

```bash
POST /api/v1/google/workspace/groups/
Content-Type: application/json

{
  "email": "team@yourdomain.com",
  "name": "Development Team",
  "description": "Team group for developers"
}
```

#### Add Group Member

```bash
POST /api/v1/google/workspace/groups/{group_email}/members/
Content-Type: application/json

{
  "member_email": "member@example.com",
  "role": "MEMBER"
}
```

### Google Sites

#### Create Site

```bash
POST /api/v1/google/workspace/sites/
Content-Type: application/json

{
  "title": "My Website",
  "site_type": "WEB_PAGE"
}
```

### Cloud Search

#### Search Workspace

```bash
POST /api/v1/google/workspace/search/
Content-Type: application/json

{
  "query": "project proposal",
  "data_source": "optional-data-source"
}
```

## Python SDK Usage

You can also use the connector directly in Python code:

```python
from connectors.google.workspace import GoogleWorkspaceConnector

# Initialize connector for current user
connector = GoogleWorkspaceConnector(user_id=str(request.user.id))

# Send email
result = connector.send_email(
    to="recipient@example.com",
    subject="Hello",
    body="This is a test email"
)

# Create calendar event
from datetime import datetime, timedelta
result = connector.create_event(
    summary="Meeting",
    start=datetime.now(),
    end=datetime.now() + timedelta(hours=1),
    attendees=["attendee@example.com"]
)

# Upload file to Drive
result = connector.upload_file(
    file_path="/path/to/file.pdf",
    file_name="document.pdf"
)

# Create Google Doc
result = connector.create_document(title="My Document")

# Create spreadsheet
result = connector.create_spreadsheet(title="Data Sheet")
connector.update_sheet(
    spreadsheet_id=result['spreadsheet_id'],
    range_name="Sheet1!A1:B2",
    values=[["Name", "Value"], ["Item 1", "100"]]
)
```

## Error Handling

All API methods return a dictionary with a `success` key:

```python
result = connector.send_email(...)
if result.get('success'):
    # Success
    message_id = result.get('message_id')
else:
    # Error
    error = result.get('error')
    logger.error(f"Failed to send email: {error}")
```

## Rate Limiting

Google Workspace APIs have rate limits. The connector handles:
- Automatic token refresh
- Error logging
- Graceful error handling

For production, consider:
- Implementing request queuing
- Adding retry logic with exponential backoff
- Monitoring API quota usage

## Security Considerations

1. **OAuth Tokens**: Stored encrypted in the database
2. **Scopes**: Request only necessary scopes
3. **Admin Features**: Require Google Workspace admin privileges
4. **Rate Limiting**: Implement rate limiting on API endpoints
5. **Audit Logging**: Log all Google Workspace operations

## Troubleshooting

### Common Issues

1. **"No valid credentials available"**
   - User needs to complete OAuth flow
   - Check if token exists in database
   - Verify token hasn't expired

2. **"Insufficient permissions"**
   - Check if required scopes are granted
   - For admin features, verify admin access

3. **"API not enabled"**
   - Enable the required API in Google Cloud Console
   - Wait a few minutes for propagation

4. **"Rate limit exceeded"**
   - Implement request queuing
   - Add delays between requests
   - Monitor quota usage in Google Cloud Console

## Support

For issues or questions:
1. Check Google Workspace API documentation
2. Review error logs in Django
3. Check Google Cloud Console for API status
4. Verify OAuth token status in database

## Additional Resources

- [Google Workspace API Documentation](https://developers.google.com/workspace)
- [Google API Python Client](https://github.com/googleapis/google-api-python-client)
- [OAuth 2.0 for Google APIs](https://developers.google.com/identity/protocols/oauth2)















