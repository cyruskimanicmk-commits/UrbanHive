"""
Management command to create AI integration permissions.
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import Permission
from django.contrib.contenttypes.models import ContentType
from ai_integration.models import AIConfiguration


class Command(BaseCommand):
    """Create AI integration permissions."""
    help = 'Create permissions for AI integration'

    def handle(self, *args, **options):
        """Create permissions."""
        content_type = ContentType.objects.get_for_model(AIConfiguration)

        permissions = [
            ('use_ai', 'Can use AI features'),
            ('use_chatgpt', 'Can use ChatGPT'),
            ('use_claude', 'Can use Claude'),
            ('use_gemini', 'Can use Gemini'),
            ('use_copilot', 'Can use Microsoft Copilot'),
            ('use_matlab', 'Can use MATLAB Copilot'),
            ('use_albert', 'Can use Albert AI'),
            ('execute_workflow', 'Can execute AI workflows'),
            ('create_workflow', 'Can create AI workflows'),
            ('edit_workflow', 'Can edit AI workflows'),
            ('view_workflow', 'Can view AI workflows'),
            ('view_workflow_all', 'Can view all AI workflows'),
            ('view_audit', 'Can view own AI audit logs'),
            ('view_audit_all', 'Can view all AI audit logs'),
            ('manage_audit', 'Can manage AI audit logs'),
            ('manage_config', 'Can manage AI configuration'),
        ]

        created_count = 0
        for codename, name in permissions:
            permission, created = Permission.objects.get_or_create(
                codename=codename,
                name=name,
                content_type=content_type
            )
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'Created permission: {codename}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Permission already exists: {codename}')
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'\nCreated {created_count} new permissions. '
                f'Total permissions: {len(permissions)}'
            )
        )





