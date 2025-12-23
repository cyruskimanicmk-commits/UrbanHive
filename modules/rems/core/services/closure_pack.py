"""Closure pack workflow service."""
from django.db import transaction
from django.utils import timezone
from core.models import ClosurePack, ClosureTask, ClosureApproval
from core.services.state_machine import transition_project


class ClosurePackService:
    REQUIRED_TASKS = [
        "inventory_reco",
        "finance_reco",
        "commission_settlement",
        "final_reports",
        "docs_check",
    ]
    APPROVALS = ["Finance", "Legal"]

    def start(self, project_id, actor):
        with transaction.atomic():
            pack = ClosurePack.objects.create(project_id=project_id, status="in_progress", started_by=actor)
            for t in self.REQUIRED_TASKS:
                ClosureTask.objects.create(closure_pack=pack, task_type=t, status="pending")
            for role in self.APPROVALS:
                ClosureApproval.objects.create(closure_pack=pack, role_required=role, status="pending")
            return pack

    def complete_task(self, task_id, status, notes, actor):
        task = ClosureTask.objects.select_for_update().get(id=task_id)
        task.status = status
        task.notes = notes
        task.completed_at = timezone.now()
        task.assignee = task.assignee or actor
        task.save()
        self._maybe_complete_pack(task.closure_pack)

    def approve(self, approval_id, decision, actor, comment=""):
        appr = ClosureApproval.objects.select_for_update().get(id=approval_id)
        appr.status = decision
        appr.decided_at = timezone.now()
        appr.approver = actor
        appr.comment = comment
        appr.save()
        self._maybe_complete_pack(appr.closure_pack)

    def _maybe_complete_pack(self, pack: ClosurePack):
        if pack.status != "in_progress":
            return
        all_done = not pack.tasks.filter(status__in=["pending", "failed"]).exists()
        all_approved = not pack.approvals.filter(status__in=["pending", "reject"]).exists()
        if all_done and all_approved:
            pack.status = "completed"
            pack.completed_at = timezone.now()
            pack.save(update_fields=["status", "completed_at"])
            transition_project(pack.project, "closed", actor=None, reason="Closure pack completed")
