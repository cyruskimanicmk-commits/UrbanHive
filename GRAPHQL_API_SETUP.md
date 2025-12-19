# GraphQL API Setup Guide

This guide explains how to use the GraphQL API for querying leads, consent, and event data.

## Overview

The GraphQL API provides a flexible way to query marketing data with:
- **Filtering**: Filter by any field
- **Pagination**: Relay-style pagination
- **Relationships**: Query related data (company, campaign, user)
- **Single Queries**: Query individual records by ID
- **Flexible Fields**: Request only the fields you need

## Installation

Dependencies are already included in `requirements.txt`:
- `graphene-django==3.2.0`
- `django-filter==23.5`

Install dependencies:
```bash
pip install -r requirements.txt
```

## GraphQL Endpoint

- **URL**: `/graphql/`
- **GraphiQL Interface**: `/graphql/` (interactive query editor)
- **Authentication**: JWT Bearer token (optional, required for protected data)

## Basic Usage

### Access GraphiQL

Navigate to `http://localhost:8000/graphql/` in your browser to use the interactive GraphiQL interface.

### Example Queries

#### Query Leads

```graphql
query {
  leads(first: 10) {
    edges {
      node {
        id
        name
        email
        phone
        leadSource
        status
        consentStatus
        createdAt
        company {
          id
          name
        }
        campaign {
          id
          name
        }
      }
    }
    pageInfo {
      hasNextPage
      hasPreviousPage
      startCursor
      endCursor
    }
  }
}
```

#### Query Leads with Filters

```graphql
query {
  leads(
    first: 20
    email_Icontains: "example.com"
    status: "converted"
    leadSource: "website"
    createdAt_Gte: "2024-01-01T00:00:00Z"
  ) {
    edges {
      node {
        id
        name
        email
        status
        createdAt
      }
    }
    pageInfo {
      hasNextPage
    }
  }
}
```

#### Query Consents

```graphql
query {
  consents(
    first: 10
    consentType: "marketing"
    status: "granted"
  ) {
    edges {
      node {
        id
        consentType
        status
        timestamp
        isActive
        user {
          id
          email
        }
      }
    }
  }
}
```

#### Query Events

```graphql
query {
  events(
    first: 50
    eventType: "conversion"
    timestamp_Gte: "2024-01-01T00:00:00Z"
  ) {
    edges {
      node {
        id
        eventName
        eventType
        timestamp
        path
        sessionId
        user {
          id
          email
        }
        eventProperties
      }
    }
  }
}
```

#### Query Single Lead by ID

```graphql
query {
  lead(id: "TGVhZFR5cGU6MQ==") {
    id
    name
    email
    phone
    status
    company {
      name
    }
  }
}
```

## Filtering

### Available Filters

#### Leads

- `name`: Exact or `name_Icontains` for partial match
- `email`: Exact or `email_Icontains`
- `phone`: Exact or `phone_Icontains`
- `leadSource`: Exact match
- `status`: Exact match (new, contacted, qualified, converted, lost)
- `consentStatus`: Exact match (pending, granted, revoked, expired)
- `isDeleted`: Boolean
- `syncedToHubspot`: Boolean
- `syncedToGoogleAds`: Boolean
- `createdAt_Gte`: Greater than or equal date
- `createdAt_Lte`: Less than or equal date

#### Consents

- `consentType`: Exact match
- `status`: Exact match
- `user_Email`: Exact or `user_Email_Icontains`
- `timestamp_Gte`: Greater than or equal date
- `timestamp_Lte`: Less than or equal date

#### Events

- `eventName`: Exact or `eventName_Icontains`
- `eventType`: Exact match
- `sessionId`: Exact match
- `user_Email`: Exact or `user_Email_Icontains`
- `path`: Exact or `path_Icontains`
- `deviceType`: Exact match
- `timestamp_Gte`: Greater than or equal date
- `timestamp_Lte`: Less than or equal date

## Pagination

GraphQL API uses Relay-style cursor-based pagination.

### Basic Pagination

```graphql
query {
  leads(first: 10) {
    edges {
      node {
        id
        name
      }
      cursor
    }
    pageInfo {
      hasNextPage
      hasPreviousPage
      startCursor
      endCursor
    }
  }
}
```

### Next Page

```graphql
query {
  leads(first: 10, after: "YXJyYXljb25uZWN0aW9uOjk=") {
    edges {
      node {
        id
        name
      }
    }
    pageInfo {
      hasNextPage
      endCursor
    }
  }
}
```

### Previous Page

```graphql
query {
  leads(last: 10, before: "YXJyYXljb25uZWN0aW9uOjE5") {
    edges {
      node {
        id
        name
      }
    }
    pageInfo {
      hasPreviousPage
      startCursor
    }
  }
}
```

## Authentication

### Using JWT Token

Include JWT token in Authorization header:

```bash
curl -X POST \
  http://localhost:8000/graphql/ \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{
    "query": "{ leads(first: 10) { edges { node { id name email } } } }"
  }'
```

### Get JWT Token

```bash
curl -X POST \
  http://localhost:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "password"
  }'
```

## Using with JavaScript/TypeScript

### Apollo Client Example

```javascript
import { ApolloClient, InMemoryCache, gql } from '@apollo/client';

const client = new ApolloClient({
  uri: 'http://localhost:8000/graphql/',
  cache: new InMemoryCache(),
  headers: {
    authorization: `Bearer ${jwtToken}`,
  },
});

const GET_LEADS = gql`
  query GetLeads($first: Int, $status: String) {
    leads(first: $first, status: $status) {
      edges {
        node {
          id
          name
          email
          status
        }
      }
      pageInfo {
        hasNextPage
      }
    }
  }
`;

const { data, loading, error } = await client.query({
  query: GET_LEADS,
  variables: {
    first: 20,
    status: 'converted',
  },
});
```

### Fetch API Example

```javascript
const query = `
  query {
    leads(first: 10, status: "converted") {
      edges {
        node {
          id
          name
          email
        }
      }
    }
  }
`;

const response = await fetch('http://localhost:8000/graphql/', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': `Bearer ${jwtToken}`,
  },
  body: JSON.stringify({ query }),
});

const data = await response.json();
```

### Python Example

```python
import requests

query = """
{
  leads(first: 10, status: "converted") {
    edges {
      node {
        id
        name
        email
        status
      }
    }
  }
}
"""

response = requests.post(
    'http://localhost:8000/graphql/',
    json={'query': query},
    headers={
        'Authorization': f'Bearer {jwt_token}',
        'Content-Type': 'application/json',
    }
)

data = response.json()
```

## Advanced Queries

### Nested Relationships

```graphql
query {
  leads(first: 10) {
    edges {
      node {
        id
        name
        email
        company {
          id
          name
          industry
          website
        }
        campaign {
          id
          name
          description
        }
      }
    }
  }
}
```

### Multiple Queries in One Request

```graphql
query {
  leads: leads(first: 10, status: "converted") {
    edges {
      node {
        id
        name
        email
      }
    }
  }
  events: events(first: 20, eventType: "conversion") {
    edges {
      node {
        id
        eventName
        timestamp
      }
    }
  }
  consents: consents(first: 5, status: "granted") {
    edges {
      node {
        id
        consentType
        timestamp
      }
    }
  }
}
```

### Query with Aliases

```graphql
query {
  convertedLeads: leads(first: 10, status: "converted") {
    edges {
      node {
        id
        name
      }
    }
  }
  newLeads: leads(first: 10, status: "new") {
    edges {
      node {
        id
        name
      }
    }
  }
}
```

## Error Handling

GraphQL returns errors in the response:

```json
{
  "data": null,
  "errors": [
    {
      "message": "Cannot query field 'invalidField' on type 'LeadType'",
      "locations": [{"line": 3, "column": 5}]
    }
  ]
}
```

## Best Practices

1. **Request Only Needed Fields**: GraphQL lets you request only the fields you need
2. **Use Pagination**: Always paginate large result sets
3. **Use Filters**: Apply filters to reduce data transfer
4. **Cache Results**: Use client-side caching (Apollo, Relay)
5. **Handle Errors**: Always check for errors in responses
6. **Use Variables**: Use GraphQL variables for dynamic queries

## Performance Considerations

- Use `select_related` for foreign keys (already implemented)
- Apply filters early to reduce query size
- Use pagination limits (default: 20, max recommended: 100)
- Index frequently filtered fields (already implemented in models)

## Security

- Authentication required for sensitive data
- Rate limiting should be applied at API level
- Input validation on all filters
- CSRF protection disabled for GraphQL (handled by authentication)

## Troubleshooting

### Query Returns Empty Results

- Check filters are correct
- Verify date ranges
- Check authentication if required

### Slow Queries

- Add filters to reduce result set
- Use pagination
- Check database indexes

### Authentication Errors

- Verify JWT token is valid
- Check token hasn't expired
- Ensure Authorization header format is correct

## Resources

- [GraphQL Documentation](https://graphql.org/learn/)
- [Graphene-Django Documentation](https://docs.graphene-python.org/projects/django/en/latest/)
- [Relay Pagination](https://relay.dev/graphql/connections.htm)

