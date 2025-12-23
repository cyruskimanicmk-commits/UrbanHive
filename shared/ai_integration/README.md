# AI Integration Module

Secure AI integration layer for UrbanHive with support for multiple AI platforms.

## Features

- **Multi-Provider Support**: ChatGPT, Claude, Gemini, Copilot, MATLAB Copilot, Albert AI
- **Security**: RBAC, audit logging, consent controls, data minimization
- **Workflow Automation**: Pre-built workflows for real estate operations
- **Offline-First**: Desktop app sync support
- **Compliance**: GDPR/CCPA compliant with consent management

## Quick Start

1. Install dependencies: `pip install -r requirements.txt`
2. Run migrations: `python manage.py migrate ai_integration`
3. Create permissions: `python manage.py create_ai_permissions`
4. Configure providers in Django admin
5. Grant user consent
6. Start using AI features!

See `AI_INTEGRATION_SETUP.md` for detailed setup instructions.

## Architecture

See `AI_ECOSYSTEM_ARCHITECTURE.md` for complete architecture documentation.

## API Endpoints

- `POST /api/v1/ai/chat/chat/` - Send chat request
- `GET /api/v1/ai/consent/` - Get user consents
- `POST /api/v1/ai/consent/grant/` - Grant consent
- `GET /api/v1/ai/audit/` - View audit logs
- `GET /api/v1/ai/workflows/` - List workflows
- `POST /api/v1/ai/workflows/{id}/execute/` - Execute workflow
- `POST /api/v1/ai/offline/push/` - Push offline requests
- `GET /api/v1/ai/offline/pull/` - Pull completed requests

## Usage Examples

### Python

```python
from ai_integration.gateway import AIGateway

gateway = AIGateway(user)
result = gateway.chat(
    provider='openai',
    messages=[{'role': 'user', 'content': 'Hello!'}],
    required_consents=['ai_processing']
)
```

### API

```bash
curl -X POST /api/v1/ai/chat/chat/ \
  -H "Authorization: Bearer TOKEN" \
  -d '{"provider": "openai", "messages": [...]}'
```

## Security

- All API keys encrypted at rest
- PII automatically removed/hashed before AI transmission
- Complete audit trail of all operations
- Role-based access control
- Consent required for all operations

## License

Part of UrbanHive project.





