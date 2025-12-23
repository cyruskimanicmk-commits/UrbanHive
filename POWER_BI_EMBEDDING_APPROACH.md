# Power BI Embedding Approach
## Secure Embedding in REMS with Entra ID Authentication

---

## Overview

Power BI dashboards are embedded directly into REMS, providing seamless access to analytics without users leaving the operational console. All embedding uses secure authentication with Entra ID and enforces the same RBAC scopes as REMS.

---

## Authentication Flow

### 1. User Authentication

```
User → REMS Login (Entra ID)
    ↓
REMS validates user credentials
    ↓
REMS stores user session (JWT token)
    ↓
User navigates to embedded dashboard
```

### 2. Embed Token Request

```
REMS → Power BI REST API
    ↓
Request embed token for user
    ↓
Power BI validates user's RBAC scopes
    ↓
Power BI issues embed token (1 hour TTL)
    ↓
REMS receives embed token
```

### 3. Dashboard Embedding

```
REMS → Power BI Embedded Service
    ↓
Load dashboard with embed token
    ↓
Power BI applies RLS filters
    ↓
Dashboard rendered in REMS iframe
```

---

## Implementation

### REMS Backend: Embed Token Endpoint

**Endpoint:** `POST /api/v1/powerbi/embed-token`

**Request:**
```json
{
  "report_id": "report-uuid",
  "workspace_id": "workspace-uuid",
  "user_email": "user@urbanhive.com"
}
```

**Response:**
```json
{
  "embed_token": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "embed_url": "https://app.powerbi.com/reportEmbed?reportId=...",
  "token_expires_at": "2024-01-01T13:00:00Z"
}
```

**Implementation:**
```python
# REMS: powerbi/views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
import requests

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def get_embed_token(request):
    """
    Get Power BI embed token for authenticated user
    """
    user = request.user
    report_id = request.data.get('report_id')
    workspace_id = request.data.get('workspace_id')
    
    # Get service principal token
    service_token = get_service_principal_token()
    
    # Request embed token from Power BI
    url = f"https://api.powerbi.com/v1.0/myorg/groups/{workspace_id}/reports/{report_id}/GenerateToken"
    
    headers = {
        "Authorization": f"Bearer {service_token}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "accessLevel": "View",
        "identities": [
            {
                "username": user.email,
                "roles": get_user_roles(user),  # From RBAC service
                "datasets": [report_id]
            }
        ]
    }
    
    response = requests.post(url, headers=headers, json=payload)
    embed_data = response.json()
    
    return Response({
        "embed_token": embed_data["token"],
        "embed_url": embed_data["embedUrl"],
        "token_expires_at": embed_data.get("expiration")
    })
```

---

### REMS Frontend: Dashboard Embedding

**Component:** `PowerBIDashboard.vue`

```vue
<template>
  <div class="powerbi-dashboard">
    <iframe
      v-if="embedUrl"
      :src="embedUrl"
      frameborder="0"
      width="100%"
      height="800px"
      allowfullscreen
    ></iframe>
    <div v-else class="loading">Loading dashboard...</div>
  </div>
</template>

<script>
export default {
  name: 'PowerBIDashboard',
  props: {
    reportId: {
      type: String,
      required: true
    },
    workspaceId: {
      type: String,
      required: true
    }
  },
  data() {
    return {
      embedUrl: null,
      token: null
    }
  },
  async mounted() {
    await this.loadEmbedToken()
  },
  methods: {
    async loadEmbedToken() {
      try {
        const response = await this.$http.post('/api/v1/powerbi/embed-token', {
          report_id: this.reportId,
          workspace_id: this.workspaceId,
          user_email: this.$store.state.user.email
        })
        
        this.token = response.data.embed_token
        this.embedUrl = `${response.data.embed_url}&access_token=${this.token}`
      } catch (error) {
        console.error('Failed to load embed token:', error)
        this.$notify.error('Failed to load dashboard')
      }
    }
  }
}
</script>
```

---

## Embedded Dashboards

### Executive Scorecard

**Route:** `/dashboard/executive`

**Report ID:** `executive-scorecard-report-id`

**Access:** C-suite, Admin 1, Admin 2

**Metrics:**
- Total Revenue
- Pipeline Value
- Cash Collection Efficiency
- Deals Closed

---

### Sales Pipeline

**Route:** `/dashboard/sales`

**Report ID:** `sales-pipeline-report-id`

**Access:** Sales team, Sales Managers

**Metrics:**
- Pipeline stages
- Conversion rates
- Time to close
- Sales performance by agent

**RLS:** By county, project, department scope

---

### Marketing Attribution

**Route:** `/dashboard/marketing`

**Report ID:** `marketing-attribution-report-id`

**Access:** Marketing team, Marketing Managers

**Metrics:**
- Campaign performance
- Funnel conversion by source
- ROI and ROAS
- Demand-based listing rank

**RLS:** By campaign and channel scope

---

### Operations Throughput

**Route:** `/dashboard/operations`

**Report ID:** `operations-throughput-report-id`

**Access:** Operations team, Project Managers

**Metrics:**
- Inventory status
- Project health
- Transfer readiness gates
- Throughput metrics

**RLS:** By county and project scope

---

### Finance Integrity

**Route:** `/dashboard/finance`

**Report ID:** `finance-integrity-report-id`

**Access:** Finance team, Finance Managers, Admin 1, Admin 2

**Metrics:**
- Receivables aging
- Journal balance
- Reconciliation status
- Refunds and reversals

**RLS:** By county, project, department scope

**OLS:** Full access (finance workspace only)

---

### Reconciliation Backlog

**Route:** `/dashboard/reconciliation`

**Report ID:** `reconciliation-backlog-report-id`

**Access:** Finance team, Finance Managers, Admin 1, Admin 2

**Metrics:**
- Pending reconciliations
- Reconciliation breaks
- Subledger to GL variance

**RLS:** By county, project, department scope

---

### Refunds and Reversals

**Route:** `/dashboard/refunds`

**Report ID:** `refunds-reversals-report-id`

**Access:** Finance team, Finance Managers, Admin 1, Admin 2

**Metrics:**
- Refund status
- Reversal audit trail
- Refund rate
- Chargeback rate

**RLS:** By county, project, department scope

---

### Transfer Readiness Gates

**Route:** `/dashboard/transfers`

**Report ID:** `transfer-readiness-report-id`

**Access:** Operations team, Project Managers, Legal team

**Metrics:**
- Transfer checklist status
- Legal readiness
- Finance clearance
- Document pack status

**RLS:** By county and project scope

---

## Export Controls

### Power BI Export Restrictions

**Restrictions:**
- Exports from Power BI are logged
- Exports > 1000 rows require approval
- Exports > 10 per day trigger alert
- After-hours exports trigger alert

**Implementation:**
- Power BI REST API webhook on export
- Log to `analytics_audit_log`
- Alert Admin 1 and Admin 2 if threshold exceeded

---

### Alternative Export: REMS ExportJob

**Approved Export Workflow:**

1. User requests export in REMS
2. REMS creates `ExportJob` record
3. Export requires approval (if > 1000 rows)
4. Approved export generates file
5. File stored in secure location
6. User notified when ready
7. Download logged to audit trail

**Formats:**
- Excel (.xlsx)
- CSV (.csv)
- Google Sheets (via API)

**Audit:**
- All exports logged to `analytics_audit_log`
- Includes user, rows exported, format, timestamp

---

## Token Management

### Token Lifetime

**Default:** 1 hour

**Refresh:**
- Token refreshed automatically before expiry
- Refresh triggered 5 minutes before expiry
- Seamless user experience (no re-authentication)

**Implementation:**
```javascript
// REMS Frontend: Token refresh
setInterval(() => {
  const tokenExpiry = this.tokenExpiresAt
  const now = new Date()
  const fiveMinutes = 5 * 60 * 1000
  
  if (tokenExpiry - now < fiveMinutes) {
    this.loadEmbedToken()
  }
}, 60000) // Check every minute
```

---

## Security Considerations

### Token Storage

**Backend:**
- Tokens stored in memory only
- Never logged or persisted
- Expired tokens discarded

**Frontend:**
- Tokens stored in component state
- Not in localStorage or sessionStorage
- Cleared on component unmount

---

### RLS Enforcement

**Verification:**
- RLS filters applied server-side by Power BI
- User's RBAC scopes passed in embed token request
- Power BI validates scopes against Security Bridge table

**Testing:**
- Test with different user scopes
- Verify data filtered correctly
- Verify admin users see all data

---

## Error Handling

### Token Expiry

**Handling:**
- Automatic token refresh
- User notification if refresh fails
- Redirect to login if authentication expired

---

### Dashboard Load Failure

**Handling:**
- Retry with exponential backoff (max 3 attempts)
- User notification with error message
- Fallback to REMS native reports if Power BI unavailable

---

## Performance Optimization

### Lazy Loading

**Implementation:**
- Dashboards loaded only when user navigates to route
- Embed token requested on-demand
- Iframe loaded after token received

---

### Caching

**Token Caching:**
- Tokens cached in memory (1 hour TTL)
- Shared across dashboard instances for same user
- Invalidated on user logout

---

## Monitoring

### Embed Metrics

**Tracked:**
- Embed token requests
- Token refresh count
- Dashboard load time
- Dashboard load failures

**Storage:**
- `analytics_audit_log` table
- Immutable audit trail

---

## Implementation Checklist

- [ ] Create Power BI embed token endpoint in REMS
- [ ] Implement frontend dashboard component
- [ ] Configure embed token authentication
- [ ] Set up RLS enforcement
- [ ] Implement export controls
- [ ] Set up token refresh mechanism
- [ ] Configure error handling
- [ ] Set up monitoring and logging
- [ ] Test with different user scopes
- [ ] Document dashboard routes

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: REMS Development Team







