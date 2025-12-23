"""
Django management command to test Microsoft 365 OAuth integration.
"""
from django.core.management.base import BaseCommand
from django.conf import settings
from connectors.microsoft.graph_api import MicrosoftGraphAPIConnector
from core.models.oauth import OAuthToken, OAuthProvider


class Command(BaseCommand):
    help = 'Test Microsoft 365 OAuth integration and Graph API connectivity'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user-id',
            type=str,
            help='User ID to test with (optional)',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('\n' + '=' * 60))
        self.stdout.write(self.style.SUCCESS('  Microsoft 365 OAuth Integration Test'))
        self.stdout.write(self.style.SUCCESS('=' * 60 + '\n'))

        # Check configuration
        self.stdout.write('Checking configuration...')
        client_id = getattr(settings, 'MICROSOFT_365_CLIENT_ID', None)
        client_secret = getattr(settings, 'MICROSOFT_365_CLIENT_SECRET', None)
        redirect_uri = getattr(settings, 'MICROSOFT_365_REDIRECT_URI', None)

        if not client_id:
            self.stdout.write(self.style.ERROR('❌ MICROSOFT_365_CLIENT_ID not set'))
            return
        else:
            self.stdout.write(self.style.SUCCESS(f'✅ MICROSOFT_365_CLIENT_ID: {client_id[:20]}...'))

        if not client_secret:
            self.stdout.write(self.style.ERROR('❌ MICROSOFT_365_CLIENT_SECRET not set'))
            return
        else:
            self.stdout.write(self.style.SUCCESS(f'✅ MICROSOFT_365_CLIENT_SECRET: {client_secret[:10]}...'))

        if not redirect_uri:
            self.stdout.write(self.style.ERROR('❌ MICROSOFT_365_REDIRECT_URI not set'))
            return
        else:
            self.stdout.write(self.style.SUCCESS(f'✅ MICROSOFT_365_REDIRECT_URI: {redirect_uri}'))

        # Check for OAuth tokens
        self.stdout.write('\nChecking for OAuth tokens...')
        user_id = options.get('user_id')
        
        if user_id:
            token = OAuthToken.objects.filter(
                provider=OAuthProvider.MICROSOFT_365,
                user_id=user_id
            ).first()
        else:
            token = OAuthToken.objects.filter(
                provider=OAuthProvider.MICROSOFT_365
            ).first()

        if not token:
            self.stdout.write(self.style.WARNING('⚠️  No OAuth token found'))
            self.stdout.write('\nTo get a token:')
            self.stdout.write('  1. Start Django server: python manage.py runserver')
            self.stdout.write('  2. Make authenticated request to: GET /api/v1/microsoft365/oauth/initiate/')
            self.stdout.write('  3. Follow the OAuth flow')
            return

        self.stdout.write(self.style.SUCCESS(f'✅ Found OAuth token (ID: {token.id})'))
        self.stdout.write(f'   Expires at: {token.expires_at}')
        self.stdout.write(f'   Is expired: {token.is_expired}')

        # Test Graph API connection
        self.stdout.write('\nTesting Microsoft Graph API connection...')
        try:
            connector = MicrosoftGraphAPIConnector(user_id=user_id)
            user_info = connector.get_user_info()
            
            if user_info:
                self.stdout.write(self.style.SUCCESS('✅ Graph API connection successful!'))
                self.stdout.write(f'   Display Name: {user_info.get("displayName", "N/A")}')
                self.stdout.write(f'   Email: {user_info.get("mail", user_info.get("userPrincipalName", "N/A"))}')
                self.stdout.write(f'   ID: {user_info.get("id", "N/A")}')
            else:
                self.stdout.write(self.style.ERROR('❌ Failed to get user info'))
        except ValueError as e:
            self.stdout.write(self.style.ERROR(f'❌ Token error: {e}'))
            self.stdout.write('   Token may be expired. Please re-authenticate.')
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ API call failed: {e}'))

        self.stdout.write('\n' + '=' * 60)
        self.stdout.write(self.style.SUCCESS('Test Complete!'))
        self.stdout.write('=' * 60 + '\n')





