# Marketing RBAC & Approval Matrix

## Overview

This document defines the Role-Based Access Control (RBAC) matrix and approval workflows for the UrbanHive marketing ecosystem, ensuring proper governance across REMS orchestration, platform publishing, and AFMS confirmations.

## Architecture Principles

1. **Website/Landing Pages**: Read-optimized, fast acquisition surfaces
2. **Integration Layer**: All writes routed through with signed webhooks, idempotency, retries, DLQ
3. **REMS**: Only operational console for listings, sales workflow, approvals, marketing execution
4. **AFMS**: Only source of truth for monetary facts, reconciliations, journals, period controls

## Role Hierarchy

### System Roles

| Role | Code | Description | Trust Level |
|------|------|-------------|-------------|
| Super Admin | `SUPER_ADMIN` | Full system access, can delegate all permissions | 10 |
| Admin 1 | `ADMIN_1` | Primary admin for dual-control approvals | 9 |
| Admin 2 | `ADMIN_2` | Secondary admin for dual-control approvals | 9 |
| Marketing Manager | `MARKETING_MANAGER` | Manages campaigns, approves content | 7 |
| Marketing Specialist | `MARKETING_SPECIALIST` | Creates and optimizes campaigns | 5 |
| Content Creator | `CONTENT_CREATOR` | Creates content briefs and drafts | 4 |
| Sales Manager | `SALES_MANAGER` | Views marketing analytics, manages leads | 6 |
| Sales Agent | `SALES_AGENT` | Views assigned leads, limited analytics | 3 |
| Finance Manager | `FINANCE_MANAGER` | Views spend reports, reconciliation | 6 |
| Finance Officer | `FINANCE_OFFICER` | Views payment reports | 4 |
| Viewer | `VIEWER` | Read-only access to dashboards | 1 |

### RBAC Scopes

All permissions are scoped by:
- **County**: Geographic scope (e.g., Nairobi, Kiambu)
- **Project**: Specific real estate project
- **Department**: Organizational unit

## Permission Matrix

### Marketing Orchestration

| Action | Super Admin | Admin 1/2 | Marketing Manager | Marketing Specialist | Content Creator | Sales Manager | Viewer |
|--------|-------------|-----------|-------------------|---------------------|-----------------|---------------|--------|
| Create Content Brief | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| Approve Content Brief | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Create Campaign (Draft) | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| Submit for Review | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| Approve Campaign (Low Risk) | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Approve Campaign (Medium Risk) | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Approve Campaign (High Risk) | ✅ | ✅ (dual) | ❌ | ❌ | ❌ | ❌ | ❌ |
| Publish Campaign | ✅ | ✅ | ✅ (+ step-up) | ❌ | ❌ | ❌ | ❌ |
| Pause/Resume Campaign | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| Change Spend (< KES 5K) | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |
| Change Spend (KES 5K-50K) | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Change Spend (> KES 50K) | ✅ | ✅ (dual) | ❌ | ❌ | ❌ | ❌ | ❌ |
| View Campaign Analytics | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

### Platform Connections

| Action | Super Admin | Admin 1/2 | Marketing Manager | Marketing Specialist | Others |
|--------|-------------|-----------|-------------------|---------------------|--------|
| Connect Platform Account | ✅ | ✅ (dual) | ❌ | ❌ | ❌ |
| Rotate Token | ✅ | ✅ (dual) | ❌ | ❌ | ❌ |
| Change Scopes | ✅ | ✅ (dual) | ❌ | ❌ | ❌ |
| Disconnect Account | ✅ | ✅ (dual) | ❌ | ❌ | ❌ |
| View Connection Health | ✅ | ✅ | ✅ | ✅ | ❌ |

### Social Publishing

| Action | Super Admin | Admin 1/2 | Marketing Manager | Marketing Specialist | Content Creator |
|--------|-------------|-----------|-------------------|---------------------|-----------------|
| Create Social Post (Draft) | ✅ | ✅ | ✅ | ✅ | ✅ |
| Submit for Brand Review | ✅ | ✅ | ✅ | ✅ | ✅ |
| Approve Brand Review | ✅ | ✅ | ✅ | ❌ | ❌ |
| Submit for Compliance | ✅ | ✅ | ✅ | ❌ | ❌ |
| Approve Compliance | ✅ | ✅ | ✅ | ❌ | ❌ |
| Publish (Low Risk) | ✅ | ✅ | ✅ | ✅ (+ step-up) | ❌ |
| Publish (High Risk) | ✅ | ✅ | ✅ (+ step-up) | ❌ | ❌ |
| Schedule Post | ✅ | ✅ | ✅ | ✅ | ❌ |
| Request Takedown | ✅ | ✅ | ✅ | ✅ | ✅ |
| Execute Takedown | ✅ | ✅ | ✅ | ❌ | ❌ |
| Emergency Takedown | ✅ | ✅ | ❌ | ❌ | ❌ |

### Messaging Campaigns

| Action | Super Admin | Admin 1/2 | Marketing Manager | Marketing Specialist | Sales Manager |
|--------|-------------|-----------|-------------------|---------------------|---------------|
| Create Message Template | ✅ | ✅ | ✅ | ✅ | ❌ |
| Approve Template | ✅ | ✅ | ✅ | ❌ | ❌ |
| Create Campaign | ✅ | ✅ | ✅ | ✅ | ❌ |
| Approve Campaign | ✅ | ✅ | ✅ | ❌ | ❌ |
| Send Campaign | ✅ | ✅ | ✅ | ❌ | ❌ |
| Manage Suppression Lists | ✅ | ✅ | ✅ | ❌ | ❌ |
| View Delivery Reports | ✅ | ✅ | ✅ | ✅ | ✅ |

### Exports

| Action | Super Admin | Admin 1/2 | Marketing Manager | Marketing Specialist | Sales Manager | Finance Manager |
|--------|-------------|-----------|-------------------|---------------------|---------------|-----------------|
| Export Listings | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Export Leads | ✅ | ✅ | ✅ | ✅ | ✅ (scoped) | ❌ |
| Export Deals | ✅ | ✅ | ✅ | ❌ | ✅ (scoped) | ✅ |
| Export Campaign Performance | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Export Payments | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ |
| Export Reconciliation | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ |
| Export Audit Logs | ✅ | ✅ (approval) | ❌ | ❌ | ❌ | ❌ |
| Create Google Sheets Export | ✅ | ✅ | ✅ | ❌ | ❌ | ✅ |
| Share Export Link | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ |

### Drift Control

| Action | Super Admin | Admin 1/2 | Marketing Manager | Marketing Specialist |
|--------|-------------|-----------|-------------------|---------------------|
| View Drift Reports | ✅ | ✅ | ✅ | ✅ |
| Resolve Drift (Accept Internal) | ✅ | ✅ | ✅ | ❌ |
| Resolve Drift (Sync from Platform) | ✅ | ✅ | ✅ | ❌ |
| Trigger Manual Reconciliation | ✅ | ✅ | ✅ | ❌ |

---

## Approval Workflows

### Risk Score Thresholds

| Risk Level | Score Range | Required Approvals |
|------------|-------------|-------------------|
| Low | 0-30 | Single approver (Marketing Manager+) |
| Medium | 31-60 | Dual approver (Two Marketing Managers or one Admin) |
| High | 61-100 | Admin dual control (Admin 1 AND Admin 2) |

### Risk Scoring Factors

```
Campaign Risk Score = Budget Risk + Platform Risk + Targeting Risk + Creative Risk

Budget Risk:
- Daily budget > KES 10,000: +30
- Daily budget > KES 5,000: +20
- Daily budget > KES 1,000: +10
- Lifetime budget > KES 100,000: +25
- Lifetime budget > KES 50,000: +15

Platform Multipliers:
- Meta: 1.2x
- Google: 1.0x
- TikTok: 1.5x
- LinkedIn: 0.8x
- X: 1.3x

Targeting Risk:
- No geo targeting: +15
- No age restriction: +10

Creative Risk:
- External URLs: +10
- Long content (>500 chars): +5
```

### Dual Control Requirements

Actions requiring Admin 1 AND Admin 2 approval:

1. **High-risk campaign approval** (risk score > 60)
2. **Spend changes exceeding KES 50,000**
3. **Platform account connections/disconnections**
4. **Token rotation and scope changes**
5. **Sensitive exports** (audit logs, reconciliation data)
6. **Emergency actions** affecting live campaigns

### Step-Up Verification

Required for publishing actions:

| Action | Verification Methods |
|--------|---------------------|
| Publish Campaign | WebAuthn, TOTP, Push Notification |
| Execute Spend Change | WebAuthn, TOTP |
| Emergency Takedown | TOTP only |

Step-up tokens expire after **15 minutes**.

---

## Approval Matrix Summary

### Campaign Publishing Flow

```
Draft → Content Review → Budget Review → Compliance Review → Approved → Step-up → Published
          ↓                    ↓                ↓
     Content Creator    Marketing Manager   Marketing Manager
     submits            reviews budget      reviews compliance
                              ↓
                    If budget > threshold:
                    Admin approval required
```

### Spend Change Flow

```
Spend Change Request
        ↓
Risk Assessment (auto)
        ↓
   ┌────┴────┐
   ↓         ↓
< KES 5K   > KES 5K
   ↓         ↓
Marketing   ┌──┴──┐
Manager     ↓     ↓
approves  < 50K  > 50K
            ↓      ↓
         Marketing Admin 1
         Manager   AND
         approves  Admin 2
                   approve
```

### Platform Connection Flow

```
Connection Request
        ↓
Admin 1 Approval
        ↓
Admin 2 Approval
        ↓
Step-up Verification
        ↓
Connection Established
        ↓
Audit Event Logged
```

---

## Audit Requirements

### Immutable Audit Events

All high-risk actions generate immutable audit events:

| Event Type | Logged Data |
|------------|-------------|
| `campaign.published` | Campaign ID, publisher, timestamp, content hash |
| `spend.changed` | Previous/new budget, approvers, reason |
| `audience.updated` | Previous/new targeting, change details |
| `token.rotated` | Platform, previous/new scopes, approvers |
| `export.downloaded` | Export ID, downloader, IP, user agent |
| `share.created` | Export ID, recipients, access mode, expiry |
| `drift.resolved` | Resolution type, resolver, notes |

### Audit Retention

- **Marketing actions**: 7 years
- **Financial exports**: 7 years
- **Platform operations**: 5 years
- **General actions**: 3 years

---

## Implementation Notes

### RBAC Enforcement Points

1. **API Gateway**: Token validation, scope extraction
2. **Service Layer**: Permission checks before operations
3. **Database**: Row-level security for multi-tenant data
4. **UI**: Component visibility based on permissions

### Scope Inheritance

```
User → Roles → Permissions → Scopes
                    ↓
              County/Project/Department filters
                    ↓
              Query filters applied automatically
```

### Permission Caching

- Permissions cached for **5 minutes**
- Cache invalidated on role changes
- Step-up tokens not cached

---

## Quick Reference

### Who Can Approve What?

| Approval Type | Minimum Role |
|---------------|--------------|
| Content Brief | Marketing Manager |
| Low-risk Campaign | Marketing Manager |
| Medium-risk Campaign | Marketing Manager (dual) |
| High-risk Campaign | Admin 1 + Admin 2 |
| Spend < KES 5K | Marketing Specialist |
| Spend KES 5K-50K | Marketing Manager |
| Spend > KES 50K | Admin 1 + Admin 2 |
| Platform Connection | Admin 1 + Admin 2 |
| Token Rotation | Admin 1 + Admin 2 |
| Sensitive Export | Admin 1 + Admin 2 |
| Emergency Takedown | Admin 1 or Admin 2 |









