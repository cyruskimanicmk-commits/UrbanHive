"""
REMS Marketing Orchestration Module.

Unified marketing module that mirrors Meta Business Suite workflows with:
- Content briefs, creative templates, asset library
- Brand rules, approvals, schedules, takedown workflows
- Omnichannel messaging (Email, SMS, WhatsApp)
- RBAC-scoped exports with audit logging
- Drift control and reconciliation
"""

# Models are imported on-demand to avoid circular imports during app initialization
# Import them directly from the model modules when needed:
# from modules.rems.real_estate.marketing.models import AssetLibrary, etc.

__all__ = [
    # Core marketing models
    "AssetType",
    "ContentStatus",
    "ScheduleType",
    "AssetLibrary",
    "BrandRule",
    "ContentBrief",
    "CreativeTemplate",
    "MarketingSchedule",
    "TakedownRequest",
    "DriftReport",
    "PlatformConnection",
    "TokenRotationLog",
    
    # Messaging models
    "MessageChannel",
    "MessageType",
    "CampaignStatus",
    "MessageTemplate",
    "Segment",
    "SuppressionList",
    "SuppressionEntry",
    "MessageCampaign",
    "MessageDelivery",
    "ContactPreference",
    
    # Export models
    "ExportFormat",
    "ExportStatus",
    "ExportType",
    "ExportJob",
    "ExportAuditEvent",
    "ExportSchedule",
    "ShareLink",
]
