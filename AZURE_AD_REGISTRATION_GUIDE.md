# Azure AD Application Registration - Step-by-Step Guide

This guide provides detailed, step-by-step instructions for registering an application in Azure AD for Microsoft 365 integration.

## Prerequisites

- Microsoft 365 subscription (Business or Enterprise)
- Access to [Azure Portal](https://portal.azure.com)
- Admin rights to register applications (or request admin consent)

## Step 1: Access Azure Portal

1. Go to [https://portal.azure.com](https://portal.azure.com)
2. Sign in with your Microsoft 365 admin account
3. If you have multiple directories, select the correct one from the top-right menu

## Step 2: Navigate to App Registrations

1. In the Azure Portal search bar, type **"Azure Active Directory"** or **"Entra ID"**
2. Click on **Azure Active Directory** (or **Microsoft Entra ID**)
3. In the left sidebar, under **Manage**, click **App registrations**
4. Click **+ New registration** button at the top

## Step 3: Register New Application

### Application Details

1. **Name**: Enter `UrbanHive Microsoft 365 Integration`
   - This is a display name for your application

2. **Supported account types**: Choose one:
   - **Accounts in any organizational directory and personal Microsoft accounts** (Recommended for multi-tenant)
     - Use this if you want to support multiple organizations
   - **Accounts in this organizational directory only** (Single tenant)
     - Use this if only your organization will use it

3. **Redirect URI**:
   - **Platform**: Select **Web**
   - **URI**: 
     - For development: `http://localhost:8000/api/v1/microsoft365/oauth/callback/`
     - For production: `https://your-domain.com/api/v1/microsoft365/oauth/callback/`
   - ⚠️ **Important**: The URI must match exactly (including trailing slash) with what you configure in your application

4. Click **Register**

### After Registration

You'll be redirected to the application overview page. **Copy the following values immediately:**

- **Application (client) ID** - You'll need this for `MICROSOFT_365_CLIENT_ID`
- **Directory (tenant) ID** - You'll need this for `MICROSOFT_365_TENANT_ID` (or use "common" for multi-tenant)

## Step 4: Create Client Secret

1. In your app registration, click **Certificates & secrets** in the left sidebar
2. Click **+ New client secret**
3. Fill in:
   - **Description**: `UrbanHive Integration Secret`
   - **Expires**: Choose expiration (recommended: 24 months)
4. Click **Add**
5. **⚠️ CRITICAL**: Copy the **Value** immediately - it will only be shown once!
   - This is your `MICROSOFT_365_CLIENT_SECRET`
   - Store it securely (you'll add it to your `.env` file)

## Step 5: Configure API Permissions

1. In your app registration, click **API permissions** in the left sidebar
2. Click **+ Add a permission**
3. Select **Microsoft Graph**
4. Choose **Delegated permissions** (for user context operations)

### Required Permissions

Add the following permissions one by one:

#### Files and Folders
- ✅ `Files.ReadWrite.All` - Read and write all files
- ✅ `Files.ReadWrite` - Read and write user files

#### Mail
- ✅ `Mail.ReadWrite` - Read and write mail
- ✅ `Mail.Send` - Send mail

#### Calendar
- ✅ `Calendars.ReadWrite` - Read and write calendars

#### Teams
- ✅ `Chat.ReadWrite` - Read and write chats
- ✅ `ChannelMessage.ReadWrite.All` - Read and write channel messages
- ✅ `OnlineMeetings.ReadWrite` - Read and write online meetings

#### OneNote
- ✅ `Notes.ReadWrite.All` - Read and write all notes
- ✅ `Notes.ReadWrite` - Read and write user notes

#### SharePoint
- ✅ `Sites.ReadWrite.All` - Read and write all sites

#### User Management
- ✅ `User.ReadWrite.All` - Read and write all users
- ✅ `Directory.ReadWrite.All` - Read and write directory data

#### Security
- ✅ `SecurityEvents.ReadWrite.All` - Read and write security events
- ✅ `SecurityEvents.Read.All` - Read security events

#### Offline Access
- ✅ `offline_access` - Maintain access to data (required for refresh tokens)

### Grant Admin Consent

After adding all permissions:

1. Click **Grant admin consent for [Your Organization]**
2. Confirm by clicking **Yes**
3. You should see green checkmarks (✓) next to all permissions

**Note**: If you don't have admin rights, you'll need to request admin consent. The admin will see a consent request when users first try to authenticate.

## Step 6: Optional - Configure Authentication

1. Click **Authentication** in the left sidebar
2. Under **Platform configurations**, verify your redirect URI is listed
3. Under **Advanced settings**:
   - **Allow public client flows**: No (unless needed)
   - **Supported account types**: Should match what you selected during registration

## Step 7: Optional - Configure Token Configuration

1. Click **Token configuration** in the left sidebar
2. You can add optional claims if needed
3. For most use cases, default configuration is sufficient

## Step 8: Verify Configuration

### Checklist

Before proceeding, verify:

- ✅ Application is registered
- ✅ Client ID is copied
- ✅ Client Secret is created and copied
- ✅ Redirect URI is configured correctly
- ✅ All required API permissions are added
- ✅ Admin consent is granted (if you're an admin)

### Test Registration

You can verify your registration by:

1. Going to **Overview** page
2. Checking that all values are present:
   - Application (client) ID
   - Directory (tenant) ID
   - Redirect URIs

## Step 9: Configure Environment Variables

Now that you have all the values, configure them in your application:

### Option 1: Use Setup Script (Recommended)

```bash
python setup_microsoft_365.py
```

This interactive script will guide you through entering the values.

### Option 2: Manual Configuration

Add to your `.env` file:

```env
MICROSOFT_365_CLIENT_ID=your-application-client-id-here
MICROSOFT_365_CLIENT_SECRET=your-client-secret-value-here
MICROSOFT_365_REDIRECT_URI=http://localhost:8000/api/v1/microsoft365/oauth/callback/
MICROSOFT_365_TENANT_ID=common
```

**For Production:**
```env
MICROSOFT_365_REDIRECT_URI=https://your-domain.com/api/v1/microsoft365/oauth/callback/
```

## Step 10: Test the Integration

### Quick Test

```bash
python test_microsoft_365_oauth.py
```

This will:
1. Verify your configuration
2. Generate an OAuth URL
3. Guide you through the authentication flow
4. Test token exchange
5. Test a Graph API call

### Manual Test via API

1. Start your Django server:
   ```bash
   cd integration_layer
   python manage.py runserver
   ```

2. Initiate OAuth flow:
   ```bash
   curl -X GET http://localhost:8000/api/v1/microsoft365/oauth/initiate/ \
     -H "Authorization: Bearer YOUR_JWT_TOKEN"
   ```

3. Open the `authorization_url` from the response in a browser

4. Sign in and grant permissions

5. Check connection status:
   ```bash
   curl -X GET http://localhost:8000/api/v1/microsoft365/oauth/check/ \
     -H "Authorization: Bearer YOUR_JWT_TOKEN"
   ```

## Troubleshooting

### "AADSTS50011: The redirect URI specified in the request does not match"

**Solution**: 
- Ensure the redirect URI in Azure AD exactly matches `MICROSOFT_365_REDIRECT_URI` in your `.env` file
- Check for trailing slashes, http vs https, and exact path

### "AADSTS7000215: Invalid client secret is provided"

**Solution**:
- Verify `MICROSOFT_365_CLIENT_SECRET` is correct
- Check if the secret has expired
- Create a new secret if needed

### "AADSTS65001: The user or administrator has not consented"

**Solution**:
- Grant admin consent in Azure AD (Step 5 above)
- Or request admin to grant consent

### "Insufficient privileges to complete the operation"

**Solution**:
- Verify all required API permissions are added
- Ensure admin consent is granted
- Check if your account has necessary permissions in Microsoft 365

### "AADSTS700016: Application was not found"

**Solution**:
- Verify `MICROSOFT_365_CLIENT_ID` is correct
- Check that you're using the correct tenant ID
- Ensure the application exists in the Azure AD tenant

## Security Best Practices

1. **Never commit secrets to version control**
   - Use `.env` files (add to `.gitignore`)
   - Use environment variables in production

2. **Rotate secrets regularly**
   - Set expiration dates for client secrets
   - Update secrets before expiration

3. **Use least privilege**
   - Only request permissions you actually need
   - Review permissions periodically

4. **Monitor access**
   - Review sign-in logs in Azure AD
   - Monitor application usage

5. **Use separate apps for dev/prod**
   - Register separate applications for different environments
   - Use different redirect URIs

## Additional Resources

- [Microsoft Identity Platform Documentation](https://docs.microsoft.com/en-us/azure/active-directory/develop/)
- [Microsoft Graph API Reference](https://docs.microsoft.com/en-us/graph/api/overview)
- [OAuth 2.0 Authorization Code Flow](https://docs.microsoft.com/en-us/azure/active-directory/develop/v2-oauth2-auth-code-flow)
- [Azure AD App Registration Best Practices](https://docs.microsoft.com/en-us/azure/active-directory/develop/security-best-practices-for-app-registration)

## Next Steps

After completing registration:

1. ✅ Run `python setup_microsoft_365.py` to configure credentials
2. ✅ Run `python test_microsoft_365_oauth.py` to test the flow
3. ✅ Review `MICROSOFT_365_SETUP.md` for detailed integration guide
4. ✅ Start using Microsoft 365 APIs in your application!

---

**Last Updated:** 2024















