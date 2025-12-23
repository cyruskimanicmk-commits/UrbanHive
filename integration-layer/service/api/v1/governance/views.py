from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.services.closure_pack import ClosurePackService
from core.models.project_governance import ClosurePack, ClosureTask, ClosureApproval
from .serializers import ClosurePackSerializer, ClosureTaskSerializer, ClosureApprovalSerializer


class ClosurePackStartView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, project_id):
        service = ClosurePackService()
        pack = service.start(project_id=project_id, actor=request.user)
        return Response(ClosurePackSerializer(pack).data, status=status.HTTP_201_CREATED)


class ClosurePackDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pack_id):
        pack = ClosurePack.objects.prefetch_related("tasks", "approvals").get(id=pack_id)
        return Response(ClosurePackSerializer(pack).data)


class ClosureTaskUpdateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, task_id):
        serializer = ClosureTaskSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        status_value = serializer.validated_data.get("status", "completed")
        notes = serializer.validated_data.get("notes", "")
        service = ClosurePackService()
        service.complete_task(task_id=task_id, status=status_value, notes=notes, actor=request.user)
        task = ClosureTask.objects.get(id=task_id)
        return Response(ClosureTaskSerializer(task).data)


class ClosureApprovalDecisionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, approval_id):
        serializer = ClosureApprovalSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        decision = serializer.validated_data.get("status", "approve")
        comment = serializer.validated_data.get("comment", "")
        service = ClosurePackService()
        service.approve(approval_id=approval_id, decision=decision, actor=request.user, comment=comment)
        approval = ClosureApproval.objects.get(id=approval_id)
        return Response(ClosureApprovalSerializer(approval).data)
