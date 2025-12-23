"""
Conflict resolution for desktop sync.
"""
from typing import Dict, Any
from django.utils import timezone


class ConflictResolver:
    """Resolve conflicts during sync."""
    
    @staticmethod
    def resolve_lead_conflict(local_lead: Dict[str, Any], remote_lead: Dict[str, Any]) -> Dict[str, Any]:
        """Resolve conflict between local and remote lead data."""
        # Last-write-wins for most fields
        # But preserve important local changes
        
        resolved = remote_lead.copy()
        
        # If local has more recent notes, keep them
        if local_lead.get("notes") and not remote_lead.get("notes"):
            resolved["notes"] = local_lead["notes"]
        
        # Merge status - prefer remote if it's more advanced
        local_status = local_lead.get("status")
        remote_status = remote_lead.get("status")
        
        status_hierarchy = ["new", "contacted", "qualified", "site_visit", "converted"]
        if local_status in status_hierarchy and remote_status in status_hierarchy:
            local_idx = status_hierarchy.index(local_status)
            remote_idx = status_hierarchy.index(remote_status)
            resolved["status"] = status_hierarchy[max(local_idx, remote_idx)]
        
        return resolved





