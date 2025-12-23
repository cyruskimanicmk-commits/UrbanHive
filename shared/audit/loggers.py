from .models import AuditEvent


def log_event(user, action, resource, details, department_owner=None, supporting_departments=None):
    """
    Persist an audit event with optional department metadata.
    """
    AuditEvent.objects.create(
        user=user,
        action=action,
        resource=resource,
        details=details,
        department_owner=department_owner or "",
        supporting_departments=supporting_departments or [],
    )
