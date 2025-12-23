"""
Management command to verify Google Workspace configuration.
"""
from django.core.management.base import BaseCommand
from django.conf import settings
import os


class Command(BaseCommand):
    help = 'Verify Google Workspace OAuth configuration'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Verifying Google Workspace Configuration...\n'))
        
        errors = []
        warnings = []
        
        # Check required settings
        required_settings = [
            'GOOGLE_WORKSPACE_CLIENT_ID',
            'GOOGLE_WORKSPACE_CLIENT_SECRET',
            'GOOGLE_WORKSPACE_REDIRECT_URI',
        ]
        
        for setting in required_settings:
            value = getattr(settings, setting, None)
            if not value:
                errors.append(f"Missing: {setting}")
            else:
                # Mask sensitive values
                if 'SECRET' in setting:
                    display_value = f"{value[:4]}...{value[-4:]}" if len(value) > 8 else "***"
                else:
                    display_value = value
                self.stdout.write(f"✓ {setting}: {display_value}")
        
        # Check optional settings
        optional_settings = ['GOOGLE_WORKSPACE_PROJECT_ID']
        for setting in optional_settings:
            value = getattr(settings, setting, None)
            if not value:
                warnings.append(f"Optional setting not set: {setting}")
            else:
                self.stdout.write(f"✓ {setting}: {value}")
        
        # Check redirect URI format
        redirect_uri = getattr(settings, 'GOOGLE_WORKSPACE_REDIRECT_URI', None)
        if redirect_uri:
            if not redirect_uri.startswith(('http://', 'https://')):
                errors.append("GOOGLE_WORKSPACE_REDIRECT_URI must start with http:// or https://")
            if not redirect_uri.endswith('/'):
                warnings.append("GOOGLE_WORKSPACE_REDIRECT_URI should end with /")
        
        # Check client ID format
        client_id = getattr(settings, 'GOOGLE_WORKSPACE_CLIENT_ID', None)
        if client_id and not client_id.endswith('.apps.googleusercontent.com'):
            warnings.append("GOOGLE_WORKSPACE_CLIENT_ID should end with .apps.googleusercontent.com")
        
        # Summary
        self.stdout.write('\n' + '='*50)
        if errors:
            self.stdout.write(self.style.ERROR(f'\n❌ Found {len(errors)} error(s):'))
            for error in errors:
                self.stdout.write(self.style.ERROR(f'  - {error}'))
        else:
            self.stdout.write(self.style.SUCCESS('\n✓ All required settings are configured'))
        
        if warnings:
            self.stdout.write(self.style.WARNING(f'\n⚠ Found {len(warnings)} warning(s):'))
            for warning in warnings:
                self.stdout.write(self.style.WARNING(f'  - {warning}'))
        
        # Next steps
        self.stdout.write('\n' + '='*50)
        self.stdout.write('\nNext steps:')
        self.stdout.write('1. Enable Google Workspace APIs in Google Cloud Console')
        self.stdout.write('2. Configure OAuth consent screen')
        self.stdout.write('3. Test OAuth flow: python manage.py test_google_workspace_oauth')
        
        if errors:
            return 1
        return 0





