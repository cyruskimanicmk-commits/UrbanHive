# Comprehensive Compliance and Governance Framework
## Real Estate Operations in Kenya

This documentation covers the complete implementation of compliance management for UrbanHive's real estate operations in Kenya, covering 13 critical compliance areas.

---

## TABLE OF CONTENTS

1. [Governance and Company Law Compliance](#1-governance-and-company-law-compliance)
2. [Licensing and Permits](#2-licensing-and-permits)
3. [Land Acquisition Due Diligence](#3-land-acquisition-due-diligence)
4. [Planning and Subdivision Approvals](#4-planning-and-subdivision-approvals)
5. [Surveying and Titling Processes](#5-surveying-and-titling-processes)
6. [Sale Agreements and Consumer Protection](#6-sale-agreements-and-consumer-protection)
7. [Conveyancing and Transfer of Ownership](#7-conveyancing-and-transfer-of-ownership)
8. [Tax Compliance](#8-tax-compliance)
9. [Anti-Money Laundering (AML/CFT)](#9-anti-money-laundering-amlcft)
10. [Data Protection](#10-data-protection)
11. [Workplace Health, Safety, and Employment](#11-workplace-health-safety-and-employment)
12. [Statutory Payroll Deductions](#12-statutory-payroll-deductions)
13. [Record Keeping and Audit Readiness](#13-record-keeping-and-audit-readiness)

---

## 1. GOVERNANCE AND COMPANY LAW COMPLIANCE

### Overview
Build a governance baseline that is simple, documented, and repeatable through the Business Registration Service and Registrar of Companies.

### Key Requirements

#### Company Register Pack
Maintain an up-to-date company register pack containing:
- Certificate of Incorporation
- CR12 or equivalent current status report
- Company Constitution
- Shareholder and Director Registers
- Board and Shareholder Minutes
- Decisions Log

#### Statutory Filings
File statutory changes on time, including:
- Changes to directors
- Shareholding changes
- Registered office changes
- Company secretarial details
- **Annual Returns** (every year through eCitizen Business Registration Service)

#### Beneficial Ownership Register
- Maintain a beneficial ownership register
- Submit beneficial ownership information to BRS
- Update whenever control or ownership changes
- Kenya requires ongoing beneficial ownership disclosure under the Companies Act

### Models Implemented
- `CompanyRegister` - Core company documentation
- `DirectorRegister` - Director appointments and changes
- `ShareholderRegister` - Shareholding records
- `BeneficialOwnershipRegister` - Beneficial ownership tracking
- `BoardMeeting` - Board meeting minutes
- `ShareholderMeeting` - AGM and EGM records
- `DecisionLog` - Major business decisions with approvals
- `AnnualReturn` - Annual return filings

### Workflow
1. Maintain up-to-date company register pack
2. Track all director and shareholder changes
3. File changes with BRS within statutory deadlines
4. Hold board meetings and maintain minutes
5. Record major decisions with approvals
6. File annual returns through eCitizen by due date
7. Update beneficial ownership register when control changes

### Key Regulators
- **Business Registration Service** (eCitizen platform)
- **Registrar of Companies**

---

## 2. LICENSING AND PERMITS

### Overview
Create a licensing matrix that maps each revenue activity to its regulator and required permit. Make it a condition that no activity goes live until the permit is verified.

### Key Requirements

#### Estate Agency Practice
- Only market and broker through registered practitioners
- Hold current practicing certificate from Estate Agents Registration Board (EARB)
- Estate agency practice regulated under Estate Agents Act

#### Construction and Development
- Treat construction as separate compliance track
- Register projects with National Construction Authority (NCA)
- Use registered contractors and consultants
- NCA project registration required

#### County Level
- Maintain valid business permits for offices, yards, and project locations
- Maintain single source list of county contacts and payment references per county

### Models Implemented
- `LicensingMatrix` - Activity-to-permit mapping
- `EstateAgentRegistration` - EARB registrations and practicing certificates
- `NCARegistration` - NCA project and contractor registrations
- `CountyBusinessPermit` - County permits with renewal tracking

### Workflow
1. Map all activities to required permits in licensing matrix
2. Verify permit before activity goes live
3. Track EARB practicing certificate expiry and renewal
4. Register construction projects with NCA
5. Maintain county permits for all locations
6. Track renewal dates and send reminders

### Key Regulators
- **Estate Agents Registration Board (EARB)**
- **National Construction Authority (NCA)**
- **County Governments**

---

## 3. LAND ACQUISITION DUE DILIGENCE

### Overview
Standardize due diligence checklist that must be signed off by Legal, Finance, and Operations before any deposit is paid.

### Key Requirements

#### Due Diligence Checklist (Mandatory)
1. **Official Land Search** (Ministry of Lands platforms)
   - Verify registered owner and encumbrances
   - Confirm tenure and user restrictions
   - Reconcile boundaries and access with survey data and site visits
   - Use ArdhiSasa where applicable

2. **Consents and Clearances** (Gating Step)
   - Land rates and rent status clearance
   - Spousal consent where relevant
   - Lender consent if there is a charge

3. **Land Control Board Consent**
   - Obtain LCB consent for agricultural or controlled transactions
   - **MANDATORY legal requirement**
   - Lack of consent is a deal-stopping risk

### Models Implemented
- `LandAcquisitionDueDiligence` - Complete due diligence workflow with sign-offs

### Workflow
1. Initiate due diligence for property
2. Complete official land search through Ministry of Lands
3. Verify registered owner and encumbrances
4. Conduct survey verification and site visit
5. Obtain all required clearances (rates, rent, consents)
6. Apply for and obtain Land Control Board consent if required
7. Obtain sign-offs from Legal, Finance, and Operations
8. Final approval before deposit payment

### Key Platforms
- **ArdhiSasa** (ardhisasa.lands.go.ke) - Land searches and transactions
- **Ministry of Lands** (lands.go.ke)
- **Land Control Board**

---

## 4. PLANNING AND SUBDIVISION APPROVALS

### Overview
Run subdivision as a regulated workflow with clear entry and exit criteria.

### Key Requirements

#### Subdivision Workflow
1. Planning feasibility
2. County physical and land use planning approval
3. Survey instructions
4. Public participation where required
5. Environmental screening

#### Legal Framework
- Use Physical and Land Use Planning Act as framework
- Follow Ministry of Lands planning guidance
- Store stamped approvals as controlled documents

#### Environmental Assessment
- Obtain NEMA approval where required
- Assessment conducted by registered expert
- Complete before commencement

### Models Implemented
- `SubdivisionProject` - End-to-end subdivision workflow with approvals

### Workflow
1. Planning feasibility study
2. Submit county planning application
3. Conduct public participation if required
4. Environmental screening and NEMA approval if needed
5. Issue survey instructions to licensed surveyor
6. Complete survey and obtain plans
7. Obtain final stamped approvals
8. Store as controlled documents

### Key Regulators
- **County Physical Planning**
- **Ministry of Lands**
- **National Environment Management Authority (NEMA)** (nema.go.ke)

---

## 5. SURVEYING AND TITLING PROCESSES

### Overview
Treat surveying as a professional risk area and only use qualified, licensed surveyors.

### Key Requirements

#### Surveyor Qualification
- Only use qualified, licensed surveyors
- Maintain surveyor registration records

#### Standardized Deliverables
- Mutation forms
- Deed plans or survey plans
- Beacon certificates
- Updated registry index maps

#### Registration Quality Control
- Every new parcel must reconcile across:
  - Survey outputs
  - Approved subdivision scheme
  - Land registry records
- Create "registration pack" that withstands audit and dispute scrutiny

### Models Implemented
- `SurveyorRegistration` - Licensed surveyor registry
- `TitleRegistrationPack` - Quality control and registration tracking

### Workflow
1. Engage only licensed surveyors
2. Issue survey instructions
3. Receive and verify survey deliverables
4. Reconcile survey with subdivision and registry
5. Quality assurance check
6. Assemble registration pack
7. Submit to land registry
8. Track registration completion

---

## 6. SALE AGREEMENTS AND CONSUMER PROTECTION

### Overview
Create standard templates with consistent clauses and ensure marketing accuracy.

### Key Requirements

#### Standard Templates
- Offers
- Reservations
- Sale agreements
- Completion documents

#### Consistent Clauses
- Deposit handling
- Conditions precedent
- Completion timelines
- Default remedies
- Dispute resolution

#### Marketing Conduct (Consumer Protection)
Marketing listings must be accurate on:
- Acreage
- Tenure
- Approvals status
- Utilities
- Access
- Pricing

#### Contract Terms Clarity
- Refunds
- Penalties
- What happens if approvals fail

### Models Implemented
- `SaleAgreementTemplate` - Standard templates with clause tracking
- `PropertyListing` - Marketing listings with accuracy verification

### Workflow
1. Create/update standard templates
2. Obtain legal approval for templates
3. Create property listings
4. Verify all listing information (acreage, tenure, utilities, access)
5. Compliance review of listing
6. Approval before go-live
7. Use approved templates for all transactions

### Key Regulator
- **Kenya Competition and Consumer Protection Authority (KECOPACP)** (kecopac.go.ke)

---

## 7. CONVEYANCING AND TRANSFER OF OWNERSHIP

### Overview
Make transfer a controlled legal process led by an advocate with clear closing checklist.

### Key Requirements

#### Closing Checklist
1. Identity verification
2. Execution of transfer instruments
3. Valuation for stamp duty
4. Stamp duty assessment and payment
5. Registration at lands registry through prescribed channels

#### ArdhiSasa Transfer Workflow
Typical sequence:
1. Valuation
2. Stamp duty payment
3. Registration review

Internal controls should mirror this sequence with documented approvals at each stage.

### Models Implemented
- `ConveyancingTransaction` - End-to-end transfer workflow with closing controls

### Workflow
1. Initiate conveyancing transaction
2. Identity verification (seller and buyer)
3. Execute transfer instruments
4. Conduct valuation for stamp duty
5. Assess stamp duty
6. Pay stamp duty and obtain receipt
7. Submit to registry through ArdhiSasa
8. Track registration review
9. Complete registration and obtain new title
10. Closing checklist sign-off

### Key Platform
- **ArdhiSasa** - Transfer registration workflow
- **Ministry of Lands**

---

## 8. TAX COMPLIANCE

### Overview
Set up a tax control framework with three layers: correct determination, correct computation, and on-time filing/payment.

### Key Requirements

#### Corporate Income Tax (CIT)
- Standard resident company rate as baseline
- Document incentives as exceptions requiring board approval and professional tax advice

#### Value Added Tax (VAT)
- Register when taxable supplies meet KES 5 million annual threshold
- Apply standard rate where applicable
- File and pay using KRA systems
- Proper invoicing and records

#### Capital Gains Tax (CGT)
- Compute and pay CGT on net gain from property disposals
- Align tax point to transfer registration timeline
- Track prevailing CGT rate

#### Stamp Duty
- Embed valuation and payment as non-negotiable closing steps
- Track location-based rate differences
- Municipal classifications can change via gazettement

### Models Implemented
- `TaxComplianceRegister` - Master tax compliance tracking
- `VATRegistration` - VAT registration and filing history
- `CapitalGainsTaxTransaction` - CGT computation and payment

### Workflow
1. Determine tax obligations and rates
2. Compute taxes correctly
3. Reconcile to accounting records
4. File returns by due date
5. Pay by due date
6. Maintain filing and payment evidence
7. For CGT: compute on disposal, align with transfer timeline
8. For stamp duty: value, assess, pay, register

### Key Regulator
- **Kenya Revenue Authority (KRA)** - iTax system

---

## 9. ANTI-MONEY LAUNDERING (AML/CFT)

### Overview
Treat real estate transactions as higher risk and implement documented AML/CFT program.

### Key Requirements

#### AML/CFT Program Components
1. Risk assessment
2. Customer due diligence (CDD)
3. Beneficial ownership checks for entity buyers/sellers
4. Source of funds and source of wealth checks (elevated risk)
5. Sanctions screening
6. Staff training
7. Suspicious activity reporting
8. Record keeping

#### Real Estate Sector Guidance
- Financial Reporting Centre provides sector guidance
- Controls must cover reporting, record keeping, and escalation

#### Company Law Link
- Ensure own beneficial ownership records are complete and current
- Capture third-party beneficial ownership during onboarding for corporate clients

### Models Implemented
- `AMLProgram` - Program documentation and risk assessment
- `CustomerDueDiligence` - CDD records with risk assessment
- `SuspiciousActivityReport` - SAR tracking and FRC reporting

### Workflow
1. Maintain current AML/CFT program
2. Conduct risk assessment
3. Perform CDD for all customers
4. Enhanced due diligence for high-risk customers
5. Verify beneficial ownership for entities
6. Conduct source of funds/wealth checks
7. Sanctions screening
8. Identify suspicious activity
9. Report to MLRO and FRC if required
10. Staff training regularly

### Key Regulator
- **Financial Reporting Centre (FRC)** (frc.go.ke)

---

## 10. DATA PROTECTION

### Overview
Create data protection program aligned to the Data Protection Act with privacy by design.

### Key Requirements

#### Data Protection Program
1. Lawful basis mapping for each dataset
2. Privacy notices for clients
3. Role-based access
4. Encryption and secure backups
5. Retention schedules
6. Breach response plan

#### ODPC Registration
- Register with Office of the Data Protection Commissioner
- Maintain evidence of registration and ongoing compliance
- ODPC treats registration as ongoing requirement

### Models Implemented
- `DataProtectionProgram` - Program and ODPC registration
- `DataProcessingActivity` - Lawful basis mapping
- `DataBreachIncident` - Breach tracking and notification

### Workflow
1. Register with ODPC
2. Map lawful basis for all data processing activities
3. Implement privacy notices
4. Role-based access controls
5. Encryption and secure backups
6. Retention schedules
7. If breach occurs:
   - Contain breach
   - Investigate
   - Notify ODPC within 72 hours if high risk
   - Notify data subjects if required
   - Remediate

### Key Regulator
- **Office of the Data Protection Commissioner (ODPC)** (odpc.go.ke)

---

## 11. WORKPLACE HEALTH, SAFETY, AND EMPLOYMENT

### Overview
Implement OSH system and fair employment practices.

### Key Requirements

#### Occupational Safety and Health
- Risk assessments
- Incident reporting
- First aid readiness
- Contractor safety controls
- Annual safety and health audit (workplace occupiers duty)

#### Fair Employment Practices
- Standardized contracts
- Policies and disciplinary processes
- Terminations follow fair procedure and documented reasons
- Right to be heard before termination (misconduct, performance, incapacity)

### Models Implemented
- `OccupationalSafetyProgram` - OSH program and audit tracking
- `SafetyIncident` - Incident tracking and investigation
- `EmploymentContract` - Employment contracts with fair procedure compliance

### Workflow
**OSH:**
1. Maintain OSH policy
2. Conduct risk assessments
3. Ensure first aid readiness
4. Implement incident reporting
5. Contractor safety controls
6. Annual OSH audit
7. Investigate incidents
8. Corrective actions

**Employment:**
1. Standardized contracts for all employees
2. Maintain policies and procedures
3. For terminations:
   - Document reasons
   - Follow fair procedure
   - Right to be heard
   - Disciplinary hearing if misconduct
   - Final settlement

### Key Regulator
- **Ministry of Labour** - OSH audits and employment disputes

---

## 12. STATUTORY PAYROLL DEDUCTIONS

### Overview
Build payroll compliance around monthly checklist with reconciliations to accounting records.

### Key Requirements

#### Monthly Payroll Checklist
1. Gross pay
2. Taxable benefits
3. Statutory deductions
4. Net pay
5. Lock payroll register after approval

#### PAYE (Pay As You Earn)
- Remit by 9th day of following month
- File and pay via iTax
- Keep evidence of filing and payment

#### Affordable Housing Levy (AHL)
- Remit by 9th working day after month end
- File and pay via iTax
- Keep iTax declaration evidence

#### Social Health Insurance Fund (SHIF)
- Align deductions and remittances to current SHIF rules
- Remit by due date
- Retain remittance schedules for audit

### Models Implemented
- `PayrollPeriod` - Monthly payroll with approvals
- `PAYERemittance` - PAYE filing and payment tracking
- `AffordableHousingLevyRemittance` - AHL tracking
- `SocialHealthInsuranceRemittance` - SHIF tracking

### Workflow
1. Process monthly payroll
2. Calculate statutory deductions
3. Approval and lock payroll
4. File PAYE on iTax by 9th
5. Pay PAYE by 9th
6. File and pay AHL by 9th working day
7. File and pay SHIF by due date
8. Retain all filing and payment evidence
9. Reconcile to accounting records

### Key Regulator
- **Kenya Revenue Authority (KRA)** - iTax system for PAYE and AHL

---

## 13. RECORD KEEPING AND AUDIT READINESS

### Overview
Implement single compliance register and audit-ready folder structure.

### Key Requirements

#### Compliance Register
- Lists every obligation
- Owner assigned
- Evidence required
- Frequency
- Run monthly compliance meeting where each owner signs off

#### Audit-Ready Folder Structure
Organize by regulator:
- Business Registration Service filings
- KRA returns and ledgers
- Ministry of Lands transaction packs
- County approvals
- NEMA licenses
- NCA registrations
- ODPC documentation
- Workplace safety evidence

#### Compliance Calendar (High-Risk Recurring Filings)
- Annual company returns and beneficial ownership updates (BRS)
- Monthly PAYE and payroll remittances (KRA)
- VAT filing and payment where registered (KRA)

### Models Implemented
- `ComplianceObligation` - Master register of all obligations
- `ComplianceMonthlySignOff` - Monthly meeting sign-offs
- `ComplianceTaskExecution` - Individual task tracking with evidence
- `AuditFolder` - Audit folder structure
- `ComplianceCalendar` - High-risk filing calendar

### Workflow
1. Maintain compliance register with all obligations
2. Assign owner and backup for each obligation
3. Set next due dates and reminder periods
4. Generate monthly tasks automatically
5. Track task completion and evidence
6. Monthly compliance meeting:
   - Review all items
   - Each owner signs off
   - Document issues and action items
7. Maintain audit folders by regulator
8. Track high-risk recurring filings in calendar
9. Send automated reminders

---

## IMPLEMENTATION GUIDE

### Setup Instructions

1. **Add to Django Settings**
```python
INSTALLED_APPS = [
    ...
    'compliance',
    ...
]
```

2. **Include URLs**
```python
# In main urls.py
urlpatterns = [
    ...
    path('compliance/', include('compliance.urls')),
    ...
]
```

3. **Run Migrations**
```bash
python manage.py makemigrations compliance
python manage.py migrate compliance
```

4. **Create Superuser** (if not already done)
```bash
python manage.py createsuperuser
```

5. **Access Admin Interface**
Navigate to `/admin/` and log in to start entering compliance data.

### Management Commands

#### Check Compliance Deadlines
```bash
# Check deadlines for next 7 days
python manage.py check_compliance_deadlines

# Check deadlines for next 30 days
python manage.py check_compliance_deadlines --days 30
```

This command:
- Identifies overdue tasks
- Sends email reminders for upcoming tasks
- Checks expiring permits and licenses
- Updates compliance calendar

#### Generate Monthly Tasks
```bash
# Generate tasks for next month
python manage.py generate_monthly_compliance_tasks

# Generate tasks for specific month
python manage.py generate_monthly_compliance_tasks --month 2025-02
```

This command auto-generates compliance tasks based on obligations.

### Recommended Cron Jobs

```bash
# Daily compliance check at 8 AM
0 8 * * * cd /path/to/project && python manage.py check_compliance_deadlines --days 7

# Generate next month's tasks on the 25th of each month
0 9 25 * * cd /path/to/project && python manage.py generate_monthly_compliance_tasks
```

---

## COMPLIANCE CALENDAR TEMPLATE

### Annual Recurring Items

| Month | Item | Regulator | Risk Level | Owner |
|-------|------|-----------|------------|-------|
| January | Q4 VAT Return | KRA | HIGH | Finance |
| February | OSH Annual Audit | Ministry of Labour | HIGH | Operations |
| March | Corporate Income Tax Return | KRA | CRITICAL | Finance |
| April | Q1 VAT Return | KRA | HIGH | Finance |
| Ongoing | PAYE Remittance (9th of month) | KRA | CRITICAL | Payroll |
| Ongoing | AHL Remittance (9th working day) | KRA | HIGH | Payroll |
| Ongoing | SHIF Remittance | SHIF | HIGH | Payroll |
| Before Expiry | Company Annual Return | BRS | CRITICAL | Legal |
| As Needed | Beneficial Ownership Updates | BRS | HIGH | Legal |
| Before Expiry | EARB Practicing Certificate Renewal | EARB | CRITICAL | Compliance |
| Before Expiry | County Permits Renewal | County | HIGH | Operations |

---

## MONTHLY COMPLIANCE CHECKLIST

### Week 1 of Month
- [ ] Review previous month payroll compliance
- [ ] File and pay PAYE by 9th
- [ ] File and pay AHL by 9th working day
- [ ] File and pay SHIF by due date
- [ ] Review overdue compliance tasks

### Week 2 of Month
- [ ] Update compliance register
- [ ] Review land acquisition pipeline
- [ ] Check subdivision project status
- [ ] Review AML/CFT CDD pending items

### Week 3 of Month
- [ ] Review expiring licenses and permits
- [ ] Check beneficial ownership register currency
- [ ] Review data protection compliance
- [ ] Safety incident review

### Week 4 of Month
- [ ] Monthly compliance meeting
- [ ] Sign-off all completed items
- [ ] Document issues and action items
- [ ] Prepare next month tasks
- [ ] Generate next month payroll calendar

---

## EVIDENCE CHECKLIST BY REGULATOR

### Business Registration Service (BRS)
- [ ] Certificate of Incorporation
- [ ] Current CR12 Report
- [ ] Company Constitution
- [ ] Director Register with BRS filings
- [ ] Shareholder Register with BRS filings
- [ ] Beneficial Ownership Register with BRS submissions
- [ ] Annual Return filings and receipts

### Kenya Revenue Authority (KRA)
- [ ] KRA PIN Certificate
- [ ] VAT Registration (if applicable)
- [ ] Monthly PAYE returns and receipts
- [ ] Monthly AHL returns and receipts
- [ ] VAT returns and receipts (if registered)
- [ ] CIT returns and assessments
- [ ] CGT returns and receipts
- [ ] Stamp duty receipts for all transfers

### Ministry of Lands
- [ ] Land search reports
- [ ] Title deeds
- [ ] Survey plans and beacon certificates
- [ ] Land Control Board consents
- [ ] Transfer documents
- [ ] Registry submission confirmations

### County Government
- [ ] Business permits for all locations
- [ ] Payment receipts
- [ ] Renewal confirmations

### EARB
- [ ] Firm registration certificate
- [ ] Practicing certificates for all agents
- [ ] Renewal receipts

### NCA
- [ ] Project registration certificates
- [ ] Contractor registration documents

### NEMA
- [ ] Environmental licenses
- [ ] EIA/EMCA reports

### FRC
- [ ] AML/CFT program documentation
- [ ] CDD records
- [ ] SAR reports and acknowledgments

### ODPC
- [ ] Data protection registration certificate
- [ ] Privacy notices
- [ ] Data processing activity records
- [ ] Breach incident reports

### Ministry of Labour
- [ ] OSH policy
- [ ] Risk assessments
- [ ] OSH audit reports
- [ ] Employment contracts
- [ ] Disciplinary records

---

## CONTACTS AND RESOURCES

### Government Platforms
- **eCitizen**: https://ecitizen.go.ke - Business Registration Service, permits
- **ArdhiSasa**: https://ardhisasa.lands.go.ke - Land searches, transfers
- **iTax**: https://itax.kra.go.ke - Tax filings and payments
- **Ministry of Lands**: https://lands.go.ke
- **NEMA**: https://nema.go.ke
- **NCA**: https://nca.go.ke
- **ODPC**: https://odpc.go.ke
- **FRC**: https://frc.go.ke
- **EARB**: https://estateagentsboard.or.ke

### Legal References
- Kenya Law: https://www.kenya.law.org
- Companies Act
- Estate Agents Act
- Physical and Land Use Planning Act
- Employment Act
- Occupational Safety and Health Act
- Data Protection Act

---

## RISK MITIGATION

### Critical Risk Items (Deal-Stoppers)
1. **Land Control Board Consent** - Must obtain before transfer
2. **EARB Registration** - Cannot practice without current certificate
3. **PAYE Filing** - Late filing attracts penalties
4. **Beneficial Ownership** - Non-disclosure is criminal offense
5. **OSH Compliance** - Liability for workplace accidents

### Medium Risk Items (Penalties/Fines)
- County permit renewals
- VAT registration and filing
- Data breach notification
- AML/CFT record keeping
- Annual return filing

### Best Practices
- Never pay deposit before due diligence sign-off
- Lock payroll before remittances
- Verify all marketing information before publication
- Maintain audit trail for all decisions
- Regular training on compliance obligations

---

## SYSTEM MAINTENANCE

### Weekly Tasks
- Review overdue compliance tasks
- Check upcoming deadlines
- Process new land acquisition DD requests

### Monthly Tasks
- Run monthly compliance meeting
- Generate next month tasks
- Review and sign off completed items
- Update compliance register

### Quarterly Tasks
- Review licensing matrix
- Update risk assessments (AML, OSH, Data Protection)
- Review and update policies

### Annual Tasks
- Company annual return
- OSH annual audit
- Program reviews (AML, Data Protection, OSH)
- License and permit renewals

---

*This compliance framework is designed to be comprehensive, documented, and repeatable. Regular review and updates ensure ongoing compliance with Kenyan regulatory requirements.*





