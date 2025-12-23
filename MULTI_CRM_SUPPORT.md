# Multi-CRM Support - Implementation Summary

## Overview

The UrbanHive integration layer now supports **multiple CRM systems** through a flexible, pluggable connector architecture. You can use Zoho CRM, HubSpot, or any other CRM simultaneously.

## Key Features

✅ **Multiple CRM Support**: Use Zoho CRM, HubSpot, or both at the same time  
✅ **Pluggable Architecture**: Easy to add new CRM connectors  
✅ **Unified Interface**: All CRMs use the same API  
✅ **Automatic Sync**: Leads sync to all enabled CRMs automatically  
✅ **Webhook Support**: Inbound updates from all CRMs  
✅ **Status Mapping**: Automatic mapping between CRM statuses and UrbanHive lead status  

## Architecture

### Base Connector Pattern

```
CRMConnectorBase (Abstract)
    ├── ZohoCRMConnector
    ├── HubSpotCRMConnector
    └── [Your Custom CRM Connector]
```

All connectors implement the same interface:
- `sync_lead(lead)` - Main sync method
- `create_contact(lead)` - Create new contact
- `update_contact(lead, external_id)` - Update existing contact
- `find_contact_by_email(email)` - Find contact by email

### Connector Registry

The `ConnectorRegistry` class manages all CRM connectors:

```python
from connectors.registry import ConnectorRegistry

# Get specific CRM connector
zoho_connector = ConnectorRegistry.get_crm_connector("zoho_crm")
hubspot_connector = ConnectorRegistry.get_crm_connector("hubspot")

# Get all enabled CRM connectors
all_connectors = ConnectorRegistry.get_all_crm_connectors()
```

## Configuration

### Enable CRMs

In `integration_layer/config/settings.py` or environment variables:

```python
# Enable specific CRMs
ENABLED_CRM_PROVIDERS = ["zoho_crm", "hubspot"]

# Or via environment variable
ENABLED_CRM_PROVIDERS=zoho_crm,hubspot

# Empty list = enable all registered connectors
ENABLED_CRM_PROVIDERS = []
```

### Zoho CRM Setup

1. **OAuth Configuration**:
```python
ZOHO_CRM_API_URL = "https://www.zohoapis.com/crm/v2"
ZOHO_CLIENT_ID = "your-client-id"
ZOHO_CLIENT_SECRET = "your-client-secret"
WEBHOOK_SECRET_ZOHO = "your-webhook-secret"
```

2. **Store OAuth Token**: Use admin interface or OAuth flow to store encrypted token

### HubSpot Setup

1. **API Key or OAuth**:
```python
# Option 1: API Key (simpler)
HUBSPOT_API_KEY = "your-api-key"

# Option 2: OAuth (recommended)
# Store OAuth token via admin interface
WEBHOOK_SECRET_HUBSPOT = "your-webhook-secret"
```

2. **Configure Webhook in HubSpot**:
   - URL: `https://api.urbanhive.com/api/v1/webhooks/hubspot/`
   - Events: `contact.creation`, `contact.propertyChange`

## Usage

### Automatic Sync

When a lead is created, it automatically syncs to **all enabled CRMs**:

```python
# Lead creation automatically triggers sync to all CRMs
from queue.tasks import sync_lead_to_crm_task

sync_lead_to_crm_task.delay(lead_id)  # Syncs to all enabled CRMs
```

### Manual Sync

```python
from connectors.registry import ConnectorRegistry

lead = Lead.objects.get(id=lead_id)

# Sync to all enabled CRMs
connectors = ConnectorRegistry.get_all_crm_connectors()
for connector in connectors:
    connector.sync_lead(lead)

# Or sync to specific CRM
zoho = ConnectorRegistry.get_crm_connector("zoho_crm")
if zoho:
    zoho.sync_lead(lead)
```

## Status Mapping

Each CRM has different status values. Connectors handle automatic mapping:

### Zoho CRM
- Uses `Lead_Status` field directly
- Values: `new`, `contacted`, `qualified`, `converted`, `unqualified`

### HubSpot
- Uses `lifecyclestage` property
- Values: `lead`, `marketingqualifiedlead`, `customer`
- **Automatic Mapping**:
  - `lead` → `new`
  - `marketingqualifiedlead` → `qualified`
  - `customer` → `converted`

## Webhooks

### Zoho Webhook
- Endpoint: `/api/v1/webhooks/zoho/`
- Signature: `X-Signature` header (HMAC SHA256)
- Idempotency: `X-Idempotency-Key` header

### HubSpot Webhook
- Endpoint: `/api/v1/webhooks/hubspot/`
- Signature: `X-HubSpot-Signature-V3` header
- Events: `contact.creation`, `contact.propertyChange`

## Adding a New CRM

See `integration_layer/CRM_INTEGRATION_GUIDE.md` for detailed instructions.

Quick steps:
1. Create connector class extending `CRMConnectorBase`
2. Implement required methods
3. Register in `connectors/registry.py`
4. Add OAuth provider to `OAuthProvider` enum
5. Configure in settings

## Benefits

1. **Flexibility**: Switch between CRMs or use multiple simultaneously
2. **Vendor Independence**: Not locked into a single CRM
3. **Easy Extension**: Add new CRMs without changing core code
4. **Unified API**: Same interface for all CRMs
5. **Automatic Mapping**: Status values automatically mapped between systems

## Examples

### Use Both Zoho and HubSpot

```python
# In settings.py
ENABLED_CRM_PROVIDERS = ["zoho_crm", "hubspot"]

# When lead is created, it syncs to both automatically
```

### Switch from Zoho to HubSpot

```python
# In settings.py
ENABLED_CRM_PROVIDERS = ["hubspot"]  # Disable Zoho, enable HubSpot only
```

### Add Custom CRM

```python
# 1. Create connector
class SalesforceCRMConnector(CRMConnectorBase):
    # Implement methods
    pass

# 2. Register
ConnectorRegistry.register_crm("salesforce", SalesforceCRMConnector)

# 3. Enable
ENABLED_CRM_PROVIDERS = ["zoho_crm", "hubspot", "salesforce"]
```

## Files Changed

- `connectors/base.py` - Abstract base classes
- `connectors/registry.py` - Connector registry
- `connectors/zoho/crm.py` - Refactored to use base class
- `connectors/hubspot/` - New HubSpot connector
- `queue/tasks.py` - Updated to support multiple CRMs
- `api/v1/leads/views.py` - Syncs to all enabled CRMs
- `api/webhooks/` - Added HubSpot webhook receiver
- `config/settings.py` - Added CRM configuration options

## Documentation

- **CRM Integration Guide**: `integration_layer/CRM_INTEGRATION_GUIDE.md`
- **Architecture**: `INTEGRATION_ARCHITECTURE.md`
- **Implementation Summary**: `IMPLEMENTATION_SUMMARY.md`















