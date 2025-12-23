# 🚀 Google Workspace Setup - Start Here!

## Quick Setup (30 minutes)

Follow these steps in order:

### 1. Install Dependencies (2 min)
```bash
pip install -r requirements.txt
```

### 2. Enable Google APIs (10 min)

**Option A: Manual (Easiest)**
1. Go to: https://console.cloud.google.com/apis/library
2. Enable these APIs (search, click, enable):
   - Gmail API
   - Google Calendar API
   - Google Drive API
   - Google Docs API
   - Google Sheets API
   - People API
   - Tasks API
   - Google Chat API
   - Admin SDK API

**Option B: Automated (If gcloud CLI installed)**
```bash
# Windows
powershell -ExecutionPolicy Bypass -File enable_google_apis.ps1

# Linux/Mac
bash enable_google_apis.sh
```

### 3. Create OAuth Credentials (10 min)

1. **OAuth Consent Screen:**
   - Go to: https://console.cloud.google.com/apis/credentials/consent
   - Choose: Internal (Workspace) or External (Gmail)
   - Fill in app details
   - Add scopes (select all Google Workspace scopes)
   - Save

2. **Create OAuth Client:**
   - Go to: https://console.cloud.google.com/apis/credentials
   - Click: **+ CREATE CREDENTIALS** > **OAuth client ID**
   - Type: **Web application**
   - Redirect URI: `http://localhost:8000/api/v1/google/oauth/callback/`
   - **Copy Client ID and Secret**

### 4. Update .env File (2 min)

Edit `integration_layer/.env`:

```env
GOOGLE_WORKSPACE_CLIENT_ID=paste-your-client-id-here
GOOGLE_WORKSPACE_CLIENT_SECRET=paste-your-secret-here
GOOGLE_WORKSPACE_REDIRECT_URI=http://localhost:8000/api/v1/google/oauth/callback/
GOOGLE_WORKSPACE_PROJECT_ID=your-project-id
```

### 5. Run Migrations (1 min)
```bash
python manage.py migrate
```

### 6. Verify Setup (1 min)
```bash
python manage.py verify_google_workspace_config
```

### 7. Test OAuth (5 min)
```bash
python manage.py test_google_workspace_oauth --user-id=1
# Follow the instructions
```

### 8. Test APIs (5 min)
```bash
python manage.py test_google_workspace_api --user-id=1 --service=all
```

## ✅ Done!

Your Google Workspace integration is now ready to use!

## 📚 Need Help?

- **Detailed Setup**: `GOOGLE_WORKSPACE_SETUP.md`
- **OAuth Guide**: `OAUTH_SETUP_GUIDE.md`
- **API Reference**: `GOOGLE_WORKSPACE_API_REFERENCE.md`















