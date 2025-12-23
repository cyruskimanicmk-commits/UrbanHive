# Google Workspace Setup - Step-by-Step Guide

## Step 1: Enable Google Workspace APIs in Google Cloud Console

### 1.1 Access Google Cloud Console

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Sign in with your Google Workspace admin account
3. Select your project or create a new one

### 1.2 Enable Required APIs

Navigate to **APIs & Services** > **Library** and enable the following APIs:

#### Core Services APIs
- ✅ **Gmail API** - For email operations
- ✅ **Google Calendar API** - For calendar events
- ✅ **Google Chat API** - For chat messages
- ✅ **Google Cloud Search API** - For workspace search
- ✅ **People API** - For contacts management
- ✅ **Google Drive API** - For file operations
- ✅ **Admin SDK API** - For groups and admin operations

#### Creation Tools APIs
- ✅ **Google Docs API** - For document operations
- ✅ **Google Sheets API** - For spreadsheet operations
- ✅ **Google Slides API** - For presentation operations
- ✅ **Google Forms API** - For form operations
- ✅ **Google Sites API** - For site creation
- ✅ **Tasks API** - For task management

#### Collaboration APIs
- ✅ **Google Meet API** - For meeting creation (if available)

#### Governance APIs
- ✅ **Google Vault API** - For eDiscovery (if using Vault)

### Quick Enable Script

You can enable multiple APIs at once using the Google Cloud CLI:

```bash
# Install gcloud CLI if not installed
# https://cloud.google.com/sdk/docs/install

# Authenticate
gcloud auth login

# Set your project
gcloud config set project YOUR_PROJECT_ID

# Enable all required APIs
gcloud services enable gmail.googleapis.com
gcloud services enable calendar-json.googleapis.com
gcloud services enable chat.googleapis.com
gcloud services enable cloudsearch.googleapis.com
gcloud services enable people.googleapis.com
gcloud services enable drive.googleapis.com
gcloud services enable admin.googleapis.com
gcloud services enable docs.googleapis.com
gcloud services enable sheets.googleapis.com
gcloud services enable slides.googleapis.com
gcloud services enable forms.googleapis.com
gcloud services enable sites.googleapis.com
gcloud services enable tasks.googleapis.com
gcloud services enable vault.googleapis.com
```

## Step 2: Configure OAuth Credentials

### 2.1 Create OAuth 2.0 Client ID

1. Go to **APIs & Services** > **Credentials**
2. Click **+ CREATE CREDENTIALS** > **OAuth client ID**
3. If prompted, configure the OAuth consent screen first:
   - **User Type**: Internal (for Workspace) or External
   - **App name**: UrbanHive Google Workspace Integration
   - **User support email**: Your email
   - **Developer contact**: Your email
   - **Scopes**: Add all required scopes (see below)
   - **Test users**: Add test users if using External type

### 2.2 Configure OAuth Consent Screen

**Scopes to add:**
```
https://www.googleapis.com/auth/gmail.readonly
https://www.googleapis.com/auth/gmail.send
https://www.googleapis.com/auth/gmail.modify
https://www.googleapis.com/auth/calendar
https://www.googleapis.com/auth/calendar.events
https://www.googleapis.com/auth/chat.messages
https://www.googleapis.com/auth/chat.spaces
https://www.googleapis.com/auth/cloud_search
https://www.googleapis.com/auth/contacts
https://www.googleapis.com/auth/contacts.readonly
https://www.googleapis.com/auth/drive
https://www.googleapis.com/auth/drive.file
https://www.googleapis.com/auth/drive.readonly
https://www.googleapis.com/auth/admin.directory.group
https://www.googleapis.com/auth/admin.directory.group.member
https://www.googleapis.com/auth/documents
https://www.googleapis.com/auth/spreadsheets
https://www.googleapis.com/auth/presentations
https://www.googleapis.com/auth/forms
https://www.googleapis.com/auth/forms.responses.readonly
https://www.googleapis.com/auth/sites
https://www.googleapis.com/auth/sites.readonly
https://www.googleapis.com/auth/tasks
https://www.googleapis.com/auth/keep
https://www.googleapis.com/auth/meetings.space.created
https://www.googleapis.com/auth/meetings.space.readonly
https://www.googleapis.com/auth/admin.directory.user
https://www.googleapis.com/auth/admin.directory.domain.readonly
https://www.googleapis.com/auth/ediscovery
https://www.googleapis.com/auth/appsheet
```

### 2.3 Create OAuth Client ID

1. **Application type**: Web application
2. **Name**: UrbanHive Google Workspace Integration
3. **Authorized JavaScript origins**:
   ```
   http://localhost:8000
   https://your-domain.com
   ```
4. **Authorized redirect URIs**:
   ```
   http://localhost:8000/api/v1/google/oauth/callback/
   https://your-domain.com/api/v1/google/oauth/callback/
   ```

5. Click **CREATE**
6. **Copy the Client ID and Client Secret** (you'll need these for Step 3)

### 2.4 Download Credentials (Optional)

You can download the credentials JSON file for reference, but you'll need to add the values to your `.env` file.

## Step 3: Configure Environment Variables

### 3.1 Update .env File

Add the following to your `.env` file (or `integration_layer/.env`):

```env
# Google Workspace OAuth Credentials
GOOGLE_WORKSPACE_CLIENT_ID=your-client-id-here.apps.googleusercontent.com
GOOGLE_WORKSPACE_CLIENT_SECRET=your-client-secret-here
GOOGLE_WORKSPACE_REDIRECT_URI=http://localhost:8000/api/v1/google/oauth/callback/
GOOGLE_WORKSPACE_PROJECT_ID=your-google-cloud-project-id
```

**Important Notes:**
- Replace `your-client-id-here` with your actual Client ID
- Replace `your-client-secret-here` with your actual Client Secret
- Update `GOOGLE_WORKSPACE_REDIRECT_URI` to match your domain
- Replace `your-google-cloud-project-id` with your Google Cloud Project ID

### 3.2 Verify Configuration

You can use the management command to verify your configuration:

```bash
python manage.py verify_google_workspace_config
```

## Step 4: Run Database Migrations

### 4.1 Run Migrations

```bash
# From project root
python manage.py migrate

# Or from integration_layer directory
cd integration_layer
python manage.py migrate
```

This will create the necessary tables for OAuth token storage.

### 4.2 Verify Migration

Check that the `oauth_tokens` table was created:

```bash
python manage.py dbshell
# Then in SQL:
\dt oauth_tokens
```

## Step 5: Test the Integration

### 5.1 Test OAuth Flow

1. **Start the development server:**
   ```bash
   python manage.py runserver
   ```

2. **Initiate OAuth flow:**
   ```bash
   # Using curl
   curl -X GET "http://localhost:8000/api/v1/google/oauth/initiate/" \
     -H "Authorization: Bearer YOUR_JWT_TOKEN"
   ```

3. **Or use the test script:**
   ```bash
   python manage.py test_google_workspace_oauth
   ```

### 5.2 Test API Endpoints

After completing OAuth, test the API endpoints:

```bash
# Test sending email
curl -X POST "http://localhost:8000/api/v1/google/workspace/gmail/send/" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "to": "test@example.com",
    "subject": "Test Email",
    "body": "This is a test email"
  }'

# Test creating calendar event
curl -X POST "http://localhost:8000/api/v1/google/workspace/calendar/events/" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "summary": "Test Event",
    "start": "2024-01-20T10:00:00Z",
    "end": "2024-01-20T11:00:00Z"
  }'
```

## Troubleshooting

### Issue: "API not enabled"
**Solution**: Make sure you've enabled all required APIs in Google Cloud Console

### Issue: "Redirect URI mismatch"
**Solution**: Ensure the redirect URI in your OAuth client matches exactly with `GOOGLE_WORKSPACE_REDIRECT_URI` in your `.env` file

### Issue: "Invalid client"
**Solution**: Verify your Client ID and Client Secret are correct in the `.env` file

### Issue: "Access denied"
**Solution**: 
- Check OAuth consent screen configuration
- Ensure test users are added (for External apps)
- Verify scopes are properly configured

### Issue: "Token expired"
**Solution**: The system should automatically refresh tokens. If not, re-authenticate.

## Next Steps

After successful setup:
1. Test all API endpoints
2. Implement rate limiting for production
3. Set up monitoring for API quota usage
4. Configure admin features if needed (Groups, Vault, etc.)

## Security Checklist

- [ ] OAuth credentials stored securely (not in code)
- [ ] Redirect URIs match exactly
- [ ] HTTPS enabled for production
- [ ] Scopes limited to what's needed
- [ ] Token encryption enabled
- [ ] Rate limiting configured
- [ ] Audit logging enabled















