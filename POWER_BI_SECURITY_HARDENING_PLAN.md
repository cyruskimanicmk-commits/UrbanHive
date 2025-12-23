# Power BI Security Hardening Plan
## Comprehensive Security Controls and Best Practices

---

## Authentication and Authorization

### Service Principal Configuration

**Service Principal:**
- Name: `powerbi-service-principal@urbanhive.onmicrosoft.com`
- Type: Application (not user)
- MFA: Not applicable (service principal)

**Credentials:**
- Stored in Azure Key Vault
- Secret rotation: Every 90 days
- Dual control: Admin 1 + Admin 2 approval required for rotation

**Permissions:**
- Power BI Service: Dataset Read, Dataset Refresh
- Analytics Store: Read-only access
- Azure Key Vault: Secret Read

---

### User Authentication

**Method:** Microsoft Entra ID (Azure AD)

**Requirements:**
- MFA required for all users
- Conditional access policies:
  - Require MFA from untrusted networks
  - Block access from high-risk countries
  - Require compliant devices

**Session Management:**
- Session timeout: 8 hours
- Token refresh: Automatic
- Logout on inactivity: 30 minutes

---

## Access Control

### Workspace Permissions

**Admin Roles:**
- Admin 1, Admin 2: Full control
- Can modify datasets, reports, RLS/OLS
- Can grant/revoke access

**Member Roles:**
- Department managers: View and edit reports
- Cannot modify datasets or RLS/OLS

**Viewer Roles:**
- Department staff: View reports only
- Cannot export (unless via REMS ExportJob)

**Principle of Least Privilege:**
- Users granted minimum access required
- Regular access reviews (quarterly)
- Automatic deprovisioning on user termination

---

### Row Level Security (RLS)

**Enforcement:**
- RLS filters applied at query time
- Filters based on Security Bridge table
- Admin users bypass all filters

**Testing:**
- Regular RLS validation tests
- Verify filters applied correctly
- Test with different user scopes

**Monitoring:**
- RLS filter application logged
- Anomalies detected and alerted

---

### Object Level Security (OLS)

**Sensitive Objects:**
- Finance tables: `fact_journals`, `fact_payroll_summaries`
- Payroll fields: Salary, tax, commission details
- Customer PII: Email, phone, national ID

**Access Rules:**
- Finance tables: Finance department + Admin 1/2 only
- Payroll fields: HR + Finance + Admin 1/2 only
- Customer PII: Sales + Customer Service + Admin 1/2 only

**Verification:**
- Regular OLS validation tests
- Verify fields hidden for unauthorized users
- Test with different user roles

---

## Data Protection

### Encryption

**At Rest:**
- Analytics Store: Encrypted with TDE (Transparent Data Encryption)
- Power BI datasets: Encrypted with Microsoft-managed keys
- Backup files: Encrypted with AES-256

**In Transit:**
- All connections use TLS 1.2 or higher
- Power BI connections: HTTPS only
- Analytics Store connections: SSL/TLS required

**Key Management:**
- Keys stored in Azure Key Vault
- Key rotation: Every 90 days
- Dual control: Admin 1 + Admin 2 approval required

---

### Data Masking

**Field Masking:**
- Non-finance users: Aggregated totals only
- Non-HR users: Payroll fields hidden
- Non-sales users: Customer PII hidden

**Implementation:**
- OLS rules hide sensitive fields
- Aggregated measures for non-authorized users
- Deep links preserve masking

---

### Data Retention

**Retention Policy:**
- Financial data: 7 years
- Operational data: 3 years
- Audit logs: 7 years (immutable)

**Deletion:**
- Automated deletion after retention period
- Deletion logged to audit trail
- Admin 1 + Admin 2 approval required for early deletion

---

## Network Security

### Firewall Rules

**Analytics Store:**
- Allow only Power BI service principal IPs
- Block all other connections
- VPN required for admin access

**Power BI Service:**
- Allow only from trusted networks
- Block access from high-risk countries
- Require VPN for external access

---

### Network Segmentation

**Segmentation:**
- Analytics Store in private subnet
- Power BI service in isolated network
- No direct internet access

**Access:**
- VPN required for admin access
- Service principal access via private endpoint

---

## Monitoring and Audit

### Audit Logging

**Logged Events:**
- Dataset refresh (start, completion, failure)
- Report view (user, report, timestamp, filters)
- Export attempt (user, report, format, row count)
- Embed token issuance (user, dashboard, scopes)
- RLS filter application (user, tables filtered)
- OLS field access (user, field accessed)
- Security Bridge table updates (user, scope changes)
- Credential changes (Admin 1 + Admin 2)

**Storage:**
- `analytics_audit_log` table
- Immutable audit trail
- 7-year retention

**Access:**
- Audit logs accessible only to Risk/Audit team
- Admin 1 and Admin 2 can view (with approval)

---

### Anomaly Detection

**Monitored Anomalies:**
- Unusual export volume (>1000 rows, >10 exports/day)
- After-hours access to finance dashboards (outside 08:00-18:00 EAT)
- Access from untrusted networks
- Multiple failed authentication attempts
- Unusual refresh patterns
- Reconciliation breaks
- Data quality failures

**Alerting:**
- High risk: Admin 1 + Admin 2
- Medium risk: Department Manager + IT Security
- Low risk: Department Manager only

**Response:**
- Automatic account lockout after 5 failed attempts
- Immediate alert to Admin 1 and Admin 2
- Investigation and remediation

---

## Incident Response

### Security Incident Procedure

**Detection:**
- Automated anomaly detection
- Manual security review
- User reporting

**Response:**
1. Immediate containment (disable access if needed)
2. Alert Admin 1 and Admin 2
3. Notify IT Security team
4. Investigate and document
5. Remediate and restore
6. Post-incident review

**Communication:**
- Internal: Admin 1, Admin 2, IT Security
- External: Legal, Compliance (if required)

---

### Data Breach Procedure

**If Data Breach Suspected:**
1. Immediate containment (disable access, revoke tokens)
2. Alert Admin 1 and Admin 2
3. Notify Legal and Compliance
4. Assess scope and impact
5. Notify affected users (if required by law)
6. Remediate and prevent recurrence
7. Post-incident review

---

## Compliance

### Regulatory Compliance

**Kenya Data Protection Act:**
- Customer PII protected
- Consent flags enforced
- Right to deletion honored

**Financial Regulations:**
- Financial data retention: 7 years
- Audit trail maintained
- Reconciliation requirements met

---

### Security Standards

**ISO 27001:**
- Security controls documented
- Regular security audits
- Continuous improvement

**SOC 2:**
- Access controls enforced
- Monitoring and logging
- Incident response procedures

---

## Security Testing

### Penetration Testing

**Frequency:** Annually

**Scope:**
- Authentication and authorization
- RLS/OLS enforcement
- Network security
- Data protection

**Remediation:**
- Critical findings: 30 days
- High findings: 90 days
- Medium findings: 180 days

---

### Vulnerability Scanning

**Frequency:** Monthly

**Scope:**
- Analytics Store database
- Power BI service configuration
- Network infrastructure

**Remediation:**
- Critical vulnerabilities: 7 days
- High vulnerabilities: 30 days
- Medium vulnerabilities: 90 days

---

## Security Training

### User Training

**Topics:**
- Power BI security best practices
- RLS/OLS understanding
- Export controls
- Incident reporting

**Frequency:** Annually

**Mandatory:** Yes

---

### Admin Training

**Topics:**
- Advanced security configuration
- Incident response
- Audit log analysis
- Compliance requirements

**Frequency:** Quarterly

**Mandatory:** Yes

---

## Security Checklist

### Initial Setup

- [ ] Service principal created and configured
- [ ] Credentials stored in Azure Key Vault
- [ ] RLS rules implemented and tested
- [ ] OLS rules implemented and tested
- [ ] Security Bridge table populated
- [ ] Audit logging configured
- [ ] Anomaly detection enabled
- [ ] Network security configured
- [ ] Encryption enabled
- [ ] Access controls enforced

### Ongoing Maintenance

- [ ] Quarterly access reviews
- [ ] Monthly vulnerability scans
- [ ] Annual penetration testing
- [ ] Quarterly security training
- [ ] Regular security audits
- [ ] Incident response drills
- [ ] Compliance reviews

---

**Document Version**: 1.0.0  
**Last Updated**: 2024-01-15  
**Owner**: IT Security Team  
**Approvers**: Admin 1, Admin 2







