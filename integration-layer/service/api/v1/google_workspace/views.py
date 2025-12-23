"""
API views for Google Workspace operations.
"""
import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.http import FileResponse
from connectors.google.workspace import GoogleWorkspaceConnector
from .serializers import (
    EmailSerializer, CalendarEventSerializer, ChatMessageSerializer,
    DriveFileSerializer, ContactSerializer, GroupSerializer,
    DocumentSerializer, SpreadsheetSerializer, SheetUpdateSerializer,
    PresentationSerializer, FormSerializer, TaskSerializer,
    MeetingSerializer, SearchSerializer
)

logger = logging.getLogger(__name__)


class GoogleWorkspaceViewSet(viewsets.ViewSet):
    """ViewSet for Google Workspace operations."""
    permission_classes = [IsAuthenticated]
    
    def _get_connector(self):
        """Get Google Workspace connector for current user."""
        return GoogleWorkspaceConnector(user_id=str(self.request.user.id))
    
    # ==================== Gmail ====================
    
    @action(detail=False, methods=['post'], url_path='gmail/send')
    def send_email(self, request):
        """Send email via Gmail."""
        serializer = EmailSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            result = connector.send_email(
                to=serializer.validated_data['to'],
                subject=serializer.validated_data['subject'],
                body=serializer.validated_data['body'],
                html_body=serializer.validated_data.get('html_body')
            )
            if result.get('success'):
                return Response(result, status=status.HTTP_200_OK)
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'], url_path='gmail/messages')
    def get_messages(self, request):
        """Get Gmail messages."""
        connector = self._get_connector()
        query = request.query_params.get('q')
        max_results = int(request.query_params.get('max_results', 10))
        messages = connector.get_messages(query=query, max_results=max_results)
        return Response({'messages': messages}, status=status.HTTP_200_OK)
    
    # ==================== Calendar ====================
    
    @action(detail=False, methods=['post'], url_path='calendar/events')
    def create_event(self, request):
        """Create calendar event."""
        serializer = CalendarEventSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            result = connector.create_event(
                summary=serializer.validated_data['summary'],
                start=serializer.validated_data['start'],
                end=serializer.validated_data['end'],
                description=serializer.validated_data.get('description'),
                attendees=serializer.validated_data.get('attendees', [])
            )
            if result.get('success'):
                return Response(result, status=status.HTTP_201_CREATED)
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'], url_path='calendar/events')
    def list_events(self, request):
        """List calendar events."""
        connector = self._get_connector()
        from django.utils.dateparse import parse_datetime
        time_min = parse_datetime(request.query_params.get('time_min'))
        time_max = parse_datetime(request.query_params.get('time_max'))
        events = connector.get_events(time_min=time_min, time_max=time_max)
        return Response({'events': events}, status=status.HTTP_200_OK)
    
    # ==================== Chat ====================
    
    @action(detail=False, methods=['post'], url_path='chat/messages')
    def send_chat_message(self, request):
        """Send Google Chat message."""
        serializer = ChatMessageSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            result = connector.send_chat_message(
                space_id=serializer.validated_data['space_id'],
                message_text=serializer.validated_data['message_text']
            )
            if result.get('success'):
                return Response(result, status=status.HTTP_200_OK)
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'], url_path='chat/spaces')
    def list_spaces(self, request):
        """List Google Chat spaces."""
        connector = self._get_connector()
        spaces = connector.get_spaces()
        return Response({'spaces': spaces}, status=status.HTTP_200_OK)
    
    # ==================== Drive ====================
    
    @action(detail=False, methods=['post'], url_path='drive/upload')
    def upload_file(self, request):
        """Upload file to Google Drive."""
        serializer = DriveFileSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            if 'file' not in request.FILES:
                return Response({'error': 'File is required'}, status=status.HTTP_400_BAD_REQUEST)
            
            file = request.FILES['file']
            # Save temporarily
            import tempfile
            import os
            with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
                for chunk in file.chunks():
                    tmp_file.write(chunk)
                tmp_path = tmp_file.name
            
            try:
                result = connector.upload_file(
                    file_path=tmp_path,
                    file_name=serializer.validated_data['file_name'],
                    folder_id=serializer.validated_data.get('folder_id')
                )
                if result.get('success'):
                    return Response(result, status=status.HTTP_201_CREATED)
                return Response(result, status=status.HTTP_400_BAD_REQUEST)
            finally:
                os.unlink(tmp_path)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'], url_path='drive/folders')
    def create_folder(self, request):
        """Create folder in Google Drive."""
        folder_name = request.data.get('folder_name')
        parent_folder_id = request.data.get('parent_folder_id')
        if not folder_name:
            return Response({'error': 'folder_name is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        connector = self._get_connector()
        result = connector.create_folder(folder_name, parent_folder_id)
        if result.get('success'):
            return Response(result, status=status.HTTP_201_CREATED)
        return Response(result, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'], url_path='drive/files')
    def list_files(self, request):
        """List files in Google Drive."""
        connector = self._get_connector()
        folder_id = request.query_params.get('folder_id')
        query = request.query_params.get('q')
        files = connector.list_files(folder_id=folder_id, query=query)
        return Response({'files': files}, status=status.HTTP_200_OK)
    
    # ==================== Contacts ====================
    
    @action(detail=False, methods=['post'], url_path='contacts')
    def create_contact(self, request):
        """Create Google Contact."""
        serializer = ContactSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            result = connector.create_contact(
                name=serializer.validated_data['name'],
                email=serializer.validated_data.get('email'),
                phone=serializer.validated_data.get('phone')
            )
            if result.get('success'):
                return Response(result, status=status.HTTP_201_CREATED)
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'], url_path='contacts')
    def list_contacts(self, request):
        """List Google Contacts."""
        connector = self._get_connector()
        query = request.query_params.get('q')
        contacts = connector.get_contacts(query=query)
        return Response({'contacts': contacts}, status=status.HTTP_200_OK)
    
    # ==================== Groups ====================
    
    @action(detail=False, methods=['post'], url_path='groups')
    def create_group(self, request):
        """Create Google Group."""
        serializer = GroupSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            result = connector.create_group(
                email=serializer.validated_data['email'],
                name=serializer.validated_data['name'],
                description=serializer.validated_data.get('description')
            )
            if result.get('success'):
                return Response(result, status=status.HTTP_201_CREATED)
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'], url_path='groups/(?P<group_email>[^/.]+)/members')
    def add_group_member(self, request, group_email=None):
        """Add member to Google Group."""
        member_email = request.data.get('member_email')
        role = request.data.get('role', 'MEMBER')
        if not member_email:
            return Response({'error': 'member_email is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        connector = self._get_connector()
        result = connector.add_group_member(group_email, member_email, role)
        if result.get('success'):
            return Response(result, status=status.HTTP_200_OK)
        return Response(result, status=status.HTTP_400_BAD_REQUEST)
    
    # ==================== Docs ====================
    
    @action(detail=False, methods=['post'], url_path='docs')
    def create_document(self, request):
        """Create Google Doc."""
        serializer = DocumentSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            result = connector.create_document(serializer.validated_data['title'])
            if result.get('success'):
                if serializer.validated_data.get('content'):
                    connector.update_document(result['document_id'], serializer.validated_data['content'])
                return Response(result, status=status.HTTP_201_CREATED)
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['patch'], url_path='docs/(?P<document_id>[^/.]+)')
    def update_document(self, request, document_id=None):
        """Update Google Doc."""
        content = request.data.get('content')
        if not content:
            return Response({'error': 'content is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        connector = self._get_connector()
        result = connector.update_document(document_id, content)
        if result.get('success'):
            return Response(result, status=status.HTTP_200_OK)
        return Response(result, status=status.HTTP_400_BAD_REQUEST)
    
    # ==================== Sheets ====================
    
    @action(detail=False, methods=['post'], url_path='sheets')
    def create_spreadsheet(self, request):
        """Create Google Sheet."""
        serializer = SpreadsheetSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            result = connector.create_spreadsheet(serializer.validated_data['title'])
            if result.get('success'):
                return Response(result, status=status.HTTP_201_CREATED)
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'], url_path='sheets/update')
    def update_sheet(self, request):
        """Update Google Sheet."""
        serializer = SheetUpdateSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            result = connector.update_sheet(
                spreadsheet_id=serializer.validated_data['spreadsheet_id'],
                range_name=serializer.validated_data['range_name'],
                values=serializer.validated_data['values']
            )
            if result.get('success'):
                return Response(result, status=status.HTTP_200_OK)
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    # ==================== Slides ====================
    
    @action(detail=False, methods=['post'], url_path='slides')
    def create_presentation(self, request):
        """Create Google Slides presentation."""
        serializer = PresentationSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            result = connector.create_presentation(serializer.validated_data['title'])
            if result.get('success'):
                return Response(result, status=status.HTTP_201_CREATED)
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    # ==================== Forms ====================
    
    @action(detail=False, methods=['post'], url_path='forms')
    def create_form(self, request):
        """Create Google Form."""
        serializer = FormSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            result = connector.create_form(
                title=serializer.validated_data['title'],
                description=serializer.validated_data.get('description')
            )
            if result.get('success'):
                return Response(result, status=status.HTTP_201_CREATED)
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'], url_path='forms/(?P<form_id>[^/.]+)/responses')
    def get_form_responses(self, request, form_id=None):
        """Get Google Form responses."""
        connector = self._get_connector()
        responses = connector.get_form_responses(form_id)
        return Response({'responses': responses}, status=status.HTTP_200_OK)
    
    # ==================== Sites ====================
    
    @action(detail=False, methods=['post'], url_path='sites')
    def create_site(self, request):
        """Create Google Site."""
        title = request.data.get('title')
        site_type = request.data.get('site_type', 'WEB_PAGE')
        if not title:
            return Response({'error': 'title is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        connector = self._get_connector()
        result = connector.create_site(title, site_type)
        if result.get('success'):
            return Response(result, status=status.HTTP_201_CREATED)
        return Response(result, status=status.HTTP_400_BAD_REQUEST)
    
    # ==================== Tasks ====================
    
    @action(detail=False, methods=['post'], url_path='tasks')
    def create_task(self, request):
        """Create Google Task."""
        serializer = TaskSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            result = connector.create_task(
                title=serializer.validated_data['title'],
                tasklist_id=serializer.validated_data.get('tasklist_id', '@default'),
                notes=serializer.validated_data.get('notes'),
                due=serializer.validated_data.get('due')
            )
            if result.get('success'):
                return Response(result, status=status.HTTP_201_CREATED)
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'], url_path='tasks')
    def list_tasks(self, request):
        """List Google Tasks."""
        connector = self._get_connector()
        tasklist_id = request.query_params.get('tasklist_id', '@default')
        tasks = connector.get_tasks(tasklist_id)
        return Response({'tasks': tasks}, status=status.HTTP_200_OK)
    
    # ==================== Meet ====================
    
    @action(detail=False, methods=['post'], url_path='meet/meetings')
    def create_meeting(self, request):
        """Create Google Meet meeting."""
        serializer = MeetingSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            result = connector.create_meeting(
                summary=serializer.validated_data['summary'],
                start_time=serializer.validated_data['start_time'],
                duration_minutes=serializer.validated_data.get('duration_minutes', 60)
            )
            if result.get('success'):
                return Response(result, status=status.HTTP_201_CREATED)
            return Response(result, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    # ==================== Cloud Search ====================
    
    @action(detail=False, methods=['post'], url_path='search')
    def search(self, request):
        """Search across Google Workspace."""
        serializer = SearchSerializer(data=request.data)
        if serializer.is_valid():
            connector = self._get_connector()
            results = connector.search(
                query=serializer.validated_data['query'],
                data_source=serializer.validated_data.get('data_source')
            )
            return Response({'results': results}, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)





