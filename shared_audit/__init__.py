"""
Shared Audit Package
Re-exports from shared.audit for backward compatibility while ensuring imports stay lazy
to avoid AppRegistryNotReady errors before Django finishes loading apps.
"""
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover
    from shared.audit.loggers import log_event as _log_event
    from shared.audit.models import AuditEvent as _AuditEvent


def __getattr__(name: str) -> Any:
    """Lazily resolve audit helpers to avoid importing models at module import time."""
    if name == "AuditEvent":
        from shared.audit.models import AuditEvent

        return AuditEvent
    if name == "log_event":
        from shared.audit.loggers import log_event

        return log_event
    if name == "audit_logger":
        from shared.audit.loggers import log_event

        return log_event
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")


__all__ = [
    "AuditEvent",
    "log_event",
    "audit_logger",  # Backward compatibility
]
