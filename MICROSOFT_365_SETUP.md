# Microsoft 365 Integration Setup Guide

## Overview

This guide explains how to set up Microsoft 365 integration for UrbanHive. The integration provides access to all Microsoft 365 tools and services via Microsoft Graph API.

## Prerequisites

1. Microsoft 365 subscription (Business or Enterprise plan)
2. Azure AD (Entra ID) application registration
3. Admin access to configure OAuth permissions

## Step 1: Register Application in Azure AD

1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to **Azure Active Directory** > **App registrations**
3. Click **New registration**
4. Configure:
   - **Name**: UrbanHive Microsoft 365 Integration
   - **Supported account types**: 
     - Accounts in any organizational directory and personal Microsoft accounts (for multi-tenant)
     - Or Single tenant (for organization-only)
   - **Redirect URI**: 
     - Type: **Web**
     - URI: `http://localhost:8000/api/v1/microsoft365/oauth/callback/` (for development)
     - Production: `https://your-domain.com/api/v1/microsoft365/oauth/callback/`
5. Click **Register**
6. **Copy the Application (client) ID** - you'll need this for configuration

## Step 2: Create Client Secret

1. In your app registration, go to **Certificates & secrets**
2. Click **New client secret**
3. Add description: "UrbanHive Integration Secret"
4. Set expiration (recommended: 24 months)
5. Click **Add**
6. **Copy the secret value immediately** - it won't be shown again

## Step 3: Configure API Permissions

1. In your app registration, go to **API permissions**
2. Click **Add a permission**
3. Select **Microsoft Graph**
4. Select **Delegated permissions** (for user context) or **Application permissions** (for app-only)

### Required Delegated Permissions:

**Files and Folders:**
- `Files.ReadWrite.All` - Read and write all files
- `Files.ReadWrite` - Read and write user files

**Mail:**
- `Mail.ReadWrite` - Read and write mail
- `Mail.Send` - Send mail

**Calendar:**
- `Calendars.ReadWrite` - Read and write calendars

**Teams:**
- `Chat.ReadWrite` - Read and write chats
- `ChannelMessage.ReadWrite.All` - Read and write channel messages
- `OnlineMeetings.ReadWrite` - Read and write online meetings

**OneNote:**
- `Notes.ReadWrite.All` - Read and write all notes
- `Notes.ReadWrite` - Read and write user notes

**SharePoint:**
- `Sites.ReadWrite.All` - Read and write all sites

**Power Platform:**
- `https://graph.microsoft.com/.default` - Application permissions (for Power Apps/Automate)

**Security:**
- `SecurityEvents.ReadWrite.All` - Read and write security events
- `SecurityEvents.Read.All` - Read security events

**User Management:**
- `User.ReadWrite.All` - Read and write all users
- `Directory.ReadWrite.All` - Read and write directory data

**Offline Access:**
- `offline_access` - Maintain access to data (for refresh tokens)

5. Click **Add permissions**
6. **Important**: If using admin-consent required permissions, click **Grant admin consent for [Your Organization]**

## Step 4: Configure Environment Variables

Add to your `.env` file (or `integration_layer/.env`):

```env
# Microsoft 365 Configuration
MICROSOFT_365_CLIENT_ID=your-application-client-id
MICROSOFT_365_CLIENT_SECRET=your-client-secret-value
MICROSOFT_365_REDIRECT_URI=http://localhost:8000/api/v1/microsoft365/oauth/callback/
MICROSOFT_365_TENANT_ID=common  # Use "common" for multi-tenant, or specific tenant ID
```

**For Production:**
```env
MICROSOFT_365_REDIRECT_URI=https://your-domain.com/api/v1/microsoft365/oauth/callback/
```

## Step 5: Database Migration

Run database migrations to ensure OAuth token tables are created:

```bash
cd integration_layer
python manage.py migrate
```

This will create the `oauth_tokens` table if it doesn't exist.

## Step 6: Test OAuth Flow

### Initiate OAuth

1. Make an authenticated request to:
   ```
   GET /api/v1/microsoft365/oauth/initiate/
   ```

2. You'll receive an `authorization_url` in the response

3. Open the URL in a browser and sign in with your Microsoft 365 account

4. Grant the requested permissions

5. You'll be redirected to the callback URL with an authorization code

### Check Connection

```bash
GET /api/v1/microsoft365/oauth/check/
```

This will verify if Microsoft 365 is connected and return user information.

## Step 7: Verify Integration

### Test Word Document Creation

```bash
POST /api/v1/microsoft365/word/documents/
Content-Type: application/json

{
  "name": "Test Document",
  "content": "Hello from UrbanHive!"
}
```

### Test Email Sending

```bash
POST /api/v1/microsoft365/outlook/send-email/
Content-Type: application/json

{
  "to_recipients": ["recipient@example.com"],
  "subject": "Test Email",
  "body": "This is a test email from UrbanHive",
  "body_type": "HTML"
}
```

### Test Teams Message

```bash
POST /api/v1/microsoft365/teams/{team_id}/channels/{channel_id}/messages/
Content-Type: application/json

{
  "content": "Hello from UrbanHive!"
}
```

## Available API Endpoints

### OAuth Authentication
- `GET /api/v1/microsoft365/oauth/initiate/` - Start OAuth flow
- `GET /api/v1/microsoft365/oauth/callback/` - OAuth callback
- `GET /api/v1/microsoft365/oauth/check/` - Check connection status
- `POST /api/v1/microsoft365/oauth/disconnect/` - Disconnect Microsoft 365

### Core Productivity
- `GET/POST /api/v1/microsoft365/word/documents/` - Word documents
- `GET/POST /api/v1/microsoft365/excel/workbooks/` - Excel workbooks
- `POST /api/v1/microsoft365/outlook/send-email/` - Send email
- `GET /api/v1/microsoft365/outlook/messages/` - Get messages

### Collaboration
- `GET /api/v1/microsoft365/teams/` - Get Teams
- `GET /api/v1/microsoft365/teams/{team_id}/channels/` - Get channels
- `POST /api/v1/microsoft365/teams/{team_id}/channels/{channel_id}/messages/` - Send message
- `GET /api/v1/microsoft365/onedrive/items/` - OneDrive items
- `GET /api/v1/microsoft365/sharepoint/sites/` - SharePoint sites
- `GET /api/v1/microsoft365/sharepoint/sites/{site_id}/lists/` - SharePoint lists

### Power Platform
- `GET /api/v1/microsoft365/power-apps/` - Power Apps
- `GET /api/v1/microsoft365/power-automate/flows/` - Power Automate flows
- `GET /api/v1/microsoft365/power-bi/reports/` - Power BI reports

### Security
- `GET /api/v1/microsoft365/security/alerts/` - Security alerts
- `GET /api/v1/microsoft365/entra-id/users/` - Users
- `GET /api/v1/microsoft365/intune/devices/` - Managed devices

## Supported Services

### Core Productivity Apps
✅ Word, Excel, PowerPoint, Outlook, OneNote

### Collaboration
✅ Teams, Exchange, OneDrive, SharePoint

### Work Management
✅ Loop, Bookings, Lists, Forms, Stream

### Power Platform
✅ Power Apps, Power Automate, Power BI

### Security & Compliance
✅ Defender, Purview, Entra ID, Intune

### Employee Experience
✅ Viva Engage, Clipchamp

## Troubleshooting

### "Invalid client" error
- Verify `MICROSOFT_365_CLIENT_ID` is correct
- Check that the application is registered in Azure AD

### "Invalid redirect URI" error
- Ensure the redirect URI in Azure AD matches exactly with `MICROSOFT_365_REDIRECT_URI`
- Check for trailing slashes and protocol (http vs https)

### "Insufficient privileges" error
- Verify API permissions are granted in Azure AD
- Check if admin consent is required and has been granted
- Ensure the user has necessary permissions in Microsoft 365

### Token expiration
- The system automatically refreshes tokens using refresh tokens
- If refresh fails, user needs to re-authenticate

### Rate limiting
- Microsoft Graph API has rate limits
- The connector automatically handles rate limiting with retry logic
- For high-volume operations, consider implementing request throttling

## Security Best Practices

1. **Store secrets securely** - Never commit secrets to version control
2. **Use environment variables** - Store credentials in `.env` files (not committed)
3. **Rotate secrets regularly** - Update client secrets periodically
4. **Limit permissions** - Only request permissions you actually need
5. **Use application permissions** - For service-to-service calls, use application permissions instead of delegated
6. **Monitor access** - Review sign-in logs and audit logs regularly
7. **Enable MFA** - Require multi-factor authentication for admin accounts

## Additional Resources

- [Microsoft Graph API Documentation](https://docs.microsoft.com/en-us/graph/overview)
- [Microsoft Graph Explorer](https://developer.microsoft.com/en-us/graph/graph-explorer)
- [Azure AD App Registration Guide](https://docs.microsoft.com/en-us/azure/active-directory/develop/quickstart-register-app)
- [Microsoft 365 Developer Documentation](https://docs.microsoft.com/en-us/office/developer-program/)

## Support

For issues or questions:
1. Check the troubleshooting section above
2. Review Microsoft Graph API documentation
3. Check application logs in `logs/django.log`
4. Verify OAuth token status in the database

---

**Last Updated:** 2024















