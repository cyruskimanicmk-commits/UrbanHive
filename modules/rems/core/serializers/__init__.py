"""
Serializers package for core business logic.
Main serializers are in the parent serializers.py file.
"""
# Import main serializers from parent serializers.py module file directly
# since we have both serializers.py (module) and serializers/ (package)
import sys
import importlib.util
from pathlib import Path

# Import from the serializers.py module file directly (not the package)
_serializers_module_path = Path(__file__).parent.parent / "serializers.py"
spec = importlib.util.spec_from_file_location("core_serializers", _serializers_module_path)
core_serializers = importlib.util.module_from_spec(spec)
# Set package for relative imports
core_serializers.__package__ = "modules.rems.core"
spec.loader.exec_module(core_serializers)

# Import serializers from the module
PartySerializer = core_serializers.PartySerializer
LeadProfileSerializer = core_serializers.LeadProfileSerializer
CustomerProfileSerializer = core_serializers.CustomerProfileSerializer
ProjectSerializer = core_serializers.ProjectSerializer
ParcelSerializer = core_serializers.ParcelSerializer
PlotSerializer = core_serializers.PlotSerializer
ApprovalRequestSerializer = core_serializers.ApprovalRequestSerializer
ReservationSerializer = core_serializers.ReservationSerializer
QuoteSerializer = core_serializers.QuoteSerializer
ReceiptSerializer = core_serializers.ReceiptSerializer
PaymentScheduleItemSerializer = core_serializers.PaymentScheduleItemSerializer
RefundSerializer = core_serializers.RefundSerializer
PipelineInstanceSerializer = core_serializers.PipelineInstanceSerializer

# Import specialized serializers from submodules
from .title_search import (
    TitleSearchRequestSerializer,
    TitleSearchRequestCreateSerializer,
    TitleSearchCaseSerializer,
    TitleSearchAuditEventSerializer,
)
from .demand_ranking import (
    DemandScoreSerializer,
    DemandRankingAnalyticsSerializer,
)

__all__ = [
    'PartySerializer',
    'LeadProfileSerializer',
    'CustomerProfileSerializer',
    'ProjectSerializer',
    'ParcelSerializer',
    'PlotSerializer',
    'ApprovalRequestSerializer',
    'ReservationSerializer',
    'QuoteSerializer',
    'ReceiptSerializer',
    'PaymentScheduleItemSerializer',
    'RefundSerializer',
    'PipelineInstanceSerializer',
    'TitleSearchRequestSerializer',
    'TitleSearchRequestCreateSerializer',
    'TitleSearchCaseSerializer',
    'TitleSearchAuditEventSerializer',
    'DemandScoreSerializer',
    'DemandRankingAnalyticsSerializer',
]

