"""
Serializers for Google Workspace API endpoints.
"""
from rest_framework import serializers
from datetime import datetime


class EmailSerializer(serializers.Serializer):
    """Serializer for sending email."""
    to = serializers.EmailField(required=True)
    subject = serializers.CharField(required=True, max_length=500)
    body = serializers.CharField(required=True)
    html_body = serializers.CharField(required=False, allow_blank=True)


class CalendarEventSerializer(serializers.Serializer):
    """Serializer for creating calendar event."""
    summary = serializers.CharField(required=True, max_length=200)
    start = serializers.DateTimeField(required=True)
    end = serializers.DateTimeField(required=True)
    description = serializers.CharField(required=False, allow_blank=True)
    attendees = serializers.ListField(
        child=serializers.EmailField(),
        required=False,
        allow_empty=True
    )


class ChatMessageSerializer(serializers.Serializer):
    """Serializer for sending chat message."""
    space_id = serializers.CharField(required=True)
    message_text = serializers.CharField(required=True)


class DriveFileSerializer(serializers.Serializer):
    """Serializer for uploading file."""
    file_name = serializers.CharField(required=True)
    folder_id = serializers.CharField(required=False, allow_null=True)


class ContactSerializer(serializers.Serializer):
    """Serializer for creating contact."""
    name = serializers.CharField(required=True, max_length=200)
    email = serializers.EmailField(required=False, allow_null=True)
    phone = serializers.CharField(required=False, allow_null=True, max_length=20)


class GroupSerializer(serializers.Serializer):
    """Serializer for creating group."""
    email = serializers.EmailField(required=True)
    name = serializers.CharField(required=True, max_length=200)
    description = serializers.CharField(required=False, allow_blank=True)


class DocumentSerializer(serializers.Serializer):
    """Serializer for creating/updating document."""
    title = serializers.CharField(required=True, max_length=200)
    content = serializers.CharField(required=False, allow_blank=True)


class SpreadsheetSerializer(serializers.Serializer):
    """Serializer for creating spreadsheet."""
    title = serializers.CharField(required=True, max_length=200)


class SheetUpdateSerializer(serializers.Serializer):
    """Serializer for updating sheet."""
    spreadsheet_id = serializers.CharField(required=True)
    range_name = serializers.CharField(required=True)
    values = serializers.ListField(
        child=serializers.ListField(child=serializers.CharField()),
        required=True
    )


class PresentationSerializer(serializers.Serializer):
    """Serializer for creating presentation."""
    title = serializers.CharField(required=True, max_length=200)


class FormSerializer(serializers.Serializer):
    """Serializer for creating form."""
    title = serializers.CharField(required=True, max_length=200)
    description = serializers.CharField(required=False, allow_blank=True)


class TaskSerializer(serializers.Serializer):
    """Serializer for creating task."""
    title = serializers.CharField(required=True, max_length=200)
    tasklist_id = serializers.CharField(required=False, default='@default')
    notes = serializers.CharField(required=False, allow_blank=True)
    due = serializers.DateTimeField(required=False, allow_null=True)


class MeetingSerializer(serializers.Serializer):
    """Serializer for creating meeting."""
    summary = serializers.CharField(required=True, max_length=200)
    start_time = serializers.DateTimeField(required=True)
    duration_minutes = serializers.IntegerField(required=False, default=60, min_value=1)


class SearchSerializer(serializers.Serializer):
    """Serializer for cloud search."""
    query = serializers.CharField(required=True)
    data_source = serializers.CharField(required=False, allow_null=True)





