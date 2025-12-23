"""
Microsoft 365 Integration Setup Script
Helps configure OAuth credentials and test the integration.
"""
import os
import sys
import requests
from pathlib import Path

def print_header(text):
    """Print a formatted header."""
    print("\n" + "=" * 60)
    print(f"  {text}")
    print("=" * 60 + "\n")

def print_step(number, text):
    """Print a formatted step."""
    print(f"\n[Step {number}] {text}")
    print("-" * 60)

def check_env_file():
    """Check if .env file exists and show current configuration."""
    env_files = [
        Path(".env"),
        Path("integration_layer/.env"),
        Path(".env.example"),
    ]
    
    env_file = None
    for file_path in env_files:
        if file_path.exists():
            env_file = file_path
            break
    
    if not env_file:
        print("\n⚠️  No .env file found. Creating one...")
        env_file = Path(".env")
        env_file.touch()
        print(f"✅ Created {env_file}")
    
    return env_file

def get_current_config(env_file):
    """Get current Microsoft 365 configuration from .env file."""
    config = {}
    if env_file.exists():
        with open(env_file, 'r') as f:
            for line in f:
                line = line.strip()
                if line.startswith('MICROSOFT_365_'):
                    key, value = line.split('=', 1)
                    config[key] = value.strip('"\'')
    return config

def update_env_file(env_file, config):
    """Update .env file with Microsoft 365 configuration."""
    lines = []
    microsoft_365_keys = [
        'MICROSOFT_365_CLIENT_ID',
        'MICROSOFT_365_CLIENT_SECRET',
        'MICROSOFT_365_REDIRECT_URI',
        'MICROSOFT_365_TENANT_ID',
    ]
    
    # Read existing file
    if env_file.exists():
        with open(env_file, 'r') as f:
            lines = f.readlines()
    
    # Update or add Microsoft 365 config
    updated_keys = set()
    new_lines = []
    
    for line in lines:
        line_stripped = line.strip()
        if any(line_stripped.startswith(key + '=') for key in microsoft_365_keys):
            # Update existing line
            key = line_stripped.split('=', 1)[0]
            if key in config:
                new_lines.append(f"{key}={config[key]}\n")
                updated_keys.add(key)
            else:
                new_lines.append(line)  # Keep original if not in config
        else:
            new_lines.append(line)
    
    # Add missing keys
    for key in microsoft_365_keys:
        if key not in updated_keys and key in config:
            new_lines.append(f"{key}={config[key]}\n")
    
    # Write back
    with open(env_file, 'w') as f:
        f.writelines(new_lines)

def main():
    """Main setup function."""
    print_header("Microsoft 365 Integration Setup")
    
    print("This script will help you configure Microsoft 365 OAuth credentials.")
    print("\nPrerequisites:")
    print("  1. Azure AD application registered (see MICROSOFT_365_SETUP.md)")
    print("  2. Client ID and Client Secret from Azure Portal")
    print("  3. Redirect URI configured in Azure AD")
    
    input("\nPress Enter to continue...")
    
    # Step 1: Check .env file
    print_step(1, "Checking Environment Configuration")
    env_file = check_env_file()
    current_config = get_current_config(env_file)
    
    if current_config.get('MICROSOFT_365_CLIENT_ID'):
        print(f"\n✅ Found existing configuration:")
        print(f"   Client ID: {current_config.get('MICROSOFT_365_CLIENT_ID', 'Not set')[:20]}...")
        print(f"   Redirect URI: {current_config.get('MICROSOFT_365_REDIRECT_URI', 'Not set')}")
        print(f"   Tenant ID: {current_config.get('MICROSOFT_365_TENANT_ID', 'Not set')}")
        
        update = input("\nUpdate configuration? (y/n): ").lower()
        if update != 'y':
            print("\n✅ Keeping existing configuration.")
            return
    else:
        print("\n⚠️  No Microsoft 365 configuration found.")
    
    # Step 2: Get configuration from user
    print_step(2, "Enter Microsoft 365 OAuth Credentials")
    
    config = {}
    
    print("\n1. Client ID (Application ID from Azure Portal):")
    client_id = input("   Enter Client ID: ").strip()
    if not client_id:
        print("   ⚠️  Client ID is required!")
        return
    config['MICROSOFT_365_CLIENT_ID'] = client_id
    
    print("\n2. Client Secret (from Azure Portal > Certificates & secrets):")
    client_secret = input("   Enter Client Secret: ").strip()
    if not client_secret:
        print("   ⚠️  Client Secret is required!")
        return
    config['MICROSOFT_365_CLIENT_SECRET'] = client_secret
    
    print("\n3. Redirect URI:")
    print("   Development: http://localhost:8000/api/v1/microsoft365/oauth/callback/")
    print("   Production: https://your-domain.com/api/v1/microsoft365/oauth/callback/")
    redirect_uri = input("   Enter Redirect URI (or press Enter for default): ").strip()
    if not redirect_uri:
        redirect_uri = "http://localhost:8000/api/v1/microsoft365/oauth/callback/"
    config['MICROSOFT_365_REDIRECT_URI'] = redirect_uri
    
    print("\n4. Tenant ID:")
    print("   Use 'common' for multi-tenant (recommended)")
    print("   Or enter your specific tenant ID")
    tenant_id = input("   Enter Tenant ID (or press Enter for 'common'): ").strip()
    if not tenant_id:
        tenant_id = "common"
    config['MICROSOFT_365_TENANT_ID'] = tenant_id
    
    # Step 3: Update .env file
    print_step(3, "Updating Environment File")
    update_env_file(env_file, config)
    print(f"✅ Configuration saved to {env_file}")
    
    # Step 4: Verify configuration
    print_step(4, "Verifying Configuration")
    
    # Check if values are set
    all_set = all(key in config and config[key] for key in [
        'MICROSOFT_365_CLIENT_ID',
        'MICROSOFT_365_CLIENT_SECRET',
        'MICROSOFT_365_REDIRECT_URI',
    ])
    
    if all_set:
        print("✅ All required configuration values are set!")
        print("\nNext steps:")
        print("  1. Ensure API permissions are granted in Azure AD")
        print("  2. Run: python test_microsoft_365_oauth.py")
        print("  3. Or start the Django server and test via API")
    else:
        print("⚠️  Some configuration values are missing!")
    
    print("\n" + "=" * 60)
    print("Setup Complete!")
    print("=" * 60 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Setup cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        sys.exit(1)















