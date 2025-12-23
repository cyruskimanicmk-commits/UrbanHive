"""
Microsoft 365 API views for all services.
"""
import logging
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from connectors.microsoft import (
    WordConnector,
    ExcelConnector,
    PowerPointConnector,
    OutlookConnector,
    OneNoteConnector,
    TeamsConnector,
    ExchangeConnector,
    OneDriveConnector,
    SharePointConnector,
    LoopConnector,
    BookingsConnector,
    ListsConnector,
    FormsConnector,
    StreamConnector,
    PowerAppsConnector,
    PowerAutomateConnector,
    PowerBIConnector,
    DefenderConnector,
    PurviewConnector,
    EntraIDConnector,
    IntuneConnector,
    VivaEngageConnector,
    ClipchampConnector,
)

logger = logging.getLogger(__name__)


def get_connector(connector_class, request):
    """Helper to get connector instance for authenticated user."""
    try:
        return connector_class(user_id=str(request.user.id))
    except Exception as e:
        logger.error(f"Error creating connector: {e}")
        raise


# Core Productivity Apps Views

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def word_documents(request):
    """List or create Word documents."""
    connector = get_connector(WordConnector, request)
    
    if request.method == 'GET':
        folder_id = request.query_params.get('folder_id')
        documents = connector.list_documents(folder_id=folder_id)
        return Response({'documents': documents}, status=status.HTTP_200_OK)
    
    elif request.method == 'POST':
        name = request.data.get('name')
        content = request.data.get('content')
        folder_id = request.data.get('folder_id')
        
        if not name:
            return Response({'error': 'name is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        document = connector.create_document(name=name, content=content, folder_id=folder_id)
        if document:
            return Response({'document': document}, status=status.HTTP_201_CREATED)
        return Response({'error': 'Failed to create document'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def excel_workbooks(request):
    """List or create Excel workbooks."""
    connector = get_connector(ExcelConnector, request)
    
    if request.method == 'GET':
        folder_id = request.query_params.get('folder_id')
        workbooks = connector.list_workbooks(folder_id=folder_id)
        return Response({'workbooks': workbooks}, status=status.HTTP_200_OK)
    
    elif request.method == 'POST':
        name = request.data.get('name')
        folder_id = request.data.get('folder_id')
        
        if not name:
            return Response({'error': 'name is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        workbook = connector.create_workbook(name=name, folder_id=folder_id)
        if workbook:
            return Response({'workbook': workbook}, status=status.HTTP_201_CREATED)
        return Response({'error': 'Failed to create workbook'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_email(request):
    """Send email via Outlook."""
    connector = get_connector(OutlookConnector, request)
    
    to_recipients = request.data.get('to_recipients', [])
    subject = request.data.get('subject')
    body = request.data.get('body')
    body_type = request.data.get('body_type', 'HTML')
    cc_recipients = request.data.get('cc_recipients')
    bcc_recipients = request.data.get('bcc_recipients')
    
    if not to_recipients or not subject or not body:
        return Response(
            {'error': 'to_recipients, subject, and body are required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    result = connector.send_mail(
        to_recipients=to_recipients,
        subject=subject,
        body=body,
        body_type=body_type,
        cc_recipients=cc_recipients,
        bcc_recipients=bcc_recipients,
    )
    
    if result:
        return Response({'success': True}, status=status.HTTP_200_OK)
    return Response({'error': 'Failed to send email'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_messages(request):
    """Get email messages."""
    connector = get_connector(OutlookConnector, request)
    
    folder_id = request.query_params.get('folder_id')
    filter_query = request.query_params.get('filter')
    top = int(request.query_params.get('top', 25))
    
    messages = connector.get_messages(folder_id=folder_id, filter_query=filter_query, top=top)
    return Response({'messages': messages}, status=status.HTTP_200_OK)


# Teams Views

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_teams(request):
    """Get Teams."""
    connector = get_connector(TeamsConnector, request)
    teams = connector.get_teams()
    return Response({'teams': teams}, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_channels(request, team_id):
    """Get channels in a team."""
    connector = get_connector(TeamsConnector, request)
    channels = connector.get_channels(team_id=team_id)
    return Response({'channels': channels}, status=status.HTTP_200_OK)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_teams_message(request, team_id, channel_id):
    """Send message to Teams channel."""
    connector = get_connector(TeamsConnector, request)
    
    content = request.data.get('content')
    if not content:
        return Response({'error': 'content is required'}, status=status.HTTP_400_BAD_REQUEST)
    
    result = connector.send_channel_message(
        team_id=team_id,
        channel_id=channel_id,
        content=content,
    )
    
    if result:
        return Response({'message': result}, status=status.HTTP_201_CREATED)
    return Response({'error': 'Failed to send message'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# OneDrive Views

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_drive_items(request):
    """Get OneDrive items."""
    connector = get_connector(OneDriveConnector, request)
    
    drive_id = request.query_params.get('drive_id')
    folder_id = request.query_params.get('folder_id')
    
    if folder_id:
        items = connector.get_item(item_id=folder_id, drive_id=drive_id)
        if items and 'children' in items:
            return Response({'items': items['children']}, status=status.HTTP_200_OK)
    
    items = connector.get_root_children(drive_id=drive_id)
    return Response({'items': items}, status=status.HTTP_200_OK)


# SharePoint Views

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_sites(request):
    """Get SharePoint sites."""
    connector = get_connector(SharePointConnector, request)
    
    search = request.query_params.get('search')
    sites = connector.get_sites(search=search)
    return Response({'sites': sites}, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_lists(request, site_id):
    """Get lists in a SharePoint site."""
    connector = get_connector(SharePointConnector, request)
    lists = connector.get_lists(site_id=site_id)
    return Response({'lists': lists}, status=status.HTTP_200_OK)


# Power Platform Views

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_power_apps(request):
    """Get Power Apps."""
    connector = get_connector(PowerAppsConnector, request)
    
    environment_id = request.query_params.get('environment_id')
    apps = connector.get_apps(environment_id=environment_id)
    return Response({'apps': apps}, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_power_automate_flows(request):
    """Get Power Automate flows."""
    connector = get_connector(PowerAutomateConnector, request)
    
    environment_id = request.query_params.get('environment_id')
    flows = connector.get_flows(environment_id=environment_id)
    return Response({'flows': flows}, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_power_bi_reports(request):
    """Get Power BI reports."""
    connector = get_connector(PowerBIConnector, request)
    
    group_id = request.query_params.get('group_id')
    reports = connector.get_reports(group_id=group_id)
    return Response({'reports': reports}, status=status.HTTP_200_OK)


# Security Views

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_security_alerts(request):
    """Get security alerts from Microsoft Defender."""
    connector = get_connector(DefenderConnector, request)
    
    filter_by = request.query_params.get('filter')
    top = int(request.query_params.get('top', 25))
    
    alerts = connector.get_security_alerts(filter_by=filter_by, top=top)
    return Response({'alerts': alerts}, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_users(request):
    """Get users from Entra ID."""
    connector = get_connector(EntraIDConnector, request)
    
    filter_by = request.query_params.get('filter')
    top = int(request.query_params.get('top', 25))
    
    users = connector.get_users(filter_by=filter_by, top=top)
    return Response({'users': users}, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_devices(request):
    """Get managed devices from Intune."""
    connector = get_connector(IntuneConnector, request)
    
    filter_by = request.query_params.get('filter')
    top = int(request.query_params.get('top', 25))
    
    devices = connector.get_devices(filter_by=filter_by, top=top)
    return Response({'devices': devices}, status=status.HTTP_200_OK)





