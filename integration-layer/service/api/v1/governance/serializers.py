from rest_framework import serializers

from core.models.project_governance import ClosurePack, ClosureTask, ClosureApproval


class ClosureApprovalSerializer(serializers.ModelSerializer):
    approver_email = serializers.EmailField(source="approver.email", read_only=True)

    class Meta:
        model = ClosureApproval
        fields = [
            "id",
            "closure_pack",
            "role_required",
            "status",
            "approver",
            "approver_email",
            "decided_at",
            "comment",
        ]
        read_only_fields = ["decided_at"]


class ClosureTaskSerializer(serializers.ModelSerializer):
    assignee_email = serializers.EmailField(source="assignee.email", read_only=True)

    class Meta:
        model = ClosureTask
        fields = [
            "id",
            "closure_pack",
            "task_type",
            "status",
            "assignee",
            "assignee_email",
            "completed_at",
            "notes",
        ]
        read_only_fields = ["completed_at"]


class ClosurePackSerializer(serializers.ModelSerializer):
    project_id = serializers.UUIDField(source="project.id", read_only=True)
    tasks = ClosureTaskSerializer(many=True, read_only=True)
    approvals = ClosureApprovalSerializer(many=True, read_only=True)

    class Meta:
        model = ClosurePack
        fields = [
            "id",
            "project",
            "project_id",
            "status",
            "started_by",
            "started_at",
            "completed_at",
            "tasks",
            "approvals",
        ]
