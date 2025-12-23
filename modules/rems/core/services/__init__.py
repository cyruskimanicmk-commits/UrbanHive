"""
Core services for REMS module.
Re-exports services from the parent services.py module.
"""
import sys
from pathlib import Path

# Import from parent module's services.py
_parent_dir = Path(__file__).parent.parent
_parent_services_path = _parent_dir / "services.py"

if _parent_services_path.exists():
    import importlib.util
    spec = importlib.util.spec_from_file_location("core_services", _parent_services_path)
    core_services = importlib.util.module_from_spec(spec)
    sys.modules["core_services"] = core_services
    spec.loader.exec_module(core_services)
    
    # Re-export the service classes
    ReservationService = core_services.ReservationService
    ReceiptService = core_services.ReceiptService
    ApprovalService = core_services.ApprovalService
    PipelineService = core_services.PipelineService
    PlotService = core_services.PlotService
    
    __all__ = [
        "ReservationService",
        "ReceiptService", 
        "ApprovalService",
        "PipelineService",
        "PlotService",
    ]
