# Google Workspace Integration - Setup Complete ✅

## What Has Been Created

### 1. Core Integration Files ✅
- **Connector**: `integration_layer/connectors/google/workspace.py` - Full Google Workspace connector
- **API Endpoints**: `integration_layer/api/v1/google_workspace/` - Complete REST API
- **OAuth Handler**: Authentication flow implementation
- **Serializers**: Request/response validation

### 2. Management Commands ✅
- `verify_google_workspace_config` - Verify configuration
- `test_google_workspace_oauth` - Test OAuth flow
- `test_google_workspace_api` - Test API endpoints

### 3. Documentation ✅
- `GOOGLE_WORKSPACE_SETUP.md` - Complete setup guide
- `GOOGLE_WORKSPACE_SETUP_STEPS.md` - Step-by-step instructions
- `GOOGLE_WORKSPACE_QUICK_START.md` - Quick start guide
- `GOOGLE_WORKSPACE_API_REFERENCE.md` - API reference
- `GOOGLE_WORKSPACE_INTEGRATION_SUMMARY.md` - Implementation summary

### 4. Test Scripts ✅
- `test_google_workspace_integration.py` - Integration test script

## Next Steps - Follow These in Order

### Step 1: Enable Google Workspace APIs ⏳

**Time: 5-10 minutes**

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Select your project
3. Navigate to **APIs & Services** > **Library**
4. Enable these APIs:
   ```
   - Gmail API
   - Google Calendar API
   - Google Drive API
   - Google Docs API
   - Google Sheets API
   - Google Slides API
   - People API (Contacts)
   - Tasks API
   - Google Chat API
   - Google Cloud Search API
   - Admin SDK API (for Groups)
   ```

**Quick enable (if using gcloud CLI):**
```bash
gcloud services enable \
  gmail.googleapis.com \
  calendar-json.googleapis.com \
  drive.googleapis.com \
  docs.googleapis.com \
  sheets.googleapis.com \
  people.googleapis.com \
  tasks.googleapis.com \
  chat.googleapis.com \
  cloudsearch.googleapis.com \
  admin.googleapis.com
```

### Step 2: Configure OAuth Credentials ⏳

**Time: 10-15 minutes**

1. **Configure OAuth Consent Screen:**
   - Go to **APIs & Services** > **OAuth consent screen**
   - Choose **Internal** (Workspace) or **External**
   - Fill in app details
   - Add required scopes (all scopes from connector are included)

2. **Create OAuth Client ID:**
   - Go to **APIs & Services** > **Credentials**
   - Click **+ CREATE CREDENTIALS** > **OAuth client ID**
   - Type: **Web application**
   - Name: **UrbanHive Google Workspace**
   - **Authorized redirect URIs:**
     ```
     http://localhost:8000/api/v1/google/oauth/callback/
     https://your-domain.com/api/v1/google/oauth/callback/
     ```
   - **Copy Client ID and Client Secret**

### Step 3: Configure Environment Variables ⏳

**Time: 2 minutes**

Add to your `.env` file:

```env
GOOGLE_WORKSPACE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_WORKSPACE_CLIENT_SECRET=your-client-secret
GOOGLE_WORKSPACE_REDIRECT_URI=http://localhost:8000/api/v1/google/oauth/callback/
GOOGLE_WORKSPACE_PROJECT_ID=your-google-cloud-project-id
```

### Step 4: Verify Configuration ⏳

**Time: 1 minute**

```bash
python manage.py verify_google_workspace_config
```

This will check:
- ✅ All required settings are present
- ✅ Client ID format is correct
- ✅ Redirect URI format is correct
- ⚠️ Optional settings (warnings only)

### Step 5: Run Migrations ⏳

**Time: 1 minute**

```bash
# Activate virtual environment first
.\venv\Scripts\Activate.ps1  # Windows PowerShell (Primary)
# or
venv\Scripts\activate.bat  # Windows CMD
# or (Linux/Mac)
# source venv/bin/activate

# Install dependencies if not already installed
pip install -r requirements.txt

# Run migrations
python manage.py migrate
```

This creates the `oauth_tokens` table for storing OAuth credentials.

### Step 6: Test OAuth Flow ⏳

**Time: 5-10 minutes**

#### Option A: Using Management Command

```bash
# Check existing token
python manage.py test_google_workspace_oauth --user-id=1 --check-only

# Initiate OAuth flow
python manage.py test_google_workspace_oauth --user-id=1
# Follow the printed instructions
```

#### Option B: Using API Endpoints

1. **Start server:**
   ```bash
   python manage.py runserver
   ```

2. **Get JWT token** (login):
   ```bash
   curl -X POST http://localhost:8000/api/v1/auth/login/ \
     -H "Content-Type: application/json" \
     -d '{"email": "your@email.com", "password": "password"}'
   ```

3. **Initiate OAuth:**
   ```bash
   curl -X GET http://localhost:8000/api/v1/google/oauth/initiate/ \
     -H "Authorization: Bearer YOUR_JWT_TOKEN"
   ```

4. **Visit authorization_url** from response

5. **Complete OAuth** - you'll be redirected

6. **Verify connection:**
   ```bash
   curl -X GET http://localhost:8000/api/v1/google/oauth/check/ \
     -H "Authorization: Bearer YOUR_JWT_TOKEN"
   ```

### Step 7: Test API Endpoints ⏳

**Time: 5-10 minutes**

#### Using Management Command

```bash
# Test all services
python manage.py test_google_workspace_api --user-id=1 --service=all

# Test specific service
python manage.py test_google_workspace_api --user-id=1 --service=gmail
python manage.py test_google_workspace_api --user-id=1 --service=calendar
python manage.py test_google_workspace_api --user-id=1 --service=drive
```

#### Using API Endpoints

```bash
# Send email
curl -X POST http://localhost:8000/api/v1/google/workspace/gmail/send/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "to": "test@example.com",
    "subject": "Test Email",
    "body": "Hello from UrbanHive!"
  }'

# Create calendar event
curl -X POST http://localhost:8000/api/v1/google/workspace/calendar/events/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "summary": "Test Meeting",
    "start": "2024-01-20T10:00:00Z",
    "end": "2024-01-20T11:00:00Z"
  }'

# List Drive files
curl -X GET http://localhost:8000/api/v1/google/workspace/drive/files/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

## Quick Reference

| Task | Command | Time |
|------|---------|------|
| Verify config | `python manage.py verify_google_workspace_config` | 1 min |
| Check OAuth | `python manage.py test_google_workspace_oauth --user-id=1 --check-only` | 1 min |
| Test APIs | `python manage.py test_google_workspace_api --user-id=1 --service=all` | 5 min |
| Run migrations | `python manage.py migrate` | 1 min |

## Troubleshooting

### Common Issues

1. **"API not enabled"**
   - Enable the API in Google Cloud Console
   - Wait 1-2 minutes for propagation

2. **"Redirect URI mismatch"**
   - Check redirect URI matches exactly (including trailing slash)
   - Update in both OAuth client and `.env` file

3. **"Invalid client"**
   - Verify Client ID and Secret in `.env`
   - Check for extra spaces/quotes
   - Regenerate if needed

4. **"Module not found"**
   - Activate virtual environment
   - Install: `pip install -r requirements.txt`

5. **"Token expired"**
   - Re-run OAuth flow
   - System should auto-refresh, but may need re-auth

## Documentation Files

- **Quick Start**: `GOOGLE_WORKSPACE_QUICK_START.md` - Fast setup guide
- **Detailed Setup**: `GOOGLE_WORKSPACE_SETUP.md` - Complete instructions
- **Step-by-Step**: `GOOGLE_WORKSPACE_SETUP_STEPS.md` - Detailed steps
- **API Reference**: `GOOGLE_WORKSPACE_API_REFERENCE.md` - All endpoints
- **Summary**: `GOOGLE_WORKSPACE_INTEGRATION_SUMMARY.md` - What was built

## Support

If you encounter issues:
1. Check the troubleshooting section above
2. Review the detailed setup guides
3. Verify configuration with `verify_google_workspace_config`
4. Check Google Cloud Console for API status
5. Review error logs in Django

## Success Criteria

You'll know setup is complete when:
- ✅ `verify_google_workspace_config` shows no errors
- ✅ OAuth flow completes successfully
- ✅ `test_google_workspace_api` passes all tests
- ✅ You can send emails, create events, etc. via API

## Estimated Total Time

- **Minimum**: 30-40 minutes (if everything goes smoothly)
- **Realistic**: 45-60 minutes (including troubleshooting)

---

**Ready to start?** Begin with Step 1: Enable Google Workspace APIs in Google Cloud Console!














