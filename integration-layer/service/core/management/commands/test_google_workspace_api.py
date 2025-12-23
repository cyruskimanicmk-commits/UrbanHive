"""
Management command to test Google Workspace API endpoints.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from connectors.google.workspace import GoogleWorkspaceConnector
from core.models.oauth import OAuthToken, OAuthProvider
from datetime import datetime, timedelta

User = get_user_model()


class Command(BaseCommand):
    help = 'Test Google Workspace API endpoints'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user-id',
            type=int,
            required=True,
            help='User ID to test with',
        )
        parser.add_argument(
            '--service',
            type=str,
            choices=['gmail', 'calendar', 'drive', 'docs', 'sheets', 'all'],
            default='all',
            help='Service to test',
        )

    def handle(self, *args, **options):
        user_id = options['user_id']
        service = options['service']
        
        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            self.stdout.write(self.style.ERROR(f'User with ID {user_id} not found'))
            return 1
        
        # Check token
        token = OAuthToken.objects.filter(
            provider=OAuthProvider.GOOGLE_WORKSPACE,
            user=user
        ).first()
        
        if not token:
            self.stdout.write(self.style.ERROR('No OAuth token found. Run OAuth flow first.'))
            return 1
        
        if token.is_expired:
            self.stdout.write(self.style.WARNING('Token is expired. Attempting refresh...'))
        
        self.stdout.write(self.style.SUCCESS(f'Testing Google Workspace API for user: {user.email}\n'))
        
        try:
            connector = GoogleWorkspaceConnector(user_id=str(user.id))
            if not connector.credentials:
                self.stdout.write(self.style.ERROR('Failed to initialize connector. Check token.'))
                return 1
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Error initializing connector: {e}'))
            return 1
        
        results = {}
        
        # Test Gmail
        if service in ['gmail', 'all']:
            self.stdout.write('Testing Gmail API...')
            try:
                messages = connector.get_messages(max_results=5)
                results['gmail'] = {'success': True, 'messages_count': len(messages)}
                self.stdout.write(self.style.SUCCESS(f'✓ Retrieved {len(messages)} messages'))
            except Exception as e:
                results['gmail'] = {'success': False, 'error': str(e)}
                self.stdout.write(self.style.ERROR(f'❌ Error: {e}'))
        
        # Test Calendar
        if service in ['calendar', 'all']:
            self.stdout.write('\nTesting Calendar API...')
            try:
                events = connector.get_events(
                    time_min=datetime.now(),
                    time_max=datetime.now() + timedelta(days=7)
                )
                results['calendar'] = {'success': True, 'events_count': len(events)}
                self.stdout.write(self.style.SUCCESS(f'✓ Retrieved {len(events)} events'))
            except Exception as e:
                results['calendar'] = {'success': False, 'error': str(e)}
                self.stdout.write(self.style.ERROR(f'❌ Error: {e}'))
        
        # Test Drive
        if service in ['drive', 'all']:
            self.stdout.write('\nTesting Drive API...')
            try:
                files = connector.list_files()
                results['drive'] = {'success': True, 'files_count': len(files)}
                self.stdout.write(self.style.SUCCESS(f'✓ Retrieved {len(files)} files'))
            except Exception as e:
                results['drive'] = {'success': False, 'error': str(e)}
                self.stdout.write(self.style.ERROR(f'❌ Error: {e}'))
        
        # Test Docs
        if service in ['docs', 'all']:
            self.stdout.write('\nTesting Docs API...')
            try:
                result = connector.create_document(title='Test Document - ' + datetime.now().strftime('%Y%m%d%H%M%S'))
                if result.get('success'):
                    results['docs'] = {'success': True, 'document_id': result.get('document_id')}
                    self.stdout.write(self.style.SUCCESS(f'✓ Created document: {result.get("document_id")}'))
                else:
                    results['docs'] = {'success': False, 'error': result.get('error')}
                    self.stdout.write(self.style.ERROR(f'❌ Error: {result.get("error")}'))
            except Exception as e:
                results['docs'] = {'success': False, 'error': str(e)}
                self.stdout.write(self.style.ERROR(f'❌ Error: {e}'))
        
        # Test Sheets
        if service in ['sheets', 'all']:
            self.stdout.write('\nTesting Sheets API...')
            try:
                result = connector.create_spreadsheet(title='Test Sheet - ' + datetime.now().strftime('%Y%m%d%H%M%S'))
                if result.get('success'):
                    results['sheets'] = {'success': True, 'spreadsheet_id': result.get('spreadsheet_id')}
                    self.stdout.write(self.style.SUCCESS(f'✓ Created spreadsheet: {result.get("spreadsheet_id")}'))
                else:
                    results['sheets'] = {'success': False, 'error': result.get('error')}
                    self.stdout.write(self.style.ERROR(f'❌ Error: {result.get("error")}'))
            except Exception as e:
                results['sheets'] = {'success': False, 'error': str(e)}
                self.stdout.write(self.style.ERROR(f'❌ Error: {e}'))
        
        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write('Test Summary')
        self.stdout.write('='*50)
        
        success_count = sum(1 for r in results.values() if r.get('success'))
        total_count = len(results)
        
        for service_name, result in results.items():
            if result.get('success'):
                self.stdout.write(self.style.SUCCESS(f'✓ {service_name}: Success'))
            else:
                self.stdout.write(self.style.ERROR(f'❌ {service_name}: {result.get("error", "Unknown error")}'))
        
        self.stdout.write(f'\nTotal: {success_count}/{total_count} tests passed')
        
        if success_count == total_count:
            return 0
        else:
            return 1





