"""Project state machine and bulk archive trigger."""
from django.db import transaction
from django.utils import timezone
from core.models import Project, ProjectStateHistory, AuditEvent
from integration_layer.core.services.outbox import enqueue_outbox


PROJECT_STATES = ("active", "paused", "closed", "terminated", "archived")


def validate_transition(current: str, to_state: str) -> None:
    if to_state not in PROJECT_STATES:
        raise ValueError("Invalid target state")
    allowed = {
        "active": {"paused", "closed", "terminated", "archived"},
        "paused": {"active", "closed", "terminated", "archived"},
        "closed": {"archived"},
        "terminated": {"archived"},
        "archived": set(),
    }
    if to_state not in allowed.get(current, set()):
        raise ValueError(f"Illegal transition {current}->{to_state}")


def transition_project(project: Project, to_state: str, actor, reason: str):
    validate_transition(project.state, to_state)
    now = timezone.now()
    with transaction.atomic():
        ProjectStateHistory.objects.create(
            project=project,
            from_state=project.state,
            to_state=to_state,
            reason=reason,
            actor=actor,
            occurred_at=now,
        )
        project.state = to_state
        project.state_effective_at = now
        if to_state == "closed":
            project.archived_at = now
        if to_state == "terminated":
            project.terminated_at = now
        project.save(update_fields=["state", "state_effective_at", "archived_at", "terminated_at"])
        AuditEvent.objects.create(
            actor=actor,
            actor_type="user" if actor else "",
            object_type="project",
            object_id=str(project.id),
            action="ProjectStateChanged",
            data={"to": to_state, "reason": reason},
            occurred_at=now,
        )
        enqueue_outbox("ProjectStateChanged", str(project.id), {"to": to_state})
    if to_state in ["closed", "terminated"]:
        from core.services.jobs import trigger_bulk_archive
        trigger_bulk_archive(project.id)
