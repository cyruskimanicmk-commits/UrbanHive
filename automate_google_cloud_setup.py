#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Browser automation script to help with Google Cloud Console setup.
This opens the necessary pages in your browser with instructions.
"""
import webbrowser
import time
import os
from pathlib import Path


def print_header(text):
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70 + "\n")


def open_url(url, description):
    """Open URL in browser and print description."""
    print(f"\nOpening: {description}")
    print(f"URL: {url}")
    try:
        webbrowser.open(url)
        time.sleep(1)
    except Exception as e:
        print(f"Could not open browser automatically: {e}")
        print(f"Please visit: {url}")


def create_automated_instructions():
    """Create step-by-step instructions file."""
    instructions = """# Automated Google Cloud Console Setup

## Quick Setup Script

Run this script to open all necessary pages:

```bash
python automate_google_cloud_setup.py
```

## Manual Steps

### Step 1: Enable APIs

1. Visit: https://console.cloud.google.com/apis/library
2. Search for each API and click "ENABLE":
   - Gmail API
   - Google Calendar API
   - Google Drive API
   - Google Docs API
   - Google Sheets API
   - Google Slides API
   - People API
   - Tasks API
   - Google Chat API
   - Google Cloud Search API
   - Admin SDK API
   - Google Forms API
   - Google Sites API

### Step 2: Configure OAuth Consent Screen

1. Visit: https://console.cloud.google.com/apis/credentials/consent
2. Choose: Internal (Workspace) or External
3. Fill in app details
4. Add scopes (select all Google Workspace related)
5. Save

### Step 3: Create OAuth Client

1. Visit: https://console.cloud.google.com/apis/credentials
2. Click: + CREATE CREDENTIALS > OAuth client ID
3. Type: Web application
4. Redirect URI: http://localhost:8000/api/v1/google/oauth/callback/
5. Copy Client ID and Secret

### Step 4: Update .env

Add credentials to integration_layer/.env file.
"""
    
    with open('AUTOMATED_SETUP_INSTRUCTIONS.md', 'w', encoding='utf-8') as f:
        f.write(instructions)
    print("[OK] Created AUTOMATED_SETUP_INSTRUCTIONS.md")


def main():
    """Main automation function."""
    print_header("Google Cloud Console Setup Automation")
    
    print("This script will open the necessary Google Cloud Console pages")
    print("in your browser. Follow the on-screen instructions.\n")
    
    input("Press Enter to start...")
    
    # Step 1: APIs Library
    print("\n" + "=" * 70)
    print("STEP 1: Enable Google Workspace APIs")
    print("=" * 70)
    print("\nEnable these APIs:")
    apis = [
        "Gmail API",
        "Google Calendar API",
        "Google Drive API",
        "Google Docs API",
        "Google Sheets API",
        "Google Slides API",
        "People API (Contacts)",
        "Tasks API",
        "Google Chat API",
        "Google Cloud Search API",
        "Admin SDK API",
        "Google Forms API",
        "Google Sites API",
    ]
    for api in apis:
        print(f"  - {api}")
    
    open_url(
        "https://console.cloud.google.com/apis/library",
        "Google Cloud Console - APIs Library"
    )
    
    input("\nPress Enter when you've enabled all APIs...")
    
    # Step 2: OAuth Consent Screen
    print("\n" + "=" * 70)
    print("STEP 2: Configure OAuth Consent Screen")
    print("=" * 70)
    print("\n1. Choose User Type (Internal for Workspace, External for Gmail)")
    print("2. Fill in app details")
    print("3. Add required scopes")
    print("4. Save")
    
    open_url(
        "https://console.cloud.google.com/apis/credentials/consent",
        "OAuth Consent Screen Configuration"
    )
    
    input("\nPress Enter when consent screen is configured...")
    
    # Step 3: Create OAuth Client
    print("\n" + "=" * 70)
    print("STEP 3: Create OAuth Client ID")
    print("=" * 70)
    print("\n1. Click '+ CREATE CREDENTIALS' > 'OAuth client ID'")
    print("2. Type: Web application")
    print("3. Name: UrbanHive Google Workspace")
    print("4. Redirect URI: http://localhost:8000/api/v1/google/oauth/callback/")
    print("5. Click CREATE")
    print("6. Copy Client ID and Client Secret")
    
    open_url(
        "https://console.cloud.google.com/apis/credentials",
        "OAuth Credentials"
    )
    
    input("\nPress Enter when OAuth client is created...")
    
    # Step 4: Update .env
    print("\n" + "=" * 70)
    print("STEP 4: Update .env File")
    print("=" * 70)
    
    env_file = "integration_layer/.env"
    if not os.path.exists(env_file):
        env_file = ".env"
    
    print(f"\nOpen: {env_file}")
    print("\nUpdate these values:")
    print("  GOOGLE_WORKSPACE_CLIENT_ID=your-client-id")
    print("  GOOGLE_WORKSPACE_CLIENT_SECRET=your-client-secret")
    print("  GOOGLE_WORKSPACE_REDIRECT_URI=http://localhost:8000/api/v1/google/oauth/callback/")
    print("  GOOGLE_WORKSPACE_PROJECT_ID=your-project-id")
    
    # Try to open .env file
    if os.path.exists(env_file):
        try:
            os.startfile(env_file)  # Windows
        except:
            try:
                os.system(f"open {env_file}")  # Mac
            except:
                try:
                    os.system(f"xdg-open {env_file}")  # Linux
                except:
                    print(f"Please manually open: {env_file}")
    
    input("\nPress Enter when .env file is updated...")
    
    # Final instructions
    print("\n" + "=" * 70)
    print("Setup Complete!")
    print("=" * 70)
    print("\nNext steps:")
    print("1. Verify configuration:")
    print("   python manage.py verify_google_workspace_config")
    print("\n2. Test OAuth flow:")
    print("   python manage.py test_google_workspace_oauth --user-id=1")
    print("\n3. Test API endpoints:")
    print("   python manage.py test_google_workspace_api --user-id=1 --service=all")
    print("\n" + "=" * 70 + "\n")
    
    create_automated_instructions()


if __name__ == '__main__':
    main()















