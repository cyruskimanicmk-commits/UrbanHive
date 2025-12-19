# API Contract Validation Setup Guide

This guide explains how to validate API responses against JSON schemas defined in an Excel file.

## Overview

The API validation system allows you to:
- Define API contracts in an Excel file (`API_Contracts.xlsx`)
- Validate actual API responses against JSON schemas
- Generate validation reports
- Integrate into CI/CD pipelines

## Installation

### Dependencies

Install required packages:

```bash
pip install -r requirements.txt
```

Dependencies:
- `openpyxl==3.1.2` - For reading Excel files
- `jsonschema==4.20.0` - For JSON schema validation

### Add to INSTALLED_APPS

The `api_validation` app is already added to `INSTALLED_APPS`.

## Excel File Format

### Create Template

Create a template Excel file:

```bash
python manage.py create_api_contracts_template
```

This creates `API_Contracts_Template.xlsx` with example contracts.

### Excel Structure

The Excel file should have a sheet named `API_Contracts` with the following columns:

| Column | Description | Required | Example |
|--------|-------------|----------|---------|
| **Endpoint** | API endpoint path | Yes | `/api/leads/` |
| **Method** | HTTP method | Yes | `GET`, `POST`, `PUT`, `DELETE` |
| **Status Code** | Expected HTTP status code | No | `200`, `201`, `400` |
| **Response Schema (JSON)** | JSON Schema for response | No | `{"type": "object", ...}` |
| **Request Headers (JSON)** | Headers to send (JSON) | No | `{"Authorization": "Bearer token"}` |
| **Request Body (JSON)** | Request body schema/data (JSON) | No | `{"name": "string"}` |
| **Description** | Contract description | No | `List all leads` |

### Example Excel Row

```
Endpoint: /api/leads/
Method: GET
Status Code: 200
Response Schema: {"type": "object", "properties": {"results": {"type": "array", "items": {"type": "object"}}}}
Request Headers: {"Authorization": "Bearer {token}"}
Request Body: 
Description: List all leads
```

## JSON Schema Format

Use JSON Schema Draft 7 for defining response schemas.

### Example Schema

```json
{
  "type": "object",
  "properties": {
    "user_email": {
      "type": "string"
    },
    "user_id": {
      "type": "integer"
    },
    "consents": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "consent_type": {
            "type": "string"
          },
          "status": {
            "type": "string",
            "enum": ["granted", "revoked", "pending"]
          }
        },
        "required": ["consent_type", "status"]
      }
    }
  },
  "required": ["user_email", "user_id"]
}
```

## Usage

### Basic Validation

Validate all contracts in `API_Contracts.xlsx`:

```bash
python manage.py validate_api_contracts
```

### Validate Specific Endpoint

Validate a single endpoint:

```bash
python manage.py validate_api_contracts --endpoint "/api/leads/" --method GET
```

### Custom Excel File

Use a different Excel file:

```bash
python manage.py validate_api_contracts --excel path/to/MyContracts.xlsx
```

### Custom Base URL

Test against a different server:

```bash
python manage.py validate_api_contracts --base-url https://staging.example.com
```

### Authentication

Authenticate with specific user:

```bash
python manage.py validate_api_contracts --auth-email admin@example.com --auth-password password123
```

### Save Results

Save validation results to JSON file:

```bash
python manage.py validate_api_contracts --output validation_report.json
```

### Verbose Output

Show detailed validation errors:

```bash
python manage.py validate_api_contracts --verbose
```

## Command Options

| Option | Description | Default |
|--------|-------------|---------|
| `--excel` | Path to API_Contracts.xlsx | `API_Contracts.xlsx` in project root |
| `--base-url` | API base URL | `http://localhost:8000` |
| `--auth-email` | Email for authentication | First staff user |
| `--auth-password` | Password for authentication | Optional |
| `--endpoint` | Validate specific endpoint only | All endpoints |
| `--method` | HTTP method (requires --endpoint) | All methods |
| `--output` | Save results to JSON file | Console only |
| `--verbose` | Show detailed errors | Summary only |

## Example Workflows

### 1. Local Development Validation

```bash
# Start Django server
python manage.py runserver

# In another terminal, validate APIs
python manage.py validate_api_contracts
```

### 2. Staging Environment Validation

```bash
python manage.py validate_api_contracts \
    --base-url https://staging.example.com \
    --auth-email admin@example.com \
    --output staging_validation.json
```

### 3. CI/CD Pipeline

```yaml
# .github/workflows/api-validation.yml
name: API Contract Validation

on: [push, pull_request]

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Setup Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: |
          pip install -r requirements.txt
      - name: Start server
        run: |
          python manage.py runserver &
          sleep 5
      - name: Validate API contracts
        run: |
          python manage.py validate_api_contracts \
            --output validation_results.json
      - name: Upload results
        uses: actions/upload-artifact@v2
        with:
          name: validation-results
          path: validation_results.json
```

## Validation Results

### Console Output

```
Starting API Contract Validation...
======================================================================

Found 5 contract(s) to validate

✓ [GET] /api/leads/ - PASSED
  Status Code: 200 ✓
  Description: List all leads

✗ [POST] /api/leads/ - FAILED
  Status Code: 201 ✓
  Description: Create a new lead
  Errors:
    - results.items[0].email: 'email' is a required property

======================================================================
Validation Summary
======================================================================
Total Contracts: 5
✓ Passed: 4
✗ Failed: 1
- Skipped: 0
```

### JSON Output

When using `--output`, results are saved as JSON:

```json
{
  "total": 5,
  "passed": 4,
  "failed": 1,
  "skipped": 0,
  "results": [
    {
      "endpoint": "/api/leads/",
      "method": "GET",
      "expected_status": 200,
      "description": "List all leads",
      "status": "passed",
      "errors": [],
      "response_data": {...},
      "response_status": 200
    },
    {
      "endpoint": "/api/leads/",
      "method": "POST",
      "expected_status": 201,
      "description": "Create a new lead",
      "status": "failed",
      "errors": [
        "results.items[0].email: 'email' is a required property"
      ],
      "response_data": {...},
      "response_status": 201
    }
  ]
}
```

## API Contract Examples

### GET Endpoint Example

```
Endpoint: /api/leads/
Method: GET
Status Code: 200
Response Schema:
{
  "type": "object",
  "properties": {
    "results": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "id": {"type": "integer"},
          "name": {"type": "string"},
          "email": {"type": "string", "format": "email"},
          "status": {"type": "string"}
        },
        "required": ["id", "name", "email"]
      }
    }
  }
}
Request Headers: {"Authorization": "Bearer {token}"}
Description: List all leads
```

### POST Endpoint Example

```
Endpoint: /api/leads/
Method: POST
Status Code: 201
Response Schema:
{
  "type": "object",
  "properties": {
    "message": {"type": "string"},
    "lead": {
      "type": "object",
      "properties": {
        "id": {"type": "integer"},
        "name": {"type": "string"},
        "email": {"type": "string", "format": "email"}
      }
    }
  },
  "required": ["message", "lead"]
}
Request Headers: {"Authorization": "Bearer {token}", "Content-Type": "application/json"}
Request Body: {"name": "Test Lead", "email": "test@example.com"}
Description: Create a new lead
```

## Common Validation Patterns

### Validate Array Response

```json
{
  "type": "array",
  "items": {
    "type": "object",
    "properties": {
      "id": {"type": "integer"},
      "name": {"type": "string"}
    }
  }
}
```

### Validate Nested Objects

```json
{
  "type": "object",
  "properties": {
    "user": {
      "type": "object",
      "properties": {
        "id": {"type": "integer"},
        "email": {"type": "string"}
      }
    }
  }
}
```

### Validate Enums

```json
{
  "type": "object",
  "properties": {
    "status": {
      "type": "string",
      "enum": ["granted", "revoked", "pending", "expired"]
    }
  }
}
```

### Validate Date Formats

```json
{
  "type": "object",
  "properties": {
    "created_at": {
      "type": "string",
      "format": "date-time"
    }
  }
}
```

## Troubleshooting

### Excel File Not Found

**Error**: `FileNotFoundError: API contracts file not found`

**Solution**:
- Ensure `API_Contracts.xlsx` exists in project root
- Or specify path with `--excel` option

### Schema Parse Error

**Error**: `Invalid JSON schema`

**Solution**:
- Verify JSON schema syntax
- Use JSON Schema Draft 7 format
- Validate schema at https://jsonschema.dev/

### Authentication Failed

**Error**: `401 Unauthorized` responses

**Solution**:
- Provide `--auth-email` and `--auth-password`
- Ensure user has `is_staff=True`
- Or manually set token in Excel headers

### Request Timeout

**Error**: Request timeout errors

**Solution**:
- Check that Django server is running
- Verify `--base-url` is correct
- Check network connectivity

## Best Practices

### 1. Schema Design

- Use clear, descriptive property names
- Mark required fields with `"required"` array
- Use appropriate types (`string`, `integer`, `boolean`, etc.)
- Validate formats (`email`, `date-time`, `uri`)

### 2. Contract Maintenance

- Keep Excel file in version control
- Document changes in commit messages
- Update contracts when APIs change
- Review contracts during code review

### 3. Validation Strategy

- Validate critical endpoints first
- Run validations in CI/CD pipeline
- Test against staging before production
- Keep validation reports for audit

### 4. Error Handling

- Use `--verbose` for debugging
- Save results with `--output` for analysis
- Review failed validations regularly
- Fix schema mismatches promptly

## Integration with CI/CD

### GitHub Actions

```yaml
- name: Validate API contracts
  run: |
    python manage.py validate_api_contracts \
      --base-url http://localhost:8000 \
      --output api_validation.json || true
```

### GitLab CI

```yaml
api-validation:
  script:
    - python manage.py validate_api_contracts --output results.json
  artifacts:
    paths:
      - results.json
```

## Additional Resources

- [JSON Schema Documentation](https://json-schema.org/)
- [JSON Schema Validator](https://jsonschema.dev/)
- [OpenPyXL Documentation](https://openpyxl.readthedocs.io/)
- [Django Management Commands](https://docs.djangoproject.com/en/stable/howto/custom-management-commands/)

