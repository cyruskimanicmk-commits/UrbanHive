# AI Integration Setup - Ready to Execute

## ✅ What's Been Done

1. **AI Integration Module Created** - Complete implementation with all connectors
2. **Added to INSTALLED_APPS** - `ai_integration` added to Django settings
3. **URLs Configured** - API endpoints added to main URL configuration
4. **Setup Scripts Created** - Automated setup scripts for easy installation
5. **Documentation Complete** - Comprehensive guides and examples

## 🚀 Ready to Run

### Step 1: Activate Virtual Environment

**Windows (PowerShell):**
```powershell
.\venv\Scripts\Activate.ps1
```

**Windows (Primary):**
```powershell
.\venv\Scripts\Activate.ps1
```

**Linux/Mac:**
```bash
source venv/bin/activate
```

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- `openai>=1.0.0`
- `anthropic>=0.18.0`
- `google-generativeai>=0.3.0`
- `azure-openai>=1.0.0`
- `django-encrypted-model-fields>=0.8.0`

### Step 3: Run Setup Script

**Windows (PowerShell):**
```powershell
.\setup_ai_integration.ps1
```

**Linux/Mac:**
```bash
chmod +x setup_ai_integration.sh
./setup_ai_integration.sh
```

**Or manually:**
```bash
python manage.py makemigrations ai_integration
python manage.py migrate ai_integration
python manage.py create_ai_permissions
python setup_ai_integration.py
```

### Step 4: Configure AI Providers

1. Start Django server: `python manage.py runserver`
2. Go to admin: http://localhost:8000/admin/
3. Navigate to: **AI Integration > AI Configurations**
4. For each provider you want to use:
   - Click on the configuration
   - Add your API key
   - Set `enabled = True`
   - Save

### Step 5: Set Up User Roles

1. Go to: http://localhost:8000/admin/auth/group/
2. Assign users to groups:
   - **AI Admin** - Full access
   - **AI Power User** - Can use all features
   - **AI Standard User** - Limited access
   - **AI Viewer** - Read-only

### Step 6: Grant User Consent

Users need consent before using AI. Grant via:

**Django Admin:**
- Go to: http://localhost:8000/admin/ai_integration/aiconsent/
- Create new consent for user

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

### Step 7: Test Integration

```bash
python test_ai_integration.py
```

## 📋 Quick Reference

### API Endpoints

- `POST /api/v1/ai/chat/chat/` - Send chat request
- `GET /api/v1/ai/consent/` - Get user consents
- `POST /api/v1/ai/consent/grant/` - Grant consent
- `GET /api/v1/ai/workflows/` - List workflows
- `POST /api/v1/ai/workflows/{id}/execute/` - Execute workflow
- `GET /api/v1/ai/audit/` - View audit logs
- `POST /api/v1/ai/offline/push/` - Push offline requests
- `GET /api/v1/ai/offline/pull/` - Pull completed requests

### Python Usage

```python
from ai_integration.gateway import AIGateway
from ai_integration.workflows import WorkflowEngine

# Chat
gateway = AIGateway(user)
result = gateway.chat(
    provider='openai',
    messages=[{'role': 'user', 'content': 'Hello!'}],
    required_consents=['ai_processing']
)

# Workflow
engine = WorkflowEngine(user)
result = engine.qualify_lead({
    'source': 'Website',
    'location': 'Nairobi',
    'budget': 'KES 5,000,000'
})
```

## 📚 Documentation

- **Quick Start**: `QUICK_START_AI_INTEGRATION.md`
- **Setup Guide**: `AI_INTEGRATION_SETUP.md`
- **Architecture**: `AI_ECOSYSTEM_ARCHITECTURE.md`
- **Implementation Summary**: `AI_ECOSYSTEM_IMPLEMENTATION_SUMMARY.md`

## ✅ Checklist

- [ ] Virtual environment activated
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] Migrations run (`python manage.py migrate ai_integration`)
- [ ] Permissions created (`python manage.py create_ai_permissions`)
- [ ] User groups created (via setup script)
- [ ] AI providers configured with API keys
- [ ] Users assigned to groups
- [ ] User consent granted
- [ ] Test script run successfully
- [ ] API endpoints tested

## 🎯 Next Steps After Setup

1. **Create Custom Workflows** - Build workflows for your specific use cases
2. **Integrate with Existing Systems** - Connect to Google Workspace, Microsoft 365, CRM
3. **Set Up Monitoring** - Configure alerts for costs and errors
4. **Train Users** - Educate team on AI features

## 🆘 Troubleshooting

See `QUICK_START_AI_INTEGRATION.md` for troubleshooting tips.

## ✨ You're All Set!

The AI integration ecosystem is ready to use. Follow the steps above to complete the setup and start using AI features in UrbanHive.














