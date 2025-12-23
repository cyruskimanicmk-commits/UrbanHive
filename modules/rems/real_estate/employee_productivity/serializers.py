from rest_framework import serializers
from .models import Session, WorkItem, TaskEvent, Approval, Shift, UnattributedTime, TelemetryEvent, Export, ReportRun


class TelemetryEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = TelemetryEvent
        fields = ['event_type', 'correlation_id', 'user', 'payload', 'version']
        read_only_fields = ['processed']

    def create(self, validated_data):
        # Implement idempotency logic here
        correlation_id = validated_data['correlation_id']
        event_type = validated_data['event_type']
        if TelemetryEvent.objects.filter(correlation_id=correlation_id, event_type=event_type).exists():
            # Return existing if already processed
            return TelemetryEvent.objects.get(correlation_id=correlation_id, event_type=event_type)
        return super().create(validated_data)


class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Session
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class WorkItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkItem
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class TaskEventSerializer(serializers.ModelSerializer):
    class Meta:
        model = TaskEvent
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class ApprovalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Approval
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'requested_at', 'decided_at']

    def create(self, validated_data):
        validated_data['requested_by'] = self.context['request'].user
        return super().create(validated_data)


class ShiftSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shift
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class UnattributedTimeSerializer(serializers.ModelSerializer):
    class Meta:
        model = UnattributedTime
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at']


class ReportRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReportRun
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'status', 'data', 'recommendations']


class ExportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Export
        fields = '__all__'
        read_only_fields = ['id', 'created_at', 'updated_at', 'signature']
