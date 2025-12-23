# AI Integration Setup Guide

This guide will help you set up the AI integration ecosystem for UrbanHive.

## Prerequisites

1. Django 4.2.7 or higher
2. Python 3.10 or higher
3. PostgreSQL database
4. Redis (for caching and rate limiting)
5. API keys for AI providers you want to use

## Installation

### 1. Install Required Packages

Add these packages to your `requirements.txt`:

```txt
# AI Provider SDKs
openai>=1.0.0
anthropic>=0.18.0
google-generativeai>=0.3.0
azure-openai>=1.0.0
requests>=2.31.0

# Encryption for API keys
django-encrypted-model-fields>=0.8.0

# Additional dependencies (if not already installed)
djangorestframework>=3.14.0
```

Install packages:

```bash
pip install -r requirements.txt
```

### 2. Add to Django Settings

Add `ai_integration` to your `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    # ... other apps
    'ai_integration',
]
```

### 3. Run Migrations

```bash
python manage.py makemigrations ai_integration
python manage.py migrate ai_integration
```

### 4. Create Django Permissions

Run this management command to create permissions:

```bash
python manage.py create_ai_permissions
```

Or manually create permissions in Django admin or via shell:

```python
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from ai_integration.models import AIConfiguration

content_type = ContentType.objects.get_for_model(AIConfiguration)

permissions = [
    ('use_ai', 'Can use AI features'),
    ('use_chatgpt', 'Can use ChatGPT'),
    ('use_claude', 'Can use Claude'),
    ('use_gemini', 'Can use Gemini'),
    ('use_copilot', 'Can use Microsoft Copilot'),
    ('use_matlab', 'Can use MATLAB Copilot'),
    ('use_albert', 'Can use Albert AI'),
    ('execute_workflow', 'Can execute AI workflows'),
    ('create_workflow', 'Can create AI workflows'),
    ('view_workflow', 'Can view AI workflows'),
    ('view_audit', 'Can view own AI audit logs'),
    ('view_audit_all', 'Can view all AI audit logs'),
    ('manage_audit', 'Can manage AI audit logs'),
    ('manage_config', 'Can manage AI configuration'),
]

for codename, name in permissions:
    Permission.objects.get_or_create(
        codename=codename,
        name=name,
        content_type=content_type
    )
```

### 5. Configure AI Providers

#### OpenAI (ChatGPT)

1. Get API key from https://platform.openai.com/api-keys
2. In Django admin, create `AIConfiguration`:
   - Provider: OpenAI (ChatGPT)
   - API Key: Your OpenAI API key
   - Default Model: `gpt-3.5-turbo` or `gpt-4`
   - Max Tokens: 2000
   - Temperature: 0.7

#### Anthropic (Claude)

1. Get API key from https://console.anthropic.com/
2. Create `AIConfiguration`:
   - Provider: Anthropic (Claude)
   - API Key: Your Anthropic API key
   - Default Model: `claude-3-sonnet-20240229`
   - Max Tokens: 2000
   - Temperature: 0.7

#### Google (Gemini)

1. Get API key from https://makersuite.google.com/app/apikey
2. Create `AIConfiguration`:
   - Provider: Google (Gemini)
   - API Key: Your Google API key
   - Default Model: `gemini-pro`
   - Max Tokens: 2000
   - Temperature: 0.7

#### Microsoft (Copilot)

1. Set up Azure OpenAI service
2. Get API key and endpoint from Azure portal
3. Create `AIConfiguration`:
   - Provider: Microsoft (Copilot)
   - API Key: Your Azure OpenAI API key
   - API Endpoint: Your Azure OpenAI endpoint (e.g., `https://your-resource.openai.azure.com/`)
   - Default Model: Your deployment name (e.g., `gpt-4`)
   - Max Tokens: 2000
   - Temperature: 0.7

#### MATLAB Copilot

1. Get API key from MathWorks
2. Create `AIConfiguration`:
   - Provider: MathWorks (MATLAB Copilot)
   - API Key: Your MATLAB Copilot API key
   - API Endpoint: `https://api.mathworks.com/copilot/v1` (or your custom endpoint)
   - Default Model: `matlab-copilot-standard`

#### Albert AI

1. Get API key from Albert AI
2. Create `AIConfiguration`:
   - Provider: Albert AI
   - API Key: Your Albert AI API key
   - API Endpoint: `https://api.albert.ai/v1` (or your custom endpoint)
   - Default Model: `albert-property-analyst`

### 6. Add URL Configuration

Add to your main `urls.py`:

```python
urlpatterns = [
    # ... other patterns
    path('api/v1/ai/', include('ai_integration.urls')),
]
```

### 7. Configure User Roles

Assign permissions to user roles:

```python
from django.contrib.auth.models import Group, Permission

# AI Admin - Full access
ai_admin_group, _ = Group.objects.get_or_create(name='AI Admin')
ai_admin_group.permissions.set(
    Permission.objects.filter(codename__startswith='ai_')
)

# AI Power User - Can use all AI features
ai_power_user_group, _ = Group.objects.get_or_create(name='AI Power User')
ai_power_user_group.permissions.set(
    Permission.objects.filter(
        codename__in=[
            'use_ai', 'use_chatgpt', 'use_claude', 'use_gemini',
            'use_copilot', 'execute_workflow', 'create_workflow',
            'view_workflow', 'view_audit'
        ]
    )
)

# AI Standard User - Limited access
ai_standard_user_group, _ = Group.objects.get_or_create(name='AI Standard User')
ai_standard_user_group.permissions.set(
    Permission.objects.filter(
        codename__in=['use_ai', 'execute_workflow', 'view_workflow', 'view_audit']
    )
)
```

## Usage Examples

### 1. Grant AI Consent

```python
from ai_integration.models import AIConsent, AIConsentType
from django.utils import timezone
from datetime import timedelta

# Grant consent for AI processing
consent = AIConsent.objects.create(
    user=user,
    consent_type=AIConsentType.AI_PROCESSING,
    status='granted',
    granted_at=timezone.now(),
    expires_at=timezone.now() + timedelta(days=365)
)
```

### 2. Send Chat Request

```python
from ai_integration.gateway import AIGateway

gateway = AIGateway(user)

result = gateway.chat(
    provider='openai',
    messages=[
        {'role': 'user', 'content': 'Analyze this lead...'}
    ],
    required_consents=['ai_processing', 'ai_lead_analysis'],
    data_minimization=True
)

print(result['response']['content'])
```

### 3. Execute Workflow

```python
from ai_integration.workflows import WorkflowEngine

engine = WorkflowEngine(user)

result = engine.qualify_lead({
    'source': 'Website',
    'location': 'Nairobi',
    'budget': 'KES 5,000,000',
    'timeline': '3 months',
    'notes': 'Interested in residential property'
})

print(result['output'])
```

### 4. API Usage

#### Chat Endpoint

```bash
curl -X POST http://localhost:8000/api/v1/ai/chat/chat/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "provider": "openai",
    "messages": [
      {"role": "user", "content": "Hello, AI!"}
    ],
    "data_minimization": true
  }'
```

#### Grant Consent

```bash
curl -X POST http://localhost:8000/api/v1/ai/consent/grant/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "consent_type": "ai_processing",
    "status": "granted",
    "expires_in_days": 365
  }'
```

#### Execute Workflow

```bash
curl -X POST http://localhost:8000/api/v1/ai/workflows/{workflow_id}/execute/ \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "input_data": {
      "source": "Website",
      "location": "Nairobi"
    }
  }'
```

## Desktop App Integration

### Offline Request Queue

The desktop app can queue AI requests when offline:

```javascript
// Queue request
const request = {
  request_id: generateUUID(),
  provider: 'openai',
  messages: [
    { role: 'user', content: 'Analyze this lead...' }
  ],
  timestamp: new Date().toISOString()
};

// Store in local SQLite
await db.query(`
  INSERT INTO offline_ai_requests 
  (id, provider, messages, status, created_at)
  VALUES (?, ?, ?, 'queued', ?)
`, [request.request_id, request.provider, JSON.stringify(request.messages), request.timestamp]);
```

### Sync When Online

```javascript
// Push queued requests
const queuedRequests = await db.query(`
  SELECT * FROM offline_ai_requests WHERE status = 'queued'
`);

const response = await fetch(`${API_URL}/api/v1/ai/offline/push/`, {
  method: 'POST',
  headers: {
    'Authorization': `Bearer ${accessToken}`,
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    device_id: deviceId,
    queued_requests: queuedRequests.map(req => ({
      request_id: req.id,
      provider: req.provider,
      messages: JSON.parse(req.messages),
      ...JSON.parse(req.parameters || '{}')
    }))
  })
});

// Update local records
for (const processed of response.data.processed_requests) {
  if (processed.status === 'completed') {
    await db.query(`
      UPDATE offline_ai_requests 
      SET status = 'completed', response_data = ?, processed_at = ?
      WHERE id = ?
    `, [JSON.stringify(processed.result), new Date().toISOString(), processed.request_id]);
  }
}
```

## Security Best Practices

1. **Encrypt API Keys**: All API keys are stored encrypted using `django-encrypted-model-fields`
2. **Data Minimization**: Enable data minimization to remove PII before sending to AI
3. **Consent Management**: Always check consent before AI operations
4. **Audit Logging**: All AI operations are logged for compliance
5. **Rate Limiting**: Configure rate limits per provider
6. **RBAC**: Use role-based access control for AI features

## Monitoring

### View Audit Logs

```python
from ai_integration.audit import AIAuditLogger

logger = AIAuditLogger()
logs = logger.get_user_logs(user, limit=100)
```

### Cost Tracking

```python
from ai_integration.audit import AIAuditLogger

logger = AIAuditLogger()
summary = logger.get_cost_summary(user=user, start_date=start_date, end_date=end_date)
print(f"Total cost: ${summary['total_cost']:.2f}")
print(f"Total requests: {summary['total_requests']}")
```

## Troubleshooting

### Common Issues

1. **Permission Denied**: Check user has required permissions
2. **Consent Required**: User must grant consent for AI operations
3. **API Key Invalid**: Verify API key in AIConfiguration
4. **Rate Limit Exceeded**: Check rate limit settings
5. **Data Minimization Errors**: Check data format

### Debug Mode

Enable debug logging:

```python
import logging
logging.getLogger('ai_integration').setLevel(logging.DEBUG)
```

## Next Steps

1. Create custom workflows for your use cases
2. Integrate with existing systems (CRM, Google Workspace, Microsoft 365)
3. Set up monitoring and alerts
4. Configure cost budgets and limits
5. Train users on AI features

## Support

For issues or questions, refer to:
- Architecture document: `AI_ECOSYSTEM_ARCHITECTURE.md`
- API documentation: `/api/v1/ai/` (when running)
- Django admin: `/admin/ai_integration/`















