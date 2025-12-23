# Power BI RLS and OLS Design
## Row Level Security and Object Level Security Aligned to RBAC

---

## Overview

Power BI security mirrors the RBAC system used by REMS and AFMS, ensuring consistent access control across all modules. Security is enforced through:

1. **Row Level Security (RLS)**: Filters data by county, project, and department scope
2. **Object Level Security (OLS)**: Hides sensitive tables/fields from non-authorized users
3. **Security Bridge Table**: Maps user identities to allowed scopes

---

## Security Bridge Table

### Structure

The `bridge_security` table maps Entra ID user identities to their allowed scopes:

```sql
CREATE TABLE bridge_security (
  id UUID PRIMARY KEY,
  user_id UUID,              -- Entra ID user ID
  user_email VARCHAR(255),  -- User email (for Power BI USERPRINCIPALNAME())
  county_code VARCHAR(10),  -- KE-001 to KE-047 (NULL = all counties)
  project_id UUID,          -- Specific project (NULL = all projects in county)
  department_code VARCHAR(50), -- Department code (NULL = all departments)
  role VARCHAR(50),         -- User role
  is_admin BOOLEAN,         -- Admin 1 or Admin 2
  is_active BOOLEAN,
  created_at TIMESTAMP,
  updated_at TIMESTAMP
);
```

### Population

The Security Bridge table is populated from the same RBAC service used by REMS and AFMS:

1. **Source**: RBAC Service API (`/api/v1/rbac/user-scopes/{user_id}`)
2. **Sync Frequency**: Real-time (on user login or scope change)
3. **Update Trigger**: User scope changes in REMS/AFMS

### Example Data

```sql
-- Admin 1: Global access
INSERT INTO bridge_security VALUES (
  'uuid-1', 'admin1@urbanhive.com', NULL, NULL, NULL, 'admin1', TRUE, TRUE
);

-- Sales Manager: Nairobi County, Sales Department
INSERT INTO bridge_security VALUES (
  'uuid-2', 'sales.mgr@urbanhive.com', 'KE-047', NULL, 'sales', 'sales_manager', FALSE, TRUE
);

-- Project Manager: Specific Project
INSERT INTO bridge_security VALUES (
  'uuid-3', 'proj.mgr@urbanhive.com', 'KE-047', 'project-uuid', NULL, 'project_manager', FALSE, TRUE
);
```

---

## Row Level Security (RLS) Rules

### County-Level RLS

**Rule Name:** `County Access`

**DAX Expression:**
```dax
[County Access] = 
VAR UserCounties = 
  CALCULATETABLE(
    VALUES(bridge_security[county_code]),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_active] = TRUE,
    NOT ISBLANK(bridge_security[county_code])
  )
VAR IsAdmin = 
  CALCULATE(
    COUNTROWS(bridge_security),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_admin] = TRUE,
    bridge_security[is_active] = TRUE
  ) > 0
RETURN
  IF(
    IsAdmin,
    TRUE(),
    COUNTROWS(
      FILTER(
        VALUES(dim_location[county_code]),
        dim_location[county_code] IN UserCounties
      )
    ) > 0
  )
```

**Applied To:**
- `dim_location`
- `dim_project` (via `location_key`)
- All fact tables (via `project_key` or `location_key`)

---

### Project-Level RLS

**Rule Name:** `Project Access`

**DAX Expression:**
```dax
[Project Access] = 
VAR UserProjects = 
  CALCULATETABLE(
    VALUES(bridge_security[project_id]),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_active] = TRUE,
    NOT ISBLANK(bridge_security[project_id])
  )
VAR UserCounties = 
  CALCULATETABLE(
    VALUES(bridge_security[county_code]),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_active] = TRUE,
    NOT ISBLANK(bridge_security[county_code])
  )
VAR IsAdmin = 
  CALCULATE(
    COUNTROWS(bridge_security),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_admin] = TRUE,
    bridge_security[is_active] = TRUE
  ) > 0
RETURN
  IF(
    IsAdmin,
    TRUE(),
    OR(
      COUNTROWS(
        FILTER(
          VALUES(dim_project[project_id]),
          dim_project[project_id] IN UserProjects
        )
      ) > 0,
      COUNTROWS(
        FILTER(
          VALUES(dim_project[project_id]),
          dim_project[location_key] IN 
            FILTER(
              VALUES(dim_location[location_key]),
              dim_location[county_code] IN UserCounties
            )
        )
      ) > 0
    )
  )
```

**Applied To:**
- `dim_project`
- All fact tables (via `project_key`)

---

### Department-Level RLS

**Rule Name:** `Department Access`

**DAX Expression:**
```dax
[Department Access] = 
VAR UserDepartments = 
  CALCULATETABLE(
    VALUES(bridge_security[department_code]),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_active] = TRUE,
    NOT ISBLANK(bridge_security[department_code])
  )
VAR IsAdmin = 
  CALCULATE(
    COUNTROWS(bridge_security),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_admin] = TRUE,
    bridge_security[is_active] = TRUE
  ) > 0
RETURN
  IF(
    IsAdmin,
    TRUE(),
    COUNTROWS(
      FILTER(
        VALUES(dim_department[department_code]),
        dim_department[department_code] IN UserDepartments
      )
    ) > 0
  )
```

**Applied To:**
- `dim_department`
- `fact_journals` (via `department_key`)
- `fact_payroll_summaries` (via `department_key`)
- `fact_procurement_spend` (via `department_key`)

---

### Combined RLS Rule

**Rule Name:** `Combined Scope Access`

**DAX Expression:**
```dax
[Combined Scope Access] = 
[County Access] && [Project Access] && [Department Access]
```

**Applied To:**
- All fact tables (enforces all three scopes)

---

## Object Level Security (OLS) Rules

### Finance Tables (OLS)

**Restricted Tables:**
- `fact_journals`
- `fact_payroll_summaries`
- `fact_receivables` (line-item details)

**Access Rules:**
- **Finance Department**: Full access
- **Admin 1, Admin 2**: Full access
- **All Others**: No access (table hidden)

**Implementation:**
```dax
// OLS Rule: Finance Tables Access
[Finance Tables Access] = 
VAR UserDepartments = 
  CALCULATETABLE(
    VALUES(bridge_security[department_code]),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_active] = TRUE
  )
VAR IsFinance = 
  COUNTROWS(
    FILTER(
      UserDepartments,
      [department_code] = "finance"
    )
  ) > 0
VAR IsAdmin = 
  CALCULATE(
    COUNTROWS(bridge_security),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_admin] = TRUE,
    bridge_security[is_active] = TRUE
  ) > 0
RETURN
  IsFinance || IsAdmin
```

---

### Payroll Fields (OLS)

**Restricted Fields:**
- `fact_payroll_summaries[gross_salary_kes]`
- `fact_payroll_summaries[tax_withheld_kes]`
- `fact_payroll_summaries[net_salary_kes]`
- `fact_commissions[commission_rate]`
- `fact_commissions[commission_amount_kes]`

**Access Rules:**
- **HR Department**: Full access
- **Finance Department**: Full access
- **Admin 1, Admin 2**: Full access
- **All Others**: Field hidden (returns BLANK())

**Implementation:**
```dax
// OLS Rule: Payroll Fields Access
[Payroll Fields Access] = 
VAR UserDepartments = 
  CALCULATETABLE(
    VALUES(bridge_security[department_code]),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_active] = TRUE
  )
VAR IsHR = 
  COUNTROWS(
    FILTER(
      UserDepartments,
      [department_code] = "hr"
    )
  ) > 0
VAR IsFinance = 
  COUNTROWS(
    FILTER(
      UserDepartments,
      [department_code] = "finance"
    )
  ) > 0
VAR IsAdmin = 
  CALCULATE(
    COUNTROWS(bridge_security),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_admin] = TRUE,
    bridge_security[is_active] = TRUE
  ) > 0
RETURN
  IsHR || IsFinance || IsAdmin

// Masked Measure
[Gross Salary (Masked)] = 
IF(
  [Payroll Fields Access],
  SUM(fact_payroll_summaries[gross_salary_kes]),
  BLANK()
)
```

---

### Customer PII Fields (OLS)

**Restricted Fields:**
- `dim_customer[email]`
- `dim_customer[phone]`
- `dim_customer[national_id]`
- `dim_customer[kra_pin]`

**Access Rules:**
- **Sales Department**: Full access (with consent flags)
- **Customer Service**: Full access (with consent flags)
- **Admin 1, Admin 2**: Full access
- **All Others**: Field hidden (returns BLANK())

**Implementation:**
```dax
// OLS Rule: Customer PII Access
[Customer PII Access] = 
VAR UserDepartments = 
  CALCULATETABLE(
    VALUES(bridge_security[department_code]),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_active] = TRUE
  )
VAR IsSales = 
  COUNTROWS(
    FILTER(
      UserDepartments,
      [department_code] = "sales"
    )
  ) > 0
VAR IsCustomerService = 
  COUNTROWS(
    FILTER(
      UserDepartments,
      [department_code] = "customer_service"
    )
  ) > 0
VAR IsAdmin = 
  CALCULATE(
    COUNTROWS(bridge_security),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_admin] = TRUE,
    bridge_security[is_active] = TRUE
  ) > 0
RETURN
  IsSales || IsCustomerService || IsAdmin

// Masked Measure
[Customer Email (Masked)] = 
IF(
  [Customer PII Access],
  VALUES(dim_customer[email]),
  BLANK()
)
```

---

## Field Masking (Aggregation Rules)

### Non-Finance Users: Aggregated Totals Only

**Rule:** Sales and Marketing users see aggregated totals but not line-item details.

**Implementation:**
```dax
// Aggregated Receivables (for non-finance users)
[Total Receivables (Aggregated)] = 
VAR UserDepartments = 
  CALCULATETABLE(
    VALUES(bridge_security[department_code]),
    bridge_security[user_email] = USERPRINCIPALNAME(),
    bridge_security[is_active] = TRUE
  )
VAR IsFinance = 
  COUNTROWS(
    FILTER(
      UserDepartments,
      [department_code] = "finance"
    )
  ) > 0
RETURN
  IF(
    IsFinance,
    SUM(fact_receivables[outstanding_amount_kes]),
    // Aggregated by project only (no invoice details)
    SUMX(
      VALUES(dim_project[project_id]),
      CALCULATE(SUM(fact_receivables[outstanding_amount_kes]))
    )
  )
```

---

## RLS Testing

### Test Cases

**Test 1: County Scope**
- User: `sales.agent@urbanhive.com` (Nairobi County only)
- Expected: Can see only Nairobi projects and deals
- Verify: `COUNTROWS(fact_deals)` = deals in Nairobi only

**Test 2: Project Scope**
- User: `proj.mgr@urbanhive.com` (Specific project only)
- Expected: Can see only that project's data
- Verify: `COUNTROWS(fact_deals)` = deals in that project only

**Test 3: Department Scope**
- User: `sales.mgr@urbanhive.com` (Sales department only)
- Expected: Can see sales data, not finance journals
- Verify: `COUNTROWS(fact_journals)` = 0 (table hidden)

**Test 4: Admin Override**
- User: `admin1@urbanhive.com` (Admin 1)
- Expected: Can see all data (no RLS filters)
- Verify: `COUNTROWS(fact_deals)` = all deals

---

## Security Bridge Table Refresh

### Real-Time Sync

**Trigger:** User login or scope change in REMS/AFMS

**Process:**
1. REMS/AFMS emits `UserScopeChanged` event
2. Integration Layer updates `bridge_security` table
3. Power BI dataset refresh (if needed)
4. User's RLS filters updated immediately

### Batch Sync

**Schedule:** Daily at 01:00 EAT

**Process:**
1. Query RBAC Service for all active users
2. Upsert `bridge_security` table
3. Log sync results to `analytics_audit_log`

---

## Security Audit

### Audit Events

**Logged Events:**
- RLS filter application (user, tables filtered, row count)
- OLS field access (user, field accessed, masked/unmasked)
- Security Bridge table updates (user, scope changes)

**Storage:**
- `analytics_audit_log` table
- Immutable audit trail
- 7-year retention

---

## Implementation Checklist

- [ ] Create `bridge_security` table in Analytics Store
- [ ] Populate Security Bridge table from RBAC Service
- [ ] Create RLS rules in Power BI datasets
- [ ] Create OLS rules for finance/payroll tables
- [ ] Create OLS rules for customer PII fields
- [ ] Implement field masking measures
- [ ] Test RLS with sample users
- [ ] Test OLS with sample users
- [ ] Set up Security Bridge table refresh
- [ ] Configure audit logging

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: Power BI Admin Team  
**Approvers**: Admin 1, Admin 2







