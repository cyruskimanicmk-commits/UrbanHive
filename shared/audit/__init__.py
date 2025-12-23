"""
Shared Audit Module
Provides audit logging functionality.
"""
# Lazy imports to avoid circular dependencies during Django app initialization
def __getattr__(name):
    if name == 'AuditEvent':
        from .models import AuditEvent
        return AuditEvent
    elif name == 'log_event':
        from .loggers import log_event
        return log_event
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")

__all__ = [
    'AuditEvent',
    'log_event',
]




