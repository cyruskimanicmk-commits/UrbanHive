from django.contrib import admin
from .models import Session, WorkItem, TaskEvent, Approval, Shift, UnattributedTime, TelemetryEvent, Export, ReportRun


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ['user', 'started_at', 'ended_at', 'device_id']
    list_filter = ['started_at', 'auth_method']


@admin.register(WorkItem)
class WorkItemAdmin(admin.ModelAdmin):
    list_display = ['user', 'anchor_type', 'anchor_id', 'status']
    list_filter = ['anchor_type', 'status']


@admin.register(TaskEvent)
class TaskEventAdmin(admin.ModelAdmin):
    list_display = ['work_item', 'event_type', 'timestamp']


@admin.register(Approval)
class ApprovalAdmin(admin.ModelAdmin):
    list_display = ['workflow_id', 'requested_by', 'decision', 'requested_at']
    list_filter = ['decision']


@admin.register(Shift)
class ShiftAdmin(admin.ModelAdmin):
    list_display = ['user', 'started_at', 'ended_at', 'work_mode']


@admin.register(UnattributedTime)
class UnattributedTimeAdmin(admin.ModelAdmin):
    list_display = ['user', 'started_at', 'ended_at']


@admin.register(TelemetryEvent)
class TelemetryEventAdmin(admin.ModelAdmin):
    list_display = ['event_type', 'user', 'created_at', 'processed']
    list_filter = ['event_type', 'processed']


@admin.register(Export)
class ExportAdmin(admin.ModelAdmin):
    list_display = ['report_run', 'export_type', 'accessed_by', 'created_at']


@admin.register(ReportRun)
class ReportRunAdmin(admin.ModelAdmin):
    list_display = ['report_type', 'run_date', 'status']
    list_filter = ['report_type', 'status']
