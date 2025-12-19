# GDPR Data Anonymization Command

This document describes the GDPR-compliant data anonymization management command.

## Overview

The `anonymize_user_data` command anonymizes user data after account deletion, replacing PII (Personally Identifiable Information) fields with hashed placeholders. This ensures GDPR compliance while preserving data relationships for analytics purposes.

## Features

- **Consistent Hashing**: Uses SHA256 with SECRET_KEY as salt for reproducible hashing
- **Comprehensive Coverage**: Anonymizes user accounts, leads, events, consents, and webhook logs
- **Safe Operation**: Includes confirmation prompts, dry-run mode, and transactional safety
- **Relationship Preservation**: Maintains data relationships while removing PII
- **Audit Logging**: Logs all anonymization operations

## Usage

### Basic Usage

```bash
# Anonymize by email
python manage.py anonymize_user_data --email user@example.com

# Anonymize by user ID
python manage.py anonymize_user_data --user-id 123

# Skip confirmation prompt
python manage.py anonymize_user_data --email user@example.com --force

# Dry run (preview without making changes)
python manage.py anonymize_user_data --dry-run --email user@example.com
```

### Command Options

- `--email`: Email address of the user to anonymize
- `--user-id`: ID of the user to anonymize
- `--force`: Skip confirmation prompt (use with caution)
- `--dry-run`: Preview what would be anonymized without making changes

## What Gets Anonymized

### User Account
- **Email**: Replaced with `anon_<hash>@anonymized.local`
- **First Name**: Replaced with `Anon_<hash>`
- **Last Name**: Replaced with `User_<hash>`
- **Account Status**: Set to inactive (`is_active=False`)

### Leads (matching email)
- **Email**: Anonymized consistently with user email
- **Name**: Replaced with anonymized value
- **Phone**: Replaced with `+<hash>` format
- **Notes**: Replaced with `[Anonymized for GDPR compliance]`

### Events (linked to user)
- **IP Address**: Removed (set to NULL)
- **User Agent**: Removed (set to empty string)
- **URL/Path**: Anonymized (user-specific paths removed)
- **Event Properties**: PII fields in JSON anonymized

### Consent Records (linked to user)
- **IP Address**: Removed (set to NULL)
- **User Agent**: Removed (set to empty string)
- **Metadata**: PII fields in JSON anonymized

### Webhook Logs (containing user email)
- **IP Address**: Removed (set to NULL)
- **User Agent**: Removed (set to empty string)
- **Payload**: PII fields in JSON anonymized
- **Error Message**: Email addresses replaced with anonymized versions

## Anonymization Process

1. **Preview**: Shows what will be anonymized (leads, events, consents count)
2. **Confirmation**: Prompts for confirmation (unless `--force` is used)
3. **Transaction**: All changes are wrapped in a database transaction
4. **Execution**: 
   - First: Anonymize related data (needs original email to find records)
   - Second: Anonymize user account (changes email, so done last)
5. **Logging**: Operation logged for audit trail

## Hashing Algorithm

The command uses **SHA256** hashing with the Django `SECRET_KEY` as salt. This ensures:
- **Consistency**: Same input always produces same hash
- **Determinism**: Relationships are preserved across anonymization runs
- **Security**: SECRET_KEY ensures hashing is unique to this installation

### Hash Format Examples

- Email: `anon_a1b2c3d4e5f6g7h8@anonymized.local`
- Name: `Anon_1a2b3c4d`
- Phone: `+phone_5e6f7g8h`

## Safety Features

1. **Confirmation Prompt**: Requires explicit "yes" confirmation
2. **Dry Run Mode**: Preview changes without applying them
3. **Transactional**: All changes in a single transaction (rollback on error)
4. **Logging**: All operations logged for audit purposes
5. **Error Handling**: Comprehensive error handling with rollback

## Example Output

```
================================================================================
GDPR DATA ANONYMIZATION
================================================================================

User: user@example.com (ID: 123)
Name: John Doe

Data to be anonymized:
  - User account: user@example.com
  - Leads with matching email: 5
  - Events: 142
  - Consent records: 3

Are you sure you want to anonymize this user's data? (yes/no): yes

Anonymizing 5 lead(s)...
  [OK] 5 lead(s) anonymized

Anonymizing 142 event(s)...
  [OK] 142 event(s) anonymized

Anonymizing 3 consent record(s)...
  [OK] 3 consent record(s) anonymized

Anonymizing user account...
  [OK] User email: user@example.com → anon_a1b2c3d4e5f6g7h8@anonymized.local
  [OK] User name anonymized

[OK] User data anonymized successfully.
```

## GDPR Compliance

This command helps ensure GDPR Article 17 (Right to Erasure) compliance by:

1. **Removing PII**: All personally identifiable information is replaced with hashed placeholders
2. **Preserving Analytics**: Statistical relationships are maintained for business intelligence
3. **Audit Trail**: All anonymization operations are logged
4. **Comprehensive Coverage**: All related data across the system is anonymized
5. **Account Deactivation**: User account is marked inactive

## Important Notes

⚠️ **Warning**: This operation is **irreversible**. Once anonymized, the original data cannot be recovered.

⚠️ **Best Practice**: Always use `--dry-run` first to preview changes.

⚠️ **Production**: Consider backing up data before running in production.

## Related Commands

- `python manage.py check_data_quality`: Check for data quality issues
- `python manage.py sync_to_bigquery`: Export data to data warehouse

## Technical Details

### Dependencies
- Django (core)
- Standard library: `hashlib`, `json`, `logging`

### Database Impact
- Updates multiple tables: `accounts_customuser`, `leads_lead`, `analytics_event`, `consent_consent`, `leads_webhooklog`
- Uses database transactions for atomicity
- Indexed fields ensure fast lookups

### Performance
- Processes records in batches
- Uses efficient database queries with `select_related` and `filter`
- Transaction wrapping ensures fast rollback if needed

## Troubleshooting

### "User not found"
- Verify the email/user ID is correct
- Check if user has been deleted or already anonymized

### Transaction Errors
- Check database connection
- Verify sufficient database permissions
- Check for foreign key constraints

### Hashing Inconsistencies
- Ensure `SECRET_KEY` hasn't changed (hashing uses it as salt)
- Verify no data was manually modified between runs

## Support

For issues or questions, refer to:
- Django management command documentation
- GDPR compliance documentation
- Data privacy policy

