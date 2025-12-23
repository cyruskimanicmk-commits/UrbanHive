Internal User RBAC Matrix and Scope Rules
=======================================

This document defines the complete Role-Based Access Control (RBAC) system for internal UrbanHive users. The system enforces access control on every read and write path across the public website, desktop real estate management system, finance subsystem, and admin console.

## Scope Hierarchy

Scopes provide data-level access control beyond role permissions:

1. **County Scope**: Limits access to projects and data within specific Kenyan counties
2. **Project Scope**: Limits access to specific project data (parcels, plots, listings, deals)
3. **Department Scope**: Limits access within organizational departments (Sales, Finance, Marketing, etc.)
4. **Role Scope**: Hierarchical permissions within roles (Junior, Senior, Manager, Director)

## User Roles

### Super Admin Roles

#### Admin 1
- **Credentials**: Separate login, MFA required
- **Access**: Full system access except Admin 2's dedicated functions
- **Dual Control**: Required for high-risk actions with Admin 2
- **Dedicated Console**: Admin Console with elevated permissions
- **Scope**: Global (no county/project restrictions)

#### Admin 2
- **Credentials**: Separate login, MFA required
- **Access**: Full system access except Admin 1's dedicated functions
- **Dual Control**: Required for high-risk actions with Admin 1
- **Dedicated Console**: Admin Console with elevated permissions
- **Scope**: Global (no county/project restrictions)

### Operational Roles

#### System Admin
- **Scope**: Global
- **Permissions**: System configuration, user management, audit reviews
- **Restrictions**: Cannot access Admin 1/2 console, cannot perform dual-control actions

#### County Manager
- **Scope**: Assigned counties only
- **Permissions**: Project oversight, regional reporting, staff management within county
- **Subordinates**: Project Managers, Sales Agents in their counties

#### Project Manager
- **Scope**: Assigned projects only
- **Permissions**: Plot management, listing approval, deal oversight, team management
- **Subordinates**: Sales Agents, Field Staff for their projects

#### Sales Director
- **Scope**: Assigned counties or projects
- **Permissions**: Deal approvals, commission management, sales analytics
- **Subordinates**: Sales Agents, Sales Managers

#### Sales Manager
- **Scope**: Assigned projects
- **Permissions**: Deal reviews, team performance, lead assignment
- **Subordinates**: Sales Agents

#### Sales Agent
- **Scope**: Assigned projects
- **Permissions**: Lead management, deal creation, customer interaction
- **Restrictions**: Cannot approve deals, cannot modify pricing

#### Finance Director
- **Scope**: Global or assigned business units
- **Permissions**: Journal approvals, period close, financial reporting
- **Subordinates**: Finance Managers, Accountants

#### Finance Manager
- **Scope**: Assigned projects or regions
- **Permissions**: Payment processing, reconciliation, budget management
- **Subordinates**: Accountants, Cashiers

#### Accountant
- **Scope**: Assigned projects or transaction types
- **Permissions**: Journal entry creation, invoice management, basic reporting
- **Restrictions**: Cannot approve high-value transactions

#### Marketing Manager
- **Scope**: Assigned campaigns or regions
- **Permissions**: Campaign management, ad creation, analytics access
- **Subordinates**: Marketing Specialists

#### Marketing Specialist
- **Scope**: Assigned campaigns
- **Permissions**: Content creation, ad optimization, basic analytics
- **Restrictions**: Cannot publish ads without approval

#### Field Supervisor
- **Scope**: Assigned projects
- **Permissions**: Plot readiness checks, field operations, staff oversight
- **Subordinates**: Field Technicians

#### Field Technician
- **Scope**: Assigned plots/parcels
- **Permissions**: Beacon installation, survey data entry, basic plot updates
- **Restrictions**: Cannot modify legal status or pricing

## Permission Matrix

### Entity Permissions

| Entity | Operation | Admin1 | Admin2 | SysAdmin | CountyMgr | ProjMgr | SalesDir | SalesMgr | SalesAgent | FinDir | FinMgr | Acct | MktMgr | MktSpec | FieldSup | FieldTech |
|--------|-----------|--------|--------|----------|-----------|---------|----------|----------|------------|--------|--------|------|--------|---------|----------|-----------|
| Party | Read | ✓ | ✓ | ✓ | County | Project | County | Project | Project | Global | Project | Project | Global | Campaign | Project | Plot |
| Party | Create | ✓ | ✓ | ✓ | County | Project | County | Project | Project | - | - | - | - | - | - | - |
| Party | Update | ✓ | ✓ | ✓ | County | Project | County | Project | Own | - | - | - | - | - | - | - |
| Party | Delete | Admin2 | Admin1 | - | - | - | - | - | - | - | - | - | - | - | - | - |

| Entity | Operation | Admin1 | Admin2 | SysAdmin | CountyMgr | ProjMgr | SalesDir | SalesMgr | SalesAgent | FinDir | FinMgr | Acct | MktMgr | MktSpec | FieldSup | FieldTech |
|--------|-----------|--------|--------|----------|-----------|---------|----------|----------|------------|--------|--------|------|--------|---------|----------|-----------|
| Project | Read | ✓ | ✓ | ✓ | Own | Own | County | Project | Project | Global | Project | Project | Global | Region | Project | Project |
| Project | Create | Admin2 | Admin1 | - | - | - | - | - | - | - | - | - | - | - | - | - |
| Project | Update | Admin2 | Admin1 | ✓ | Limited | Limited | - | - | - | - | - | - | - | - | - | - |
| Project | State Change | Dual | Dual | - | - | Approval | - | - | - | - | - | - | - | - | - | - |

| Entity | Operation | Admin1 | Admin2 | SysAdmin | CountyMgr | ProjMgr | SalesDir | SalesMgr | SalesAgent | FinDir | FinMgr | Acct | MktMgr | MktSpec | FieldSup | FieldTech |
|--------|-----------|--------|--------|----------|-----------|---------|----------|----------|------------|--------|--------|------|--------|---------|----------|-----------|
| Plot | Read | ✓ | ✓ | ✓ | County | Project | County | Project | Project | Global | Project | Project | Global | Region | Project | Own |
| Plot | Create | ✓ | ✓ | ✓ | - | - | - | - | - | - | - | - | - | - | - | - |
| Plot | Update | ✓ | ✓ | ✓ | Limited | Limited | - | - | - | - | - | - | - | - | Limited | Limited |
| Plot | Status Change | ✓ | ✓ | ✓ | Approval | Approval | - | - | - | - | - | - | - | - | Approval | - |

| Entity | Operation | Admin1 | Admin2 | SysAdmin | CountyMgr | ProjMgr | SalesDir | SalesMgr | SalesAgent | FinDir | FinMgr | Acct | MktMgr | MktSpec | FieldSup | FieldTech |
|--------|-----------|--------|--------|----------|-----------|---------|----------|----------|------------|--------|--------|------|--------|---------|----------|-----------|
| Listing | Read | ✓ | ✓ | ✓ | County | Project | County | Project | Project | Global | Project | Project | Global | Region | Project | Project |
| Listing | Create | ✓ | ✓ | ✓ | - | Approval | - | - | - | - | - | - | - | - | - | - |
| Listing | Update | ✓ | ✓ | ✓ | - | Approval | - | - | - | - | - | - | - | - | - | - |
| Listing | Publish | Admin2 | Admin1 | - | - | Approval | - | - | - | - | - | - | - | - | - | - |

| Entity | Operation | Admin1 | Admin2 | SysAdmin | CountyMgr | ProjMgr | SalesDir | SalesMgr | SalesAgent | FinDir | FinMgr | Acct | MktMgr | MktSpec | FieldSup | FieldTech |
|--------|-----------|--------|--------|----------|-----------|---------|----------|----------|------------|--------|--------|------|--------|---------|----------|-----------|
| Deal | Read | ✓ | ✓ | ✓ | County | Project | County | Project | Own | Global | Project | Project | Global | Region | Project | - |
| Deal | Create | ✓ | ✓ | ✓ | - | - | - | Approval | Own | - | - | - | - | - | - | - |
| Deal | Update | ✓ | ✓ | ✓ | - | Approval | Approval | Approval | Own | - | - | - | - | - | - | - |
| Deal | Approve | Admin2 | Admin1 | - | - | - | Approval | - | - | - | - | - | - | - | - | - |

| Entity | Operation | Admin1 | Admin2 | SysAdmin | CountyMgr | ProjMgr | SalesDir | SalesMgr | SalesAgent | FinDir | FinMgr | Acct | MktMgr | MktSpec | FieldSup | FieldTech |
|--------|-----------|--------|--------|----------|-----------|---------|----------|----------|------------|--------|--------|------|--------|--------|----------|-----------|
| Receipt | Read | ✓ | ✓ | ✓ | County | Project | County | Project | Project | Global | Project | Own | Global | Region | Project | - |
| Receipt | Create | ✓ | ✓ | ✓ | - | - | - | - | Own | Approval | Approval | Own | - | - | - | - |
| Receipt | Post | ✓ | ✓ | ✓ | - | - | - | - | - | Approval | Approval | Approval | - | - | - | - |
| Receipt | Reverse | Admin2 | Admin1 | - | - | - | - | - | - | Approval | - | - | - | - | - | - |

| Entity | Operation | Admin1 | Admin2 | SysAdmin | CountyMgr | ProjMgr | SalesDir | SalesMgr | SalesAgent | FinDir | FinMgr | Acct | MktMgr | MktSpec | FieldSup | FieldTech |
|--------|-----------|--------|--------|----------|-----------|---------|----------|----------|------------|--------|--------|------|--------|--------|----------|-----------|
| Journal Entry | Read | ✓ | ✓ | ✓ | County | Project | County | Project | - | Global | Project | Own | Global | - | Project | - |
| Journal Entry | Create | ✓ | ✓ | ✓ | - | - | - | - | - | Approval | Approval | Own | - | - | - | - |
| Journal Entry | Post | Admin2 | Admin1 | - | - | - | - | - | - | Approval | - | - | - | - | - | - |
| Journal Entry | Reverse | Dual | Dual | - | - | - | - | - | - | Approval | - | - | - | - | - | - |

| Entity | Operation | Admin1 | Admin2 | SysAdmin | CountyMgr | ProjMgr | SalesDir | SalesMgr | SalesAgent | FinDir | FinMgr | Acct | MktMgr | MktSpec | FieldSup | FieldTech |
|--------|-----------|--------|--------|----------|-----------|---------|----------|----------|------------|--------|--------|------|--------|--------|----------|-----------|
| Task | Read | ✓ | ✓ | ✓ | County | Project | County | Project | Own | Global | Project | Project | Global | Own | Project | Own |
| Task | Create | ✓ | ✓ | ✓ | Project | Project | Project | Project | Own | Project | Project | Project | Project | Own | Project | Own |
| Task | Update | ✓ | ✓ | ✓ | Project | Project | Project | Project | Own | Project | Project | Project | Project | Own | Project | Own |
| Task | Approve | ✓ | ✓ | ✓ | Approval | Approval | Approval | Approval | - | Approval | Approval | - | Approval | - | Approval | - |

| Entity | Operation | Admin1 | Admin2 | SysAdmin | CountyMgr | ProjMgr | SalesDir | SalesMgr | SalesAgent | FinDir | FinMgr | Acct | MktMgr | MktSpec | FieldSup | FieldTech |
|--------|-----------|--------|--------|----------|-----------|---------|----------|----------|------------|--------|--------|------|--------|--------|----------|-----------|
| Approval | Read | ✓ | ✓ | ✓ | County | Project | County | Project | Own | Global | Project | Project | Global | Own | Project | Own |
| Approval | Create | ✓ | ✓ | ✓ | - | - | - | - | - | - | - | - | - | - | - | - |
| Approval | Approve | Own | Own | - | - | - | - | - | - | - | - | - | - | - | - | - |

| Entity | Operation | Admin1 | Admin2 | SysAdmin | CountyMgr | ProjMgr | SalesDir | SalesMgr | SalesAgent | FinDir | FinMgr | Acct | MktMgr | MktSpec | FieldSup | FieldTech |
|--------|-----------|--------|--------|----------|-----------|---------|----------|----------|------------|--------|--------|------|--------|--------|----------|-----------|
| Audit Event | Read | ✓ | ✓ | ✓ | County | Project | County | Project | - | Global | Project | Project | Global | - | Project | - |
| Audit Event | Create | System | System | System | System | System | System | System | System | System | System | System | System | System | System | System |
| Audit Event | Delete | - | - | - | - | - | - | - | - | - | - | - | - | - | - | - |

## Scope Rule Definitions

### County Scope
- Filters all queries by `project.county IN user.assigned_counties`
- Applied to: Project, Parcel, Plot, Listing, Deal, Receipt, Task, Approval
- Exception: Admin roles have no county restrictions

### Project Scope
- Filters by `entity.project_id IN user.assigned_projects`
- Applied to: Parcel, Plot, Listing, Deal, Receipt, Task, Approval
- Hierarchical: County Managers inherit all projects in their counties

### Department Scope
- Filters by `staff_profile.department IN user.allowed_departments`
- Applied to: Staff assignments, internal documents, department-specific entities

### Role Scope
- Hierarchical permissions within departments
- Example: Sales Agent < Sales Manager < Sales Director
- Escalation paths for approvals

## High-Risk Actions Requiring Dual Control

### Admin 1 + Admin 2 Required
- Publishing new listings
- Changing project states (Close/Terminate/Archive)
- Posting high-value journals (>KES 10M)
- Issuing refunds (>KES 500K)
- Reversing receipts
- Closing accounting periods
- Rotating API tokens/credentials
- Changing user roles/permissions
- Accessing encrypted backups

### Admin Approval Required (Either Admin 1 or 2)
- Deal approvals (>KES 5M)
- Price changes (>10% variance)
- Creating new projects
- Modifying payment schedules
- Granting elevated permissions

## AI Assistant RBAC Integration

The AI assistant operates strictly under the logged-in user's RBAC scope:
- No direct database queries
- Only approved tools exposed by integration layer
- User confirmation required for operational writes
- Admin 1/2 approval for high-impact actions
- Audit logging of all AI interactions

## Implementation Notes

- Scopes implemented as database row-level security (RLS) policies
- Permission checks on every API endpoint
- Audit events logged for all permission denials
- Session tokens include scope metadata
- Cache invalidation on role/permission changes
