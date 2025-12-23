# Quick Start: AI Integration Setup

## Prerequisites

1. Activate your virtual environment
2. Ensure Django is installed and configured
3. Have API keys ready for AI providers you want to use

## Setup Steps

### Option 1: Automated Setup (Recommended)

#### Windows (PowerShell)
```powershell
# Activate virtual environment first
.\venv\Scripts\Activate.ps1  # or your venv path

# Run setup script
.\setup_ai_integration.ps1
```

#### Linux/Mac (Bash)
```bash
# Activate virtual environment first
source venv/bin/activate  # Linux/Mac

# Run setup script
chmod +x setup_ai_integration.sh
./setup_ai_integration.sh
```

### Option 2: Manual Setup

#### Step 1: Run Migrations
```bash
python manage.py makemigrations ai_integration
python manage.py migrate ai_integration
```

#### Step 2: Create Permissions
```bash
python manage.py create_ai_permissions
```

#### Step 3: Run Python Setup
```bash
python setup_ai_integration.py
```

## Configuration

### 1. Add AI Provider API Keys

1. Go to Django admin: `http://localhost:8000/admin/ai_integration/aiconfiguration/`
2. For each provider you want to use:
   - Click on the provider configuration
   - Add your API key
   - Set `enabled = True`
   - Save

### 2. Set Up User Roles

1. Go to Django admin: `http://localhost:8000/admin/auth/group/`
2. Assign users to appropriate groups:
   - **AI Admin** - Full access to all AI features
   - **AI Power User** - Can use all AI features and create workflows
   - **AI Standard User** - Can use approved workflows
   - **AI Viewer** - Read-only access

### 3. Grant User Consent

Users need to grant consent before using AI features. This can be done via:

**API:**
```bash
POST /api/v1/ai/consent/grant/
{
  "consent_type": "ai_processing",
  "status": "granted",
  "expires_in_days": 365
}
```

**Python:**
```python
from ai_integration.models import AIConsent, AIConsentType
from django.utils import timezone
from datetime import timedelta

AIConsent.objects.create(
    user=user,
    consent_type=AIConsentType.AI_PROCESSING,
    status='granted',
    granted_at=timezone.now(),
    expires_at=timezone.now() + timedelta(days=365)
)
```

## Testing

Run the test script to verify setup:

```bash
python test_ai_integration.py
```

## Quick Test: Send a Chat Request

### Using Python

```python
from ai_integration.gateway import AIGateway
from django.contrib.auth import get_user_model

User = get_user_model()
user = User.objects.first()  # Get your user

gateway = AIGateway(user)
result = gateway.chat(
    provider='openai',  # or 'anthropic', 'google', etc.
    messages=[
        {'role': 'user', 'content': 'Hello, AI!'}
    ],
    required_consents=['ai_processing'],
    data_minimization=True
)

print(result['response']['content'])
```

### Using API

```bash
curl -X POST http://localhost:8000/api/v1/ai/chat/chat/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "provider": "openai",
    "messages": [
      {"role": "user", "content": "Hello, AI!"}
    ],
    "data_minimization": true
  }'
```

## Execute a Workflow

### Using Python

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

### Using API

```bash
# First, get workflow ID
curl http://localhost:8000/api/v1/ai/workflows/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"

# Then execute
curl -X POST http://localhost:8000/api/v1/ai/workflows/{workflow_id}/execute/ \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "input_data": {
      "source": "Website",
      "location": "Nairobi"
    }
  }'
```

## Troubleshooting

### "Permission Denied" Error
- Check user has required permissions
- Assign user to appropriate group
- Verify permissions in Django admin

### "Consent Required" Error
- User must grant consent for AI operations
- Check consent status: `GET /api/v1/ai/consent/status/`
- Grant consent: `POST /api/v1/ai/consent/grant/`

### "Provider Not Configured" Error
- Add API key in Django admin
- Set `enabled = True` for the provider
- Verify API key is valid

### "No Module Named 'ai_integration'" Error
- Ensure `ai_integration` is in `INSTALLED_APPS`
- Run migrations: `python manage.py migrate ai_integration`
- Restart Django server

## Next Steps

1. **Create Custom Workflows** - Build workflows specific to your use cases
2. **Integrate with Existing Systems** - Connect to Google Workspace, Microsoft 365, CRM
3. **Set Up Monitoring** - Configure alerts for costs, errors, etc.
4. **Train Users** - Educate team on AI features and best practices

## Documentation

- **Setup Guide**: `AI_INTEGRATION_SETUP.md` - Detailed setup instructions
- **Architecture**: `AI_ECOSYSTEM_ARCHITECTURE.md` - Complete system architecture
- **Implementation Summary**: `AI_ECOSYSTEM_IMPLEMENTATION_SUMMARY.md` - What was implemented
- **Module README**: `ai_integration/README.md` - Module documentation

## Support

For issues or questions:
1. Check the documentation files
2. Review Django admin for configuration
3. Check audit logs: `/admin/ai_integration/aiauditlog/`
4. Enable debug logging for detailed error messages














