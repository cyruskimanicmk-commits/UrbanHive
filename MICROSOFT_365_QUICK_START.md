# Microsoft 365 Integration - Quick Start Guide

This guide provides a fast-track setup for Microsoft 365 integration. Follow these steps in order.

## 🚀 Quick Setup (5 Steps)

### Step 1: Register Application in Azure AD (5-10 minutes)

**Option A: Follow Detailed Guide**
- Open `AZURE_AD_REGISTRATION_GUIDE.md` for step-by-step instructions with screenshots

**Option B: Quick Steps**
1. Go to [Azure Portal](https://portal.azure.com) → **Azure Active Directory** → **App registrations**
2. Click **+ New registration**
3. Enter:
   - **Name**: `UrbanHive Microsoft 365 Integration`
   - **Redirect URI**: `http://localhost:8000/api/v1/microsoft365/oauth/callback/` (Web)
   - **Supported account types**: Choose based on your needs
4. Click **Register**
5. Copy **Application (client) ID**
6. Go to **Certificates & secrets** → **+ New client secret**
7. Copy the **Value** (secret) immediately
8. Go to **API permissions** → **+ Add a permission** → **Microsoft Graph** → **Delegated permissions**
9. Add required permissions (see `AZURE_AD_REGISTRATION_GUIDE.md` for full list)
10. Click **Grant admin consent**

### Step 2: Configure OAuth Credentials (2 minutes)

**Run the setup script:**
```bash
python setup_microsoft_365.py
```

This interactive script will:
- Check for existing configuration
- Prompt you to enter:
  - Client ID
  - Client Secret
  - Redirect URI
  - Tenant ID
- Save configuration to `.env` file

**Or manually edit `.env`:**
```env
MICROSOFT_365_CLIENT_ID=your-client-id-here
MICROSOFT_365_CLIENT_SECRET=your-secret-here
MICROSOFT_365_REDIRECT_URI=http://localhost:8000/api/v1/microsoft365/oauth/callback/
MICROSOFT_365_TENANT_ID=common
```

### Step 3: Grant Required API Permissions (2-3 minutes)

If you haven't already done this in Step 1:

1. In Azure Portal → Your App Registration → **API permissions**
2. Add these permissions (Delegated):
   - `Files.ReadWrite.All`
   - `Mail.ReadWrite`, `Mail.Send`
   - `Calendars.ReadWrite`
   - `Chat.ReadWrite`, `ChannelMessage.ReadWrite.All`
   - `Notes.ReadWrite.All`
   - `Sites.ReadWrite.All`
   - `User.ReadWrite.All`
   - `SecurityEvents.ReadWrite.All`
   - `offline_access`
3. Click **Grant admin consent for [Your Organization]**

### Step 4: Test OAuth Flow (3-5 minutes)

**Option A: Use Test Script**
```bash
python test_microsoft_365_oauth.py
```

This will:
- Verify configuration
- Generate OAuth URL
- Guide you through authentication
- Test token exchange
- Test Graph API call

**Option B: Use Django Management Command**
```bash
cd integration_layer
python manage.py test_microsoft365_oauth
```

**Option C: Test via API**

1. Start Django server:
   ```bash
   cd integration_layer
   python manage.py runserver
   ```

2. Get JWT token (login first):
   ```bash
   curl -X POST http://localhost:8000/api/v1/auth/login/ \
     -H "Content-Type: application/json" \
     -d '{"email": "your@email.com", "password": "yourpassword"}'
   ```

3. Initiate OAuth:
   ```bash
   curl -X GET http://localhost:8000/api/v1/microsoft365/oauth/initiate/ \
     -H "Authorization: Bearer YOUR_JWT_TOKEN"
   ```

4. Open the `authorization_url` from response in browser

5. Sign in and grant permissions

6. Check connection:
   ```bash
   curl -X GET http://localhost:8000/api/v1/microsoft365/oauth/check/ \
     -H "Authorization: Bearer YOUR_JWT_TOKEN"
   ```

### Step 5: Verify Integration (1 minute)

Test a simple API call:

```bash
# Send an email
curl -X POST http://localhost:8000/api/v1/microsoft365/outlook/send-email/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "to_recipients": ["test@example.com"],
    "subject": "Test Email",
    "body": "Hello from UrbanHive!",
    "body_type": "HTML"
  }'
```

## 📋 Checklist

Use this checklist to ensure everything is set up:

- [ ] Application registered in Azure AD
- [ ] Client ID copied
- [ ] Client Secret created and copied
- [ ] Redirect URI configured in Azure AD
- [ ] API permissions added
- [ ] Admin consent granted
- [ ] Environment variables configured (`.env` file)
- [ ] OAuth flow tested successfully
- [ ] Graph API call tested successfully

## 🔧 Troubleshooting

### Common Issues

**"Invalid redirect URI"**
- Ensure redirect URI in Azure AD matches exactly with `MICROSOFT_365_REDIRECT_URI` in `.env`
- Check for trailing slashes and protocol (http vs https)

**"Invalid client secret"**
- Verify secret is correct
- Check if secret expired (create new one if needed)

**"Insufficient privileges"**
- Grant admin consent in Azure AD
- Verify all required permissions are added

**"Token expired"**
- Re-authenticate via OAuth flow
- System should auto-refresh, but may need manual refresh

### Get Help

1. Check `AZURE_AD_REGISTRATION_GUIDE.md` for detailed Azure AD setup
2. Check `MICROSOFT_365_SETUP.md` for comprehensive integration guide
3. Review error messages in application logs
4. Check Microsoft Graph API documentation

## 📚 Documentation Files

- **`AZURE_AD_REGISTRATION_GUIDE.md`** - Detailed Azure AD registration steps
- **`MICROSOFT_365_SETUP.md`** - Comprehensive setup and configuration guide
- **`BUSINESS_LOGIC_REPORT.md`** - System architecture and Microsoft 365 integration details

## 🎯 Next Steps

After setup is complete:

1. ✅ Explore available API endpoints (see `MICROSOFT_365_SETUP.md`)
2. ✅ Integrate Microsoft 365 features into your workflows
3. ✅ Set up automated tasks using Power Automate
4. ✅ Monitor security alerts via Defender
5. ✅ Use Teams for team collaboration
6. ✅ Leverage SharePoint for document management

## 🚨 Security Reminders

- ⚠️ Never commit `.env` file to version control
- ⚠️ Rotate client secrets regularly
- ⚠️ Use least privilege (only request needed permissions)
- ⚠️ Monitor access logs in Azure AD
- ⚠️ Use separate apps for dev/prod environments

---

**Ready to go!** 🎉 Your Microsoft 365 integration is now set up and ready to use.

For detailed information, refer to the comprehensive guides mentioned above.















