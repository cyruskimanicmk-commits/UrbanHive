# UrbanHive AI Access Layer - RBAC Matrix and Field Masking Rules

## Overview

This document defines the Role-Based Access Control (RBAC) matrix and field masking rules for the AI Access Layer. These rules ensure that AI assistants can only access data appropriate to the user's role, with automatic field masking for sensitive information.

## Role Definitions

### 1. sales_agent
- **Description**: Field sales representatives handling leads and property viewings
- **Scope**: Assigned territories, projects, and leads
- **Primary Access**: Customer-facing data, sales pipeline, basic analytics

### 2. finance_officer
- **Description**: Accounting and finance staff managing payments and reconciliations
- **Scope**: Financial data for assigned projects/departments
- **Primary Access**: Financial records, reconciliation data, payment processing

### 3. admin
- **Description**: System administrators with full access
- **Scope**: All data across the system
- **Primary Access**: Complete system access for management and troubleshooting

### 4. marketing_manager
- **Description**: Marketing team managing campaigns and analytics
- **Scope**: Marketing data and campaign performance
- **Primary Access**: Marketing metrics, campaign data, lead attribution

## Tool Permission Matrix

| Tool | sales_agent | finance_officer | admin | marketing_manager |
|------|-------------|-----------------|-------|-------------------|
| get_listings | ✓ | ✓ | ✓ | ✓ |
| get_leads | ✓ (assigned only) | ✓ (all) | ✓ | ✓ (marketing leads) |
| get_deal_pipeline | ✓ (assigned) | ✓ | ✓ | ❌ |
| get_receipts | ❌ | ✓ (assigned projects) | ✓ | ❌ |
| get_reconciliation_status | ❌ | ✓ (assigned dept) | ✓ | ❌ |
| get_project_profitability | ❌ | ✓ (assigned projects) | ✓ | ❌ |
| get_marketing_insights | ❌ | ❌ | ✓ | ✓ |
| metrics_query | ✓ (limited metrics) | ✓ (finance metrics) | ✓ | ✓ (marketing metrics) |
| task_coach | ✓ | ✓ | ✓ | ✓ |
| write_proposal | ✓ (limited) | ✓ (finance ops) | ✓ | ✓ (campaign updates) |

## Row-Level Security (RLS) Filters

### Sales Agent Scope
```python
{
    'leads': {
        'assigned_to': 'current_user_id',
        'territory__in': user_territories,
    },
    'listings': {
        'project_id__in': assigned_projects,
        'county__in': user_territories,
    },
    'deal_pipeline': {
        'sales_agent_id': 'current_user_id',
    },
}
```

### Finance Officer Scope
```python
{
    'receipts': {
        'project_id__in': assigned_projects,
        'department__in': user_departments,
    },
    'reconciliation': {
        'department__in': user_departments,
    },
    'project_profitability': {
        'project_id__in': assigned_projects,
    },
}
```

### Marketing Manager Scope
```python
{
    'leads': {
        'source__in': ['marketing', 'campaign', 'social'],
    },
    'marketing_insights': {
        'campaign_owner': 'current_user_id',
    },
}
```

## Field Masking Rules

### Global Masking Rules
All roles have the following fields masked universally:
- `password`: Always masked as "***"
- `secret_key`: Always masked as "***"
- `api_key`: Always masked as "***"
- `oauth_token`: Always masked as "***"

### Role-Specific Field Masking

#### Sales Agent Masking
```python
{
    'leads': [
        'phone',      # Masked as "***-***-****"
        'email',      # Masked as "****@****.***"
        'address',    # Masked as "**** ****"
        'full_name',  # Masked as "**** ****"
    ],
    'finance': ['all'],  # All finance fields masked
    'marketing': [
        'campaign_cost',    # Masked as "***"
        'budget',          # Masked as "***"
    ],
}
```

#### Finance Officer Masking
```python
{
    'leads': [],  # No masking for leads
    'finance': [],  # No masking for finance
    'marketing': [
        'campaign_cost',  # Masked as "***"
        'budget',        # Masked as "***"
    ],
    'admin': [
        'system_config',  # Masked as "***"
        'api_keys',      # Masked as "***"
    ],
}
```

#### Admin Masking
```python
{
    # No masking - full access
    'leads': [],
    'finance': [],
    'marketing': [],
    'admin': [],
}
```

#### Marketing Manager Masking
```python
{
    'leads': [
        'phone',    # Masked as "***-***-****"
        'address',  # Masked as "**** ****"
    ],
    'finance': ['all'],  # All finance fields masked
    'admin': [
        'system_config',  # Masked as "***"
        'user_permissions', # Masked as "***"
    ],
}
```

## Metric Access Control

### Available Metrics by Role

#### Sales Agent Metrics
- `lead_to_visit_rate`
- `visit_to_reservation_rate`
- `demand_ranking_drivers` (county/locality level only)

#### Finance Officer Metrics
- `cleared_deposit_conversion`
- `overdue_installment_volume`
- `reconciliation_breaks`
- `approval_bottlenecks`

#### Admin Metrics
- All metrics available
- Can query employee-level data (with explicit consent)

#### Marketing Manager Metrics
- `lead_to_visit_rate`
- `demand_ranking_drivers`
- `approval_bottlenecks`

### Metric Dimension Restrictions

```python
METRIC_DIMENSION_RULES = {
    'lead_to_visit_rate': {
        'allowed_dimensions': ['county', 'locality', 'project', 'time_period'],
        'restricted_dimensions': ['employee_id', 'user_id'],
        'aggregation_level': 'county',  # Minimum aggregation
    },
    'reconciliation_breaks': {
        'allowed_dimensions': ['county', 'locality', 'project', 'break_type'],
        'restricted_dimensions': ['employee_id', 'customer_id'],
        'aggregation_level': 'project',
    },
    'demand_ranking_drivers': {
        'allowed_dimensions': ['county', 'locality', 'property_type'],
        'restricted_dimensions': ['employee_id', 'specific_listing_id'],
        'aggregation_level': 'county',
    },
}
```

## Write Operation Permissions

### Write Proposal Permissions

| Operation Type | sales_agent | finance_officer | admin | marketing_manager |
|----------------|-------------|-----------------|-------|-------------------|
| create_lead | ✓ | ❌ | ✓ | ✓ |
| update_lead_status | ✓ (assigned) | ❌ | ✓ | ❌ |
| create_reservation | ✓ (assigned) | ❌ | ✓ | ❌ |
| update_listing | ❌ | ❌ | ✓ | ❌ |
| refund_payment | ❌ | ✓ (approval req) | ✓ | ❌ |
| journal_entry | ❌ | ✓ (approval req) | ✓ | ❌ |
| reconcile_transaction | ❌ | ✓ | ✓ | ❌ |
| update_campaign | ❌ | ❌ | ✓ | ✓ |
| create_task | ✓ | ✓ | ✓ | ✓ |

### Approval Requirements

#### High-Risk Operations (Always Require Approval)
- `refund_payment`: Requires Finance Manager approval
- `journal_entry`: Requires CFO or Admin approval
- `bulk_update`: Requires Admin approval
- `system_configuration`: Requires Admin approval

#### Medium-Risk Operations (Require Approval Based on Amount/Impact)
- `large_refund` (> KES 100,000): Requires Manager approval
- `inventory_adjustment`: Requires Supervisor approval
- `permission_change`: Requires Admin approval

### Step-Up Authentication Requirements

#### 2FA Required Operations
- Any operation involving financial data > KES 50,000
- Reconciliation adjustments
- Employee data access
- System configuration changes
- Bulk operations (>10 records)

#### Time-Based Restrictions
- Financial operations: 9 AM - 5 PM business hours only
- System changes: Outside peak hours (10 PM - 6 AM)
- Bulk operations: Weekdays only

## Delegation Policies

### Temporary Role Elevation
- **Purpose**: Allow temporary access for specific tasks
- **Duration**: Maximum 24 hours
- **Approval**: Requires current role supervisor
- **Audit**: All actions logged with delegation context

### Cross-Functional Access
- **Sales to Finance**: Read-only access to basic financial status
- **Finance to Sales**: Read-only access to deal pipeline
- **Marketing to Sales**: Read-only access to lead conversion metrics

## Implementation in Code

### Permission Checking Function
```python
def check_tool_permission(user, tool_name, context=None):
    """
    Check if user has permission to execute a tool.
    """
    user_role = get_user_role(user)
    tool_permissions = TOOL_PERMISSIONS.get(tool_name, [])

    if user_role not in tool_permissions:
        return False

    # Check delegation policies
    if context and context.get('delegation_policy'):
        return check_delegation_permission(user, tool_name, context['delegation_policy'])

    return True
```

### Field Masking Implementation
```python
def apply_field_masking(data, user, tool_name):
    """
    Apply field masking based on user role and tool.
    """
    user_role = get_user_role(user)
    masking_rules = FIELD_MASKING_RULES.get(user_role, {})

    # Apply global masking first
    data = apply_global_masking(data)

    # Apply role-specific masking
    for category, fields in masking_rules.items():
        if fields == ['all']:
            data = mask_all_fields_in_category(data, category)
        else:
            for field in fields:
                data = mask_field(data, field)

    return data
```

### Scope Filtering Implementation
```python
def apply_row_level_security(queryset, user, tool_name):
    """
    Apply row-level security filters to queryset.
    """
    user_role = get_user_role(user)
    scope_filters = ROW_LEVEL_FILTERS.get(user_role, {})

    filters = scope_filters.get(tool_name, {})
    if filters:
        # Apply user-specific filters
        if 'current_user_id' in str(filters):
            filters = replace_current_user(filters, user.id)

        queryset = queryset.filter(**filters)

    return queryset
```

## Audit and Compliance

### Audit Logging Requirements
- All permission checks logged
- Field masking events recorded
- Scope filter applications tracked
- Delegation policy usage monitored

### Compliance Checks
- Regular review of role assignments
- Automated audit of high-risk operations
- Quarterly access review reports
- Incident response procedures for breaches

### Monitoring and Alerts
- Failed permission attempts alerted
- Unusual access patterns flagged
- Role change notifications sent
- Compliance violation reports generated

## Testing Strategy

### Unit Tests
- Permission matrix validation
- Field masking accuracy
- Scope filter correctness
- Role transition handling

### Integration Tests
- End-to-end permission enforcement
- Multi-role scenario testing
- Delegation policy validation
- Audit log completeness

### Security Testing
- Permission bypass attempts
- Field masking circumvention
- Scope filter injection
- Audit log tampering detection

## Maintenance Procedures

### Role Updates
1. Update role definitions in code
2. Modify permission matrices
3. Update field masking rules
4. Test all affected tools
5. Update documentation
6. Notify affected users

### New Tool Addition
1. Define tool permissions for all roles
2. Implement scope filters
3. Configure field masking
4. Add to audit logging
5. Update OpenAPI specification
6. Test with all roles

### Emergency Access
1. Admin can grant temporary elevated access
2. All actions logged with emergency flag
3. Automatic expiration after 24 hours
4. Post-incident review required
