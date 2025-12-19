# Google Workspace OAuth Credentials Setup Guide

## Step 1: Enable APIs

Visit: https://console.cloud.google.com/apis/library

Enable these APIs (click each, then click "ENABLE"):
- Gmail API
- Google Calendar API  
- Google Drive API
- Google Docs API
- Google Sheets API
- Google Slides API
- People API (for Contacts)
- Tasks API
- Google Chat API
- Google Cloud Search API
- Admin SDK API (for Groups)
- Google Forms API
- Google Sites API

## Step 2: Configure OAuth Consent Screen

Visit: https://console.cloud.google.com/apis/credentials/consent

1. Choose User Type:
   - **Internal** (if using Google Workspace)
   - **External** (if using personal Gmail)

2. Fill in App Information:
   - App name: UrbanHive Integration
   - User support email: your-email@example.com
   - Developer contact: your-email@example.com

3. Add Scopes (click "ADD OR REMOVE SCOPES"):
   - Select all scopes related to:
     - Gmail
     - Calendar
     - Drive
     - Docs, Sheets, Slides
     - Contacts
     - Tasks
     - Chat
     - Cloud Search
     - Admin SDK

4. Add Test Users (if External):
   - Add your email address

5. Save and Continue

## Step 3: Create OAuth Client ID

Visit: https://console.cloud.google.com/apis/credentials

1. Click **+ CREATE CREDENTIALS** > **OAuth client ID**

2. Application type: **Web application**

3. Name: **UrbanHive Google Workspace**

4. Authorized JavaScript origins:
   ```
   http://localhost:8000
   https://your-domain.com
   ```

5. Authorized redirect URIs:
   ```
   http://localhost:8000/api/v1/google/oauth/callback/
   https://your-domain.com/api/v1/google/oauth/callback/
   ```

6. Click **CREATE**

7. **Copy the Client ID and Client Secret**

## Step 4: Update .env File

Open your `.env` file and update:

```env
GOOGLE_WORKSPACE_CLIENT_ID=paste-client-id-here.apps.googleusercontent.com
GOOGLE_WORKSPACE_CLIENT_SECRET=paste-client-secret-here
GOOGLE_WORKSPACE_REDIRECT_URI=http://localhost:8000/api/v1/google/oauth/callback/
GOOGLE_WORKSPACE_PROJECT_ID=your-project-id
```

## Step 5: Verify Setup

Run:
```bash
python manage.py verify_google_workspace_config
```

## Quick Links

- APIs Library: https://console.cloud.google.com/apis/library
- OAuth Consent: https://console.cloud.google.com/apis/credentials/consent
- Credentials: https://console.cloud.google.com/apis/credentials
- Project Selector: https://console.cloud.google.com/home/dashboard
