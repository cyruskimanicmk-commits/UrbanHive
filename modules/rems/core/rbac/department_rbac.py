"""
Department-Integrated RBAC Framework.

This module extends the base RBAC system to integrate with the departmental structure,
providing comprehensive role definitions, permissions, and access control aligned
with each department's responsibilities and workflows.
"""

from typing import Dict, List, Set, Optional
from dataclasses import dataclass, field
from enum import Enum

from ..models.departments import DepartmentCode


class PermissionLevel(Enum):
    """Permission access levels."""
    NONE = "none"
    VIEW = "view"
    CREATE = "create"
    EDIT = "edit"
    DELETE = "delete"
    APPROVE = "approve"
    ADMIN = "admin"


@dataclass
class DepartmentPermission:
    """Permission definition with department scope."""
    
    permission_code: str
    name: str
    description: str
    module: str
    actions: Set[str] = field(default_factory=set)
    department_scope: Optional[str] = None  # None means all departments
    requires_approval: bool = False
    risk_level: str = "low"  # low, medium, high, critical
    
    def full_code(self) -> str:
        """Get the full permission code with module prefix."""
        return f"{self.module}.{self.permission_code}"


class DepartmentPermissionRegistry:
    """
    Central registry of all department-scoped permissions.
    Organized by module and department ownership.
    """
    
    # =========================
    # EXECUTIVE & STRATEGY
    # =========================
    EXEC_VIEW_DASHBOARD = DepartmentPermission(
        "view_executive_dashboard", "View Executive Dashboard",
        "Access to executive-level dashboards and KPIs",
        "executive", {"view"}, DepartmentCode.EXECUTIVE
    )
    EXEC_APPROVE_PRICING = DepartmentPermission(
        "approve_pricing", "Approve Pricing",
        "Approve price list changes and special pricing",
        "executive", {"approve"}, DepartmentCode.EXECUTIVE,
        requires_approval=True, risk_level="high"
    )
    EXEC_APPROVE_PROJECTS = DepartmentPermission(
        "approve_projects", "Approve Projects",
        "Approve new project launches and major initiatives",
        "executive", {"approve"}, DepartmentCode.EXECUTIVE,
        requires_approval=True, risk_level="high"
    )
    EXEC_VIEW_ALL_REPORTS = DepartmentPermission(
        "view_all_reports", "View All Reports",
        "Access to all organizational reports",
        "executive", {"view"}, DepartmentCode.EXECUTIVE
    )
    
    # =========================
    # SALES DEPARTMENT
    # =========================
    SALES_VIEW_LEADS = DepartmentPermission(
        "view_leads", "View Leads",
        "View leads assigned to sales",
        "sales", {"view"}, DepartmentCode.SALES
    )
    SALES_MANAGE_LEADS = DepartmentPermission(
        "manage_leads", "Manage Leads",
        "Create, edit, and qualify leads",
        "sales", {"create", "edit"}, DepartmentCode.SALES
    )
    SALES_SCHEDULE_VISITS = DepartmentPermission(
        "schedule_visits", "Schedule Site Visits",
        "Schedule and manage site visits",
        "sales", {"create", "edit"}, DepartmentCode.SALES
    )
    SALES_CREATE_RESERVATIONS = DepartmentPermission(
        "create_reservations", "Create Reservations",
        "Create plot reservations and bookings",
        "sales", {"create"}, DepartmentCode.SALES
    )
    SALES_NEGOTIATE_PRICING = DepartmentPermission(
        "negotiate_pricing", "Negotiate Pricing",
        "Request price adjustments within limits",
        "sales", {"edit"}, DepartmentCode.SALES,
        requires_approval=True
    )
    SALES_CLOSE_DEALS = DepartmentPermission(
        "close_deals", "Close Deals",
        "Mark deals as closed and complete sales",
        "sales", {"edit", "approve"}, DepartmentCode.SALES
    )
    SALES_VIEW_COMMISSIONS = DepartmentPermission(
        "view_commissions", "View Commissions",
        "View own commission statements",
        "sales", {"view"}, DepartmentCode.SALES
    )
    SALES_VIEW_PIPELINE = DepartmentPermission(
        "view_pipeline", "View Sales Pipeline",
        "Access sales pipeline and funnel analytics",
        "sales", {"view"}, DepartmentCode.SALES
    )
    
    # =========================
    # MARKETING & CUSTOMER ACQUISITION
    # =========================
    MKTG_VIEW_CAMPAIGNS = DepartmentPermission(
        "view_campaigns", "View Campaigns",
        "View marketing campaigns and analytics",
        "marketing", {"view"}, DepartmentCode.MARKETING
    )
    MKTG_MANAGE_CAMPAIGNS = DepartmentPermission(
        "manage_campaigns", "Manage Campaigns",
        "Create and edit marketing campaigns",
        "marketing", {"create", "edit"}, DepartmentCode.MARKETING
    )
    MKTG_PUBLISH_CONTENT = DepartmentPermission(
        "publish_content", "Publish Content",
        "Publish marketing content and listings",
        "marketing", {"create", "edit", "approve"}, DepartmentCode.MARKETING,
        requires_approval=True
    )
    MKTG_VIEW_ANALYTICS = DepartmentPermission(
        "view_analytics", "View Marketing Analytics",
        "Access marketing analytics and attribution data",
        "marketing", {"view"}, DepartmentCode.MARKETING
    )
    MKTG_MANAGE_LEADS_CAPTURE = DepartmentPermission(
        "manage_lead_capture", "Manage Lead Capture",
        "Configure lead capture forms and landing pages",
        "marketing", {"create", "edit"}, DepartmentCode.MARKETING
    )
    
    # =========================
    # CUSTOMER SERVICE & AFTER-SALES
    # =========================
    CS_VIEW_TICKETS = DepartmentPermission(
        "view_tickets", "View Tickets",
        "View customer service tickets",
        "customer_service", {"view"}, DepartmentCode.CUSTOMER_SERVICE
    )
    CS_MANAGE_TICKETS = DepartmentPermission(
        "manage_tickets", "Manage Tickets",
        "Create, edit, and resolve tickets",
        "customer_service", {"create", "edit"}, DepartmentCode.CUSTOMER_SERVICE
    )
    CS_SEND_REMINDERS = DepartmentPermission(
        "send_reminders", "Send Payment Reminders",
        "Send payment reminder communications",
        "customer_service", {"create"}, DepartmentCode.CUSTOMER_SERVICE
    )
    CS_MANAGE_ONBOARDING = DepartmentPermission(
        "manage_onboarding", "Manage Onboarding",
        "Manage customer onboarding workflows",
        "customer_service", {"create", "edit"}, DepartmentCode.CUSTOMER_SERVICE
    )
    CS_VIEW_CUSTOMER_HISTORY = DepartmentPermission(
        "view_customer_history", "View Customer History",
        "Access customer communication history",
        "customer_service", {"view"}, DepartmentCode.CUSTOMER_SERVICE
    )
    
    # =========================
    # LAND SOURCING & ACQUISITION
    # =========================
    LAND_VIEW_OPPORTUNITIES = DepartmentPermission(
        "view_opportunities", "View Land Opportunities",
        "View land sourcing opportunities",
        "land_sourcing", {"view"}, DepartmentCode.LAND_SOURCING
    )
    LAND_MANAGE_SOURCING = DepartmentPermission(
        "manage_sourcing", "Manage Sourcing Cases",
        "Create and manage land sourcing cases",
        "land_sourcing", {"create", "edit"}, DepartmentCode.LAND_SOURCING
    )
    LAND_MANAGE_BROKERS = DepartmentPermission(
        "manage_brokers", "Manage Brokers",
        "Manage broker relationships and agreements",
        "land_sourcing", {"create", "edit"}, DepartmentCode.LAND_SOURCING
    )
    LAND_SUBMIT_OFFERS = DepartmentPermission(
        "submit_offers", "Submit Acquisition Offers",
        "Submit land acquisition offers",
        "land_sourcing", {"create"}, DepartmentCode.LAND_SOURCING,
        requires_approval=True, risk_level="high"
    )
    LAND_VIEW_COSTS = DepartmentPermission(
        "view_acquisition_costs", "View Acquisition Costs",
        "View acquisition cost tracking",
        "land_sourcing", {"view"}, DepartmentCode.LAND_SOURCING
    )
    
    # =========================
    # LEGAL & COMPLIANCE
    # =========================
    LEGAL_VIEW_CASES = DepartmentPermission(
        "view_legal_cases", "View Legal Cases",
        "View legal and compliance cases",
        "legal", {"view"}, DepartmentCode.LEGAL
    )
    LEGAL_MANAGE_DUE_DILIGENCE = DepartmentPermission(
        "manage_due_diligence", "Manage Due Diligence",
        "Manage due diligence processes and checklists",
        "legal", {"create", "edit", "approve"}, DepartmentCode.LEGAL
    )
    LEGAL_MANAGE_CONTRACTS = DepartmentPermission(
        "manage_contracts", "Manage Contracts",
        "Create and manage contract templates",
        "legal", {"create", "edit"}, DepartmentCode.LEGAL
    )
    LEGAL_APPROVE_CONTRACTS = DepartmentPermission(
        "approve_contracts", "Approve Contracts",
        "Approve contract templates and final contracts",
        "legal", {"approve"}, DepartmentCode.LEGAL,
        requires_approval=True, risk_level="high"
    )
    LEGAL_MANAGE_TITLES = DepartmentPermission(
        "manage_titles", "Manage Titles",
        "Manage title searches and transfers",
        "legal", {"create", "edit"}, DepartmentCode.LEGAL
    )
    LEGAL_APPROVE_TITLE_RELEASE = DepartmentPermission(
        "approve_title_release", "Approve Title Release",
        "Authorize title release to customers",
        "legal", {"approve"}, DepartmentCode.LEGAL,
        requires_approval=True, risk_level="critical"
    )
    LEGAL_MANAGE_DOCUMENTS = DepartmentPermission(
        "manage_legal_documents", "Manage Legal Documents",
        "Manage document custody and control",
        "legal", {"create", "edit"}, DepartmentCode.LEGAL
    )
    LEGAL_VIEW_DISPUTES = DepartmentPermission(
        "view_disputes", "View Disputes",
        "View dispute cases and resolutions",
        "legal", {"view"}, DepartmentCode.LEGAL
    )
    
    # =========================
    # SURVEY, PLANNING & PROJECT DELIVERY
    # =========================
    SURVEY_VIEW_PROJECTS = DepartmentPermission(
        "view_survey_projects", "View Survey Projects",
        "View survey and planning projects",
        "survey", {"view"}, DepartmentCode.SURVEY_PLANNING
    )
    SURVEY_MANAGE_INSTRUCTIONS = DepartmentPermission(
        "manage_survey_instructions", "Manage Survey Instructions",
        "Create and manage survey instructions",
        "survey", {"create", "edit"}, DepartmentCode.SURVEY_PLANNING
    )
    SURVEY_MANAGE_PLANS = DepartmentPermission(
        "manage_subdivision_plans", "Manage Subdivision Plans",
        "Manage subdivision and mutation plans",
        "survey", {"create", "edit"}, DepartmentCode.SURVEY_PLANNING
    )
    SURVEY_APPROVE_READINESS = DepartmentPermission(
        "approve_plot_readiness", "Approve Plot Readiness",
        "Approve plots as ready for sale",
        "survey", {"approve"}, DepartmentCode.SURVEY_PLANNING
    )
    SURVEY_MANAGE_MILESTONES = DepartmentPermission(
        "manage_milestones", "Manage Project Milestones",
        "Manage project delivery milestones",
        "survey", {"create", "edit"}, DepartmentCode.SURVEY_PLANNING
    )
    
    # =========================
    # LAND INVENTORY & LISTINGS MANAGEMENT
    # =========================
    INV_VIEW_INVENTORY = DepartmentPermission(
        "view_inventory", "View Inventory",
        "View land inventory and plots",
        "inventory", {"view"}, DepartmentCode.INVENTORY
    )
    INV_MANAGE_PLOTS = DepartmentPermission(
        "manage_plots", "Manage Plots",
        "Create and edit plot records",
        "inventory", {"create", "edit"}, DepartmentCode.INVENTORY
    )
    INV_MANAGE_PRICING = DepartmentPermission(
        "manage_inventory_pricing", "Manage Inventory Pricing",
        "Manage price list versions",
        "inventory", {"create", "edit"}, DepartmentCode.INVENTORY
    )
    INV_MANAGE_AVAILABILITY = DepartmentPermission(
        "manage_availability", "Manage Availability",
        "Manage plot availability status",
        "inventory", {"edit"}, DepartmentCode.INVENTORY
    )
    INV_APPROVE_LISTINGS = DepartmentPermission(
        "approve_listings", "Approve Listings",
        "Approve plots for public listing",
        "inventory", {"approve"}, DepartmentCode.INVENTORY
    )
    INV_VIEW_DEMAND_RANKING = DepartmentPermission(
        "view_demand_ranking", "View Demand Ranking",
        "View demand ranking analytics",
        "inventory", {"view"}, DepartmentCode.INVENTORY
    )
    
    # =========================
    # FINANCE & ACCOUNTING
    # =========================
    FIN_VIEW_RECORDS = DepartmentPermission(
        "view_finance_records", "View Finance Records",
        "View financial records and transactions",
        "finance", {"view"}, DepartmentCode.FINANCE
    )
    FIN_CREATE_RECEIPTS = DepartmentPermission(
        "create_receipts", "Create Receipts",
        "Create payment receipts",
        "finance", {"create"}, DepartmentCode.FINANCE
    )
    FIN_REVERSE_RECEIPTS = DepartmentPermission(
        "reverse_receipts", "Reverse Receipts",
        "Reverse payment receipts",
        "finance", {"edit"}, DepartmentCode.FINANCE,
        requires_approval=True, risk_level="high"
    )
    FIN_MARK_CLEARED = DepartmentPermission(
        "mark_payments_cleared", "Mark Payments Cleared",
        "Mark payments as cleared",
        "finance", {"edit"}, DepartmentCode.FINANCE
    )
    FIN_APPROVE_REFUNDS = DepartmentPermission(
        "approve_refunds", "Approve Refunds",
        "Approve refund requests",
        "finance", {"approve"}, DepartmentCode.FINANCE,
        requires_approval=True, risk_level="high"
    )
    FIN_MANAGE_RECONCILIATIONS = DepartmentPermission(
        "manage_reconciliations", "Manage Reconciliations",
        "Manage daily reconciliations",
        "finance", {"create", "edit"}, DepartmentCode.FINANCE
    )
    FIN_PROCESS_PAYROLL = DepartmentPermission(
        "process_payroll", "Process Payroll",
        "Process payroll and disbursements",
        "finance", {"create", "edit", "approve"}, DepartmentCode.FINANCE,
        requires_approval=True, risk_level="high"
    )
    FIN_VIEW_REPORTS = DepartmentPermission(
        "view_finance_reports", "View Finance Reports",
        "View financial reports",
        "finance", {"view"}, DepartmentCode.FINANCE
    )
    FIN_EXPORT_DATA = DepartmentPermission(
        "export_finance_data", "Export Finance Data",
        "Export financial data",
        "finance", {"view"}, DepartmentCode.FINANCE,
        requires_approval=True
    )
    FIN_MANAGE_COMMISSIONS = DepartmentPermission(
        "manage_commissions", "Manage Commissions",
        "Calculate and approve commissions",
        "finance", {"create", "edit", "approve"}, DepartmentCode.FINANCE
    )
    
    # =========================
    # PROCUREMENT & ADMINISTRATION
    # =========================
    PROC_VIEW_REQUESTS = DepartmentPermission(
        "view_procurement_requests", "View Procurement Requests",
        "View purchase requests",
        "procurement", {"view"}, DepartmentCode.PROCUREMENT
    )
    PROC_CREATE_REQUESTS = DepartmentPermission(
        "create_procurement_requests", "Create Procurement Requests",
        "Create purchase requests",
        "procurement", {"create"}, DepartmentCode.PROCUREMENT
    )
    PROC_MANAGE_VENDORS = DepartmentPermission(
        "manage_vendors", "Manage Vendors",
        "Manage vendor relationships",
        "procurement", {"create", "edit"}, DepartmentCode.PROCUREMENT
    )
    PROC_APPROVE_PURCHASES = DepartmentPermission(
        "approve_purchases", "Approve Purchases",
        "Approve purchase orders",
        "procurement", {"approve"}, DepartmentCode.PROCUREMENT,
        requires_approval=True
    )
    PROC_MANAGE_ASSETS = DepartmentPermission(
        "manage_assets", "Manage Assets",
        "Manage company assets and inventory",
        "procurement", {"create", "edit"}, DepartmentCode.PROCUREMENT
    )
    PROC_MANAGE_FLEET = DepartmentPermission(
        "manage_fleet", "Manage Fleet",
        "Manage vehicle fleet",
        "procurement", {"create", "edit"}, DepartmentCode.PROCUREMENT
    )
    
    # =========================
    # HUMAN RESOURCES
    # =========================
    HR_VIEW_EMPLOYEES = DepartmentPermission(
        "view_employees", "View Employees",
        "View employee records",
        "hr", {"view"}, DepartmentCode.HR
    )
    HR_MANAGE_EMPLOYEES = DepartmentPermission(
        "manage_employees", "Manage Employees",
        "Create and edit employee records",
        "hr", {"create", "edit"}, DepartmentCode.HR
    )
    HR_MANAGE_CONTRACTS = DepartmentPermission(
        "manage_hr_contracts", "Manage Employment Contracts",
        "Manage employment contracts",
        "hr", {"create", "edit"}, DepartmentCode.HR
    )
    HR_MANAGE_PAYROLL_INPUTS = DepartmentPermission(
        "manage_payroll_inputs", "Manage Payroll Inputs",
        "Manage payroll input data",
        "hr", {"create", "edit"}, DepartmentCode.HR
    )
    HR_MANAGE_LEAVE = DepartmentPermission(
        "manage_leave", "Manage Leave",
        "Manage leave applications",
        "hr", {"create", "edit", "approve"}, DepartmentCode.HR
    )
    HR_MANAGE_TRAINING = DepartmentPermission(
        "manage_training", "Manage Training",
        "Manage training programs",
        "hr", {"create", "edit"}, DepartmentCode.HR
    )
    HR_MANAGE_DISCIPLINARY = DepartmentPermission(
        "manage_disciplinary", "Manage Disciplinary",
        "Manage disciplinary processes",
        "hr", {"create", "edit"}, DepartmentCode.HR,
        risk_level="medium"
    )
    HR_VIEW_COMPLIANCE = DepartmentPermission(
        "view_hr_compliance", "View HR Compliance",
        "View HR compliance status",
        "hr", {"view"}, DepartmentCode.HR
    )
    
    # =========================
    # INFORMATION TECHNOLOGY & SECURITY
    # =========================
    IT_VIEW_SYSTEMS = DepartmentPermission(
        "view_systems", "View Systems",
        "View system status and health",
        "it", {"view"}, DepartmentCode.IT
    )
    IT_MANAGE_USERS = DepartmentPermission(
        "manage_users", "Manage Users",
        "Create and edit user accounts",
        "it", {"create", "edit"}, DepartmentCode.IT
    )
    IT_MANAGE_ROLES = DepartmentPermission(
        "manage_roles", "Manage Roles",
        "Manage RBAC roles and permissions",
        "it", {"create", "edit"}, DepartmentCode.IT,
        risk_level="high"
    )
    IT_MANAGE_INTEGRATIONS = DepartmentPermission(
        "manage_integrations", "Manage Integrations",
        "Manage system integrations",
        "it", {"create", "edit"}, DepartmentCode.IT
    )
    IT_VIEW_AUDIT_LOGS = DepartmentPermission(
        "view_audit_logs", "View Audit Logs",
        "View system audit logs",
        "it", {"view"}, DepartmentCode.IT
    )
    IT_MANAGE_BACKUPS = DepartmentPermission(
        "manage_backups", "Manage Backups",
        "Manage system backups",
        "it", {"create", "edit"}, DepartmentCode.IT
    )
    IT_MANAGE_SECURITY = DepartmentPermission(
        "manage_security", "Manage Security",
        "Manage cybersecurity controls",
        "it", {"create", "edit"}, DepartmentCode.IT,
        risk_level="critical"
    )
    IT_SUPPORT_TICKETS = DepartmentPermission(
        "manage_support_tickets", "Manage Support Tickets",
        "Handle IT support tickets",
        "it", {"create", "edit"}, DepartmentCode.IT
    )
    
    # =========================
    # RISK, INTERNAL CONTROLS & AUDIT
    # =========================
    RISK_VIEW_REGISTER = DepartmentPermission(
        "view_risk_register", "View Risk Register",
        "View organizational risk register",
        "risk", {"view"}, DepartmentCode.RISK_AUDIT
    )
    RISK_MANAGE_RISKS = DepartmentPermission(
        "manage_risks", "Manage Risks",
        "Manage risk assessments",
        "risk", {"create", "edit"}, DepartmentCode.RISK_AUDIT
    )
    RISK_MANAGE_CONTROLS = DepartmentPermission(
        "manage_controls", "Manage Controls",
        "Manage internal controls",
        "risk", {"create", "edit"}, DepartmentCode.RISK_AUDIT
    )
    RISK_EXECUTE_AUDITS = DepartmentPermission(
        "execute_audits", "Execute Audits",
        "Execute internal audits",
        "risk", {"create", "edit"}, DepartmentCode.RISK_AUDIT
    )
    RISK_VIEW_FRAUD_ALERTS = DepartmentPermission(
        "view_fraud_alerts", "View Fraud Alerts",
        "View fraud detection alerts",
        "risk", {"view"}, DepartmentCode.RISK_AUDIT
    )
    RISK_OVERRIDE_CONTROLS = DepartmentPermission(
        "override_controls", "Override Controls",
        "Override control exceptions",
        "risk", {"approve"}, DepartmentCode.RISK_AUDIT,
        requires_approval=True, risk_level="critical"
    )
    
    # =========================
    # BUSINESS DEVELOPMENT & PARTNERSHIPS
    # =========================
    BIZDEV_VIEW_OPPORTUNITIES = DepartmentPermission(
        "view_bizdev_opportunities", "View BD Opportunities",
        "View business development opportunities",
        "bizdev", {"view"}, DepartmentCode.BUSINESS_DEV
    )
    BIZDEV_MANAGE_OPPORTUNITIES = DepartmentPermission(
        "manage_opportunities", "Manage Opportunities",
        "Manage business development opportunities",
        "bizdev", {"create", "edit"}, DepartmentCode.BUSINESS_DEV
    )
    BIZDEV_MANAGE_PARTNERSHIPS = DepartmentPermission(
        "manage_partnerships", "Manage Partnerships",
        "Manage strategic partnerships",
        "bizdev", {"create", "edit"}, DepartmentCode.BUSINESS_DEV
    )
    
    # =========================
    # DATA & ANALYTICS
    # =========================
    DATA_VIEW_DASHBOARDS = DepartmentPermission(
        "view_dashboards", "View Dashboards",
        "View analytics dashboards",
        "data", {"view"}, DepartmentCode.DATA_ANALYTICS
    )
    DATA_CREATE_REPORTS = DepartmentPermission(
        "create_reports", "Create Reports",
        "Create custom reports",
        "data", {"create"}, DepartmentCode.DATA_ANALYTICS
    )
    DATA_EXPORT_DATA = DepartmentPermission(
        "export_analytics_data", "Export Analytics Data",
        "Export analytics data",
        "data", {"view"}, DepartmentCode.DATA_ANALYTICS,
        requires_approval=True
    )
    DATA_MANAGE_KPIs = DepartmentPermission(
        "manage_kpis", "Manage KPIs",
        "Manage KPI definitions",
        "data", {"create", "edit"}, DepartmentCode.DATA_ANALYTICS
    )
    
    # =========================
    # CORPORATE COMMUNICATIONS
    # =========================
    COMMS_VIEW_CONTENT = DepartmentPermission(
        "view_comms_content", "View Communications",
        "View corporate communications",
        "comms", {"view"}, DepartmentCode.CORPORATE_COMMS
    )
    COMMS_MANAGE_INTERNAL = DepartmentPermission(
        "manage_internal_comms", "Manage Internal Comms",
        "Manage internal communications",
        "comms", {"create", "edit"}, DepartmentCode.CORPORATE_COMMS
    )
    COMMS_MANAGE_EXTERNAL = DepartmentPermission(
        "manage_external_comms", "Manage External Comms",
        "Manage external communications",
        "comms", {"create", "edit"}, DepartmentCode.CORPORATE_COMMS
    )
    COMMS_APPROVE_PUBLISH = DepartmentPermission(
        "approve_publish_comms", "Approve Communications",
        "Approve communications for publishing",
        "comms", {"approve"}, DepartmentCode.CORPORATE_COMMS
    )
    
    # =========================
    # HEALTH, SAFETY & ENVIRONMENT
    # =========================
    HSE_VIEW_STATUS = DepartmentPermission(
        "view_hse_status", "View HSE Status",
        "View health, safety, and environment status",
        "hse", {"view"}, DepartmentCode.HSE
    )
    HSE_MANAGE_INCIDENTS = DepartmentPermission(
        "manage_hse_incidents", "Manage HSE Incidents",
        "Manage safety incidents",
        "hse", {"create", "edit"}, DepartmentCode.HSE
    )
    HSE_MANAGE_AUDITS = DepartmentPermission(
        "manage_hse_audits", "Manage HSE Audits",
        "Manage safety audits",
        "hse", {"create", "edit"}, DepartmentCode.HSE
    )
    HSE_MANAGE_TRAINING = DepartmentPermission(
        "manage_hse_training", "Manage HSE Training",
        "Manage safety training",
        "hse", {"create", "edit"}, DepartmentCode.HSE
    )


@dataclass
class DepartmentRoleDefinition:
    """
    Complete role definition for a department position.
    """
    
    role_code: str
    role_name: str
    department: str
    level: str  # head, deputy, manager, senior, officer, assistant, intern
    description: str
    permissions: List[DepartmentPermission] = field(default_factory=list)
    approval_limit: float = 0.0
    risk_level: str = "low"
    
    def has_permission(self, permission: DepartmentPermission) -> bool:
        """Check if role has a specific permission."""
        return permission in self.permissions


class DepartmentRoleRegistry:
    """
    Registry of all department roles with their permissions.
    """
    
    # =========================
    # EXECUTIVE ROLES
    # =========================
    @staticmethod
    def get_ceo_role() -> DepartmentRoleDefinition:
        return DepartmentRoleDefinition(
            role_code="EXEC-CEO",
            role_name="Chief Executive Officer",
            department=DepartmentCode.EXECUTIVE,
            level="head",
            description="Chief Executive Officer with full organizational authority",
            permissions=[
                DepartmentPermissionRegistry.EXEC_VIEW_DASHBOARD,
                DepartmentPermissionRegistry.EXEC_APPROVE_PRICING,
                DepartmentPermissionRegistry.EXEC_APPROVE_PROJECTS,
                DepartmentPermissionRegistry.EXEC_VIEW_ALL_REPORTS,
            ],
            approval_limit=float('inf'),
            risk_level="critical"
        )
    
    @staticmethod
    def get_coo_role() -> DepartmentRoleDefinition:
        return DepartmentRoleDefinition(
            role_code="EXEC-COO",
            role_name="Chief Operating Officer",
            department=DepartmentCode.EXECUTIVE,
            level="deputy",
            description="Chief Operating Officer overseeing operations",
            permissions=[
                DepartmentPermissionRegistry.EXEC_VIEW_DASHBOARD,
                DepartmentPermissionRegistry.EXEC_APPROVE_PROJECTS,
                DepartmentPermissionRegistry.EXEC_VIEW_ALL_REPORTS,
            ],
            approval_limit=50000000.00,
            risk_level="critical"
        )
    
    # =========================
    # SALES ROLES
    # =========================
    @staticmethod
    def get_sales_director_role() -> DepartmentRoleDefinition:
        return DepartmentRoleDefinition(
            role_code="SALES-DIR",
            role_name="Sales Director",
            department=DepartmentCode.SALES,
            level="head",
            description="Head of Sales Department",
            permissions=[
                DepartmentPermissionRegistry.SALES_VIEW_LEADS,
                DepartmentPermissionRegistry.SALES_MANAGE_LEADS,
                DepartmentPermissionRegistry.SALES_SCHEDULE_VISITS,
                DepartmentPermissionRegistry.SALES_CREATE_RESERVATIONS,
                DepartmentPermissionRegistry.SALES_NEGOTIATE_PRICING,
                DepartmentPermissionRegistry.SALES_CLOSE_DEALS,
                DepartmentPermissionRegistry.SALES_VIEW_COMMISSIONS,
                DepartmentPermissionRegistry.SALES_VIEW_PIPELINE,
            ],
            approval_limit=10000000.00,
            risk_level="high"
        )
    
    @staticmethod
    def get_sales_manager_role() -> DepartmentRoleDefinition:
        return DepartmentRoleDefinition(
            role_code="SALES-MGR",
            role_name="Sales Manager",
            department=DepartmentCode.SALES,
            level="manager",
            description="Sales team manager",
            permissions=[
                DepartmentPermissionRegistry.SALES_VIEW_LEADS,
                DepartmentPermissionRegistry.SALES_MANAGE_LEADS,
                DepartmentPermissionRegistry.SALES_SCHEDULE_VISITS,
                DepartmentPermissionRegistry.SALES_CREATE_RESERVATIONS,
                DepartmentPermissionRegistry.SALES_NEGOTIATE_PRICING,
                DepartmentPermissionRegistry.SALES_CLOSE_DEALS,
                DepartmentPermissionRegistry.SALES_VIEW_COMMISSIONS,
                DepartmentPermissionRegistry.SALES_VIEW_PIPELINE,
            ],
            approval_limit=5000000.00,
            risk_level="medium"
        )
    
    @staticmethod
    def get_sales_agent_role() -> DepartmentRoleDefinition:
        return DepartmentRoleDefinition(
            role_code="SALES-AGENT",
            role_name="Sales Agent",
            department=DepartmentCode.SALES,
            level="officer",
            description="Field sales agent",
            permissions=[
                DepartmentPermissionRegistry.SALES_VIEW_LEADS,
                DepartmentPermissionRegistry.SALES_MANAGE_LEADS,
                DepartmentPermissionRegistry.SALES_SCHEDULE_VISITS,
                DepartmentPermissionRegistry.SALES_CREATE_RESERVATIONS,
                DepartmentPermissionRegistry.SALES_VIEW_COMMISSIONS,
            ],
            approval_limit=0.0,
            risk_level="low"
        )
    
    # =========================
    # FINANCE ROLES
    # =========================
    @staticmethod
    def get_finance_director_role() -> DepartmentRoleDefinition:
        return DepartmentRoleDefinition(
            role_code="FIN-DIR",
            role_name="Finance Director",
            department=DepartmentCode.FINANCE,
            level="head",
            description="Head of Finance & Accounting",
            permissions=[
                DepartmentPermissionRegistry.FIN_VIEW_RECORDS,
                DepartmentPermissionRegistry.FIN_CREATE_RECEIPTS,
                DepartmentPermissionRegistry.FIN_REVERSE_RECEIPTS,
                DepartmentPermissionRegistry.FIN_MARK_CLEARED,
                DepartmentPermissionRegistry.FIN_APPROVE_REFUNDS,
                DepartmentPermissionRegistry.FIN_MANAGE_RECONCILIATIONS,
                DepartmentPermissionRegistry.FIN_PROCESS_PAYROLL,
                DepartmentPermissionRegistry.FIN_VIEW_REPORTS,
                DepartmentPermissionRegistry.FIN_EXPORT_DATA,
                DepartmentPermissionRegistry.FIN_MANAGE_COMMISSIONS,
            ],
            approval_limit=float('inf'),
            risk_level="critical"
        )
    
    @staticmethod
    def get_accountant_role() -> DepartmentRoleDefinition:
        return DepartmentRoleDefinition(
            role_code="FIN-ACCT",
            role_name="Accountant",
            department=DepartmentCode.FINANCE,
            level="officer",
            description="Finance accountant",
            permissions=[
                DepartmentPermissionRegistry.FIN_VIEW_RECORDS,
                DepartmentPermissionRegistry.FIN_CREATE_RECEIPTS,
                DepartmentPermissionRegistry.FIN_MARK_CLEARED,
                DepartmentPermissionRegistry.FIN_MANAGE_RECONCILIATIONS,
                DepartmentPermissionRegistry.FIN_VIEW_REPORTS,
            ],
            approval_limit=500000.00,
            risk_level="medium"
        )
    
    # =========================
    # LEGAL ROLES
    # =========================
    @staticmethod
    def get_legal_counsel_role() -> DepartmentRoleDefinition:
        return DepartmentRoleDefinition(
            role_code="LEGAL-COUNSEL",
            role_name="Legal Counsel",
            department=DepartmentCode.LEGAL,
            level="head",
            description="Head of Legal & Compliance",
            permissions=[
                DepartmentPermissionRegistry.LEGAL_VIEW_CASES,
                DepartmentPermissionRegistry.LEGAL_MANAGE_DUE_DILIGENCE,
                DepartmentPermissionRegistry.LEGAL_MANAGE_CONTRACTS,
                DepartmentPermissionRegistry.LEGAL_APPROVE_CONTRACTS,
                DepartmentPermissionRegistry.LEGAL_MANAGE_TITLES,
                DepartmentPermissionRegistry.LEGAL_APPROVE_TITLE_RELEASE,
                DepartmentPermissionRegistry.LEGAL_MANAGE_DOCUMENTS,
                DepartmentPermissionRegistry.LEGAL_VIEW_DISPUTES,
            ],
            approval_limit=float('inf'),
            risk_level="critical"
        )
    
    @staticmethod
    def get_legal_officer_role() -> DepartmentRoleDefinition:
        return DepartmentRoleDefinition(
            role_code="LEGAL-OFFICER",
            role_name="Legal Officer",
            department=DepartmentCode.LEGAL,
            level="officer",
            description="Legal department officer",
            permissions=[
                DepartmentPermissionRegistry.LEGAL_VIEW_CASES,
                DepartmentPermissionRegistry.LEGAL_MANAGE_DUE_DILIGENCE,
                DepartmentPermissionRegistry.LEGAL_MANAGE_CONTRACTS,
                DepartmentPermissionRegistry.LEGAL_MANAGE_TITLES,
                DepartmentPermissionRegistry.LEGAL_MANAGE_DOCUMENTS,
                DepartmentPermissionRegistry.LEGAL_VIEW_DISPUTES,
            ],
            approval_limit=0.0,
            risk_level="medium"
        )
    
    # Get all roles
    @classmethod
    def get_all_roles(cls) -> Dict[str, DepartmentRoleDefinition]:
        """Get all defined department roles."""
        return {
            "EXEC-CEO": cls.get_ceo_role(),
            "EXEC-COO": cls.get_coo_role(),
            "SALES-DIR": cls.get_sales_director_role(),
            "SALES-MGR": cls.get_sales_manager_role(),
            "SALES-AGENT": cls.get_sales_agent_role(),
            "FIN-DIR": cls.get_finance_director_role(),
            "FIN-ACCT": cls.get_accountant_role(),
            "LEGAL-COUNSEL": cls.get_legal_counsel_role(),
            "LEGAL-OFFICER": cls.get_legal_officer_role(),
        }


def generate_department_permission_matrix() -> Dict[str, Dict[str, List[str]]]:
    """
    Generate a comprehensive permission matrix showing which departments
    have access to which modules and actions.
    """
    matrix = {}
    
    # Collect all permissions by department
    for attr_name in dir(DepartmentPermissionRegistry):
        attr = getattr(DepartmentPermissionRegistry, attr_name)
        if isinstance(attr, DepartmentPermission):
            dept = attr.department_scope or "GLOBAL"
            module = attr.module
            
            if dept not in matrix:
                matrix[dept] = {}
            
            if module not in matrix[dept]:
                matrix[dept][module] = []
            
            matrix[dept][module].append({
                "permission": attr.full_code(),
                "name": attr.name,
                "actions": list(attr.actions),
                "requires_approval": attr.requires_approval,
                "risk_level": attr.risk_level,
            })
    
    return matrix

