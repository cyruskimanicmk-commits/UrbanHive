# Meta Business Setup Guide

## Prerequisites
- Meta Business Manager access as Business Admin
- Admin 1 and Admin 2 user accounts
- Domain ownership verification (optional but recommended)

## Step 1: Create Business Portfolio

1. Navigate to [Meta Business Manager](https://business.facebook.com/)
2. Click "Create Account" if you don't have a business account
3. Go to "Business Settings" → "Business Portfolios"
4. Click "Create Portfolio"
5. Name: "UrbanHive Real Estate Marketing"
6. Add Admin 1 and Admin 2 as portfolio admins

## Step 2: Create System User

1. In Business Settings → "System Users"
2. Click "Add" to create new system user
3. Name: "UrbanHive Meta Connector"
4. System user role: "Manage ads" (full access)

## Step 3: Generate Access Token

1. For the new system user, click "Generate New Token"
2. Select these permissions:
   - `ads_management` - Create and manage ads
   - `pages_read_engagement` - Read page content and engagement
   - `instagram_basic` - Read Instagram profile info
   - `instagram_content_publish` - Publish Instagram content
   - `business_management` - Manage business assets
   - `pages_show_list` - Access pages list
   - `instagram_manage_insights` - Read Instagram insights
   - `ads_read` - Read ads and campaigns

3. Token expiry: "Never" (long-lived token)
4. Copy the generated token immediately (it won't be shown again)

## Step 4: Assign Assets to System User

### Ad Accounts
1. Go to "Ad Accounts" in Business Manager
2. For each ad account, click "Assign People"
3. Add the system user with "Manage ads" permission

### Facebook Pages
1. Go to "Pages" in Business Manager
2. For each page, click "Settings" → "Page Roles"
3. Add system user as "Editor" or "Advertiser"

### Instagram Business Accounts
1. Go to "Instagram Accounts" in Business Manager
2. For each account, click "Assign"
3. Add system user with appropriate permissions

### Pixels
1. Go to "Data Sources" → "Pixels"
2. For each pixel, click "Settings" → "Assign People"
3. Add system user

### Datasets (for Conversions API)
1. Go to "Data Sources" → "Datasets"
2. Create new dataset for offline conversions
3. Assign system user with "Manage" permission

## Step 5: Verify Permissions

Use Meta's [Graph API Explorer](https://developers.facebook.com/tools/explorer/) to test:

1. Use the system user token
2. Test these endpoints:
   - `GET /me` - Should return system user info
   - `GET /me/adaccounts` - Should list assigned ad accounts
   - `GET /{page_id}` - Should access assigned pages
   - `GET /{instagram_account_id}` - Should access Instagram accounts

## Step 6: Security Best Practices

1. **Never share the token** - Store only in approved vault system
2. **Regular rotation** - Rotate tokens every 60 days
3. **Monitor usage** - Set up alerts for unusual activity
4. **Limit scope** - Only assign necessary assets and permissions
5. **Access reviews** - Quarterly review of assigned assets

## Step 7: Emergency Procedures

### Token Compromise
1. Immediately revoke token in Business Manager
2. Generate new token following steps above
3. Update vault with new token
4. Update MetaTokenRegistry in database
5. Monitor for unauthorized activity

### Asset Removal
1. Remove system user from compromised assets
2. Create new system user if needed
3. Update asset assignments in database

## Common Issues

### Token Not Working
- Check token hasn't expired
- Verify all required permissions are assigned
- Confirm system user has access to specific assets

### Asset Not Accessible
- Check system user is assigned to the asset
- Verify correct asset IDs are used
- Confirm business portfolio ownership

### Rate Limiting
- Meta has strict rate limits (200 calls/hour for Marketing API)
- Implement proper rate limiting in connector
- Use batch operations where possible

## Support Resources

- [Meta Business Manager Help](https://www.facebook.com/business/help)
- [Marketing API Documentation](https://developers.facebook.com/docs/marketing-api/)
- [Conversions API Guide](https://developers.facebook.com/docs/marketing-api/conversions-api/)
- [Graph API Explorer](https://developers.facebook.com/tools/explorer/)
