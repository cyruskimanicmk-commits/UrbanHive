"""
OAuth authentication views for Microsoft 365.
"""
import logging
import requests
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from core.models.oauth import OAuthToken, OAuthProvider
from connectors.microsoft.graph_api import MicrosoftGraphAPIConnector

logger = logging.getLogger(__name__)

# Microsoft 365 OAuth scopes
MICROSOFT_365_SCOPES = [
    # Core productivity
    "Files.ReadWrite.All",
    "Files.ReadWrite",
    "Sites.ReadWrite.All",
    "Sites.ReadWrite",
    # Email and calendar
    "Mail.ReadWrite",
    "Mail.Send",
    "Calendars.ReadWrite",
    # Teams
    "Chat.ReadWrite",
    "ChannelMessage.ReadWrite.All",
    "OnlineMeetings.ReadWrite",
    # OneNote
    "Notes.ReadWrite.All",
    "Notes.ReadWrite",
    # SharePoint
    "Sites.ReadWrite.All",
    # Power Platform
    "https://graph.microsoft.com/.default",  # Application permissions
    # Security
    "SecurityEvents.ReadWrite.All",
    "SecurityEvents.Read.All",
    # User management
    "User.ReadWrite.All",
    "Directory.ReadWrite.All",
    # Offline access
    "offline_access",
]


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def initiate_oauth(request):
    """Initiate Microsoft 365 OAuth flow."""
    try:
        client_id = getattr(settings, "MICROSOFT_365_CLIENT_ID", None)
        client_secret = getattr(settings, "MICROSOFT_365_CLIENT_SECRET", None)
        redirect_uri = getattr(settings, "MICROSOFT_365_REDIRECT_URI", None)
        
        if not client_id or not redirect_uri:
            return Response(
                {'error': 'Microsoft 365 OAuth not configured'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        # Build authorization URL
        scopes = " ".join(MICROSOFT_365_SCOPES)
        auth_url = (
            f"https://login.microsoftonline.com/common/oauth2/v2.0/authorize?"
            f"client_id={client_id}&"
            f"response_type=code&"
            f"redirect_uri={redirect_uri}&"
            f"response_mode=query&"
            f"scope={scopes}&"
            f"state=state_{request.user.id}&"
            f"prompt=consent"  # Force consent to get refresh token
        )
        
        # Store state in session
        request.session['microsoft_365_oauth_state'] = f"state_{request.user.id}"
        
        return Response({
            'authorization_url': auth_url,
            'state': f"state_{request.user.id}"
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error initiating Microsoft 365 OAuth: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def oauth_callback(request):
    """Handle Microsoft 365 OAuth callback."""
    try:
        code = request.query_params.get('code')
        error = request.query_params.get('error')
        state = request.query_params.get('state')
        session_state = request.session.get('microsoft_365_oauth_state')
        
        if error:
            return Response(
                {'error': f'OAuth error: {error}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not code:
            return Response(
                {'error': 'No authorization code provided'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if state != session_state:
            return Response(
                {'error': 'Invalid state parameter'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        client_id = getattr(settings, "MICROSOFT_365_CLIENT_ID", None)
        client_secret = getattr(settings, "MICROSOFT_365_CLIENT_SECRET", None)
        redirect_uri = getattr(settings, "MICROSOFT_365_REDIRECT_URI", None)
        
        if not client_id or not client_secret or not redirect_uri:
            return Response(
                {'error': 'Microsoft 365 OAuth not configured'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        # Exchange code for token
        token_url = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
        
        data = {
            "client_id": client_id,
            "client_secret": client_secret,
            "code": code,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
        }
        
        response = requests.post(token_url, data=data)
        response.raise_for_status()
        
        token_data = response.json()
        
        # Calculate expiration time
        expires_in = token_data.get("expires_in", 3600)
        expires_at = timezone.now() + timedelta(seconds=expires_in)
        
        # Save to database
        token, created = OAuthToken.objects.update_or_create(
            provider=OAuthProvider.MICROSOFT_365,
            user=request.user,
            defaults={
                'access_token': token_data.get("access_token"),
                'refresh_token': token_data.get("refresh_token"),
                'expires_at': expires_at,
                'scope': token_data.get("scope", " ".join(MICROSOFT_365_SCOPES)),
                'token_type': token_data.get("token_type", "Bearer"),
            }
        )
        
        # Clean up session
        request.session.pop('microsoft_365_oauth_state', None)
        
        return Response({
            'success': True,
            'message': 'Microsoft 365 connected successfully',
            'token_id': str(token.id)
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error in Microsoft 365 OAuth callback: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_connection(request):
    """Check if user has Microsoft 365 connected."""
    try:
        token = OAuthToken.objects.filter(
            provider=OAuthProvider.MICROSOFT_365,
            user=request.user
        ).first()
        
        if not token:
            return Response({
                'connected': False,
                'message': 'Microsoft 365 not connected'
            }, status=status.HTTP_200_OK)
        
        # Check if token is valid by making a test API call
        try:
            connector = MicrosoftGraphAPIConnector(user_id=str(request.user.id))
            user_info = connector.get_user_info()
            
            if user_info:
                return Response({
                    'connected': True,
                    'expires_at': token.expires_at.isoformat() if token.expires_at else None,
                    'scopes': token.scope.split() if token.scope else [],
                    'user_info': {
                        'display_name': user_info.get('displayName'),
                        'email': user_info.get('mail') or user_info.get('userPrincipalName'),
                    }
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'connected': False,
                    'message': 'Token expired or invalid'
                }, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Error validating token: {e}")
            return Response({
                'connected': False,
                'message': f'Token validation failed: {str(e)}'
            }, status=status.HTTP_200_OK)
            
    except Exception as e:
        logger.error(f"Error checking connection: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def disconnect(request):
    """Disconnect Microsoft 365."""
    try:
        token = OAuthToken.objects.filter(
            provider=OAuthProvider.MICROSOFT_365,
            user=request.user
        ).first()
        
        if token:
            token.delete()
            return Response({
                'success': True,
                'message': 'Microsoft 365 disconnected'
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'message': 'No connection found'
            }, status=status.HTTP_404_NOT_FOUND)
            
    except Exception as e:
        logger.error(f"Error disconnecting: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )





