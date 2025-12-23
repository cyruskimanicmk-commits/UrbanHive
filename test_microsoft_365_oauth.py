"""
Test Microsoft 365 OAuth Integration
Verifies OAuth configuration and tests the authentication flow.
"""
import os
import sys
import requests
from pathlib import Path
from urllib.parse import urlparse, parse_qs

# Add integration_layer to path if needed
sys.path.insert(0, str(Path(__file__).parent / "integration_layer"))

def print_header(text):
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60 + "\n")

def load_env_config():
    """Load configuration from .env file."""
    env_files = [
        Path(".env"),
        Path("integration_layer/.env"),
    ]
    
    config = {}
    for env_file in env_files:
        if env_file.exists():
            with open(env_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line.startswith('MICROSOFT_365_') and '=' in line:
                        key, value = line.split('=', 1)
                        config[key] = value.strip('"\'')
            break
    
    return config

def test_configuration():
    """Test if configuration is set up correctly."""
    print_header("Testing Microsoft 365 OAuth Configuration")
    
    config = load_env_config()
    
    required_keys = [
        'MICROSOFT_365_CLIENT_ID',
        'MICROSOFT_365_CLIENT_SECRET',
        'MICROSOFT_365_REDIRECT_URI',
    ]
    
    print("Checking configuration...")
    missing_keys = []
    for key in required_keys:
        if key in config and config[key]:
            print(f"  ✅ {key}: {config[key][:30]}...")
        else:
            print(f"  ❌ {key}: Not set")
            missing_keys.append(key)
    
    if missing_keys:
        print(f"\n⚠️  Missing required configuration: {', '.join(missing_keys)}")
        print("   Run: python setup_microsoft_365.py")
        return False
    
    print("\n✅ All required configuration is set!")
    return True

def test_oauth_url_generation():
    """Test OAuth URL generation."""
    print_header("Testing OAuth URL Generation")
    
    config = load_env_config()
    client_id = config.get('MICROSOFT_365_CLIENT_ID')
    redirect_uri = config.get('MICROSOFT_365_REDIRECT_URI')
    tenant_id = config.get('MICROSOFT_365_TENANT_ID', 'common')
    
    # Scopes for Microsoft 365
    scopes = [
        "Files.ReadWrite.All",
        "Mail.ReadWrite",
        "Mail.Send",
        "Calendars.ReadWrite",
        "Chat.ReadWrite",
        "ChannelMessage.ReadWrite.All",
        "Notes.ReadWrite.All",
        "Sites.ReadWrite.All",
        "User.ReadWrite.All",
        "SecurityEvents.ReadWrite.All",
        "offline_access",
    ]
    
    scope_string = " ".join(scopes)
    
    auth_url = (
        f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/authorize?"
        f"client_id={client_id}&"
        f"response_type=code&"
        f"redirect_uri={redirect_uri}&"
        f"response_mode=query&"
        f"scope={scope_string}&"
        f"state=test_state&"
        f"prompt=consent"
    )
    
    print("Generated OAuth URL:")
    print(f"  {auth_url[:100]}...")
    print("\n✅ OAuth URL generated successfully!")
    print("\nTo test the OAuth flow:")
    print("  1. Copy the full URL above")
    print("  2. Open it in a browser")
    print("  3. Sign in with your Microsoft 365 account")
    print("  4. Grant permissions")
    print("  5. You'll be redirected with an authorization code")
    
    return auth_url

def test_token_exchange(auth_code):
    """Test token exchange with authorization code."""
    print_header("Testing Token Exchange")
    
    config = load_env_config()
    client_id = config.get('MICROSOFT_365_CLIENT_ID')
    client_secret = config.get('MICROSOFT_365_CLIENT_SECRET')
    redirect_uri = config.get('MICROSOFT_365_REDIRECT_URI')
    tenant_id = config.get('MICROSOFT_365_TENANT_ID', 'common')
    
    token_url = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
    
    data = {
        "client_id": client_id,
        "client_secret": client_secret,
        "code": auth_code,
        "redirect_uri": redirect_uri,
        "grant_type": "authorization_code",
    }
    
    print("Exchanging authorization code for token...")
    try:
        response = requests.post(token_url, data=data)
        response.raise_for_status()
        
        token_data = response.json()
        
        print("✅ Token exchange successful!")
        print(f"  Access Token: {token_data.get('access_token', '')[:30]}...")
        print(f"  Token Type: {token_data.get('token_type', 'N/A')}")
        print(f"  Expires In: {token_data.get('expires_in', 'N/A')} seconds")
        
        if 'refresh_token' in token_data:
            print(f"  Refresh Token: {token_data.get('refresh_token', '')[:30]}...")
        
        return token_data
    except requests.exceptions.RequestException as e:
        print(f"❌ Token exchange failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            try:
                error_data = e.response.json()
                print(f"  Error: {error_data}")
            except:
                print(f"  Response: {e.response.text}")
        return None

def test_graph_api_call(access_token):
    """Test a simple Microsoft Graph API call."""
    print_header("Testing Microsoft Graph API Call")
    
    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json",
    }
    
    # Test getting user info
    api_url = "https://graph.microsoft.com/v1.0/me"
    
    print("Calling Microsoft Graph API (GET /me)...")
    try:
        response = requests.get(api_url, headers=headers)
        response.raise_for_status()
        
        user_data = response.json()
        
        print("✅ API call successful!")
        print(f"  Display Name: {user_data.get('displayName', 'N/A')}")
        print(f"  Email: {user_data.get('mail', user_data.get('userPrincipalName', 'N/A'))}")
        print(f"  ID: {user_data.get('id', 'N/A')}")
        
        return True
    except requests.exceptions.RequestException as e:
        print(f"❌ API call failed: {e}")
        if hasattr(e, 'response') and e.response is not None:
            try:
                error_data = e.response.json()
                print(f"  Error: {error_data}")
            except:
                print(f"  Response: {e.response.text}")
        return False

def interactive_test():
    """Interactive OAuth flow test."""
    print_header("Interactive OAuth Flow Test")
    
    if not test_configuration():
        return
    
    auth_url = test_oauth_url_generation()
    
    print("\n" + "=" * 60)
    print("Manual OAuth Flow Test")
    print("=" * 60)
    print("\n1. Open the OAuth URL in your browser")
    print("2. Sign in and grant permissions")
    print("3. After redirect, copy the full callback URL")
    print("4. Paste it here to continue testing\n")
    
    callback_url = input("Paste callback URL (or 'skip' to skip): ").strip()
    
    if callback_url.lower() == 'skip':
        print("\n⚠️  Skipping token exchange test.")
        return
    
    # Extract authorization code from callback URL
    try:
        parsed = urlparse(callback_url)
        params = parse_qs(parsed.query)
        
        if 'code' in params:
            auth_code = params['code'][0]
            print(f"\n✅ Extracted authorization code: {auth_code[:30]}...")
            
            token_data = test_token_exchange(auth_code)
            
            if token_data and 'access_token' in token_data:
                access_token = token_data['access_token']
                test_graph_api_call(access_token)
        else:
            print("\n❌ No authorization code found in callback URL")
            if 'error' in params:
                print(f"  Error: {params['error']}")
    except Exception as e:
        print(f"\n❌ Error parsing callback URL: {e}")

def main():
    """Main test function."""
    print_header("Microsoft 365 OAuth Integration Test")
    
    print("This script will test your Microsoft 365 OAuth configuration.")
    print("\nTests:")
    print("  1. Configuration check")
    print("  2. OAuth URL generation")
    print("  3. Token exchange (interactive)")
    print("  4. Graph API call (interactive)")
    
    input("\nPress Enter to start testing...")
    
    # Run tests
    if test_configuration():
        test_oauth_url_generation()
        
        run_interactive = input("\nRun interactive OAuth flow test? (y/n): ").lower()
        if run_interactive == 'y':
            interactive_test()
    
    print("\n" + "=" * 60)
    print("Testing Complete!")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Testing cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)















