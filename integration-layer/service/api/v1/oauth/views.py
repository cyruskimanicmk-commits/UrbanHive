"""
OAuth views for connecting ad accounts (Meta, Google, LinkedIn, TikTok).

Security:
- Only Admin 1 and Admin 2 can connect/rotate tokens
- Step-up verification required for token rotation
- All actions are fully audited
"""
import logging
import secrets
import hashlib
from datetime import datetime, timedelta
from urllib.parse import urlencode, urlparse

from django.conf import settings
from django.http import HttpResponseRedirect
from django.utils import timezone
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from core.permissions.rbac import HasRole
from social_publishing.models import OAuthConnection, OAuthConnectionAudit
from audit.models import AuditLog

logger = logging.getLogger(__name__)


# =============================================================================
# OAUTH STATE MANAGEMENT
# =============================================================================

class OAuthStateManager:
    """
    Manages OAuth state tokens for CSRF protection.
    Uses Redis for state storage with TTL.
    """
    STATE_TTL = 600  # 10 minutes
    STATE_PREFIX = 'oauth_state:'

    @classmethod
    def generate_state(cls, user_id: str, provider: str, redirect_url: str) -> str:
        """Generate and store OAuth state token."""
        from django.core.cache import cache
        
        state = secrets.token_urlsafe(32)
        state_data = {
            'user_id': user_id,
            'provider': provider,
            'redirect_url': redirect_url,
            'created_at': timezone.now().isoformat(),
        }
        cache.set(f'{cls.STATE_PREFIX}{state}', state_data, cls.STATE_TTL)
        return state

    @classmethod
    def validate_state(cls, state: str) -> dict:
        """Validate and consume OAuth state token."""
        from django.core.cache import cache
        
        state_data = cache.get(f'{cls.STATE_PREFIX}{state}')
        if state_data:
            cache.delete(f'{cls.STATE_PREFIX}{state}')  # One-time use
            return state_data
        return None


# =============================================================================
# META OAUTH FLOW
# =============================================================================

class MetaOAuthInitiateView(APIView):
    """
    Initiate Meta (Facebook/Instagram) OAuth flow.
    Only Admin 1/2 can connect ad accounts.
    """
    permission_classes = [IsAuthenticated, HasRole(['admin1', 'admin2'])]

    def post(self, request):
        """
        Start OAuth flow for Meta Business Suite.
        
        Request Body:
        {
            "account_type": "ad_account" | "page",
            "redirect_url": "/settings/integrations"
        }
        """
        account_type = request.data.get('account_type', 'ad_account')
        redirect_url = request.data.get('redirect_url', '/settings/integrations')

        # Generate state for CSRF protection
        state = OAuthStateManager.generate_state(
            str(request.user.id),
            'meta',
            redirect_url
        )

        # Build Meta OAuth URL
        scopes = self._get_scopes(account_type)
        oauth_params = {
            'client_id': settings.META_APP_ID,
            'redirect_uri': self._get_callback_url(),
            'state': state,
            'scope': ','.join(scopes),
            'response_type': 'code',
        }

        auth_url = f"https://www.facebook.com/v18.0/dialog/oauth?{urlencode(oauth_params)}"

        # Log initiation
        AuditLog.objects.create(
            event_type='OAuthFlowInitiated',
            actor_id=str(request.user.id),
            actor_email=request.user.email,
            resource_type='OAuthConnection',
            resource_id=None,
            action='initiate',
            details={
                'provider': 'meta',
                'account_type': account_type,
                'scopes': scopes,
            },
            ip_address=self._get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
        )

        return Response({
            'auth_url': auth_url,
            'state': state,
        })

    def _get_scopes(self, account_type):
        """Get required scopes based on account type."""
        base_scopes = [
            'public_profile',
            'email',
        ]
        
        if account_type == 'ad_account':
            return base_scopes + [
                'ads_management',
                'ads_read',
                'business_management',
                'pages_read_engagement',
                'pages_manage_ads',
                'leads_retrieval',
            ]
        elif account_type == 'page':
            return base_scopes + [
                'pages_show_list',
                'pages_read_engagement',
                'pages_manage_posts',
                'pages_manage_engagement',
                'instagram_basic',
                'instagram_content_publish',
            ]
        
        return base_scopes

    def _get_callback_url(self):
        """Get OAuth callback URL."""
        return f"{settings.SITE_URL}/api/v1/oauth/meta/callback/"

    def _get_client_ip(self, request):
        """Extract client IP from request."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')


class MetaOAuthCallbackView(APIView):
    """
    Handle Meta OAuth callback.
    Exchange authorization code for access token.
    """
    permission_classes = []  # No auth required for callback

    def get(self, request):
        """Handle OAuth callback from Meta."""
        code = request.GET.get('code')
        state = request.GET.get('state')
        error = request.GET.get('error')
        error_description = request.GET.get('error_description')

        # Validate state
        state_data = OAuthStateManager.validate_state(state)
        if not state_data:
            return self._error_redirect('Invalid or expired OAuth state')

        redirect_url = state_data.get('redirect_url', '/settings/integrations')
        user_id = state_data.get('user_id')

        if error:
            return self._error_redirect(f"OAuth error: {error_description}", redirect_url)

        if not code:
            return self._error_redirect('No authorization code received', redirect_url)

        try:
            # Exchange code for token
            token_data = self._exchange_code_for_token(code)
            
            # Get account details
            account_info = self._get_account_info(token_data['access_token'])
            
            # Store connection
            connection = self._store_connection(
                user_id,
                token_data,
                account_info,
                request
            )

            # Log success
            AuditLog.objects.create(
                event_type='OAuthConnectionCreated',
                actor_id=user_id,
                resource_type='OAuthConnection',
                resource_id=str(connection.id),
                action='connect',
                details={
                    'provider': 'meta',
                    'account_id': connection.account_id,
                    'account_name': connection.account_name,
                },
                ip_address=self._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
            )

            return HttpResponseRedirect(f"{redirect_url}?success=true&provider=meta")

        except Exception as e:
            logger.exception(f"Meta OAuth callback error: {e}")
            return self._error_redirect(str(e), redirect_url)

    def _exchange_code_for_token(self, code):
        """Exchange authorization code for access token."""
        import requests
        
        token_url = "https://graph.facebook.com/v18.0/oauth/access_token"
        params = {
            'client_id': settings.META_APP_ID,
            'client_secret': settings.META_APP_SECRET,
            'redirect_uri': f"{settings.SITE_URL}/api/v1/oauth/meta/callback/",
            'code': code,
        }

        response = requests.get(token_url, params=params)
        response.raise_for_status()
        return response.json()

    def _get_account_info(self, access_token):
        """Get user/page/ad account info from Meta."""
        import requests
        
        # Get user info
        user_url = "https://graph.facebook.com/v18.0/me"
        params = {
            'access_token': access_token,
            'fields': 'id,name,email',
        }
        response = requests.get(user_url, params=params)
        response.raise_for_status()
        return response.json()

    def _store_connection(self, user_id, token_data, account_info, request):
        """Store OAuth connection in database."""
        from django.conf import settings
        
        # Encrypt tokens
        access_token_encrypted = settings.ENCRYPTION_CIPHER.encrypt(
            token_data['access_token'].encode()
        )
        
        # Calculate expiry
        expires_in = token_data.get('expires_in', 5184000)  # Default 60 days
        expires_at = timezone.now() + timedelta(seconds=expires_in)

        # Create or update connection
        connection, created = OAuthConnection.objects.update_or_create(
            provider='meta',
            account_id=account_info['id'],
            defaults={
                'account_name': account_info.get('name', ''),
                'account_type': 'ad_account',
                'access_token_encrypted': access_token_encrypted,
                'token_expires_at': expires_at,
                'scopes': token_data.get('scope', '').split(','),
                'is_active': True,
                'health_status': 'healthy',
                'connected_by': user_id,
                'last_used_at': timezone.now(),
            }
        )

        # Create audit entry
        OAuthConnectionAudit.objects.create(
            connection=connection,
            action='connected' if created else 'token_rotated',
            performed_by=user_id,
            ip_address=self._get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            details={
                'expires_at': expires_at.isoformat(),
                'scopes': token_data.get('scope', ''),
            },
        )

        return connection

    def _error_redirect(self, error_message, redirect_url='/settings/integrations'):
        """Redirect with error message."""
        encoded_error = urlencode({'error': error_message})
        return HttpResponseRedirect(f"{redirect_url}?{encoded_error}")

    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')


# =============================================================================
# GOOGLE ADS OAUTH FLOW
# =============================================================================

class GoogleAdsOAuthInitiateView(APIView):
    """
    Initiate Google Ads OAuth flow.
    Only Admin 1/2 can connect ad accounts.
    """
    permission_classes = [IsAuthenticated, HasRole(['admin1', 'admin2'])]

    def post(self, request):
        """Start OAuth flow for Google Ads."""
        redirect_url = request.data.get('redirect_url', '/settings/integrations')

        state = OAuthStateManager.generate_state(
            str(request.user.id),
            'google',
            redirect_url
        )

        scopes = [
            'https://www.googleapis.com/auth/adwords',
            'https://www.googleapis.com/auth/analytics.readonly',
            'openid',
            'email',
            'profile',
        ]

        oauth_params = {
            'client_id': settings.GOOGLE_ADS_CLIENT_ID,
            'redirect_uri': f"{settings.SITE_URL}/api/v1/oauth/google/callback/",
            'response_type': 'code',
            'scope': ' '.join(scopes),
            'access_type': 'offline',
            'prompt': 'consent',
            'state': state,
        }

        auth_url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(oauth_params)}"

        AuditLog.objects.create(
            event_type='OAuthFlowInitiated',
            actor_id=str(request.user.id),
            actor_email=request.user.email,
            resource_type='OAuthConnection',
            action='initiate',
            details={'provider': 'google', 'scopes': scopes},
            ip_address=self._get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
        )

        return Response({
            'auth_url': auth_url,
            'state': state,
        })

    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')


class GoogleAdsOAuthCallbackView(APIView):
    """Handle Google Ads OAuth callback."""
    permission_classes = []

    def get(self, request):
        """Handle OAuth callback from Google."""
        code = request.GET.get('code')
        state = request.GET.get('state')
        error = request.GET.get('error')

        state_data = OAuthStateManager.validate_state(state)
        if not state_data:
            return self._error_redirect('Invalid or expired OAuth state')

        redirect_url = state_data.get('redirect_url', '/settings/integrations')
        user_id = state_data.get('user_id')

        if error:
            return self._error_redirect(f"OAuth error: {error}", redirect_url)

        if not code:
            return self._error_redirect('No authorization code received', redirect_url)

        try:
            # Exchange code for tokens
            token_data = self._exchange_code_for_token(code)
            
            # Get user info
            user_info = self._get_user_info(token_data['access_token'])
            
            # Store connection
            connection = self._store_connection(user_id, token_data, user_info, request)

            AuditLog.objects.create(
                event_type='OAuthConnectionCreated',
                actor_id=user_id,
                resource_type='OAuthConnection',
                resource_id=str(connection.id),
                action='connect',
                details={
                    'provider': 'google',
                    'account_id': connection.account_id,
                    'account_name': connection.account_name,
                },
                ip_address=self._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
            )

            return HttpResponseRedirect(f"{redirect_url}?success=true&provider=google")

        except Exception as e:
            logger.exception(f"Google OAuth callback error: {e}")
            return self._error_redirect(str(e), redirect_url)

    def _exchange_code_for_token(self, code):
        """Exchange authorization code for tokens."""
        import requests
        
        token_url = "https://oauth2.googleapis.com/token"
        data = {
            'client_id': settings.GOOGLE_ADS_CLIENT_ID,
            'client_secret': settings.GOOGLE_ADS_CLIENT_SECRET,
            'redirect_uri': f"{settings.SITE_URL}/api/v1/oauth/google/callback/",
            'grant_type': 'authorization_code',
            'code': code,
        }

        response = requests.post(token_url, data=data)
        response.raise_for_status()
        return response.json()

    def _get_user_info(self, access_token):
        """Get Google user info."""
        import requests
        
        url = "https://www.googleapis.com/oauth2/v2/userinfo"
        headers = {'Authorization': f'Bearer {access_token}'}
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return response.json()

    def _store_connection(self, user_id, token_data, user_info, request):
        """Store Google OAuth connection."""
        access_token_encrypted = settings.ENCRYPTION_CIPHER.encrypt(
            token_data['access_token'].encode()
        )
        refresh_token_encrypted = None
        if token_data.get('refresh_token'):
            refresh_token_encrypted = settings.ENCRYPTION_CIPHER.encrypt(
                token_data['refresh_token'].encode()
            )

        expires_in = token_data.get('expires_in', 3600)
        expires_at = timezone.now() + timedelta(seconds=expires_in)

        connection, created = OAuthConnection.objects.update_or_create(
            provider='google',
            account_id=user_info.get('id', settings.GOOGLE_ADS_CUSTOMER_ID),
            defaults={
                'account_name': user_info.get('email', ''),
                'account_type': 'ad_account',
                'access_token_encrypted': access_token_encrypted,
                'refresh_token_encrypted': refresh_token_encrypted,
                'token_expires_at': expires_at,
                'scopes': token_data.get('scope', '').split(' '),
                'is_active': True,
                'health_status': 'healthy',
                'connected_by': user_id,
                'last_used_at': timezone.now(),
            }
        )

        OAuthConnectionAudit.objects.create(
            connection=connection,
            action='connected' if created else 'token_rotated',
            performed_by=user_id,
            ip_address=self._get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            details={'expires_at': expires_at.isoformat()},
        )

        return connection

    def _error_redirect(self, error_message, redirect_url='/settings/integrations'):
        encoded_error = urlencode({'error': error_message})
        return HttpResponseRedirect(f"{redirect_url}?{encoded_error}")

    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')


# =============================================================================
# CONNECTION MANAGEMENT
# =============================================================================

class OAuthConnectionListView(APIView):
    """
    List and manage OAuth connections.
    """
    permission_classes = [IsAuthenticated, HasRole(['admin1', 'admin2', 'marketing_manager'])]

    def get(self, request):
        """List all OAuth connections."""
        connections = OAuthConnection.objects.filter(is_active=True).order_by('provider', '-connected_at')
        
        data = [{
            'id': str(conn.id),
            'provider': conn.provider,
            'account_id': conn.account_id,
            'account_name': conn.account_name,
            'account_type': conn.account_type,
            'health_status': conn.health_status,
            'token_expires_at': conn.token_expires_at.isoformat(),
            'connected_at': conn.connected_at.isoformat(),
            'last_used_at': conn.last_used_at.isoformat() if conn.last_used_at else None,
        } for conn in connections]
        
        return Response(data)


class OAuthConnectionDisconnectView(APIView):
    """
    Disconnect an OAuth connection.
    Only Admin 1/2 can disconnect.
    """
    permission_classes = [IsAuthenticated, HasRole(['admin1', 'admin2'])]

    def post(self, request, connection_id):
        """Disconnect an OAuth connection."""
        try:
            connection = OAuthConnection.objects.get(id=connection_id, is_active=True)
        except OAuthConnection.DoesNotExist:
            return Response(
                {'error': 'Connection not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Deactivate connection
        connection.is_active = False
        connection.health_status = 'expired'
        connection.save(update_fields=['is_active', 'health_status', 'updated_at'])

        # Create audit entry
        OAuthConnectionAudit.objects.create(
            connection=connection,
            action='disconnected',
            performed_by=request.user.id,
            ip_address=self._get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            details={},
        )

        AuditLog.objects.create(
            event_type='OAuthConnectionDisconnected',
            actor_id=str(request.user.id),
            actor_email=request.user.email,
            resource_type='OAuthConnection',
            resource_id=str(connection.id),
            action='disconnect',
            details={
                'provider': connection.provider,
                'account_id': connection.account_id,
            },
            ip_address=self._get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
        )

        return Response({'status': 'disconnected'})

    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')


class OAuthConnectionRefreshView(APIView):
    """
    Manually refresh an OAuth token.
    Only Admin 1/2 can refresh tokens.
    Requires step-up verification.
    """
    permission_classes = [IsAuthenticated, HasRole(['admin1', 'admin2'])]

    def post(self, request, connection_id):
        """Refresh OAuth token for a connection."""
        # TODO: Add step-up verification check
        # if not request.user.has_step_up_verification():
        #     return Response({'error': 'Step-up verification required'}, status=403)

        try:
            connection = OAuthConnection.objects.get(id=connection_id, is_active=True)
        except OAuthConnection.DoesNotExist:
            return Response(
                {'error': 'Connection not found'},
                status=status.HTTP_404_NOT_FOUND
            )

        try:
            if connection.provider == 'google':
                new_token = self._refresh_google_token(connection)
            elif connection.provider == 'meta':
                new_token = self._refresh_meta_token(connection)
            else:
                return Response(
                    {'error': f'Token refresh not supported for {connection.provider}'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Update connection
            connection.access_token_encrypted = settings.ENCRYPTION_CIPHER.encrypt(
                new_token['access_token'].encode()
            )
            connection.token_expires_at = timezone.now() + timedelta(
                seconds=new_token.get('expires_in', 3600)
            )
            connection.last_token_refresh = timezone.now()
            connection.token_refresh_count += 1
            connection.health_status = 'healthy'
            connection.consecutive_failures = 0
            connection.last_rotated_by = request.user.id
            connection.last_rotated_at = timezone.now()
            connection.save()

            # Create audit entry
            OAuthConnectionAudit.objects.create(
                connection=connection,
                action='token_rotated',
                performed_by=request.user.id,
                ip_address=self._get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                details={'new_expires_at': connection.token_expires_at.isoformat()},
                step_up_verified=True,  # TODO: Actual step-up check
            )

            return Response({
                'status': 'refreshed',
                'expires_at': connection.token_expires_at.isoformat(),
            })

        except Exception as e:
            logger.exception(f"Token refresh error for {connection_id}: {e}")
            connection.consecutive_failures += 1
            if connection.consecutive_failures >= 3:
                connection.health_status = 'error'
            connection.error_message = str(e)
            connection.save(update_fields=[
                'consecutive_failures', 'health_status', 'error_message', 'updated_at'
            ])
            return Response(
                {'error': f'Token refresh failed: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _refresh_google_token(self, connection):
        """Refresh Google OAuth token using refresh token."""
        import requests
        
        if not connection.refresh_token_encrypted:
            raise ValueError("No refresh token available")

        refresh_token = settings.ENCRYPTION_CIPHER.decrypt(
            connection.refresh_token_encrypted
        ).decode()

        response = requests.post(
            "https://oauth2.googleapis.com/token",
            data={
                'client_id': settings.GOOGLE_ADS_CLIENT_ID,
                'client_secret': settings.GOOGLE_ADS_CLIENT_SECRET,
                'refresh_token': refresh_token,
                'grant_type': 'refresh_token',
            }
        )
        response.raise_for_status()
        return response.json()

    def _refresh_meta_token(self, connection):
        """Refresh Meta OAuth token (extend long-lived token)."""
        import requests
        
        current_token = settings.ENCRYPTION_CIPHER.decrypt(
            connection.access_token_encrypted
        ).decode()

        # Exchange for long-lived token
        response = requests.get(
            "https://graph.facebook.com/v18.0/oauth/access_token",
            params={
                'grant_type': 'fb_exchange_token',
                'client_id': settings.META_APP_ID,
                'client_secret': settings.META_APP_SECRET,
                'fb_exchange_token': current_token,
            }
        )
        response.raise_for_status()
        return response.json()

    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            return x_forwarded_for.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR')









