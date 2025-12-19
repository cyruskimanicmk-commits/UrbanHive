"""
Test script for AI Integration.
Run this after setup to verify the integration is working.
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'marketing_site.settings')
django.setup()

from django.contrib.auth import get_user_model
from django.utils import timezone
from datetime import timedelta
from ai_integration.models import (
    AIConfiguration, AIConsent, AIWorkflow, AIProvider, AIConsentType
)
from ai_integration.gateway import AIGateway
from ai_integration.workflows import WorkflowEngine

User = get_user_model()


def test_ai_integration():
    """Test AI integration functionality."""
    print("=" * 60)
    print("Testing AI Integration")
    print("=" * 60)
    
    # Get or create test user
    try:
        user = User.objects.filter(is_superuser=True).first()
        if not user:
            print("✗ No superuser found. Please create one first.")
            return False
        print(f"✓ Using test user: {user.email}")
    except Exception as e:
        print(f"✗ Error getting user: {e}")
        return False
    
    # Test 1: Check configurations
    print("\n1. Checking AI configurations...")
    configs = AIConfiguration.objects.all()
    enabled_configs = configs.filter(enabled=True)
    print(f"  Total configurations: {configs.count()}")
    print(f"  Enabled configurations: {enabled_configs.count()}")
    
    if enabled_configs.count() == 0:
        print("  ⚠ No AI providers are enabled. Add API keys in Django admin.")
    else:
        for config in enabled_configs:
            print(f"  ✓ {config.get_provider_display()} is enabled")
    
    # Test 2: Check permissions
    print("\n2. Checking permissions...")
    from django.contrib.auth.models import Permission
    from django.contrib.contenttypes.models import ContentType
    from ai_integration.models import AIConfiguration
    
    content_type = ContentType.objects.get_for_model(AIConfiguration)
    ai_permissions = Permission.objects.filter(content_type=content_type)
    print(f"  Total AI permissions: {ai_permissions.count()}")
    
    user_permissions = user.user_permissions.filter(content_type=content_type)
    user_groups_permissions = Permission.objects.filter(
        group__user=user,
        content_type=content_type
    )
    all_user_permissions = (user_permissions | user_groups_permissions).distinct()
    print(f"  User has {all_user_permissions.count()} AI permissions")
    
    # Test 3: Check consent
    print("\n3. Checking consent...")
    consents = AIConsent.objects.filter(user=user)
    active_consents = [c for c in consents if c.is_active()]
    print(f"  Total consents: {consents.count()}")
    print(f"  Active consents: {len(active_consents)}")
    
    if len(active_consents) == 0:
        print("  ⚠ No active consents. Granting test consent...")
        consent = AIConsent.objects.create(
            user=user,
            consent_type=AIConsentType.AI_PROCESSING,
            status='granted',
            granted_at=timezone.now(),
            expires_at=timezone.now() + timedelta(days=365)
        )
        print(f"  ✓ Created consent: {consent.get_consent_type_display()}")
    
    # Test 4: Check workflows
    print("\n4. Checking workflows...")
    workflows = AIWorkflow.objects.filter(enabled=True)
    print(f"  Enabled workflows: {workflows.count()}")
    for workflow in workflows[:5]:  # Show first 5
        print(f"  - {workflow.name} ({workflow.get_provider_display()})")
    
    # Test 5: Test gateway initialization
    print("\n5. Testing AI Gateway...")
    try:
        gateway = AIGateway(user)
        print("  ✓ AI Gateway initialized successfully")
    except Exception as e:
        print(f"  ✗ Gateway initialization failed: {e}")
        return False
    
    # Test 6: Test workflow engine
    print("\n6. Testing Workflow Engine...")
    try:
        engine = WorkflowEngine(user)
        print("  ✓ Workflow Engine initialized successfully")
    except Exception as e:
        print(f"  ✗ Workflow Engine initialization failed: {e}")
        return False
    
    # Test 7: Test API endpoints (if server is running)
    print("\n7. Testing API endpoints...")
    print("  Note: This requires the Django server to be running")
    print("  Test endpoints:")
    print("    - GET /api/v1/ai/consent/")
    print("    - GET /api/v1/ai/workflows/")
    print("    - GET /api/v1/ai/audit/")
    
    print("\n" + "=" * 60)
    print("Testing completed!")
    print("=" * 60)
    print("\nTo test actual AI calls:")
    print("1. Ensure at least one AI provider is configured with API key")
    print("2. Grant necessary consents")
    print("3. Use the API or Python SDK to make requests")
    print("\nExample Python usage:")
    print("  from ai_integration.gateway import AIGateway")
    print("  gateway = AIGateway(user)")
    print("  result = gateway.chat(provider='openai', messages=[...])")
    
    return True


if __name__ == '__main__':
    try:
        success = test_ai_integration()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ Testing failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

