# Compliance & Governance Management System

**Comprehensive compliance framework for real estate operations in Kenya**

## Overview

This Django app provides a complete compliance and governance management system covering 13 critical areas:

1. **Governance and Company Law** - BRS filings, beneficial ownership, annual returns
2. **Licensing and Permits** - EARB, NCA, county permits
3. **Land Acquisition Due Diligence** - Searches, clearances, Land Control Board
4. **Planning and Subdivision** - County approvals, NEMA, public participation
5. **Surveying and Titling** - Licensed surveyors, quality control
6. **Sale Agreements and Consumer Protection** - Templates, marketing accuracy
7. **Conveyancing and Transfer** - ArdhiSasa workflow, stamp duty
8. **Tax Compliance** - CIT, VAT, CGT, stamp duty
9. **AML/CFT** - Customer due diligence, beneficial ownership, SAR
10. **Data Protection** - ODPC registration, lawful basis, breach response
11. **Workplace Safety and Employment** - OSH program, employment contracts
12. **Statutory Payroll** - PAYE, AHL, SHIF remittances
13. **Record Keeping and Audit** - Compliance register, calendar, folders

## Quick Start

### 1. Installation

The app is already added to `INSTALLED_APPS` in `marketing_site/settings.py`.

### 2. Run Migrations

```bash
python manage.py makemigrations compliance
python manage.py migrate compliance
```

### 3. Access

- **Admin Interface**: http://localhost:8000/admin/
- **Compliance Dashboard**: http://localhost:8000/compliance/

### 4. Create Superuser (if needed)

```bash
python manage.py createsuperuser
```

## Features

### ✅ Complete Regulatory Coverage
- Business Registration Service (BRS)
- Kenya Revenue Authority (KRA)
- Ministry of Lands (ArdhiSasa)
- Estate Agents Registration Board (EARB)
- National Construction Authority (NCA)
- National Environment Management Authority (NEMA)
- County Governments
- Financial Reporting Centre (FRC)
- Office of Data Protection Commissioner (ODPC)
- Ministry of Labour

### ✅ Automated Compliance
- Auto-generate monthly compliance tasks
- Email reminders for deadlines
- Automatic status updates
- Renewal tracking for licenses and permits

### ✅ Risk Management
- Risk-level tracking (LOW, MEDIUM, HIGH, CRITICAL)
- Gating controls (e.g., Land Control Board consent as deal-stopper)
- Multi-level approvals (Legal, Finance, Operations)
- Deal-stopping risk identification

### ✅ Audit Readiness
- Complete audit trails
- Evidence tracking and document management
- Folder structure organized by regulator
- Monthly sign-off process

## Management Commands

### Check Compliance Deadlines

```bash
# Check deadlines for next 7 days (default)
python manage.py check_compliance_deadlines

# Check deadlines for next 30 days
python manage.py check_compliance_deadlines --days 30
```

**This command:**
- Identifies overdue tasks and updates status
- Sends email reminders for upcoming tasks
- Checks expiring permits and licenses
- Tracks compliance calendar items

### Generate Monthly Tasks

```bash
# Generate tasks for next month
python manage.py generate_monthly_compliance_tasks

# Generate tasks for specific month
python manage.py generate_monthly_compliance_tasks --month 2025-02
```

**This command:**
- Auto-generates compliance tasks based on obligations
- Creates monthly and quarterly tasks
- Prevents duplicate task creation

## Cron Jobs Setup

Add these to your system crontab or task scheduler:

```bash
# Daily compliance check at 8 AM
0 8 * * * cd /path/to/UrbanHive && python manage.py check_compliance_deadlines --days 7

# Generate next month's tasks on the 25th of each month
0 9 25 * * cd /path/to/UrbanHive && python manage.py generate_monthly_compliance_tasks
```

## Initial Setup Checklist

### Company Governance
- [ ] Add company register pack
- [ ] Add all directors
- [ ] Add all shareholders
- [ ] Add beneficial owners
- [ ] Track next annual return due date

### Licensing
- [ ] Create licensing matrix for all activities
- [ ] Add EARB registrations for all agents
- [ ] Add NCA registrations if applicable
- [ ] Add all county business permits

### Tax
- [ ] Add VAT registration if applicable
- [ ] Create tax obligations in register
- [ ] Set up payroll remittance tracking

### Programs
- [ ] Upload AML/CFT program documentation
- [ ] Upload data protection program
- [ ] Upload OSH program

### Compliance Register
- [ ] Add all recurring obligations
- [ ] Assign responsible persons
- [ ] Set due dates and reminder periods
- [ ] Generate initial tasks

## Monthly Workflow

### Week 1 (1st-9th)
- Review previous month payroll compliance
- File and pay PAYE by 9th
- File and pay AHL by 9th working day
- File and pay SHIF by due date
- Review overdue compliance tasks

### Week 2 (10th-16th)
- Update compliance register
- Review land acquisition pipeline
- Check subdivision project status
- Review AML/CFT CDD pending items

### Week 3 (17th-23rd)
- Review expiring licenses and permits
- Check beneficial ownership register currency
- Review data protection compliance
- Safety incident review

### Week 4 (24th-End of Month)
- Monthly compliance meeting
- Sign off all completed items
- Document issues and action items
- Prepare next month tasks
- Generate next month payroll calendar

## Key Models

### Governance
- `CompanyRegister`, `DirectorRegister`, `ShareholderRegister`
- `BeneficialOwnershipRegister`, `BoardMeeting`, `DecisionLog`
- `AnnualReturn`

### Licensing
- `LicensingMatrix`, `EstateAgentRegistration`
- `NCARegistration`, `CountyBusinessPermit`

### Land & Property
- `LandAcquisitionDueDiligence` - Complete DD workflow
- `SubdivisionProject` - Subdivision tracking
- `TitleRegistrationPack` - Quality control
- `ConveyancingTransaction` - Transfer workflow
- `PropertyListing` - Marketing compliance

### Tax
- `TaxComplianceRegister`, `VATRegistration`
- `CapitalGainsTaxTransaction`

### Payroll
- `PayrollPeriod`, `PAYERemittance`
- `AffordableHousingLevyRemittance`, `SocialHealthInsuranceRemittance`

### Risk & Compliance
- `AMLProgram`, `CustomerDueDiligence`, `SuspiciousActivityReport`
- `DataProtectionProgram`, `DataProcessingActivity`, `DataBreachIncident`
- `OccupationalSafetyProgram`, `SafetyIncident`, `EmploymentContract`

### Master Register
- `ComplianceObligation` - Master register of all obligations
- `ComplianceTaskExecution` - Individual task tracking
- `ComplianceMonthlySignOff` - Monthly meeting records
- `AuditFolder` - Audit folder structure
- `ComplianceCalendar` - High-risk filing calendar

## Views & Dashboards

Access through `/compliance/`:

- `/compliance/` - Main dashboard with alerts
- `/compliance/calendar/` - Calendar of deadlines
- `/compliance/governance/` - Governance overview
- `/compliance/licensing/` - Licensing status
- `/compliance/land-acquisition/` - Due diligence pipeline
- `/compliance/tax/` - Tax compliance
- `/compliance/payroll/` - Payroll remittances
- `/compliance/register/` - Master compliance register
- `/compliance/audit-folders/` - Audit folder structure

## Documentation

Comprehensive documentation available:

- **COMPLIANCE_FRAMEWORK_DOCUMENTATION.md** - Complete framework guide covering all 13 areas
- **IMPLEMENTATION_SUMMARY.md** - Implementation overview and deployment guide
- **README.md** (this file) - Quick reference

## Email Configuration

For automated reminders, configure email in settings or `.env`:

```env
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.sendgrid.net
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=apikey
EMAIL_HOST_PASSWORD=<your-sendgrid-api-key>
DEFAULT_FROM_EMAIL=compliance@urbanhive.co.ke
```

## Support

For detailed guidance on each compliance area, refer to:
- `COMPLIANCE_FRAMEWORK_DOCUMENTATION.md` - Comprehensive framework documentation
- `IMPLEMENTATION_SUMMARY.md` - Implementation and deployment guide

---

**Built for UrbanHive** - Production-ready compliance management for Kenyan real estate operations





