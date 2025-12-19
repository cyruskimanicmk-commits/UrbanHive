"""
Setup script for AI Integration module.
Run this after activating your virtual environment.
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'marketing_site.settings')
django.setup()

from django.core.management import call_command
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from ai_integration.models import AIConfiguration, AIProvider


def setup_ai_integration():
    """Set up AI integration module."""
    print("=" * 60)
    print("Setting up AI Integration for UrbanHive")
    print("=" * 60)
    
    # 1. Run migrations
    print("\n1. Running migrations...")
    try:
        call_command('makemigrations', 'ai_integration', verbosity=1)
        call_command('migrate', 'ai_integration', verbosity=1)
        print("✓ Migrations completed successfully")
    except Exception as e:
        print(f"✗ Migration error: {e}")
        return False
    
    # 2. Create permissions
    print("\n2. Creating permissions...")
    try:
        call_command('create_ai_permissions', verbosity=1)
        print("✓ Permissions created successfully")
    except Exception as e:
        print(f"✗ Permission creation error: {e}")
        return False
    
    # 3. Create user groups
    print("\n3. Creating user groups...")
    try:
        content_type = ContentType.objects.get_for_model(AIConfiguration)
        
        # AI Admin - Full access
        ai_admin_group, created = Group.objects.get_or_create(name='AI Admin')
        if created:
            ai_admin_group.permissions.set(
                Permission.objects.filter(
                    content_type=content_type,
                    codename__startswith='ai_'
                ) | Permission.objects.filter(
                    content_type=content_type,
                    codename__in=['use_ai', 'use_chatgpt', 'use_claude', 'use_gemini',
                                 'use_copilot', 'use_matlab', 'use_albert']
                )
            )
            print("✓ Created 'AI Admin' group")
        else:
            print("  'AI Admin' group already exists")
        
        # AI Power User - Can use all AI features
        ai_power_user_group, created = Group.objects.get_or_create(name='AI Power User')
        if created:
            ai_power_user_group.permissions.set(
                Permission.objects.filter(
                    content_type=content_type,
                    codename__in=[
                        'use_ai', 'use_chatgpt', 'use_claude', 'use_gemini',
                        'use_copilot', 'use_matlab', 'use_albert',
                        'execute_workflow', 'create_workflow', 'view_workflow', 'view_audit'
                    ]
                )
            )
            print("✓ Created 'AI Power User' group")
        else:
            print("  'AI Power User' group already exists")
        
        # AI Standard User - Limited access
        ai_standard_user_group, created = Group.objects.get_or_create(name='AI Standard User')
        if created:
            ai_standard_user_group.permissions.set(
                Permission.objects.filter(
                    content_type=content_type,
                    codename__in=['use_ai', 'execute_workflow', 'view_workflow', 'view_audit']
                )
            )
            print("✓ Created 'AI Standard User' group")
        else:
            print("  'AI Standard User' group already exists")
        
        # AI Viewer - Read-only access
        ai_viewer_group, created = Group.objects.get_or_create(name='AI Viewer')
        if created:
            ai_viewer_group.permissions.set(
                Permission.objects.filter(
                    content_type=content_type,
                    codename__in=['view_workflow', 'view_audit']
                )
            )
            print("✓ Created 'AI Viewer' group")
        else:
            print("  'AI Viewer' group already exists")
        
        print("✓ User groups created successfully")
    except Exception as e:
        print(f"✗ Group creation error: {e}")
        return False
    
    # 4. Create placeholder configurations (disabled by default)
    print("\n4. Creating placeholder configurations...")
    try:
        providers = [
            (AIProvider.OPENAI, 'OpenAI (ChatGPT)', 'gpt-3.5-turbo'),
            (AIProvider.ANTHROPIC, 'Anthropic (Claude)', 'claude-3-sonnet-20240229'),
            (AIProvider.GOOGLE, 'Google (Gemini)', 'gemini-pro'),
            (AIProvider.MICROSOFT, 'Microsoft (Copilot)', 'gpt-4'),
            (AIProvider.MATLAB, 'MathWorks (MATLAB Copilot)', 'matlab-copilot-standard'),
            (AIProvider.ALBERT, 'Albert AI', 'albert-property-analyst'),
        ]
        
        for provider, name, default_model in providers:
            config, created = AIConfiguration.objects.get_or_create(
                provider=provider,
                defaults={
                    'enabled': False,  # Disabled until API keys are added
                    'default_model': default_model,
                    'max_tokens': 2000,
                    'temperature': 0.7,
                    'rate_limit_per_minute': 60,
                    'rate_limit_per_day': 10000,
                }
            )
            if created:
                print(f"✓ Created placeholder for {name}")
            else:
                print(f"  {name} configuration already exists")
        
        print("✓ Placeholder configurations created")
        print("  Note: Add API keys in Django admin to enable providers")
    except Exception as e:
        print(f"✗ Configuration creation error: {e}")
        return False
    
    print("\n" + "=" * 60)
    print("Setup completed successfully!")
    print("=" * 60)
    print("\nNext steps:")
    print("1. Add API keys in Django admin: /admin/ai_integration/aiconfiguration/")
    print("2. Assign users to groups: /admin/auth/group/")
    print("3. Grant user consent for AI operations")
    print("4. Test the integration using the API endpoints")
    print("\nDocumentation:")
    print("- Setup Guide: AI_INTEGRATION_SETUP.md")
    print("- Architecture: AI_ECOSYSTEM_ARCHITECTURE.md")
    print("- API Docs: /api/v1/ai/ (when server is running)")
    
    return True


if __name__ == '__main__':
    try:
        success = setup_ai_integration()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ Setup failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

