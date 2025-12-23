"""
Department Integration Service.

This service manages the initialization, configuration, and integration of all
organizational departments with the UrbanHive ecosystem. It ensures that:

1. All 17 departments are properly configured with their responsibilities
2. RBAC permissions are aligned with departmental roles
3. Workflows are properly owned and participated by correct departments
4. SLAs are defined for inter-departmental handoffs
5. KPIs are configured for performance tracking
"""

import uuid
from datetime import date, timedelta
from decimal import Decimal
from typing import Dict, List, Optional
from django.db import transaction
from django.utils import timezone

from ..models.departments import (
    Department, DepartmentCode, DepartmentRole, DepartmentWorkflow,
    WorkflowDepartmentParticipation, DepartmentKPI, DepartmentSLA,
    DepartmentCollaboration, CollaborationMembership
)


class DepartmentConfiguration:
    """
    Master configuration for all departments in a Kenya-based real estate company.
    """
    
    DEPARTMENTS = {
        DepartmentCode.EXECUTIVE: {
            "name": "Executive & Strategy Office",
            "short_name": "Executive",
            "category": "governance",
            "description": (
                "Comprises the CEO/Managing Director, business planning, governance committees, "
                "and performance management. Defines priorities for projects, pricing, and "
                "compliance escalations. Oversees strategic direction and organizational performance."
            ),
            "core_functions": [
                "Strategic planning and business direction",
                "Board and governance committee management",
                "Performance management and KPI oversight",
                "Investment decisions and capital allocation",
                "Stakeholder management and external relations",
                "Compliance escalation and final approvals",
                "Organizational structure and leadership development",
            ],
            "owned_modules": [
                "dashboard.executive",
                "reports.executive",
                "governance.committees",
                "strategy.planning",
            ],
            "default_sla_hours": 48,
            "escalation_hours": 72,
            "cost_center_code": "CC-EXEC-001",
        },
        
        DepartmentCode.SALES: {
            "name": "Sales Department",
            "short_name": "Sales",
            "category": "revenue",
            "description": (
                "Manages lead follow-up, site visits, reservations, negotiations, closing, "
                "and customer relationship ownership. Owns the complete sales pipeline from "
                "qualified lead to closed deal."
            ),
            "core_functions": [
                "Lead qualification and follow-up",
                "Site visit coordination and execution",
                "Customer reservations and booking management",
                "Price negotiations within approved limits",
                "Sales closing and contract initiation",
                "Customer relationship management (CRM)",
                "Sales pipeline and funnel management",
                "Commission tracking and performance reporting",
            ],
            "owned_modules": [
                "leads.qualified",
                "sales.pipeline",
                "sales.bookings",
                "sales.appointments",
                "crm.customer",
                "sales.commissions",
            ],
            "default_sla_hours": 4,
            "escalation_hours": 8,
            "cost_center_code": "CC-SALES-001",
        },
        
        DepartmentCode.MARKETING: {
            "name": "Marketing & Customer Acquisition",
            "short_name": "Marketing",
            "category": "revenue",
            "description": (
                "Runs listings, branding, digital ads, content, events, lead funnels, and "
                "campaign analytics. Generates and nurtures leads for sales conversion."
            ),
            "core_functions": [
                "Brand management and positioning",
                "Digital advertising (Google, Meta, etc.)",
                "Content creation and management",
                "Event planning and execution",
                "Lead generation and funnel optimization",
                "Campaign analytics and attribution",
                "Social media management",
                "SEO and website optimization",
                "Marketing automation",
            ],
            "owned_modules": [
                "marketing.campaigns",
                "marketing.content",
                "marketing.analytics",
                "leads.capture",
                "leads.nurture",
                "marketing_tags",
                "ab_testing",
            ],
            "default_sla_hours": 24,
            "escalation_hours": 48,
            "cost_center_code": "CC-MKTG-001",
        },
        
        DepartmentCode.CUSTOMER_SERVICE: {
            "name": "Customer Service & After-Sales",
            "short_name": "Customer Service",
            "category": "revenue",
            "description": (
                "Handles onboarding, buyer communications, payment reminders, issue resolution, "
                "and transfer support. Ensures customer satisfaction post-sale."
            ),
            "core_functions": [
                "Customer onboarding and orientation",
                "Buyer communication management",
                "Payment reminders and collections support",
                "Issue resolution and complaint handling",
                "Title transfer coordination and support",
                "Customer satisfaction surveys",
                "Service-level communications",
                "After-sales support tickets",
            ],
            "owned_modules": [
                "customer_service.tickets",
                "customer_service.onboarding",
                "communications.customer",
                "payments.reminders",
            ],
            "default_sla_hours": 8,
            "escalation_hours": 24,
            "cost_center_code": "CC-CS-001",
        },
        
        DepartmentCode.LAND_SOURCING: {
            "name": "Land Sourcing & Acquisition",
            "short_name": "Land Sourcing",
            "category": "operations",
            "description": (
                "Identifies land opportunities, negotiates purchases, manages brokers, and "
                "coordinates acquisition costs. Sources new inventory for the business."
            ),
            "core_functions": [
                "Land opportunity identification and scouting",
                "Market research and feasibility analysis",
                "Purchase negotiation and offer management",
                "Broker relationship management",
                "Acquisition cost tracking and budgeting",
                "Due diligence coordination",
                "Comparable sales analysis",
                "Risk assessment for acquisitions",
            ],
            "owned_modules": [
                "land_sourcing.cases",
                "land_sourcing.brokers",
                "land_sourcing.acquisitions",
                "land_sourcing.costs",
            ],
            "default_sla_hours": 48,
            "escalation_hours": 72,
            "cost_center_code": "CC-LAND-001",
        },
        
        DepartmentCode.LEGAL: {
            "name": "Legal & Compliance",
            "short_name": "Legal",
            "category": "compliance",
            "description": (
                "Manages due diligence, contracts, title matters, regulatory compliance, "
                "dispute handling, and document custody. Ensures legal protection and compliance."
            ),
            "core_functions": [
                "Due diligence execution and oversight",
                "Contract drafting and review",
                "Title search and verification",
                "Regulatory compliance management",
                "Dispute handling and litigation support",
                "Document custody and control",
                "Legal advisory services",
                "Contract template management",
                "Compliance audit support",
            ],
            "owned_modules": [
                "legal.due_diligence",
                "legal.contracts",
                "legal.titles",
                "legal.disputes",
                "legal.documents",
                "compliance.regulatory",
            ],
            "default_sla_hours": 24,
            "escalation_hours": 48,
            "cost_center_code": "CC-LEGAL-001",
        },
        
        DepartmentCode.SURVEY_PLANNING: {
            "name": "Survey, Planning & Project Delivery",
            "short_name": "Survey & Planning",
            "category": "operations",
            "description": (
                "Oversees survey work, subdivision plans, beacons, roads, utilities coordination, "
                "and handovers. Delivers project infrastructure to listing-ready state."
            ),
            "core_functions": [
                "Survey instructions and coordination",
                "Subdivision planning and approval",
                "Beacon placement and GPS marking",
                "Road and access planning",
                "Utilities coordination (water, power, etc.)",
                "Project milestone tracking",
                "Handover management to listings",
                "Plot geometry management",
                "Mutation plans processing",
            ],
            "owned_modules": [
                "survey.instructions",
                "survey.plans",
                "survey.beacons",
                "project.delivery",
                "project.milestones",
                "utilities.coordination",
            ],
            "default_sla_hours": 72,
            "escalation_hours": 120,
            "cost_center_code": "CC-SURVEY-001",
        },
        
        DepartmentCode.INVENTORY: {
            "name": "Land Inventory & Listings Management",
            "short_name": "Inventory",
            "category": "operations",
            "description": (
                "Controls parcel/project/plot records, pricing versions, availability statuses, "
                "and publication approvals. Maintains the single source of truth for inventory."
            ),
            "core_functions": [
                "Parcel and plot record management",
                "Pricing version control and approvals",
                "Availability status management",
                "Listing publication approvals",
                "Quality gates for public listings",
                "Inventory reporting and analytics",
                "Stock take and reconciliation",
                "Demand ranking management",
            ],
            "owned_modules": [
                "inventory.plots",
                "inventory.pricing",
                "inventory.availability",
                "listings.management",
                "listings.publishing",
                "demand_ranking",
            ],
            "default_sla_hours": 24,
            "escalation_hours": 48,
            "cost_center_code": "CC-INV-001",
        },
        
        DepartmentCode.FINANCE: {
            "name": "Finance & Accounting",
            "short_name": "Finance",
            "category": "support",
            "description": (
                "Runs receipting, reconciliations, cashbooks, payroll processing, reporting, "
                "audits, and tax compliance. Manages all financial operations."
            ),
            "core_functions": [
                "Receipt creation and management",
                "Bank and mobile money reconciliations",
                "Cashbook maintenance",
                "Payroll processing and disbursement",
                "Financial reporting (daily, monthly, annual)",
                "Audit preparation and support",
                "Tax compliance (KRA, SHIF, NSSF)",
                "Refund processing and approvals",
                "Commission calculations and payments",
                "Budget management",
            ],
            "owned_modules": [
                "finance.receipts",
                "finance.reconciliations",
                "finance.cashbooks",
                "finance.payroll",
                "finance.reports",
                "finance.tax",
                "finance.refunds",
                "finance.commissions",
            ],
            "default_sla_hours": 24,
            "escalation_hours": 48,
            "cost_center_code": "CC-FIN-001",
        },
        
        DepartmentCode.PROCUREMENT: {
            "name": "Procurement & Administration",
            "short_name": "Procurement",
            "category": "support",
            "description": (
                "Manages vendors, purchasing, logistics, vehicles, facilities, and general "
                "office operations. Ensures operational efficiency and cost control."
            ),
            "core_functions": [
                "Vendor management and onboarding",
                "Purchase request processing",
                "Competitive quoting and tendering",
                "Logistics and delivery coordination",
                "Vehicle and fleet management",
                "Facilities management",
                "Office operations and supplies",
                "Asset management and tracking",
            ],
            "owned_modules": [
                "procurement.vendors",
                "procurement.requests",
                "procurement.quotes",
                "logistics.assets",
                "logistics.fleet",
                "facilities.management",
            ],
            "default_sla_hours": 48,
            "escalation_hours": 72,
            "cost_center_code": "CC-PROC-001",
        },
        
        DepartmentCode.HR: {
            "name": "Human Resources",
            "short_name": "HR",
            "category": "support",
            "description": (
                "Handles hiring, contracts, payroll inputs, training, appraisals, and "
                "disciplinary processes. Manages the complete employee lifecycle."
            ),
            "core_functions": [
                "Recruitment and hiring",
                "Employment contracts management",
                "Payroll inputs and processing",
                "Training and development",
                "Performance appraisals",
                "Disciplinary processes",
                "Leave management",
                "Employee records and compliance",
                "Benefits administration",
                "Staff welfare",
            ],
            "owned_modules": [
                "hr.employees",
                "hr.contracts",
                "hr.payroll",
                "hr.training",
                "hr.performance",
                "hr.disciplinary",
                "hr.leave",
                "hr.compliance",
            ],
            "default_sla_hours": 24,
            "escalation_hours": 48,
            "cost_center_code": "CC-HR-001",
        },
        
        DepartmentCode.IT: {
            "name": "Information Technology & Security",
            "short_name": "IT",
            "category": "support",
            "description": (
                "Owns the desktop system, website, integrations, RBAC, backups, cybersecurity, "
                "and support. Ensures technology enablement and protection."
            ),
            "core_functions": [
                "Desktop application management",
                "Website development and maintenance",
                "System integrations (CRM, payments, etc.)",
                "RBAC and access control management",
                "Backup and disaster recovery",
                "Cybersecurity and threat protection",
                "IT support and helpdesk",
                "Infrastructure management",
                "Software development and deployment",
                "Data protection and privacy",
            ],
            "owned_modules": [
                "it.systems",
                "it.website",
                "it.integrations",
                "it.security",
                "it.backups",
                "it.support",
                "rbac",
            ],
            "default_sla_hours": 4,
            "escalation_hours": 8,
            "cost_center_code": "CC-IT-001",
        },
        
        DepartmentCode.RISK_AUDIT: {
            "name": "Risk, Internal Controls & Audit",
            "short_name": "Risk & Audit",
            "category": "compliance",
            "description": (
                "Oversees policy compliance, fraud prevention, approvals testing, and "
                "operational risk monitoring. Ensures control effectiveness."
            ),
            "core_functions": [
                "Policy compliance monitoring",
                "Fraud prevention and detection",
                "Internal control testing",
                "Operational risk assessment",
                "Audit planning and execution",
                "Control deficiency remediation",
                "Risk register maintenance",
                "Whistleblower management",
            ],
            "owned_modules": [
                "audit.planning",
                "audit.testing",
                "risk.register",
                "risk.monitoring",
                "controls.testing",
                "fraud.detection",
            ],
            "default_sla_hours": 48,
            "escalation_hours": 72,
            "cost_center_code": "CC-RISK-001",
        },
        
        DepartmentCode.BUSINESS_DEV: {
            "name": "Business Development & Partnerships",
            "short_name": "Business Dev",
            "category": "revenue",
            "description": (
                "Identifies growth opportunities, strategic partnerships, new market entry, "
                "and business expansion initiatives."
            ),
            "core_functions": [
                "Market opportunity identification",
                "Strategic partnership development",
                "New product/service development",
                "Market expansion planning",
                "Competitive intelligence",
                "Joint venture management",
                "B2B sales and relationships",
            ],
            "owned_modules": [
                "bizdev.opportunities",
                "bizdev.partnerships",
                "bizdev.expansion",
            ],
            "default_sla_hours": 72,
            "escalation_hours": 120,
            "cost_center_code": "CC-BIZDEV-001",
        },
        
        DepartmentCode.DATA_ANALYTICS: {
            "name": "Data & Analytics",
            "short_name": "Data Analytics",
            "category": "support",
            "description": (
                "Manages business intelligence, data warehousing, analytics, and reporting. "
                "Provides data-driven insights for decision making."
            ),
            "core_functions": [
                "Business intelligence development",
                "Data warehouse management",
                "Analytics and reporting",
                "Dashboard development",
                "Predictive analytics",
                "Data quality management",
                "KPI tracking and reporting",
                "Ad-hoc analysis support",
            ],
            "owned_modules": [
                "analytics.dashboards",
                "analytics.reports",
                "analytics.kpis",
                "data.warehouse",
                "data.quality",
            ],
            "default_sla_hours": 24,
            "escalation_hours": 48,
            "cost_center_code": "CC-DATA-001",
        },
        
        DepartmentCode.CORPORATE_COMMS: {
            "name": "Corporate Communications",
            "short_name": "Corp Comms",
            "category": "support",
            "description": (
                "Manages internal and external communications, public relations, media relations, "
                "and corporate reputation."
            ),
            "core_functions": [
                "Internal communications",
                "External communications",
                "Public relations",
                "Media relations",
                "Crisis communications",
                "Corporate branding",
                "Stakeholder communications",
                "Corporate events",
            ],
            "owned_modules": [
                "comms.internal",
                "comms.external",
                "comms.media",
                "comms.events",
            ],
            "default_sla_hours": 24,
            "escalation_hours": 48,
            "cost_center_code": "CC-COMMS-001",
        },
        
        DepartmentCode.HSE: {
            "name": "Health, Safety & Environment",
            "short_name": "HSE",
            "category": "compliance",
            "description": (
                "Manages workplace safety, occupational health, environmental compliance, "
                "and site safety for large projects."
            ),
            "core_functions": [
                "Safety policy and procedures",
                "Workplace safety audits",
                "Incident investigation and reporting",
                "Occupational health programs",
                "Environmental compliance",
                "Site safety management",
                "Safety training",
                "Emergency preparedness",
            ],
            "owned_modules": [
                "hse.policies",
                "hse.audits",
                "hse.incidents",
                "hse.training",
                "hse.environment",
            ],
            "default_sla_hours": 4,
            "escalation_hours": 8,
            "cost_center_code": "CC-HSE-001",
        },
    }
    
    # Workflow configurations with department ownership and participation
    WORKFLOWS = [
        {
            "workflow_code": "WF-LEAD-CLOSE",
            "workflow_type": "lead_to_close",
            "name": "Lead to Close Pipeline",
            "description": "Complete sales journey from lead capture to closed deal",
            "owner_department": DepartmentCode.SALES,
            "stages": [
                {"stage": "lead_capture", "owner": DepartmentCode.MARKETING},
                {"stage": "lead_qualification", "owner": DepartmentCode.SALES},
                {"stage": "site_visit", "owner": DepartmentCode.SALES},
                {"stage": "reservation", "owner": DepartmentCode.SALES},
                {"stage": "kyc_verification", "owner": DepartmentCode.LEGAL},
                {"stage": "payment_processing", "owner": DepartmentCode.FINANCE},
                {"stage": "contract_signing", "owner": DepartmentCode.LEGAL},
                {"stage": "closing", "owner": DepartmentCode.SALES},
            ],
            "participating_departments": [
                DepartmentCode.MARKETING, DepartmentCode.SALES, 
                DepartmentCode.LEGAL, DepartmentCode.FINANCE,
                DepartmentCode.CUSTOMER_SERVICE
            ],
            "total_sla_hours": 336,  # 14 days
        },
        {
            "workflow_code": "WF-LAND-LAUNCH",
            "workflow_type": "sourcing_to_launch",
            "name": "Land Sourcing to Market Launch",
            "description": "Process from land identification to public listing",
            "owner_department": DepartmentCode.LAND_SOURCING,
            "stages": [
                {"stage": "opportunity_identification", "owner": DepartmentCode.LAND_SOURCING},
                {"stage": "initial_assessment", "owner": DepartmentCode.LAND_SOURCING},
                {"stage": "due_diligence", "owner": DepartmentCode.LEGAL},
                {"stage": "offer_negotiation", "owner": DepartmentCode.LAND_SOURCING},
                {"stage": "acquisition_completion", "owner": DepartmentCode.LEGAL},
                {"stage": "survey_subdivision", "owner": DepartmentCode.SURVEY_PLANNING},
                {"stage": "infrastructure_delivery", "owner": DepartmentCode.SURVEY_PLANNING},
                {"stage": "inventory_setup", "owner": DepartmentCode.INVENTORY},
                {"stage": "pricing_approval", "owner": DepartmentCode.EXECUTIVE},
                {"stage": "marketing_launch", "owner": DepartmentCode.MARKETING},
            ],
            "participating_departments": [
                DepartmentCode.LAND_SOURCING, DepartmentCode.LEGAL,
                DepartmentCode.SURVEY_PLANNING, DepartmentCode.INVENTORY,
                DepartmentCode.MARKETING, DepartmentCode.FINANCE,
                DepartmentCode.EXECUTIVE
            ],
            "total_sla_hours": 2160,  # 90 days
        },
        {
            "workflow_code": "WF-BOOKING-TRANSFER",
            "workflow_type": "booking_to_transfer",
            "name": "Booking to Title Transfer",
            "description": "Complete process from booking to title transfer",
            "owner_department": DepartmentCode.LEGAL,
            "stages": [
                {"stage": "booking_confirmation", "owner": DepartmentCode.SALES},
                {"stage": "payment_schedule", "owner": DepartmentCode.FINANCE},
                {"stage": "kyc_completion", "owner": DepartmentCode.LEGAL},
                {"stage": "payments_clearance", "owner": DepartmentCode.FINANCE},
                {"stage": "contract_execution", "owner": DepartmentCode.LEGAL},
                {"stage": "transfer_documentation", "owner": DepartmentCode.LEGAL},
                {"stage": "registration", "owner": DepartmentCode.LEGAL},
                {"stage": "title_handover", "owner": DepartmentCode.CUSTOMER_SERVICE},
            ],
            "participating_departments": [
                DepartmentCode.SALES, DepartmentCode.FINANCE,
                DepartmentCode.LEGAL, DepartmentCode.CUSTOMER_SERVICE
            ],
            "total_sla_hours": 720,  # 30 days
        },
        {
            "workflow_code": "WF-INVOICE-CASH",
            "workflow_type": "invoice_to_cash",
            "name": "Invoice to Cash Collection",
            "description": "Revenue collection and reconciliation workflow",
            "owner_department": DepartmentCode.FINANCE,
            "stages": [
                {"stage": "invoice_generation", "owner": DepartmentCode.FINANCE},
                {"stage": "payment_reminder", "owner": DepartmentCode.CUSTOMER_SERVICE},
                {"stage": "payment_receipt", "owner": DepartmentCode.FINANCE},
                {"stage": "reconciliation", "owner": DepartmentCode.FINANCE},
                {"stage": "allocation", "owner": DepartmentCode.FINANCE},
            ],
            "participating_departments": [
                DepartmentCode.FINANCE, DepartmentCode.CUSTOMER_SERVICE,
                DepartmentCode.SALES
            ],
            "total_sla_hours": 168,  # 7 days
        },
        {
            "workflow_code": "WF-RECRUIT-ONBOARD",
            "workflow_type": "recruitment_to_onboard",
            "name": "Recruitment to Onboarding",
            "description": "Complete hiring process from requisition to onboarded employee",
            "owner_department": DepartmentCode.HR,
            "stages": [
                {"stage": "requisition_approval", "owner": DepartmentCode.HR},
                {"stage": "candidate_sourcing", "owner": DepartmentCode.HR},
                {"stage": "interviewing", "owner": DepartmentCode.HR},
                {"stage": "offer_approval", "owner": DepartmentCode.EXECUTIVE},
                {"stage": "contract_signing", "owner": DepartmentCode.HR},
                {"stage": "system_setup", "owner": DepartmentCode.IT},
                {"stage": "onboarding", "owner": DepartmentCode.HR},
            ],
            "participating_departments": [
                DepartmentCode.HR, DepartmentCode.IT,
                DepartmentCode.EXECUTIVE, DepartmentCode.FINANCE
            ],
            "total_sla_hours": 504,  # 21 days
        },
        {
            "workflow_code": "WF-INCIDENT-RESOLVE",
            "workflow_type": "incident_to_resolution",
            "name": "Incident to Resolution",
            "description": "IT/HSE incident management workflow",
            "owner_department": DepartmentCode.IT,
            "stages": [
                {"stage": "incident_report", "owner": DepartmentCode.IT},
                {"stage": "triage", "owner": DepartmentCode.IT},
                {"stage": "investigation", "owner": DepartmentCode.IT},
                {"stage": "resolution", "owner": DepartmentCode.IT},
                {"stage": "verification", "owner": DepartmentCode.IT},
                {"stage": "closure", "owner": DepartmentCode.IT},
            ],
            "participating_departments": [
                DepartmentCode.IT, DepartmentCode.HSE,
                DepartmentCode.RISK_AUDIT
            ],
            "total_sla_hours": 72,
        },
        {
            "workflow_code": "WF-PROCURE-PAY",
            "workflow_type": "procurement_to_payment",
            "name": "Procurement to Payment",
            "description": "Purchase requisition to vendor payment workflow",
            "owner_department": DepartmentCode.PROCUREMENT,
            "stages": [
                {"stage": "requisition", "owner": DepartmentCode.PROCUREMENT},
                {"stage": "approval", "owner": DepartmentCode.FINANCE},
                {"stage": "quotation", "owner": DepartmentCode.PROCUREMENT},
                {"stage": "purchase_order", "owner": DepartmentCode.PROCUREMENT},
                {"stage": "delivery", "owner": DepartmentCode.PROCUREMENT},
                {"stage": "invoice_verification", "owner": DepartmentCode.FINANCE},
                {"stage": "payment", "owner": DepartmentCode.FINANCE},
            ],
            "participating_departments": [
                DepartmentCode.PROCUREMENT, DepartmentCode.FINANCE,
                DepartmentCode.RISK_AUDIT
            ],
            "total_sla_hours": 168,  # 7 days
        },
        {
            "workflow_code": "WF-COMPLIANCE-REVIEW",
            "workflow_type": "compliance_review",
            "name": "Compliance Review Process",
            "description": "Periodic compliance review and audit workflow",
            "owner_department": DepartmentCode.RISK_AUDIT,
            "stages": [
                {"stage": "planning", "owner": DepartmentCode.RISK_AUDIT},
                {"stage": "testing", "owner": DepartmentCode.RISK_AUDIT},
                {"stage": "findings", "owner": DepartmentCode.RISK_AUDIT},
                {"stage": "remediation", "owner": DepartmentCode.RISK_AUDIT},
                {"stage": "verification", "owner": DepartmentCode.RISK_AUDIT},
                {"stage": "reporting", "owner": DepartmentCode.RISK_AUDIT},
            ],
            "participating_departments": [
                DepartmentCode.RISK_AUDIT, DepartmentCode.LEGAL,
                DepartmentCode.EXECUTIVE
            ],
            "total_sla_hours": 336,  # 14 days
        },
        {
            "workflow_code": "WF-MARKETING-CAMPAIGN",
            "workflow_type": "marketing_campaign",
            "name": "Marketing Campaign Lifecycle",
            "description": "Campaign planning to execution and analysis",
            "owner_department": DepartmentCode.MARKETING,
            "stages": [
                {"stage": "ideation", "owner": DepartmentCode.MARKETING},
                {"stage": "planning", "owner": DepartmentCode.MARKETING},
                {"stage": "content_creation", "owner": DepartmentCode.MARKETING},
                {"stage": "approval", "owner": DepartmentCode.EXECUTIVE},
                {"stage": "launch", "owner": DepartmentCode.MARKETING},
                {"stage": "monitoring", "owner": DepartmentCode.MARKETING},
                {"stage": "analysis", "owner": DepartmentCode.DATA_ANALYTICS},
            ],
            "participating_departments": [
                DepartmentCode.MARKETING, DepartmentCode.SALES,
                DepartmentCode.DATA_ANALYTICS, DepartmentCode.EXECUTIVE,
                DepartmentCode.CORPORATE_COMMS
            ],
            "total_sla_hours": 168,  # 7 days
        },
    ]
    
    # KPI definitions per department
    KPIS = {
        DepartmentCode.SALES: [
            {
                "kpi_code": "SALES-001",
                "name": "Lead Conversion Rate",
                "metric_type": "percentage",
                "target_value": 25,
                "minimum_threshold": 15,
                "frequency": "monthly",
            },
            {
                "kpi_code": "SALES-002",
                "name": "Average Days to Close",
                "metric_type": "duration",
                "unit_of_measure": "days",
                "target_value": 30,
                "minimum_threshold": 45,
                "frequency": "monthly",
            },
            {
                "kpi_code": "SALES-003",
                "name": "Monthly Revenue Closed",
                "metric_type": "currency",
                "unit_of_measure": "KES",
                "target_value": 50000000,
                "minimum_threshold": 30000000,
                "frequency": "monthly",
            },
        ],
        DepartmentCode.MARKETING: [
            {
                "kpi_code": "MKTG-001",
                "name": "Cost Per Lead",
                "metric_type": "currency",
                "unit_of_measure": "KES",
                "target_value": 500,
                "minimum_threshold": 800,
                "frequency": "monthly",
            },
            {
                "kpi_code": "MKTG-002",
                "name": "Qualified Leads Generated",
                "metric_type": "count",
                "target_value": 200,
                "minimum_threshold": 100,
                "frequency": "monthly",
            },
        ],
        DepartmentCode.CUSTOMER_SERVICE: [
            {
                "kpi_code": "CS-001",
                "name": "Customer Satisfaction Score",
                "metric_type": "percentage",
                "target_value": 90,
                "minimum_threshold": 75,
                "frequency": "monthly",
            },
            {
                "kpi_code": "CS-002",
                "name": "Average Response Time",
                "metric_type": "duration",
                "unit_of_measure": "hours",
                "target_value": 4,
                "minimum_threshold": 8,
                "frequency": "weekly",
            },
        ],
        DepartmentCode.FINANCE: [
            {
                "kpi_code": "FIN-001",
                "name": "Collection Rate",
                "metric_type": "percentage",
                "target_value": 95,
                "minimum_threshold": 85,
                "frequency": "monthly",
            },
            {
                "kpi_code": "FIN-002",
                "name": "Reconciliation Accuracy",
                "metric_type": "percentage",
                "target_value": 100,
                "minimum_threshold": 98,
                "frequency": "daily",
            },
        ],
        DepartmentCode.LEGAL: [
            {
                "kpi_code": "LEGAL-001",
                "name": "Due Diligence Completion Rate",
                "metric_type": "percentage",
                "target_value": 100,
                "minimum_threshold": 95,
                "frequency": "monthly",
            },
            {
                "kpi_code": "LEGAL-002",
                "name": "Contract Turnaround Time",
                "metric_type": "duration",
                "unit_of_measure": "days",
                "target_value": 3,
                "minimum_threshold": 7,
                "frequency": "monthly",
            },
        ],
    }


class DepartmentIntegrationService:
    """
    Service for managing department initialization, configuration, and integration.
    """
    
    def __init__(self):
        self.config = DepartmentConfiguration()
    
    @transaction.atomic
    def initialize_all_departments(self, created_by=None) -> List[Department]:
        """
        Initialize all departments with their configurations.
        Safe to run multiple times (idempotent).
        """
        departments = []
        
        for code, config in self.config.DEPARTMENTS.items():
            dept, created = Department.objects.update_or_create(
                code=code,
                defaults={
                    "name": config["name"],
                    "short_name": config["short_name"],
                    "category": config["category"],
                    "description": config["description"],
                    "core_functions": config["core_functions"],
                    "owned_modules": config["owned_modules"],
                    "default_sla_hours": config["default_sla_hours"],
                    "escalation_hours": config["escalation_hours"],
                    "cost_center_code": config["cost_center_code"],
                    "is_active": True,
                    "created_by": created_by,
                }
            )
            departments.append(dept)
        
        return departments
    
    @transaction.atomic
    def initialize_workflows(self, created_by=None) -> List[DepartmentWorkflow]:
        """
        Initialize all department workflows.
        """
        workflows = []
        
        for wf_config in self.config.WORKFLOWS:
            owner_dept = Department.objects.get(code=wf_config["owner_department"])
            
            workflow, created = DepartmentWorkflow.objects.update_or_create(
                workflow_code=wf_config["workflow_code"],
                defaults={
                    "workflow_type": wf_config["workflow_type"],
                    "name": wf_config["name"],
                    "description": wf_config["description"],
                    "owner_department": owner_dept,
                    "stages": wf_config["stages"],
                    "total_sla_hours": wf_config["total_sla_hours"],
                    "is_active": True,
                    "effective_from": date.today(),
                    "created_by": created_by,
                }
            )
            
            # Create participations
            for dept_code in wf_config["participating_departments"]:
                dept = Department.objects.get(code=dept_code)
                
                # Determine participation type based on ownership
                if dept_code == wf_config["owner_department"]:
                    participation_type = "owner"
                else:
                    participation_type = "executor"
                
                # Find applicable stages for this department
                applicable_stages = [
                    s["stage"] for s in wf_config["stages"]
                    if s["owner"] == dept_code
                ]
                
                WorkflowDepartmentParticipation.objects.update_or_create(
                    workflow=workflow,
                    department=dept,
                    participation_type=participation_type,
                    defaults={
                        "applicable_stages": applicable_stages,
                        "sla_hours": dept.default_sla_hours,
                        "is_mandatory": True,
                    }
                )
            
            workflows.append(workflow)
        
        return workflows
    
    @transaction.atomic
    def initialize_kpis(self) -> List[DepartmentKPI]:
        """
        Initialize department KPIs.
        """
        kpis = []
        
        for dept_code, kpi_configs in self.config.KPIS.items():
            dept = Department.objects.get(code=dept_code)
            
            for kpi_config in kpi_configs:
                kpi, created = DepartmentKPI.objects.update_or_create(
                    department=dept,
                    kpi_code=kpi_config["kpi_code"],
                    defaults={
                        "name": kpi_config["name"],
                        "metric_type": kpi_config["metric_type"],
                        "unit_of_measure": kpi_config.get("unit_of_measure", ""),
                        "target_value": Decimal(str(kpi_config["target_value"])),
                        "minimum_threshold": Decimal(str(kpi_config["minimum_threshold"])),
                        "frequency": kpi_config["frequency"],
                        "is_active": True,
                    }
                )
                kpis.append(kpi)
        
        return kpis
    
    @transaction.atomic
    def create_inter_department_slas(self) -> List[DepartmentSLA]:
        """
        Create standard SLAs between departments.
        """
        slas = []
        
        # Sales → Finance SLA
        slas.append(self._create_sla(
            "SLA-SALES-FIN-001",
            "Payment Processing Request",
            DepartmentCode.FINANCE,
            DepartmentCode.SALES,
            "payment_processing",
            response_hours=4,
            resolution_hours=24,
        ))
        
        # Sales → Legal SLA
        slas.append(self._create_sla(
            "SLA-SALES-LEGAL-001",
            "Contract Review Request",
            DepartmentCode.LEGAL,
            DepartmentCode.SALES,
            "contract_review",
            response_hours=8,
            resolution_hours=48,
        ))
        
        # Marketing → Sales SLA
        slas.append(self._create_sla(
            "SLA-MKTG-SALES-001",
            "Lead Handoff",
            DepartmentCode.SALES,
            DepartmentCode.MARKETING,
            "lead_handoff",
            response_hours=2,
            resolution_hours=24,
        ))
        
        # Customer Service → Finance SLA
        slas.append(self._create_sla(
            "SLA-CS-FIN-001",
            "Refund Processing Request",
            DepartmentCode.FINANCE,
            DepartmentCode.CUSTOMER_SERVICE,
            "refund_processing",
            response_hours=4,
            resolution_hours=72,
        ))
        
        # IT Support SLA
        slas.append(self._create_sla(
            "SLA-IT-ALL-001",
            "IT Support Request",
            DepartmentCode.IT,
            DepartmentCode.EXECUTIVE,  # Placeholder - applies to all
            "it_support",
            response_hours=2,
            resolution_hours=8,
        ))
        
        return slas
    
    def _create_sla(
        self,
        sla_code: str,
        name: str,
        provider_code: str,
        consumer_code: str,
        service_type: str,
        response_hours: int,
        resolution_hours: int,
        priority: str = "medium"
    ) -> DepartmentSLA:
        """Helper to create an SLA."""
        provider = Department.objects.get(code=provider_code)
        consumer = Department.objects.get(code=consumer_code)
        
        sla, created = DepartmentSLA.objects.update_or_create(
            sla_code=sla_code,
            defaults={
                "name": name,
                "description": f"SLA for {service_type} from {consumer.name} to {provider.name}",
                "provider_department": provider,
                "consumer_department": consumer,
                "service_type": service_type,
                "response_time_hours": response_hours,
                "resolution_time_hours": resolution_hours,
                "priority": priority,
                "escalation_level_1_hours": int(response_hours * 1.5),
                "escalation_level_2_hours": int(response_hours * 2),
                "escalation_level_3_hours": int(resolution_hours),
                "is_active": True,
                "effective_from": date.today(),
            }
        )
        
        return sla
    
    def get_department_by_code(self, code: str) -> Optional[Department]:
        """Get a department by its code."""
        try:
            return Department.objects.get(code=code)
        except Department.DoesNotExist:
            return None
    
    def get_department_workflows(self, department: Department) -> Dict:
        """Get all workflows for a department."""
        owned = DepartmentWorkflow.objects.filter(owner_department=department)
        participating = DepartmentWorkflow.objects.filter(
            participations__department=department
        ).exclude(owner_department=department)
        
        return {
            "owned_workflows": list(owned),
            "participating_workflows": list(participating),
        }
    
    def get_department_slas(self, department: Department) -> Dict:
        """Get all SLAs for a department."""
        provided = DepartmentSLA.objects.filter(provider_department=department)
        consumed = DepartmentSLA.objects.filter(consumer_department=department)
        
        return {
            "provided_slas": list(provided),
            "consumed_slas": list(consumed),
        }
    
    def get_department_summary(self, department: Department) -> Dict:
        """Get a complete summary of a department."""
        return {
            "department": department,
            "core_functions": department.core_functions,
            "owned_modules": department.owned_modules,
            "workflows": self.get_department_workflows(department),
            "slas": self.get_department_slas(department),
            "kpis": list(department.kpis.all()),
            "member_count": department.get_all_members().count(),
            "active_handoffs": department.incoming_handoffs.filter(
                status__in=["pending", "accepted", "in_progress"]
            ).count(),
        }
    
    def create_handoff(
        self,
        workflow: DepartmentWorkflow,
        stage: str,
        from_department: Department,
        to_department: Department,
        from_user,
        subject_type: str,
        subject_id: uuid.UUID,
        subject_description: str,
        instructions: str,
        sla: Optional[DepartmentSLA] = None
    ):
        """Create a department handoff."""
        from ..models.departments import DepartmentHandoff
        
        # Generate handoff reference
        handoff_reference = f"HO-{timezone.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
        
        # Calculate due time
        if sla:
            due_at = timezone.now() + timedelta(hours=sla.resolution_time_hours)
        else:
            due_at = timezone.now() + timedelta(hours=to_department.default_sla_hours)
        
        handoff = DepartmentHandoff.objects.create(
            handoff_reference=handoff_reference,
            workflow=workflow,
            workflow_stage=stage,
            from_department=from_department,
            to_department=to_department,
            from_user=from_user,
            subject_type=subject_type,
            subject_id=subject_id,
            subject_description=subject_description,
            instructions=instructions,
            sla=sla,
            due_at=due_at,
            status="pending",
        )
        
        return handoff


# Singleton instance
department_integration_service = DepartmentIntegrationService()

