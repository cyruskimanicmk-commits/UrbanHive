"""
Test script for Google Workspace integration.
Run this after completing OAuth setup.
"""
import os
import sys
import django

# Add the integration_layer to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'integration_layer'))

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth import get_user_model
from connectors.google.workspace import GoogleWorkspaceConnector
from core.models.oauth import OAuthToken, OAuthProvider
from datetime import datetime, timedelta

User = get_user_model()


def test_oauth_connection():
    """Test if OAuth token exists and is valid."""
    print("=" * 60)
    print("Testing OAuth Connection")
    print("=" * 60)
    
    # Get first user with Google Workspace token
    token = OAuthToken.objects.filter(
        provider=OAuthProvider.GOOGLE_WORKSPACE
    ).first()
    
    if not token:
        print("❌ No OAuth token found. Please complete OAuth flow first.")
        print("\nTo initiate OAuth flow:")
        print("1. GET /api/v1/google/oauth/initiate/")
        print("2. Visit the authorization URL")
        print("3. Complete OAuth flow")
        return False
    
    print(f"✓ Token found for user: {token.user.email if token.user else 'System'}")
    print(f"  Token ID: {token.id}")
    print(f"  Expires at: {token.expires_at}")
    print(f"  Is expired: {token.is_expired}")
    
    # Test connector
    user_id = str(token.user.id) if token.user else None
    if not user_id:
        print("❌ Token has no associated user")
        return False
    
    try:
        connector = GoogleWorkspaceConnector(user_id=user_id)
        if connector.credentials:
            print("✓ Connector initialized successfully")
            return True
        else:
            print("❌ Failed to initialize connector")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_gmail():
    """Test Gmail API."""
    print("\n" + "=" * 60)
    print("Testing Gmail API")
    print("=" * 60)
    
    token = OAuthToken.objects.filter(
        provider=OAuthProvider.GOOGLE_WORKSPACE
    ).first()
    
    if not token:
        print("❌ No OAuth token found")
        return False
    
    try:
        connector = GoogleWorkspaceConnector(user_id=str(token.user.id))
        messages = connector.get_messages(max_results=5)
        print(f"✓ Successfully retrieved {len(messages)} messages")
        if messages:
            print(f"  First message snippet: {messages[0].get('snippet', 'N/A')[:50]}...")
        return True
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_calendar():
    """Test Calendar API."""
    print("\n" + "=" * 60)
    print("Testing Calendar API")
    print("=" * 60)
    
    token = OAuthToken.objects.filter(
        provider=OAuthProvider.GOOGLE_WORKSPACE
    ).first()
    
    if not token:
        print("❌ No OAuth token found")
        return False
    
    try:
        connector = GoogleWorkspaceConnector(user_id=str(token.user.id))
        events = connector.get_events(
            time_min=datetime.now(),
            time_max=datetime.now() + timedelta(days=7)
        )
        print(f"✓ Successfully retrieved {len(events)} events")
        if events:
            print(f"  Next event: {events[0].get('summary', 'N/A')}")
        return True
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_drive():
    """Test Drive API."""
    print("\n" + "=" * 60)
    print("Testing Drive API")
    print("=" * 60)
    
    token = OAuthToken.objects.filter(
        provider=OAuthProvider.GOOGLE_WORKSPACE
    ).first()
    
    if not token:
        print("❌ No OAuth token found")
        return False
    
    try:
        connector = GoogleWorkspaceConnector(user_id=str(token.user.id))
        files = connector.list_files()
        print(f"✓ Successfully retrieved {len(files)} files")
        if files:
            print(f"  First file: {files[0].get('name', 'N/A')}")
        return True
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_docs():
    """Test Docs API."""
    print("\n" + "=" * 60)
    print("Testing Docs API")
    print("=" * 60)
    
    token = OAuthToken.objects.filter(
        provider=OAuthProvider.GOOGLE_WORKSPACE
    ).first()
    
    if not token:
        print("❌ No OAuth token found")
        return False
    
    try:
        connector = GoogleWorkspaceConnector(user_id=str(token.user.id))
        result = connector.create_document(
            title=f"Test Document - {datetime.now().strftime('%Y%m%d%H%M%S')}"
        )
        if result.get('success'):
            print(f"✓ Successfully created document: {result.get('document_id')}")
            return True
        else:
            print(f"❌ Error: {result.get('error')}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("Google Workspace Integration Test Suite")
    print("=" * 60)
    print()
    
    results = {}
    
    # Test OAuth connection
    results['oauth'] = test_oauth_connection()
    
    if not results['oauth']:
        print("\n⚠ OAuth connection failed. Please complete OAuth flow first.")
        return
    
    # Test APIs
    results['gmail'] = test_gmail()
    results['calendar'] = test_calendar()
    results['drive'] = test_drive()
    results['docs'] = test_docs()
    
    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    success_count = sum(1 for v in results.values() if v)
    total_count = len(results)
    
    for test_name, result in results.items():
        status = "✓ PASS" if result else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\nTotal: {success_count}/{total_count} tests passed")
    
    if success_count == total_count:
        print("\n🎉 All tests passed!")
        return 0
    else:
        print("\n⚠ Some tests failed. Check the errors above.")
        return 1


if __name__ == '__main__':
    sys.exit(main())















