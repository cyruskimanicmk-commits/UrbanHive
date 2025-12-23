from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from .models import Session, WorkItem, Approval, ReportRun, Export, TelemetryEvent
from .serializers import (
    SessionSerializer, WorkItemSerializer, ApprovalSerializer,
    ReportRunSerializer, ExportSerializer, TelemetryEventSerializer
)
from .permissions import Admin1Or2Permission
from .tasks import generate_report_task


class TelemetryViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['post'])
    def ingest(self, request):
        serializer = TelemetryEventSerializer(data=request.data)
        if serializer.is_valid():
            event = serializer.save()
            return Response({'status': 'ingested', 'event_id': event.id}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class AdminConsoleViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [Admin1Or2Permission]

    @action(detail=False)
    def sessions(self, request):
        queryset = Session.objects.all()
        user_id = request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        serializer = SessionSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False)
    def work_items(self, request):
        queryset = WorkItem.objects.all()
        user_id = request.query_params.get('user_id')
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        anchor_type = request.query_params.get('anchor_type')
        if anchor_type:
            queryset = queryset.filter(anchor_type=anchor_type)
        serializer = WorkItemSerializer(queryset, many=True)
        return Response(serializer.data)

    @action(detail=False)
    def approvals(self, request):
        queryset = Approval.objects.all()
        decision = request.query_params.get('decision')
        if decision:
            queryset = queryset.filter(decision=decision)
        serializer = ApprovalSerializer(queryset, many=True)
        return Response(serializer.data)


class ApprovalViewSet(viewsets.ModelViewSet):
    queryset = Approval.objects.all()
    serializer_class = ApprovalSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(requested_by=self.request.user)


class ReportViewSet(viewsets.ViewSet):
    permission_classes = [Admin1Or2Permission]

    @action(detail=False, methods=['post'])
    def generate(self, request):
        report_type = request.data.get('report_type')
        run_date = request.data.get('run_date')
        if not report_type or not run_date:
            return Response({'error': 'report_type and run_date required'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Create report run
        report_run = ReportRun.objects.create(
            report_type=report_type,
            run_date=run_date
        )
        
        # Trigger async task
        generate_report_task.delay(report_run.id)
        
        return Response({'report_run_id': report_run.id}, status=status.HTTP_202_ACCEPTED)

    @action(detail=True)
    def export(self, request, pk=None):
        report_run = get_object_or_404(ReportRun, pk=pk)
        export_type = request.query_params.get('export_type', 'pdf')
        
        # Check if export exists, else create
        export_obj, created = Export.objects.get_or_create(
            report_run=report_run,
            export_type=export_type,
            defaults={'accessed_by': request.user, 'file_path': f'/exports/{report_run.id}.{export_type}', 'signature': 'signed'}
        )
        
        # Generate file if needed (skeleton)
        if export_type == 'pdf':
            file_content = generate_signed_pdf(report_run)
            response = HttpResponse(file_content, content_type='application/pdf')
            response['Content-Disposition'] = f'attachment; filename="{report_run.report_type}_{report_run.run_date}.pdf"'
        elif export_type == 'excel':
            file_content = generate_excel_export(report_run)
            response = HttpResponse(file_content, content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
            response['Content-Disposition'] = f'attachment; filename="{report_run.report_type}_{report_run.run_date}.xlsx"'
        else:
            return Response({'error': 'Invalid export type'}, status=status.HTTP_400_BAD_REQUEST)
        
        return response

    @action(detail=True)
    def drill_down(self, request, pk=None):
        report_run = get_object_or_404(ReportRun, pk=pk)
        metric = request.query_params.get('metric')
        # Implement drill-down logic
        data = get_drill_down_data(report_run, metric)
        return Response(data)


# Skeleton functions for file generation
def generate_signed_pdf(report_run):
    # Use reportlab or similar to generate PDF
    # Sign with cryptography
    return b"PDF content"

def generate_excel_export(report_run):
    # Use openpyxl to generate Excel
    return b"Excel content"

def get_drill_down_data(report_run, metric):
    # Query events and models for drill-down
    return {"events": [], "summary": {}}
