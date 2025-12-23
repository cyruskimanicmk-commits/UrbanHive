"""Management command to set up marketing permissions and roles."""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

from marketing.models import (
    MarketingJob, MarketingAssetRegistry, MetaTokenRegistry,
    MarketingAuditEvent, ConversionUploadBatch
)


class Command(BaseCommand):
    """Set up marketing permissions and roles."""

    help = 'Set up marketing permissions and roles'

    def handle(self, *args, **options):
        """Execute command."""
        self.stdout.write('Setting up marketing permissions and roles...')

        # Create permissions for marketing models
        content_types = [
            ContentType.objects.get_for_model(MarketingJob),
            ContentType.objects.get_for_model(MarketingAssetRegistry),
            ContentType.objects.get_for_model(MetaTokenRegistry),
            ContentType.objects.get_for_model(MarketingAuditEvent),
            ContentType.objects.get_for_model(ConversionUploadBatch),
        ]

        # Define marketing permissions
        marketing_permissions = [
            # MarketingJob permissions
            ('add_marketingjob', 'Can add marketing job'),
            ('change_marketingjob', 'Can change marketing job'),
            ('delete_marketingjob', 'Can delete marketing job'),
            ('view_marketingjob', 'Can view marketing job'),
            ('approve_marketingjob', 'Can approve marketing job'),
            ('execute_marketingjob', 'Can execute marketing job'),

            # MarketingAsset permissions
            ('add_marketingassetregistry', 'Can add marketing asset registry'),
            ('change_marketingassetregistry', 'Can change marketing asset registry'),
            ('delete_marketingassetregistry', 'Can delete marketing asset registry'),
            ('view_marketingassetregistry', 'Can view marketing asset registry'),
            ('connect_asset', 'Can connect Meta assets'),

            # MetaToken permissions
            ('add_metatokenregistry', 'Can add Meta token registry'),
            ('change_metatokenregistry', 'Can change Meta token registry'),
            ('delete_metatokenregistry', 'Can delete Meta token registry'),
            ('view_metatokenregistry', 'Can view Meta token registry'),
            ('validate_token', 'Can validate tokens'),
            ('rotate_token', 'Can rotate tokens'),
            ('revoke_token', 'Can revoke tokens'),

            # Audit permissions
            ('view_marketingauditevent', 'Can view marketing audit events'),

            # Conversion permissions
            ('add_conversionuploadbatch', 'Can add conversion upload batch'),
            ('change_conversionuploadbatch', 'Can change conversion upload batch'),
            ('delete_conversionuploadbatch', 'Can delete conversion upload batch'),
            ('view_conversionuploadbatch', 'Can view conversion upload batch'),
            ('upload_conversions', 'Can upload conversions'),
        ]

        # Create permissions
        for codename, name in marketing_permissions:
            for content_type in content_types:
                permission, created = Permission.objects.get_or_create(
                    codename=codename,
                    content_type=content_type,
                    defaults={'name': name}
                )
                if created:
                    self.stdout.write(f'Created permission: {codename}')

        # Define roles and their permissions
        roles = {
            'ContentCreator': [
                'add_marketingjob', 'change_marketingjob', 'view_marketingjob',
                'view_marketingassetregistry', 'view_metatokenregistry',
                'view_marketingauditevent'
            ],
            'Reviewer': [
                'view_marketingjob', 'approve_marketingjob',
                'view_marketingassetregistry', 'view_metatokenregistry',
                'view_marketingauditevent'
            ],
            'Publisher': [
                'view_marketingjob', 'execute_marketingjob',
                'view_marketingassetregistry', 'view_metatokenregistry',
                'view_marketingauditevent'
            ],
            'Optimizer': [
                'view_marketingjob', 'change_marketingjob', 'execute_marketingjob',
                'view_marketingassetregistry', 'view_metatokenregistry',
                'view_marketingauditevent'
            ],
            'Analyst': [
                'view_marketingjob', 'view_marketingassetregistry',
                'view_metatokenregistry', 'view_marketingauditevent',
                'view_conversionuploadbatch'
            ],
            'MarketingAdmin': [
                'add_marketingjob', 'change_marketingjob', 'delete_marketingjob', 'view_marketingjob',
                'approve_marketingjob', 'execute_marketingjob',
                'add_marketingassetregistry', 'change_marketingassetregistry', 'delete_marketingassetregistry', 'view_marketingassetregistry',
                'connect_asset',
                'add_metatokenregistry', 'change_metatokenregistry', 'delete_metatokenregistry', 'view_metatokenregistry',
                'validate_token', 'rotate_token', 'revoke_token',
                'view_marketingauditevent',
                'add_conversionuploadbatch', 'change_conversionuploadbatch', 'delete_conversionuploadbatch', 'view_conversionuploadbatch',
                'upload_conversions'
            ]
        }

        # Create roles and assign permissions
        for role_name, permission_codenames in roles.items():
            group, created = Group.objects.get_or_create(name=role_name)
            if created:
                self.stdout.write(f'Created role: {role_name}')

            # Get permissions for this role
            permissions = []
            for codename in permission_codenames:
                for content_type in content_types:
                    try:
                        perm = Permission.objects.get(
                            codename=codename,
                            content_type=content_type
                        )
                        permissions.append(perm)
                    except Permission.DoesNotExist:
                        pass

            # Assign permissions to group
            group.permissions.set(permissions)
            group.save()
            self.stdout.write(f'Assigned {len(permissions)} permissions to {role_name}')

        self.stdout.write(self.style.SUCCESS('Marketing permissions and roles setup complete!'))

        # Print summary
        total_permissions = Permission.objects.filter(
            content_type__in=content_types
        ).count()
        total_roles = Group.objects.filter(
            name__in=roles.keys()
        ).count()

        self.stdout.write(f'Created {total_permissions} permissions across {len(content_types)} content types')
        self.stdout.write(f'Created {total_roles} roles')
