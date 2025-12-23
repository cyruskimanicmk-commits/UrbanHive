#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Complete automated setup for Google Workspace integration.
This script attempts to automate all possible steps.
"""
import os
import sys
import subprocess
import json
from pathlib import Path

# Fix Windows console encoding
if sys.platform == 'win32':
    try:
        import codecs
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')
    except:
        pass


def print_header(text):
    """Print formatted header."""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70 + "\n")


def print_step(step_num, text):
    """Print formatted step."""
    print(f"\n[Step {step_num}] {text}")
    print("-" * 70)


def install_dependencies():
    """Install required Python packages."""
    print_step(1, "Installing Python dependencies...")
    
    packages = [
        'google-api-python-client>=2.108.0',
        'google-auth>=2.25.2',
        'google-auth-oauthlib>=1.2.0',
        'google-auth-httplib2>=0.2.0',
    ]
    
    # Check if we're in integration_layer or root
    requirements_files = [
        'requirements.txt',
        'integration_layer/requirements.txt',
    ]
    
    installed = 0
    failed = 0
    
    for package in packages:
        try:
            print(f"  Installing {package}...", end=' ')
            result = subprocess.run(
                [sys.executable, '-m', 'pip', 'install', package, '--quiet', '--upgrade'],
                capture_output=True,
                timeout=120
            )
            if result.returncode == 0:
                print("[OK]")
                installed += 1
            else:
                print("[FAILED]")
                failed += 1
        except Exception as e:
            print(f"[ERROR: {e}]")
            failed += 1
    
    print(f"\n  Installed: {installed}, Failed: {failed}")
    
    # Also try installing from requirements.txt
    for req_file in requirements_files:
        if os.path.exists(req_file):
            print(f"\n  Installing from {req_file}...")
            try:
                result = subprocess.run(
                    [sys.executable, '-m', 'pip', 'install', '-r', req_file, '--quiet'],
                    capture_output=True,
                    timeout=300
                )
                if result.returncode == 0:
                    print(f"  [OK] Installed from {req_file}")
                else:
                    print(f"  [WARNING] Some packages from {req_file} may have failed")
            except Exception as e:
                print(f"  [WARNING] Error installing from {req_file}: {e}")
            break
    
    return failed == 0


def create_env_file():
    """Create .env file with template if it doesn't exist."""
    print_step(2, "Checking environment configuration...")
    
    env_files = ['.env', 'integration_layer/.env']
    env_file = None
    
    for path in env_files:
        if os.path.exists(path):
            env_file = path
            print(f"  [OK] Found existing .env file: {path}")
            return True, env_file
    
    # Create template
    print("  [INFO] No .env file found. Creating template...")
    
    template = """# Google Workspace Configuration
# Get these from: https://console.cloud.google.com/apis/credentials
GOOGLE_WORKSPACE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_WORKSPACE_CLIENT_SECRET=your-client-secret
GOOGLE_WORKSPACE_REDIRECT_URI=http://localhost:8000/api/v1/google/oauth/callback/
GOOGLE_WORKSPACE_PROJECT_ID=your-google-cloud-project-id

# Django Settings
SECRET_KEY=dev-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database (if using PostgreSQL)
DB_NAME=urbanhive
DB_USER=postgres
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432

# Celery (if using)
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
"""
    
    env_file = '.env'
    if os.path.exists('integration_layer'):
        env_file = 'integration_layer/.env'
    
    try:
        with open(env_file, 'w') as f:
            f.write(template)
        print(f"  [OK] Created {env_file}")
        print(f"  [INFO] Please update with your Google Workspace credentials")
        return False, env_file
    except Exception as e:
        print(f"  [ERROR] Failed to create .env file: {e}")
        return False, None


def run_migrations():
    """Run Django migrations."""
    print_step(3, "Running database migrations...")
    
    # Determine which manage.py to use
    manage_py_paths = ['manage.py', 'integration_layer/manage.py']
    manage_py = None
    
    for path in manage_py_paths:
        if os.path.exists(path):
            manage_py = path
            break
    
    if not manage_py:
        print("  [WARNING] manage.py not found. Skipping migrations.")
        print("  [INFO] You may need to run migrations manually later.")
        return None
    
    print(f"  Using: {manage_py}")
    
    # Check if we need to change directory
    original_dir = os.getcwd()
    if 'integration_layer' in manage_py:
        os.chdir('integration_layer')
        manage_py = 'manage.py'
    
    try:
        # Check if Django is available
        result = subprocess.run(
            [sys.executable, manage_py, '--version'],
            capture_output=True,
            timeout=10
        )
        
        if result.returncode != 0:
            print("  [WARNING] Django not available. Skipping migrations.")
            return None
        
        # Run migrations
        print("  Running migrations...")
        result = subprocess.run(
            [sys.executable, manage_py, 'migrate', '--verbosity=1'],
            capture_output=True,
            text=True,
            timeout=120
        )
        
        os.chdir(original_dir)
        
        if result.returncode == 0:
            print("  [OK] Migrations completed successfully")
            # Show summary
            lines = result.stdout.strip().split('\n')
            for line in lines[-3:]:
                if line.strip() and 'Applying' in line or 'OK' in line:
                    print(f"    {line}")
            return True
        else:
            print("  [WARNING] Migration had issues:")
            if result.stderr:
                print(f"    {result.stderr[:200]}")
            return False
            
    except subprocess.TimeoutExpired:
        os.chdir(original_dir)
        print("  [WARNING] Migration timed out")
        return False
    except Exception as e:
        os.chdir(original_dir)
        print(f"  [WARNING] Error running migrations: {e}")
        return None


def create_google_cloud_setup_script():
    """Create a script to help with Google Cloud Console setup."""
    print_step(4, "Creating Google Cloud Console setup helper...")
    
    script_content = """# Google Cloud Console Setup Instructions
# This script helps you set up Google Workspace APIs and OAuth credentials

echo "=========================================="
echo "Google Workspace Setup Helper"
echo "=========================================="
echo ""
echo "This will guide you through:"
echo "1. Enabling Google Workspace APIs"
echo "2. Creating OAuth credentials"
echo "3. Configuring OAuth consent screen"
echo ""
echo "Press Enter to open Google Cloud Console..."
read

# Open browser to relevant pages
echo "Opening Google Cloud Console..."

# APIs Library
if command -v xdg-open > /dev/null; then
    xdg-open "https://console.cloud.google.com/apis/library"
elif command -v open > /dev/null; then
    open "https://console.cloud.google.com/apis/library"
else
    echo "Please visit: https://console.cloud.google.com/apis/library"
fi

echo ""
echo "Enable these APIs:"
echo "  - Gmail API"
echo "  - Google Calendar API"
echo "  - Google Drive API"
echo "  - Google Docs API"
echo "  - Google Sheets API"
echo "  - People API"
echo "  - Tasks API"
echo "  - Google Chat API"
echo "  - Google Cloud Search API"
echo "  - Admin SDK API"
echo ""
echo "Press Enter when done..."
read

# OAuth Credentials
if command -v xdg-open > /dev/null; then
    xdg-open "https://console.cloud.google.com/apis/credentials"
elif command -v open > /dev/null; then
    open "https://console.cloud.google.com/apis/credentials"
else
    echo "Please visit: https://console.cloud.google.com/apis/credentials"
fi

echo ""
echo "Create OAuth client ID:"
echo "  1. Click '+ CREATE CREDENTIALS' > 'OAuth client ID'"
echo "  2. Configure consent screen if needed"
echo "  3. Type: Web application"
echo "  4. Redirect URI: http://localhost:8000/api/v1/google/oauth/callback/"
echo "  5. Copy Client ID and Secret to .env file"
echo ""
echo "Setup complete!"
"""
    
    try:
        with open('setup_google_cloud.sh', 'w') as f:
            f.write(script_content)
        os.chmod('setup_google_cloud.sh', 0o755)
        print("  [OK] Created setup_google_cloud.sh")
    except Exception as e:
        print(f"  [WARNING] Could not create helper script: {e}")


def create_oauth_credentials_guide():
    """Create detailed guide for OAuth setup."""
    print_step(5, "Creating OAuth setup guide...")
    
    guide = """# Google Workspace OAuth Credentials Setup Guide

## Step 1: Enable APIs

Visit: https://console.cloud.google.com/apis/library

Enable these APIs (click each, then click "ENABLE"):
- Gmail API
- Google Calendar API  
- Google Drive API
- Google Docs API
- Google Sheets API
- Google Slides API
- People API (for Contacts)
- Tasks API
- Google Chat API
- Google Cloud Search API
- Admin SDK API (for Groups)
- Google Forms API
- Google Sites API

## Step 2: Configure OAuth Consent Screen

Visit: https://console.cloud.google.com/apis/credentials/consent

1. Choose User Type:
   - **Internal** (if using Google Workspace)
   - **External** (if using personal Gmail)

2. Fill in App Information:
   - App name: UrbanHive Integration
   - User support email: your-email@example.com
   - Developer contact: your-email@example.com

3. Add Scopes (click "ADD OR REMOVE SCOPES"):
   - Select all scopes related to:
     - Gmail
     - Calendar
     - Drive
     - Docs, Sheets, Slides
     - Contacts
     - Tasks
     - Chat
     - Cloud Search
     - Admin SDK

4. Add Test Users (if External):
   - Add your email address

5. Save and Continue

## Step 3: Create OAuth Client ID

Visit: https://console.cloud.google.com/apis/credentials

1. Click **+ CREATE CREDENTIALS** > **OAuth client ID**

2. Application type: **Web application**

3. Name: **UrbanHive Google Workspace**

4. Authorized JavaScript origins:
   ```
   http://localhost:8000
   https://your-domain.com
   ```

5. Authorized redirect URIs:
   ```
   http://localhost:8000/api/v1/google/oauth/callback/
   https://your-domain.com/api/v1/google/oauth/callback/
   ```

6. Click **CREATE**

7. **Copy the Client ID and Client Secret**

## Step 4: Update .env File

Open your `.env` file and update:

```env
GOOGLE_WORKSPACE_CLIENT_ID=paste-client-id-here.apps.googleusercontent.com
GOOGLE_WORKSPACE_CLIENT_SECRET=paste-client-secret-here
GOOGLE_WORKSPACE_REDIRECT_URI=http://localhost:8000/api/v1/google/oauth/callback/
GOOGLE_WORKSPACE_PROJECT_ID=your-project-id
```

## Step 5: Verify Setup

Run:
```bash
python manage.py verify_google_workspace_config
```

## Quick Links

- APIs Library: https://console.cloud.google.com/apis/library
- OAuth Consent: https://console.cloud.google.com/apis/credentials/consent
- Credentials: https://console.cloud.google.com/apis/credentials
- Project Selector: https://console.cloud.google.com/home/dashboard
"""
    
    try:
        with open('OAUTH_SETUP_GUIDE.md', 'w', encoding='utf-8') as f:
            f.write(guide)
        print("  [OK] Created OAUTH_SETUP_GUIDE.md")
    except Exception as e:
        print(f"  [WARNING] Could not create guide: {e}")


def verify_installation():
    """Verify that packages are installed."""
    print_step(6, "Verifying installation...")
    
    packages = {
        'googleapiclient': 'google-api-python-client',
        'google.auth': 'google-auth',
        'google_auth_oauthlib': 'google-auth-oauthlib',
        'google_auth_httplib2': 'google-auth-httplib2',
    }
    
    all_ok = True
    for module, package in packages.items():
        try:
            __import__(module)
            print(f"  [OK] {package}")
        except ImportError:
            print(f"  [FAILED] {package} - not installed")
            all_ok = False
    
    return all_ok


def main():
    """Main setup function."""
    print_header("Complete Google Workspace Setup")
    
    print("This script will:")
    print("  1. Install Python dependencies")
    print("  2. Create .env file template")
    print("  3. Run database migrations")
    print("  4. Create setup guides")
    print("  5. Verify installation")
    print("\nNote: Google Cloud Console setup requires manual steps.")
    print("      See OAUTH_SETUP_GUIDE.md for detailed instructions.\n")
    
    results = {}
    
    # Step 1: Install dependencies
    results['dependencies'] = install_dependencies()
    
    # Step 2: Create .env file
    env_created, env_file = create_env_file()
    results['env'] = env_file is not None
    
    # Step 3: Run migrations
    results['migrations'] = run_migrations()
    
    # Step 4: Create helper scripts
    create_google_cloud_setup_script()
    create_oauth_credentials_guide()
    
    # Step 5: Verify installation
    results['verification'] = verify_installation()
    
    # Summary
    print_header("Setup Summary")
    
    print("Automated steps completed:")
    for step, result in results.items():
        if result is None:
            status = "[SKIPPED]"
        elif result:
            status = "[OK]"
        else:
            status = "[FAILED]"
        print(f"  {status}: {step}")
    
    print("\n" + "=" * 70)
    print("Next Steps (Manual):")
    print("=" * 70)
    print("\n1. Enable Google Workspace APIs in Google Cloud Console")
    print("   See: OAUTH_SETUP_GUIDE.md")
    print("   Or run: bash enable_google_apis.sh (if gcloud CLI installed)")
    print("\n2. Create OAuth credentials in Google Cloud Console")
    print("   See: OAUTH_SETUP_GUIDE.md for detailed steps")
    print("\n3. Update .env file with OAuth credentials")
    print(f"   File: {env_file or '.env'}")
    print("\n4. Verify configuration:")
    print("   python manage.py verify_google_workspace_config")
    print("\n5. Test OAuth flow:")
    print("   python manage.py test_google_workspace_oauth --user-id=1")
    print("\n6. Test API endpoints:")
    print("   python manage.py test_google_workspace_api --user-id=1 --service=all")
    print("=" * 70 + "\n")
    
    if all(r for r in results.values() if r is not None):
        print("[SUCCESS] All automated steps completed!")
        return 0
    else:
        print("[WARNING] Some steps had issues. Check output above.")
        return 1


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\nSetup cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)















