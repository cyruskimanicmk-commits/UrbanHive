# UrbanHive Departmental Ecosystem Alignment

**Version:** 1.0  
**Last Updated:** December 2024  
**Status:** Complete Implementation

---

## Executive Summary

This document details the comprehensive alignment of the UrbanHive ecosystem with a complete organizational structure for a Kenya-based real estate and land selling company. The implementation covers **17 departments** organized across governance, revenue generation, operations, support, and compliance categories.

Each department is integrated with:
- **Role-Based Access Control (RBAC)** - Fine-grained permissions aligned with job responsibilities
- **Workflow Ownership** - Clear ownership and participation in business processes
- **Service Level Agreements (SLAs)** - Inter-departmental handoff performance expectations
- **Key Performance Indicators (KPIs)** - Departmental performance metrics
- **Module Ownership** - System modules owned and maintained by each department

---

## Department Structure Overview

### Category Distribution

| Category | Departments | Focus Area |
|----------|-------------|------------|
| **Governance & Strategy** | Executive & Strategy Office | Strategic direction, performance oversight |
| **Revenue Generation** | Sales, Marketing, Customer Service, Business Dev | Customer acquisition and revenue |
| **Operations** | Land Sourcing, Survey & Planning, Inventory | Core business operations |
| **Support Functions** | Finance, Procurement, HR, IT, Data & Analytics, Corp Comms | Enabling functions |
| **Compliance & Risk** | Legal, Risk & Audit, HSE | Compliance, risk, and safety |

---

## Complete Department Definitions

### 1. Executive & Strategy Office (EXEC)

**Category:** Governance & Strategy  
**Cost Center:** CC-EXEC-001  
**Default SLA:** 48 hours

**Core Functions:**
- Strategic planning and business direction
- Board and governance committee management
- Performance management and KPI oversight
- Investment decisions and capital allocation
- Stakeholder management and external relations
- Compliance escalation and final approvals
- Organizational structure and leadership development

**Owned Modules:**
- `dashboard.executive`
- `reports.executive`
- `governance.committees`
- `strategy.planning`

**Key Roles:**
- Chief Executive Officer (EXEC-CEO)
- Chief Operating Officer (EXEC-COO)
- Chief Financial Officer (EXEC-CFO)
- Strategy Manager

---

### 2. Sales Department (SALES)

**Category:** Revenue Generation  
**Cost Center:** CC-SALES-001  
**Default SLA:** 4 hours

**Core Functions:**
- Lead qualification and follow-up
- Site visit coordination and execution
- Customer reservations and booking management
- Price negotiations within approved limits
- Sales closing and contract initiation
- Customer relationship management (CRM)
- Sales pipeline and funnel management
- Commission tracking and performance reporting

**Owned Modules:**
- `leads.qualified`
- `sales.pipeline`
- `sales.bookings`
- `sales.appointments`
- `crm.customer`
- `sales.commissions`

**Key Roles:**
- Sales Director (SALES-DIR)
- Sales Manager (SALES-MGR)
- Senior Sales Agent (SALES-SR-AGENT)
- Sales Agent (SALES-AGENT)

**Key KPIs:**
| KPI Code | Metric | Target | Frequency |
|----------|--------|--------|-----------|
| SALES-001 | Lead Conversion Rate | 25% | Monthly |
| SALES-002 | Average Days to Close | 30 days | Monthly |
| SALES-003 | Monthly Revenue Closed | KES 50M | Monthly |

---

### 3. Marketing & Customer Acquisition (MKTG)

**Category:** Revenue Generation  
**Cost Center:** CC-MKTG-001  
**Default SLA:** 24 hours

**Core Functions:**
- Brand management and positioning
- Digital advertising (Google, Meta, etc.)
- Content creation and management
- Event planning and execution
- Lead generation and funnel optimization
- Campaign analytics and attribution
- Social media management
- SEO and website optimization
- Marketing automation

**Owned Modules:**
- `marketing.campaigns`
- `marketing.content`
- `marketing.analytics`
- `leads.capture`
- `leads.nurture`
- `marketing_tags`
- `ab_testing`

**Key Roles:**
- Marketing Director
- Digital Marketing Manager
- Content Manager
- Campaign Specialist

**Key KPIs:**
| KPI Code | Metric | Target | Frequency |
|----------|--------|--------|-----------|
| MKTG-001 | Cost Per Lead | KES 500 | Monthly |
| MKTG-002 | Qualified Leads Generated | 200 | Monthly |

---

### 4. Customer Service & After-Sales (CS)

**Category:** Revenue Generation  
**Cost Center:** CC-CS-001  
**Default SLA:** 8 hours

**Core Functions:**
- Customer onboarding and orientation
- Buyer communication management
- Payment reminders and collections support
- Issue resolution and complaint handling
- Title transfer coordination and support
- Customer satisfaction surveys
- Service-level communications
- After-sales support tickets

**Owned Modules:**
- `customer_service.tickets`
- `customer_service.onboarding`
- `communications.customer`
- `payments.reminders`

**Key Roles:**
- Customer Service Manager
- Customer Service Officer
- Onboarding Specialist

**Key KPIs:**
| KPI Code | Metric | Target | Frequency |
|----------|--------|--------|-----------|
| CS-001 | Customer Satisfaction Score | 90% | Monthly |
| CS-002 | Average Response Time | 4 hours | Weekly |

---

### 5. Land Sourcing & Acquisition (LAND)

**Category:** Operations  
**Cost Center:** CC-LAND-001  
**Default SLA:** 48 hours

**Core Functions:**
- Land opportunity identification and scouting
- Market research and feasibility analysis
- Purchase negotiation and offer management
- Broker relationship management
- Acquisition cost tracking and budgeting
- Due diligence coordination
- Comparable sales analysis
- Risk assessment for acquisitions

**Owned Modules:**
- `land_sourcing.cases`
- `land_sourcing.brokers`
- `land_sourcing.acquisitions`
- `land_sourcing.costs`

**Key Roles:**
- Land Acquisition Director
- Sourcing Manager
- Land Scout
- Broker Relations Officer

---

### 6. Legal & Compliance (LEGAL)

**Category:** Compliance & Risk  
**Cost Center:** CC-LEGAL-001  
**Default SLA:** 24 hours

**Core Functions:**
- Due diligence execution and oversight
- Contract drafting and review
- Title search and verification
- Regulatory compliance management
- Dispute handling and litigation support
- Document custody and control
- Legal advisory services
- Contract template management
- Compliance audit support

**Owned Modules:**
- `legal.due_diligence`
- `legal.contracts`
- `legal.titles`
- `legal.disputes`
- `legal.documents`
- `compliance.regulatory`

**Key Roles:**
- Legal Counsel (LEGAL-COUNSEL)
- Compliance Manager
- Legal Officer (LEGAL-OFFICER)
- Contracts Administrator

**Key KPIs:**
| KPI Code | Metric | Target | Frequency |
|----------|--------|--------|-----------|
| LEGAL-001 | Due Diligence Completion Rate | 100% | Monthly |
| LEGAL-002 | Contract Turnaround Time | 3 days | Monthly |

---

### 7. Survey, Planning & Project Delivery (SURVEY)

**Category:** Operations  
**Cost Center:** CC-SURVEY-001  
**Default SLA:** 72 hours

**Core Functions:**
- Survey instructions and coordination
- Subdivision planning and approval
- Beacon placement and GPS marking
- Road and access planning
- Utilities coordination (water, power, etc.)
- Project milestone tracking
- Handover management to listings
- Plot geometry management
- Mutation plans processing

**Owned Modules:**
- `survey.instructions`
- `survey.plans`
- `survey.beacons`
- `project.delivery`
- `project.milestones`
- `utilities.coordination`

**Key Roles:**
- Survey & Planning Manager
- Project Manager
- Survey Officer
- Site Coordinator

---

### 8. Land Inventory & Listings Management (INV)

**Category:** Operations  
**Cost Center:** CC-INV-001  
**Default SLA:** 24 hours

**Core Functions:**
- Parcel and plot record management
- Pricing version control and approvals
- Availability status management
- Listing publication approvals
- Quality gates for public listings
- Inventory reporting and analytics
- Stock take and reconciliation
- Demand ranking management

**Owned Modules:**
- `inventory.plots`
- `inventory.pricing`
- `inventory.availability`
- `listings.management`
- `listings.publishing`
- `demand_ranking`

**Key Roles:**
- Inventory Manager
- Listings Coordinator
- Data Quality Officer

---

### 9. Finance & Accounting (FIN)

**Category:** Support Functions  
**Cost Center:** CC-FIN-001  
**Default SLA:** 24 hours

**Core Functions:**
- Receipt creation and management
- Bank and mobile money reconciliations
- Cashbook maintenance
- Payroll processing and disbursement
- Financial reporting (daily, monthly, annual)
- Audit preparation and support
- Tax compliance (KRA, SHIF, NSSF)
- Refund processing and approvals
- Commission calculations and payments
- Budget management

**Owned Modules:**
- `finance.receipts`
- `finance.reconciliations`
- `finance.cashbooks`
- `finance.payroll`
- `finance.reports`
- `finance.tax`
- `finance.refunds`
- `finance.commissions`

**Key Roles:**
- Finance Director (FIN-DIR)
- Finance Manager
- Senior Accountant
- Accountant (FIN-ACCT)
- Accounts Assistant

**Key KPIs:**
| KPI Code | Metric | Target | Frequency |
|----------|--------|--------|-----------|
| FIN-001 | Collection Rate | 95% | Monthly |
| FIN-002 | Reconciliation Accuracy | 100% | Daily |

---

### 10. Procurement & Administration (PROC)

**Category:** Support Functions  
**Cost Center:** CC-PROC-001  
**Default SLA:** 48 hours

**Core Functions:**
- Vendor management and onboarding
- Purchase request processing
- Competitive quoting and tendering
- Logistics and delivery coordination
- Vehicle and fleet management
- Facilities management
- Office operations and supplies
- Asset management and tracking

**Owned Modules:**
- `procurement.vendors`
- `procurement.requests`
- `procurement.quotes`
- `logistics.assets`
- `logistics.fleet`
- `facilities.management`

**Key Roles:**
- Procurement Manager
- Admin Officer
- Logistics Coordinator
- Fleet Manager

---

### 11. Human Resources (HR)

**Category:** Support Functions  
**Cost Center:** CC-HR-001  
**Default SLA:** 24 hours

**Core Functions:**
- Recruitment and hiring
- Employment contracts management
- Payroll inputs and processing
- Training and development
- Performance appraisals
- Disciplinary processes
- Leave management
- Employee records and compliance
- Benefits administration
- Staff welfare

**Owned Modules:**
- `hr.employees`
- `hr.contracts`
- `hr.payroll`
- `hr.training`
- `hr.performance`
- `hr.disciplinary`
- `hr.leave`
- `hr.compliance`

**Key Roles:**
- HR Director
- HR Manager
- HR Officer
- Recruitment Specialist
- Training Coordinator

---

### 12. Information Technology & Security (IT_SEC)

**Category:** Support Functions  
**Cost Center:** CC-IT-001  
**Default SLA:** 4 hours

**Core Functions:**
- Desktop application management
- Website development and maintenance
- System integrations (CRM, payments, etc.)
- RBAC and access control management
- Backup and disaster recovery
- Cybersecurity and threat protection
- IT support and helpdesk
- Infrastructure management
- Software development and deployment
- Data protection and privacy

**Owned Modules:**
- `it.systems`
- `it.website`
- `it.integrations`
- `it.security`
- `it.backups`
- `it.support`
- `rbac`

**Key Roles:**
- IT Director
- IT Manager
- Systems Administrator
- Security Analyst
- Support Technician
- Developer

---

### 13. Risk, Internal Controls & Audit (RISK)

**Category:** Compliance & Risk  
**Cost Center:** CC-RISK-001  
**Default SLA:** 48 hours

**Core Functions:**
- Policy compliance monitoring
- Fraud prevention and detection
- Internal control testing
- Operational risk assessment
- Audit planning and execution
- Control deficiency remediation
- Risk register maintenance
- Whistleblower management

**Owned Modules:**
- `audit.planning`
- `audit.testing`
- `risk.register`
- `risk.monitoring`
- `controls.testing`
- `fraud.detection`

**Key Roles:**
- Head of Risk & Audit
- Internal Auditor
- Risk Analyst
- Compliance Officer

---

### 14. Business Development & Partnerships (BIZDEV)

**Category:** Revenue Generation  
**Cost Center:** CC-BIZDEV-001  
**Default SLA:** 72 hours

**Core Functions:**
- Market opportunity identification
- Strategic partnership development
- New product/service development
- Market expansion planning
- Competitive intelligence
- Joint venture management
- B2B sales and relationships

**Owned Modules:**
- `bizdev.opportunities`
- `bizdev.partnerships`
- `bizdev.expansion`

**Key Roles:**
- Business Development Director
- BD Manager
- Partnership Manager

---

### 15. Data & Analytics (DATA)

**Category:** Support Functions  
**Cost Center:** CC-DATA-001  
**Default SLA:** 24 hours

**Core Functions:**
- Business intelligence development
- Data warehouse management
- Analytics and reporting
- Dashboard development
- Predictive analytics
- Data quality management
- KPI tracking and reporting
- Ad-hoc analysis support

**Owned Modules:**
- `analytics.dashboards`
- `analytics.reports`
- `analytics.kpis`
- `data.warehouse`
- `data.quality`

**Key Roles:**
- Data & Analytics Manager
- Business Analyst
- Data Engineer
- BI Developer

---

### 16. Corporate Communications (COMMS)

**Category:** Support Functions  
**Cost Center:** CC-COMMS-001  
**Default SLA:** 24 hours

**Core Functions:**
- Internal communications
- External communications
- Public relations
- Media relations
- Crisis communications
- Corporate branding
- Stakeholder communications
- Corporate events

**Owned Modules:**
- `comms.internal`
- `comms.external`
- `comms.media`
- `comms.events`

**Key Roles:**
- Corporate Communications Manager
- Communications Officer
- PR Specialist

---

### 17. Health, Safety & Environment (HSE)

**Category:** Compliance & Risk  
**Cost Center:** CC-HSE-001  
**Default SLA:** 4 hours (critical for incidents)

**Core Functions:**
- Safety policy and procedures
- Workplace safety audits
- Incident investigation and reporting
- Occupational health programs
- Environmental compliance
- Site safety management
- Safety training
- Emergency preparedness

**Owned Modules:**
- `hse.policies`
- `hse.audits`
- `hse.incidents`
- `hse.training`
- `hse.environment`

**Key Roles:**
- HSE Manager
- Safety Officer
- Environmental Officer

---

## Workflow Integration Matrix

### Key Business Workflows

| Workflow | Owner Dept | Participating Departments | Total SLA |
|----------|------------|--------------------------|-----------|
| Lead to Close | SALES | MKTG, SALES, LEGAL, FIN, CS | 14 days |
| Land Sourcing to Launch | LAND | LAND, LEGAL, SURVEY, INV, MKTG, FIN, EXEC | 90 days |
| Booking to Transfer | LEGAL | SALES, FIN, LEGAL, CS | 30 days |
| Invoice to Cash | FIN | FIN, CS, SALES | 7 days |
| Recruitment to Onboard | HR | HR, IT, EXEC, FIN | 21 days |
| Incident to Resolution | IT | IT, HSE, RISK | 72 hours |
| Procurement to Payment | PROC | PROC, FIN, RISK | 7 days |
| Compliance Review | RISK | RISK, LEGAL, EXEC | 14 days |
| Marketing Campaign | MKTG | MKTG, SALES, DATA, EXEC, COMMS | 7 days |

---

## Inter-Departmental SLAs

### Critical Handoff SLAs

| SLA Code | Service | Provider | Consumer | Response | Resolution |
|----------|---------|----------|----------|----------|------------|
| SLA-SALES-FIN-001 | Payment Processing | FIN | SALES | 4h | 24h |
| SLA-SALES-LEGAL-001 | Contract Review | LEGAL | SALES | 8h | 48h |
| SLA-MKTG-SALES-001 | Lead Handoff | SALES | MKTG | 2h | 24h |
| SLA-CS-FIN-001 | Refund Processing | FIN | CS | 4h | 72h |
| SLA-IT-ALL-001 | IT Support | IT | ALL | 2h | 8h |

---

## RBAC Permission Matrix Summary

### Permission Access by Department

| Module | EXEC | SALES | MKTG | CS | LAND | LEGAL | SURVEY | INV | FIN | PROC | HR | IT | RISK |
|--------|------|-------|------|----|------|-------|--------|-----|-----|------|----|----|------|
| executive | ✓ | - | - | - | - | - | - | - | - | - | - | - | - |
| leads | R | CRUD | CRU | R | - | - | - | - | - | - | - | - | R |
| sales | R | CRUD | R | R | - | R | - | R | R | - | - | - | R |
| marketing | R | R | CRUD | - | - | - | - | R | - | - | - | - | R |
| legal | R | R | - | R | R | CRUD | R | R | R | - | - | - | R |
| finance | R | R | - | R | R | R | - | - | CRUD | R | R | - | R |
| inventory | R | R | R | R | R | R | CRU | CRUD | R | - | - | - | R |
| hr | - | - | - | - | - | - | - | - | R | - | CRUD | R | R |
| it | - | - | - | - | - | - | - | - | - | - | - | CRUD | R |
| risk | R | - | - | - | - | R | - | - | R | - | - | R | CRUD |

**Legend:** C=Create, R=Read, U=Update, D=Delete, ✓=Full Access, -=No Access

---

## Implementation Files

### Created Files

| File | Purpose |
|------|---------|
| `modules/rems/core/models/departments.py` | Department, Role, Workflow, SLA, KPI, Handoff models |
| `modules/rems/core/services/department_integration.py` | Department initialization and management service |
| `modules/rems/core/rbac/department_rbac.py` | Department-integrated RBAC permissions |
| `modules/rems/core/management/commands/initialize_departments.py` | Django management command |

### Initialization

Run the following command to initialize all departments:

```bash
python manage.py initialize_departments --full
```

Options:
- `--full` - Initialize all components (departments, workflows, KPIs, SLAs)
- `--departments-only` - Initialize only departments
- `--workflows-only` - Initialize only workflows
- `--kpis-only` - Initialize only KPIs
- `--slas-only` - Initialize only SLAs
- `--show-summary` - Show summary of all departments

---

## Integration with Existing Modules

### Module Mapping

| Existing Module | Owning Department | Integration Status |
|-----------------|-------------------|-------------------|
| `leads/` | MKTG (capture), SALES (qualified) | ✓ Integrated |
| `sales/` | SALES | ✓ Integrated |
| `properties/` | INV, SURVEY | ✓ Integrated |
| `consent/` | LEGAL, MKTG | ✓ Integrated |
| `analytics/` | DATA | ✓ Integrated |
| `dashboard/` | EXEC, DATA | ✓ Integrated |
| `accounts/` | IT, HR | ✓ Integrated |
| `finance/` | FIN | ✓ Integrated |
| `hr_compliance/` | HR | ✓ Integrated |
| `procurement/` | PROC | ✓ Integrated |
| `legal_compliance/` | LEGAL | ✓ Integrated |
| `survey_planning/` | SURVEY | ✓ Integrated |
| `land_sourcing/` | LAND | ✓ Integrated |
| `inventory_pricing/` | INV | ✓ Integrated |
| `cost_ledger/` | FIN | ✓ Integrated |

---

## Performance and Workflow Efficiency

### Efficiency Guarantees

1. **Clear Ownership**: Every workflow has a single owning department responsible for end-to-end execution
2. **Defined Handoffs**: Inter-departmental handoffs are tracked with SLAs and escalation paths
3. **Automated Routing**: Handoffs are automatically routed to the correct department based on workflow stage
4. **SLA Monitoring**: Real-time monitoring of SLA compliance with automatic escalation
5. **KPI Tracking**: Departmental KPIs are tracked and reported on defined frequencies
6. **Audit Trail**: All actions, handoffs, and approvals are logged with full audit trails

### Escalation Matrix

| Level | Time Trigger | Escalation Target |
|-------|--------------|-------------------|
| Level 1 | 150% of SLA | Department Manager |
| Level 2 | 200% of SLA | Department Head |
| Level 3 | 300% of SLA | Executive Office |

---

## Conclusion

This implementation provides a complete organizational alignment for the UrbanHive ecosystem, ensuring:

- ✅ **17 departments** properly configured with responsibilities
- ✅ **RBAC integration** with department-scoped permissions
- ✅ **9 major workflows** with clear ownership and participation
- ✅ **5+ inter-departmental SLAs** for critical handoffs
- ✅ **10+ KPIs** for performance tracking
- ✅ **Full audit trail** for compliance and governance

The system is designed for a Kenya-based real estate and land selling company, with specific considerations for:
- M-Pesa and mobile money integration
- KRA, NSSF, SHIF statutory compliance
- Kenya land registry and title processing
- Local employment law (Employment Act) compliance

---

**Document Version:** 1.0  
**Implementation Status:** Complete  
**Last Updated:** December 2024

