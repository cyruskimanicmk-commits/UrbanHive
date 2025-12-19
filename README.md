# Digital Marketing Backend Platform

A comprehensive, production-ready Django-based digital marketing backend system with lead capture, consent tracking, CRM synchronization, analytics integration, and real-time dashboards.

## 🚀 Quick Start

### Prerequisites

- Docker 20.10+
- Docker Compose 2.0+

### Installation

```bash
# Clone repository
git clone <repository-url>
cd "Jirani Lands Limited"

# Copy environment file
cp .env.example .env

# Edit .env with your configuration
nano .env

# Start services
docker-compose up -d --build

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser

# Access the application
# Admin: http://localhost:8000/admin/
# API: http://localhost:8000/api/
```

## 📋 Features

### Core Functionality

- ✅ **Lead Management** - Capture, track, and manage marketing leads
- ✅ **Consent Tracking** - GDPR/CCPA compliant consent management with expiration
- ✅ **CRM Sync** - Two-way synchronization with HubSpot
- ✅ **Analytics Integration** - GA4 & Facebook Conversions API (CAPI)
- ✅ **KPI Dashboard** - Real-time metrics and reporting APIs
- ✅ **GraphQL API** - Flexible data querying with filters
- ✅ **Real-time Updates** - WebSocket-based live dashboard
- ✅ **Email Automation** - Automated welcome and renewal emails
- ✅ **A/B Testing** - Built-in experimentation framework
- ✅ **API Validation** - Schema-based API contract testing

### Technical Features

- ✅ **Django REST Framework** - RESTful API endpoints
- ✅ **Celery Tasks** - Background job processing
- ✅ **PostgreSQL** - Robust relational database
- ✅ **Redis** - Caching and message broker
- ✅ **Docker** - Containerized deployment
- ✅ **JWT Authentication** - Secure API access
- ✅ **Rate Limiting** - API protection
- ✅ **Audit Logging** - Request/response tracking
- ✅ **Monitoring** - Sentry + Prometheus integration

## 📁 Project Structure

```
marketing_site/
├── accounts/          # User authentication & management
├── leads/             # Lead capture & CRM sync
├── consent/           # Consent tracking & GDPR compliance
├── analytics/         # Event tracking & analytics forwarding
├── dashboard/         # KPI dashboard & real-time updates
├── ab_testing/        # A/B testing framework
├── marketing_tags/    # Marketing tag management
├── api_validation/    # API contract validation
├── monitoring/        # Prometheus metrics
└── graphql_schema/    # GraphQL API schema
```

## 🛠️ Technology Stack

| Component | Technology |
|-----------|-----------|
| Framework | Django 4.2.7 |
| API | Django REST Framework 3.14.0 |
| Database | PostgreSQL 15+ |
| Cache/Broker | Redis 7+ |
| Task Queue | Celery 5.3.4 |
| WebSockets | Django Channels 4.0.0 |
| GraphQL | Graphene-Django 3.2.0 |
| Container | Docker & Docker Compose |

## 📚 Documentation

### Architecture & Setup

- [**Complete Architecture Guide**](./MARKETING_BACKEND_ARCHITECTURE.md) - Comprehensive system overview
- [**Docker Setup**](./DOCKER_SETUP.md) - Container deployment guide
- [**Environment Variables**](./ENV_VARIABLES.md) - Configuration reference

### Feature Documentation

- [**Consent Management**](./CONSENT_EXPIRATION_SETUP.md) - Consent expiration & renewal
- [**HubSpot CRM Sync**](./HUBSPOT_SYNC_SETUP.md) - CRM integration guide
- [**GraphQL API**](./GRAPHQL_API_SETUP.md) - GraphQL usage
- [**Real-time Dashboard**](./REALTIME_DASHBOARD_SETUP.md) - WebSocket dashboard
- [**API Validation**](./API_VALIDATION_SETUP.md) - Contract testing

### Operational

- [**Testing**](./TESTING_SETUP.md) - Test suite & guidelines
- [**CI/CD**](./CICD_SETUP.md) - Continuous integration/deployment
- [**Monitoring**](./MONITORING_SETUP.md) - Observability setup

## 🔌 API Endpoints

### Authentication

```bash
POST /api/auth/login/          # Login
POST /api/auth/register/       # Register
POST /api/auth/refresh/        # Refresh token
POST /api/auth/logout/         # Logout
GET  /api/auth/profile/        # User profile
```

### Leads

```bash
GET    /api/leads/              # List leads
POST   /api/leads/              # Create lead
GET    /api/leads/{id}/         # Get lead
PUT    /api/leads/{id}/         # Update lead
DELETE /api/leads/{id}/         # Delete lead
```

### Consent

```bash
GET  /api/consent/              # Get user consents
POST /api/consent/              # Create/update consent
GET  /api/consent/{type}/       # Get consent by type
GET  /api/consent/{type}/active/ # Check active consent
```

### Analytics

```bash
POST /api/facebook/capi/        # Facebook Conversions API
POST /api/ga4/measurement/      # GA4 Measurement Protocol
```

### Dashboard

```bash
GET  /api/dashboard/metrics/    # KPI metrics
WS   /ws/dashboard/kpis/        # Real-time WebSocket
```

### GraphQL

```bash
POST /graphql/                  # GraphQL endpoint
```

See [API Documentation](./MARKETING_BACKEND_ARCHITECTURE.md#-api-documentation) for details.

## 🔧 Development

### Local Setup

```bash
# Start development environment
docker-compose -f docker-compose.yml -f docker-compose.dev.yml up

# Run migrations
docker-compose exec web python manage.py migrate

# Run tests
docker-compose exec web pytest

# Access Django shell
docker-compose exec web python manage.py shell
```

### Running Tests

```bash
# All tests
docker-compose exec web pytest

# Specific test file
docker-compose exec web pytest tests/test_lead_api.py

# With coverage
docker-compose exec web pytest --cov
```

## 🚢 Deployment

### Production Deployment

```bash
# 1. Update .env with production values
# 2. Build images
docker-compose build

# 3. Deploy
docker-compose up -d

# 4. Verify
docker-compose ps
docker-compose logs -f
```

See [Deployment Guide](./MARKETING_BACKEND_ARCHITECTURE.md#-deployment) for complete instructions.

## 📊 Monitoring

### Metrics Endpoint

```bash
GET /metrics/                   # Prometheus metrics
```

### Logging

- Console logs (stdout/stderr)
- File logs: `logs/django.log`
- Sentry (error tracking)

## 🔐 Security

- JWT authentication
- CORS & CSRF protection
- Rate limiting
- PII hashing
- Audit logging
- HTTPS enforcement (production)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📝 License

[Your License Here]

## 🙋 Support

For issues and questions:
- Check [Documentation](./MARKETING_BACKEND_ARCHITECTURE.md)
- Review [Setup Guides](./DOCKER_SETUP.md)
- Open an issue on GitHub

---

**Built with Django, Docker, and ❤️**


