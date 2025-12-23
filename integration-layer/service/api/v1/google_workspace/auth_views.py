"""
OAuth authentication views for Google Workspace.
"""
import logging
from django.shortcuts import redirect
from django.conf import settings
from django.utils import timezone
from datetime import datetime
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from connectors.google.workspace import GoogleWorkspaceConnector
from core.models.oauth import OAuthToken, OAuthProvider

logger = logging.getLogger(__name__)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def initiate_oauth(request):
    """Initiate Google Workspace OAuth flow."""
    try:
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": settings.GOOGLE_WORKSPACE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_WORKSPACE_CLIENT_SECRET,
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [settings.GOOGLE_WORKSPACE_REDIRECT_URI]
                }
            },
            scopes=GoogleWorkspaceConnector.SCOPES
        )
        flow.redirect_uri = settings.GOOGLE_WORKSPACE_REDIRECT_URI
        authorization_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true',
            prompt='consent'  # Force consent to get refresh token
        )
        request.session['oauth_state'] = state
        request.session['oauth_flow'] = flow
        
        return Response({
            'authorization_url': authorization_url,
            'state': state
        }, status=status.HTTP_200_OK)
    except Exception as e:
        logger.error(f"Error initiating OAuth: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def oauth_callback(request):
    """Handle Google Workspace OAuth callback."""
    try:
        state = request.session.get('oauth_state')
        code = request.query_params.get('code')
        error = request.query_params.get('error')
        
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
        
        flow = request.session.get('oauth_flow')
        if not flow:
            # Recreate flow if not in session
            flow = Flow.from_client_config(
                {
                    "web": {
                        "client_id": settings.GOOGLE_WORKSPACE_CLIENT_ID,
                        "client_secret": settings.GOOGLE_WORKSPACE_CLIENT_SECRET,
                        "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                        "token_uri": "https://oauth2.googleapis.com/token",
                        "redirect_uris": [settings.GOOGLE_WORKSPACE_REDIRECT_URI]
                    }
                },
                scopes=GoogleWorkspaceConnector.SCOPES
            )
            flow.redirect_uri = settings.GOOGLE_WORKSPACE_REDIRECT_URI
        
        # Exchange code for token
        flow.fetch_token(code=code)
        credentials = flow.credentials
        
        # Save to database
        token, created = OAuthToken.objects.update_or_create(
            provider=OAuthProvider.GOOGLE_WORKSPACE,
            user=request.user,
            defaults={
                'access_token': credentials.token,
                'refresh_token': credentials.refresh_token,
                'expires_at': datetime.fromtimestamp(
                    credentials.expires_at,
                    tz=timezone.utc
                ) if credentials.expires_at else None,
                'scope': ' '.join(credentials.scopes) if credentials.scopes else '',
                'token_type': credentials.token_uri or 'Bearer',
            }
        )
        
        # Clean up session
        request.session.pop('oauth_state', None)
        request.session.pop('oauth_flow', None)
        
        return Response({
            'success': True,
            'message': 'Google Workspace connected successfully',
            'token_id': str(token.id)
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        logger.error(f"Error in OAuth callback: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def check_connection(request):
    """Check if user has Google Workspace connected."""
    try:
        token = OAuthToken.objects.filter(
            provider=OAuthProvider.GOOGLE_WORKSPACE,
            user=request.user
        ).first()
        
        if not token:
            return Response({
                'connected': False,
                'message': 'Google Workspace not connected'
            }, status=status.HTTP_200_OK)
        
        # Check if token is valid
        connector = GoogleWorkspaceConnector(user_id=str(request.user.id))
        if connector.credentials:
            return Response({
                'connected': True,
                'expires_at': token.expires_at.isoformat() if token.expires_at else None,
                'scopes': token.scope.split() if token.scope else []
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'connected': False,
                'message': 'Token expired or invalid'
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
    """Disconnect Google Workspace."""
    try:
        token = OAuthToken.objects.filter(
            provider=OAuthProvider.GOOGLE_WORKSPACE,
            user=request.user
        ).first()
        
        if token:
            token.delete()
            return Response({
                'success': True,
                'message': 'Google Workspace disconnected'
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





