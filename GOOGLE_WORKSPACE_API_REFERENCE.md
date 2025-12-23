# Google Workspace API Quick Reference

## Base URL
```
/api/v1/google/
```

## Authentication

### Initiate OAuth
```http
GET /api/v1/google/oauth/initiate/
Authorization: Bearer {token}
```

### OAuth Callback
```http
GET /api/v1/google/oauth/callback/?code={code}&state={state}
Authorization: Bearer {token}
```

### Check Connection
```http
GET /api/v1/google/oauth/check/
Authorization: Bearer {token}
```

### Disconnect
```http
POST /api/v1/google/oauth/disconnect/
Authorization: Bearer {token}
```

## Gmail

### Send Email
```http
POST /api/v1/google/workspace/gmail/send/
Content-Type: application/json

{
  "to": "recipient@example.com",
  "subject": "Subject",
  "body": "Body text",
  "html_body": "<p>HTML body</p>"
}
```

### Get Messages
```http
GET /api/v1/google/workspace/gmail/messages/?q={query}&max_results=10
```

## Calendar

### Create Event
```http
POST /api/v1/google/workspace/calendar/events/
Content-Type: application/json

{
  "summary": "Event Title",
  "start": "2024-01-15T10:00:00Z",
  "end": "2024-01-15T11:00:00Z",
  "description": "Description",
  "attendees": ["email1@example.com", "email2@example.com"]
}
```

### List Events
```http
GET /api/v1/google/workspace/calendar/events/?time_min={datetime}&time_max={datetime}
```

## Google Chat

### Send Message
```http
POST /api/v1/google/workspace/chat/messages/
Content-Type: application/json

{
  "space_id": "spaces/AAAAxxxxxxx",
  "message_text": "Hello team!"
}
```

### List Spaces
```http
GET /api/v1/google/workspace/chat/spaces/
```

## Google Drive

### Upload File
```http
POST /api/v1/google/workspace/drive/upload/
Content-Type: multipart/form-data

file: [binary]
file_name: "document.pdf"
folder_id: "optional-folder-id"
```

### Create Folder
```http
POST /api/v1/google/workspace/drive/folders/
Content-Type: application/json

{
  "folder_name": "My Folder",
  "parent_folder_id": "optional-parent-id"
}
```

### List Files
```http
GET /api/v1/google/workspace/drive/files/?folder_id={id}&q={query}
```

## Contacts

### Create Contact
```http
POST /api/v1/google/workspace/contacts/
Content-Type: application/json

{
  "name": "John Doe",
  "email": "john@example.com",
  "phone": "+1234567890"
}
```

### List Contacts
```http
GET /api/v1/google/workspace/contacts/?q={query}
```

## Groups

### Create Group
```http
POST /api/v1/google/workspace/groups/
Content-Type: application/json

{
  "email": "team@domain.com",
  "name": "Team Name",
  "description": "Description"
}
```

### Add Member
```http
POST /api/v1/google/workspace/groups/{group_email}/members/
Content-Type: application/json

{
  "member_email": "member@example.com",
  "role": "MEMBER"
}
```

## Google Docs

### Create Document
```http
POST /api/v1/google/workspace/docs/
Content-Type: application/json

{
  "title": "Document Title",
  "content": "Initial content"
}
```

### Update Document
```http
PATCH /api/v1/google/workspace/docs/{document_id}/
Content-Type: application/json

{
  "content": "Updated content"
}
```

## Google Sheets

### Create Spreadsheet
```http
POST /api/v1/google/workspace/sheets/
Content-Type: application/json

{
  "title": "Spreadsheet Title"
}
```

### Update Sheet
```http
POST /api/v1/google/workspace/sheets/update/
Content-Type: application/json

{
  "spreadsheet_id": "spreadsheet-id",
  "range_name": "Sheet1!A1:B2",
  "values": [
    ["Header1", "Header2"],
    ["Value1", "Value2"]
  ]
}
```

## Google Slides

### Create Presentation
```http
POST /api/v1/google/workspace/slides/
Content-Type: application/json

{
  "title": "Presentation Title"
}
```

## Google Forms

### Create Form
```http
POST /api/v1/google/workspace/forms/
Content-Type: application/json

{
  "title": "Form Title",
  "description": "Form Description"
}
```

### Get Responses
```http
GET /api/v1/google/workspace/forms/{form_id}/responses/
```

## Google Sites

### Create Site
```http
POST /api/v1/google/workspace/sites/
Content-Type: application/json

{
  "title": "Site Title",
  "site_type": "WEB_PAGE"
}
```

## Google Tasks

### Create Task
```http
POST /api/v1/google/workspace/tasks/
Content-Type: application/json

{
  "title": "Task Title",
  "notes": "Task notes",
  "due": "2024-01-20T17:00:00Z",
  "tasklist_id": "@default"
}
```

### List Tasks
```http
GET /api/v1/google/workspace/tasks/?tasklist_id=@default
```

## Google Meet

### Create Meeting
```http
POST /api/v1/google/workspace/meet/meetings/
Content-Type: application/json

{
  "summary": "Meeting Title",
  "start_time": "2024-01-15T09:00:00Z",
  "duration_minutes": 60
}
```

## Cloud Search

### Search Workspace
```http
POST /api/v1/google/workspace/search/
Content-Type: application/json

{
  "query": "search term",
  "data_source": "optional-data-source"
}
```

## Response Format

### Success Response
```json
{
  "success": true,
  "data": { ... }
}
```

### Error Response
```json
{
  "success": false,
  "error": "Error message"
}
```

## Authentication

All endpoints require authentication:
```http
Authorization: Bearer {jwt_token}
```

## Rate Limits

Google Workspace APIs have rate limits. Implement retry logic with exponential backoff for production use.















