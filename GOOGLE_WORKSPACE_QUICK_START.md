# Google Workspace Integration - Quick Start

## Prerequisites Checklist

Before starting, ensure you have:
- [ ] Google Cloud Project created
- [ ] Google Workspace account (or Gmail account for testing)
- [ ] Python virtual environment activated
- [ ] Django dependencies installed

## Step-by-Step Setup

### 1. Enable APIs (5 minutes)

**Option A: Using Google Cloud Console (Recommended)**
1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Select your project
3. Navigate to **APIs & Services** > **Library**
4. Search and enable these APIs:
   - Gmail API
   - Google Calendar API
   - Google Drive API
   - Google Docs API
   - Google Sheets API
   - People API (Contacts)
   - Tasks API

**Option B: Using gcloud CLI**
```bash
gcloud services enable \
  gmail.googleapis.com \
  calendar-json.googleapis.com \
  drive.googleapis.com \
  docs.googleapis.com \
  sheets.googleapis.com \
  people.googleapis.com \
  tasks.googleapis.com
```

### 2. Create OAuth Credentials (10 minutes)

1. Go to **APIs & Services** > **Credentials**
2. Click **+ CREATE CREDENTIALS** > **OAuth client ID**
3. If first time, configure OAuth consent screen:
   - **User Type**: Internal (Workspace) or External
   - **App name**: UrbanHive Integration
   - **Scopes**: Add scopes from the connector (see GOOGLE_WORKSPACE_SETUP.md)
4. Create OAuth client:
   - **Type**: Web application
   - **Name**: UrbanHive Google Workspace
   - **Authorized redirect URIs**: 
     - `http://localhost:8000/api/v1/google/oauth/callback/` (development)
     - `https://your-domain.com/api/v1/google/oauth/callback/` (production)
5. **Copy Client ID and Client Secret**

### 3. Configure Environment Variables (2 minutes)

Add to your `.env` file:

```env
GOOGLE_WORKSPACE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_WORKSPACE_CLIENT_SECRET=your-client-secret
GOOGLE_WORKSPACE_REDIRECT_URI=http://localhost:8000/api/v1/google/oauth/callback/
GOOGLE_WORKSPACE_PROJECT_ID=your-project-id
```

### 4. Verify Configuration (1 minute)

```bash
# From project root
python manage.py verify_google_workspace_config

# Or from integration_layer
cd integration_layer
python manage.py verify_google_workspace_config
```

### 5. Run Migrations (1 minute)

```bash
# From project root
python manage.py migrate

# Or from integration_layer
cd integration_layer
python manage.py migrate
```

### 6. Test OAuth Flow (5 minutes)

#### Option A: Using Management Command

```bash
# Check if user has token
python manage.py test_google_workspace_oauth --user-id=1 --check-only

# Initiate OAuth flow
python manage.py test_google_workspace_oauth --user-id=1
# Follow the instructions to complete OAuth
```

#### Option B: Using API Endpoints

1. **Start server:**
   ```bash
   python manage.py runserver
   ```

2. **Get JWT token** (login first):
   ```bash
   curl -X POST http://localhost:8000/api/v1/auth/login/ \
     -H "Content-Type: application/json" \
     -d '{"email": "your@email.com", "password": "yourpassword"}'
   ```

3. **Initiate OAuth:**
   ```bash
   curl -X GET http://localhost:8000/api/v1/google/oauth/initiate/ \
     -H "Authorization: Bearer YOUR_JWT_TOKEN"
   ```

4. **Visit the authorization_url** from the response

5. **Complete OAuth** - you'll be redirected to the callback URL

6. **Check connection:**
   ```bash
   curl -X GET http://localhost:8000/api/v1/google/oauth/check/ \
     -H "Authorization: Bearer YOUR_JWT_TOKEN"
   ```

### 7. Test API Endpoints (5 minutes)

#### Using Management Command

```bash
# Test all services
python manage.py test_google_workspace_api --user-id=1 --service=all

# Test specific service
python manage.py test_google_workspace_api --user-id=1 --service=gmail
```

#### Using API Endpoints

```bash
# Send email
curl -X POST http://localhost:8000/api/v1/google/workspace/gmail/send/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "to": "test@example.com",
    "subject": "Test",
    "body": "Hello from UrbanHive"
  }'

# Create calendar event
curl -X POST http://localhost:8000/api/v1/google/workspace/calendar/events/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "summary": "Test Event",
    "start": "2024-01-20T10:00:00Z",
    "end": "2024-01-20T11:00:00Z"
  }'

# List Drive files
curl -X GET http://localhost:8000/api/v1/google/workspace/drive/files/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

## Troubleshooting

### "API not enabled"
- Go to Google Cloud Console > APIs & Services > Library
- Enable the missing API
- Wait 1-2 minutes for propagation

### "Redirect URI mismatch"
- Check that redirect URI in OAuth client matches exactly with `.env` file
- Include trailing slash: `/api/v1/google/oauth/callback/`

### "Invalid client"
- Verify Client ID and Secret in `.env` file
- Check for extra spaces or quotes
- Regenerate credentials if needed

### "Token expired"
- Re-run OAuth flow
- System should auto-refresh, but may need re-authentication

### "Module not found"
- Activate virtual environment
- Install dependencies: `pip install -r requirements.txt`

## Next Steps

After successful setup:
1. ✅ Test all API endpoints
2. ✅ Implement rate limiting
3. ✅ Set up monitoring
4. ✅ Configure admin features (if needed)

## Quick Reference

| Task | Command |
|------|---------|
| Verify config | `python manage.py verify_google_workspace_config` |
| Check OAuth | `python manage.py test_google_workspace_oauth --user-id=1 --check-only` |
| Test APIs | `python manage.py test_google_workspace_api --user-id=1 --service=all` |
| Run migrations | `python manage.py migrate` |

## Support

- Full setup guide: `GOOGLE_WORKSPACE_SETUP.md`
- API reference: `GOOGLE_WORKSPACE_API_REFERENCE.md`
- Integration summary: `GOOGLE_WORKSPACE_INTEGRATION_SUMMARY.md`















