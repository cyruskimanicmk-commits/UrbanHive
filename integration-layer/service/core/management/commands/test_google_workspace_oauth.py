"""
Management command to test Google Workspace OAuth flow.
"""
from django.core.management.base import BaseCommand
from django.conf import settings
from django.contrib.auth import get_user_model
from google_auth_oauthlib.flow import Flow
from connectors.google.workspace import GoogleWorkspaceConnector
from core.models.oauth import OAuthToken, OAuthProvider

User = get_user_model()


class Command(BaseCommand):
    help = 'Test Google Workspace OAuth flow'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user-id',
            type=int,
            help='User ID to test with (creates test user if not provided)',
        )
        parser.add_argument(
            '--check-only',
            action='store_true',
            help='Only check if user has valid token',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Testing Google Workspace OAuth...\n'))
        
        # Verify configuration
        required_settings = [
            'GOOGLE_WORKSPACE_CLIENT_ID',
            'GOOGLE_WORKSPACE_CLIENT_SECRET',
            'GOOGLE_WORKSPACE_REDIRECT_URI',
        ]
        
        for setting in required_settings:
            if not hasattr(settings, setting) or not getattr(settings, setting):
                self.stdout.write(self.style.ERROR(f'❌ {setting} is not configured'))
                self.stdout.write('Run: python manage.py verify_google_workspace_config')
                return 1
        
        self.stdout.write(self.style.SUCCESS('✓ Configuration verified\n'))
        
        # Get or create test user
        if options['user_id']:
            try:
                user = User.objects.get(id=options['user_id'])
            except User.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'User with ID {options["user_id"]} not found'))
                return 1
        else:
            # Create test user
            user, created = User.objects.get_or_create(
                email='test@example.com',
                defaults={'username': 'testuser'}
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ Created test user: {user.email}'))
            else:
                self.stdout.write(f'✓ Using existing user: {user.email}')
        
        # Check existing token
        token = OAuthToken.objects.filter(
            provider=OAuthProvider.GOOGLE_WORKSPACE,
            user=user
        ).first()
        
        if options['check_only']:
            if token:
                if token.is_expired:
                    self.stdout.write(self.style.WARNING('⚠ Token exists but is expired'))
                    self.stdout.write('Run without --check-only to refresh')
                else:
                    self.stdout.write(self.style.SUCCESS('✓ Valid token found'))
                    self.stdout.write(f'  Expires at: {token.expires_at}')
            else:
                self.stdout.write(self.style.WARNING('⚠ No token found'))
                self.stdout.write('Run without --check-only to initiate OAuth flow')
            return 0
        
        if token and not token.is_expired:
            self.stdout.write(self.style.SUCCESS('✓ Valid token already exists'))
            self.stdout.write(f'  Token ID: {token.id}')
            self.stdout.write(f'  Expires at: {token.expires_at}')
            
            # Test connector
            self.stdout.write('\nTesting connector...')
            try:
                connector = GoogleWorkspaceConnector(user_id=str(user.id))
                if connector.credentials:
                    self.stdout.write(self.style.SUCCESS('✓ Connector initialized successfully'))
                    
                    # Test a simple operation
                    self.stdout.write('\nTesting Gmail API access...')
                    messages = connector.get_messages(max_results=1)
                    self.stdout.write(self.style.SUCCESS(f'✓ Successfully retrieved {len(messages)} message(s)'))
                else:
                    self.stdout.write(self.style.ERROR('❌ Failed to initialize connector'))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f'❌ Error: {e}'))
            return 0
        
        # Initiate OAuth flow
        self.stdout.write('\n' + '='*50)
        self.stdout.write('OAuth Flow Instructions')
        self.stdout.write('='*50)
        self.stdout.write('\nTo complete OAuth flow:')
        self.stdout.write('1. Visit the authorization URL below')
        self.stdout.write('2. Sign in with your Google account')
        self.stdout.write('3. Grant the requested permissions')
        self.stdout.write('4. Copy the authorization code from the redirect URL')
        self.stdout.write('5. Run: python manage.py test_google_workspace_oauth --user-id={} --code=CODE\n'.format(user.id))
        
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
                prompt='consent'
            )
            
            self.stdout.write(self.style.SUCCESS('\nAuthorization URL:'))
            self.stdout.write(authorization_url)
            self.stdout.write(f'\nState: {state}')
            self.stdout.write('\nNote: For automated testing, use the API endpoint:')
            self.stdout.write('GET /api/v1/google/oauth/initiate/')
            
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'❌ Error creating OAuth flow: {e}'))
            return 1
        
        return 0





