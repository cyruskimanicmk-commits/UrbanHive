"""
Analytics event bus for REMS module.
Re-exports track_event from AFMS analytics module.
"""
try:
    # Try to import from AFMS analytics module
    from accounting.analytics.event_bus import track_event
except ImportError:
    # Fallback: provide a no-op implementation if AFMS analytics is not available
    from typing import Any, Dict, Optional
    
    def track_event(
        event_name: str,
        *,
        session_id: Optional[str] = None,
        user_id: Optional[int] = None,
        client_user_id: Optional[str] = None,
        event_properties: Optional[Dict[str, Any]] = None,
        pii: Optional[Dict[str, Any]] = None,
        event_source_url: Optional[str] = None,
    ) -> None:
        """No-op implementation when AFMS analytics is not available."""
        pass

__all__ = ['track_event']


