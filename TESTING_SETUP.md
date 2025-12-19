# Testing Setup Guide

This guide explains how to run Pytest unit tests for the Lead and Consent API endpoints.

## Overview

The test suite uses **Pytest** with **pytest-django** for Django integration. Tests cover:
- **Consent API**: POST (create consent), GET (list/retrieve consent)
- **Lead API**: POST (create lead), GET (list/retrieve lead), PUT/PATCH (update), DELETE (soft delete)

## Prerequisites

Install testing dependencies:

```bash
pip install -r requirements.txt
```

Or install just the testing packages:

```bash
pip install pytest pytest-django pytest-cov factory-boy
```

## Test Structure

```
tests/
├── __init__.py
├── test_consent_api.py    # Consent API endpoint tests
└── test_lead_api.py       # Lead API endpoint tests

conftest.py                # Pytest fixtures and configuration
pytest.ini                 # Pytest configuration file
```

## Running Tests

### Run All Tests

```bash
pytest
```

### Run Specific Test File

```bash
# Consent API tests
pytest tests/test_consent_api.py

# Lead API tests
pytest tests/test_lead_api.py
```

### Run Specific Test Class

```bash
pytest tests/test_consent_api.py::TestConsentAPI
pytest tests/test_lead_api.py::TestLeadAPI
```

### Run Specific Test

```bash
pytest tests/test_consent_api.py::TestConsentAPI::test_post_consent_accept
pytest tests/test_lead_api.py::TestLeadAPI::test_post_create_lead
```

### Run with Coverage

```bash
pytest --cov=. --cov-report=html --cov-report=term-missing
```

Coverage report will be generated in:
- HTML: `htmlcov/index.html`
- Terminal: Displayed after test run

### Run with Verbose Output

```bash
pytest -v
```

### Run with Extra Verbose Output

```bash
pytest -vv
```

## Test Coverage

### Consent API Tests

The `TestConsentAPI` class includes tests for:

1. **POST /api/consent/**
   - ✅ Accept consent
   - ✅ Reject consent
   - ✅ Create consent with expiration
   - ✅ Create consent with metadata
   - ✅ Invalid consent type
   - ✅ Missing required fields

2. **GET /api/consent/**
   - ✅ List all consents
   - ✅ Get consent summary
   - ✅ Filter by consent type

3. **GET /api/consent/{type}/**
   - ✅ Get specific consent type
   - ✅ Consent type not found

4. **GET /api/consent/{type}/active/**
   - ✅ Check active consent
   - ✅ Active consent not found

5. **Authentication**
   - ✅ Requires authentication for all endpoints

### Lead API Tests

The `TestLeadAPI` class includes tests for:

1. **POST /api/leads/**
   - ✅ Create lead
   - ✅ Create lead with company
   - ✅ Create lead with campaign
   - ✅ Invalid email validation
   - ✅ Missing required fields

2. **GET /api/leads/**
   - ✅ List all leads
   - ✅ Filter by status
   - ✅ Filter by lead source

3. **GET /api/leads/{id}/**
   - ✅ Get lead detail
   - ✅ Lead not found

4. **PUT /api/leads/{id}/**
   - ✅ Update lead (full update)

5. **PATCH /api/leads/{id}/**
   - ✅ Update lead (partial update)

6. **DELETE /api/leads/{id}/**
   - ✅ Soft delete lead

7. **Authentication**
   - ✅ Requires authentication for all endpoints

## Test Fixtures

### Available Fixtures

Located in `conftest.py`:

- **`api_client`**: Unauthenticated API client
- **`authenticated_client`**: Authenticated API client with JWT token
- **`test_user`**: Test user (email: test@example.com)
- **`another_user`**: Another test user (email: another@example.com)

### Using Fixtures

```python
def test_example(authenticated_client, test_user):
    """Test using authenticated client."""
    url = reverse("api:endpoint")
    response = authenticated_client.get(url)
    assert response.status_code == 200
```

## Test Database

Pytest uses a separate test database:
- Created automatically before tests run
- Deleted after tests complete
- Uses `--reuse-db` flag to reuse database across test runs

### Force Database Recreation

```bash
pytest --create-db
```

## Test Configuration

### pytest.ini

The `pytest.ini` file configures:
- Django settings module
- Test discovery patterns
- Coverage settings
- Default pytest options

### Key Settings

```ini
DJANGO_SETTINGS_MODULE = marketing_site.settings
--nomigrations          # Skip migrations (faster tests)
--reuse-db              # Reuse test database
--cov=.                 # Coverage for all code
```

## Writing New Tests

### Example Test Structure

```python
import pytest
from django.urls import reverse
from rest_framework import status

@pytest.mark.django_db
class TestMyAPI:
    """Test suite for My API."""
    
    def test_post_endpoint(self, authenticated_client):
        """Test POST request."""
        url = reverse("api:endpoint")
        data = {"field": "value"}
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_201_CREATED
        assert "message" in response.data
```

### Test Decorators

- **`@pytest.mark.django_db`**: Enable database access in test
- **`@pytest.mark.skip`**: Skip a test
- **`@pytest.mark.parametrize`**: Run test with multiple inputs

### Assertions

```python
# Status code
assert response.status_code == status.HTTP_200_OK

# Response data
assert "key" in response.data
assert response.data["key"] == "value"

# Database objects
assert Model.objects.count() == 1
assert Model.objects.filter(field="value").exists()
```

## Continuous Integration

### Example GitHub Actions Workflow

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.11
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
      - name: Run tests
        run: |
          pytest --cov=. --cov-report=xml
      - name: Upload coverage
        uses: codecov/codecov-action@v2
```

## Troubleshooting

### Tests Fail with Database Errors

```bash
# Recreate test database
pytest --create-db
```

### Tests Fail with Migration Errors

```bash
# Run migrations on test database
pytest --migrations
```

### Import Errors

Ensure you're in the project root directory:
```bash
cd "Jirani Lands Limited"
pytest
```

### Authentication Errors

Check that JWT authentication is properly configured in `settings.py`.

### Missing Dependencies

Install all requirements:
```bash
pip install -r requirements.txt
```

## Best Practices

1. **Isolated Tests**: Each test should be independent
2. **Clear Assertions**: Use descriptive assertion messages
3. **Test Coverage**: Aim for high coverage (>80%)
4. **Fast Tests**: Use `--nomigrations` for faster test runs
5. **Fixtures**: Reuse fixtures for common setup
6. **Naming**: Use descriptive test names
7. **Documentation**: Add docstrings to test classes and methods

## Additional Resources

- [Pytest Documentation](https://docs.pytest.org/)
- [pytest-django Documentation](https://pytest-django.readthedocs.io/)
- [Django Testing](https://docs.djangoproject.com/en/4.2/topics/testing/)

