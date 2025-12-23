# CRM Integration Guide

## Overview

The UrbanHive integration layer supports multiple CRM systems through a pluggable connector architecture. This guide explains how to use and extend CRM integrations.

## Supported CRMs

### Currently Supported
- **Zoho CRM**: Full support for contacts, webhooks, OAuth
- **HubSpot**: Full support for contacts, webhooks, OAuth/API key

### Architecture

The system uses an abstract base class pattern:

```
CRMConnectorBase (abstract)
    ├── ZohoCRMConnector
    └── HubSpotCRMConnector
```

All connectors implement the same interface, making it easy to:
- Switch between CRMs
- Use multiple CRMs simultaneously
- Add new CRM connectors

## Configuration

### Enable CRMs

In `settings.py` or environment variables:

```python
# Enable specific CRMs (empty list = enable all)
ENABLED_CRM_PROVIDERS = ["zoho_crm", "hubspot"]

# Or via environment variable
ENABLED_CRM_PROVIDERS=zoho_crm,hubspot
```

### Zoho CRM Setup

1. **OAuth Configuration**:
```python
# In settings.py
ZOHO_CRM_API_URL = "https://www.zohoapis.com/crm/v2"
ZOHO_CLIENT_ID = "your-client-id"
ZOHO_CLIENT_SECRET = "your-client-secret"
```

2. **Webhook Secret**:
```python
WEBHOOK_SECRET_ZOHO = "your-webhook-secret"
```

3. **OAuth Token Storage**:
   - Store OAuth tokens via admin interface or OAuth flow
   - Tokens are encrypted at rest

### HubSpot Setup

1. **API Key or OAuth**:
```python
# Option 1: API Key (simpler, for private apps)
HUBSPOT_API_KEY = "your-api-key"

# Option 2: OAuth (recommended for production)
# Store OAuth token via admin interface
```

2. **Webhook Secret**:
```python
WEBHOOK_SECRET_HUBSPOT = "your-webhook-secret"
```

3. **Configure Webhook in HubSpot**:
   - Go to HubSpot Settings > Integrations > Webhooks
   - Create webhook pointing to: `https://api.urbanhive.com/api/v1/webhooks/hubspot/`
   - Subscribe to: `contact.creation`, `contact.propertyChange`

## Usage

### Sync Lead to CRM

```python
from connectors.registry import ConnectorRegistry

# Sync to specific CRM
connector = ConnectorRegistry.get_crm_connector("zoho_crm")
if connector:
    connector.sync_lead(lead)

# Sync to all enabled CRMs
connectors = ConnectorRegistry.get_all_crm_connectors()
for connector in connectors:
    connector.sync_lead(lead)
```

### Using Celery Tasks

```python
from integration_queue.tasks import sync_lead_to_crm_task

# Sync to all enabled CRMs
sync_lead_to_crm_task.delay(lead_id)

# Sync to specific CRM
sync_lead_to_crm_task.delay(lead_id, provider_name="zoho_crm")
```

### Lead Status Mapping

Each CRM has different status/lifecycle stage values. The connectors handle mapping:

**Zoho CRM:**
- Uses `Lead_Status` field directly
- Values: `new`, `contacted`, `qualified`, `converted`, `unqualified`

**HubSpot:**
- Uses `lifecyclestage` property
- Values: `lead`, `marketingqualifiedlead`, `customer`
- Automatically mapped to UrbanHive lead status

## Adding a New CRM Connector

### Step 1: Create Connector Class

```python
# connectors/salesforce/crm.py
from connectors.base import CRMConnectorBase
from typing import Dict, Any, Optional

class SalesforceCRMConnector(CRMConnectorBase):
    def __init__(self):
        super().__init__("salesforce")
        self.api_url = self._get_api_url()
    
    def _get_access_token(self) -> str:
        # Implement OAuth token retrieval
        pass
    
    def _get_api_url(self) -> str:
        return "https://your-instance.salesforce.com/services/data/v57.0"
    
    def _get_auth_headers(self) -> Dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
    
    def _lead_to_crm_format(self, lead: Lead) -> Dict[str, Any]:
        # Convert Lead to Salesforce format
        return {
            "Email": lead.email,
            "FirstName": lead.first_name,
            "LastName": lead.last_name,
            # ... other fields
        }
    
    def _crm_to_lead_format(self, crm_data: Dict[str, Any]) -> Dict[str, Any]:
        # Convert Salesforce format to Lead format
        pass
    
    def create_contact(self, lead: Lead) -> Optional[str]:
        # Implement contact creation
        pass
    
    def update_contact(self, lead: Lead, external_id: str) -> bool:
        # Implement contact update
        pass
    
    def find_contact_by_email(self, email: str) -> Optional[str]:
        # Implement email search
        pass
```

### Step 2: Register Connector

```python
# connectors/registry.py
from connectors.salesforce.crm import SalesforceCRMConnector

ConnectorRegistry.register_crm("salesforce", SalesforceCRMConnector)
```

### Step 3: Add OAuth Provider

```python
# core/models/oauth.py
class OAuthProvider(models.TextChoices):
    # ... existing providers
    SALESFORCE = "salesforce", "Salesforce"
```

### Step 4: Configure Settings

```python
# config/settings.py
SALESFORCE_API_URL = "https://your-instance.salesforce.com"
ENABLED_CRM_PROVIDERS = ["zoho_crm", "hubspot", "salesforce"]
```

## Webhook Integration

### Zoho Webhooks

1. Configure webhook in Zoho CRM
2. Set webhook URL: `https://api.urbanhive.com/api/v1/webhooks/zoho/`
3. Include signature header: `X-Signature`
4. Include idempotency key: `X-Idempotency-Key`

### HubSpot Webhooks

1. Configure webhook in HubSpot
2. Set webhook URL: `https://api.urbanhive.com/api/v1/webhooks/hubspot/`
3. Subscribe to events: `contact.creation`, `contact.propertyChange`
4. HubSpot includes signature in `X-HubSpot-Signature-V3` header

## Best Practices

1. **Use Multiple CRMs**: Enable multiple CRMs to sync leads to all systems simultaneously
2. **OAuth Tokens**: Store OAuth tokens securely (encrypted at rest)
3. **Error Handling**: Connectors handle errors gracefully and log sync failures
4. **Idempotency**: Webhooks use idempotency keys to prevent duplicate processing
5. **Status Mapping**: Each CRM may have different status values - connectors handle mapping

## Troubleshooting

### Connector Not Found

- Check `ENABLED_CRM_PROVIDERS` setting
- Verify connector is registered in `connectors/registry.py`
- Check import errors in logs

### OAuth Token Expired

- Implement token refresh logic in connector
- Or manually refresh via admin interface
- Check token expiration in `OAuthToken` model

### Sync Failures

- Check connector logs for error messages
- Verify API credentials
- Check rate limits on CRM API
- Review `lead.sync_errors` field for details

## Testing

```python
# Test connector
from connectors.registry import ConnectorRegistry

connector = ConnectorRegistry.get_crm_connector("zoho_crm")
if connector:
    # Test sync
    lead = Lead.objects.get(email="test@example.com")
    success = connector.sync_lead(lead)
    print(f"Sync success: {success}")
```





