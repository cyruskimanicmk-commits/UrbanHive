#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Automated setup script for Google Workspace integration.
This script helps automate the setup process where possible.
"""
import os
import sys
import subprocess
from pathlib import Path

# Fix Windows console encoding
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')


def print_header(text):
    """Print formatted header."""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70 + "\n")


def print_step(step_num, text):
    """Print formatted step."""
    print(f"\n[Step {step_num}] {text}")
    print("-" * 70)


def check_python_version():
    """Check Python version."""
    print_step(1, "Checking Python version...")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("[X] Python 3.8+ required. Current version:", sys.version)
        return False
    print(f"[OK] Python {version.major}.{version.minor}.{version.micro}")
    return True


def check_dependencies():
    """Check if required packages are installed."""
    print_step(2, "Checking dependencies...")
    
    required_packages = [
        'django',
        'djangorestframework',
        'google-api-python-client',
        'google-auth',
        'google-auth-oauthlib',
    ]
    
    missing = []
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"[OK] {package}")
        except ImportError:
            print(f"[X] {package} - NOT INSTALLED")
            missing.append(package)
    
    if missing:
        print(f"\n⚠ Missing packages: {', '.join(missing)}")
        print("Install with: pip install -r requirements.txt")
        return False
    
    return True


def check_env_file():
    """Check if .env file exists and has required variables."""
    print_step(3, "Checking environment configuration...")
    
    env_files = ['.env', 'integration_layer/.env']
    env_file = None
    
    for path in env_files:
        if os.path.exists(path):
            env_file = path
            break
    
    if not env_file:
        print("[!] No .env file found")
        print("Creating .env.example template...")
        create_env_template()
        return False
    
    print(f"[OK] Found .env file: {env_file}")
    
    # Check required variables
    from dotenv import load_dotenv
    load_dotenv(env_file)
    
    required_vars = [
        'GOOGLE_WORKSPACE_CLIENT_ID',
        'GOOGLE_WORKSPACE_CLIENT_SECRET',
        'GOOGLE_WORKSPACE_REDIRECT_URI',
    ]
    
    missing = []
    for var in required_vars:
        value = os.getenv(var)
        if not value:
            print(f"[X] {var} - NOT SET")
            missing.append(var)
        else:
            # Mask sensitive values
            if 'SECRET' in var:
                display = f"{value[:4]}...{value[-4:]}" if len(value) > 8 else "***"
            else:
                display = value
            print(f"[OK] {var}: {display}")
    
    if missing:
        print(f"\n⚠ Missing environment variables: {', '.join(missing)}")
        print("Add them to your .env file")
        return False
    
    return True


def create_env_template():
    """Create .env.example template."""
    template = """# Google Workspace Configuration
GOOGLE_WORKSPACE_CLIENT_ID=your-client-id.apps.googleusercontent.com
GOOGLE_WORKSPACE_CLIENT_SECRET=your-client-secret
GOOGLE_WORKSPACE_REDIRECT_URI=http://localhost:8000/api/v1/google/oauth/callback/
GOOGLE_WORKSPACE_PROJECT_ID=your-google-cloud-project-id

# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DB_NAME=urbanhive
DB_USER=postgres
DB_PASSWORD=your-password
DB_HOST=localhost
DB_PORT=5432
"""
    
    with open('.env.example', 'w') as f:
        f.write(template)
    print("✓ Created .env.example")


def check_django_setup():
    """Check if Django is properly configured."""
    print_step(4, "Checking Django setup...")
    
    try:
        # Try to import Django settings
        os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
        
        # Check if we're in integration_layer or root
        if os.path.exists('integration_layer'):
            sys.path.insert(0, 'integration_layer')
            os.chdir('integration_layer')
        
        import django
        django.setup()
        
        from django.conf import settings
        print("[OK] Django is configured")
        print(f"  Settings module: {settings.SETTINGS_MODULE}")
        print(f"  Installed apps: {len(settings.INSTALLED_APPS)} apps")
        
        return True
    except Exception as e:
        print(f"[X] Django setup error: {e}")
        print("Make sure you're in the correct directory and Django is installed")
        return False


def run_migrations():
    """Run Django migrations."""
    print_step(5, "Running database migrations...")
    
    try:
        result = subprocess.run(
            ['python', 'manage.py', 'migrate', '--verbosity=1'],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            print("[OK] Migrations completed successfully")
            if result.stdout:
                # Show last few lines
                lines = result.stdout.strip().split('\n')
                for line in lines[-5:]:
                    if line.strip():
                        print(f"  {line}")
            return True
        else:
            print("[X] Migration failed")
            print(result.stderr)
            return False
    except subprocess.TimeoutExpired:
        print("[X] Migration timed out")
        return False
    except FileNotFoundError:
        print("[X] manage.py not found. Are you in the correct directory?")
        return False
    except Exception as e:
        print(f"[X] Error running migrations: {e}")
        return False


def verify_config():
    """Verify Google Workspace configuration."""
    print_step(6, "Verifying Google Workspace configuration...")
    
    try:
        result = subprocess.run(
            ['python', 'manage.py', 'verify_google_workspace_config'],
            capture_output=True,
            text=True,
            timeout=30
        )
        
        print(result.stdout)
        if result.stderr:
            print(result.stderr)
        
        return result.returncode == 0
    except Exception as e:
        print(f"⚠ Could not verify config: {e}")
        print("Run manually: python manage.py verify_google_workspace_config")
        return None


def print_manual_steps():
    """Print manual steps that need to be done."""
    print_header("Manual Steps Required")
    
    print("""
The following steps require manual action in Google Cloud Console:

1. ENABLE GOOGLE WORKSPACE APIS
   - Go to: https://console.cloud.google.com/apis/library
   - Enable these APIs:
     • Gmail API
     • Google Calendar API
     • Google Drive API
     • Google Docs API
     • Google Sheets API
     • People API (Contacts)
     • Tasks API
     • Google Chat API
     • Google Cloud Search API
     • Admin SDK API

2. CREATE OAUTH CREDENTIALS
   - Go to: https://console.cloud.google.com/apis/credentials
   - Click: + CREATE CREDENTIALS > OAuth client ID
   - Type: Web application
   - Authorized redirect URIs:
     http://localhost:8000/api/v1/google/oauth/callback/
   - Copy Client ID and Client Secret to .env file

3. CONFIGURE OAUTH CONSENT SCREEN
   - Go to: https://console.cloud.google.com/apis/credentials/consent
   - Choose: Internal (Workspace) or External
   - Add required scopes (see GOOGLE_WORKSPACE_SETUP.md)

4. TEST OAUTH FLOW
   - Run: python manage.py test_google_workspace_oauth --user-id=1
   - Follow the instructions to complete OAuth

5. TEST API ENDPOINTS
   - Run: python manage.py test_google_workspace_api --user-id=1 --service=all
    """)


def main():
    """Main setup function."""
    print_header("Google Workspace Integration Setup")
    
    print("This script will help you set up Google Workspace integration.")
    print("Some steps require manual action in Google Cloud Console.\n")
    
    results = {}
    
    # Step 1: Check Python
    results['python'] = check_python_version()
    if not results['python']:
        print("\n[X] Setup cannot continue. Please install Python 3.8+")
        return 1
    
    # Step 2: Check dependencies
    results['dependencies'] = check_dependencies()
    if not results['dependencies']:
        print("\n⚠ Please install missing dependencies first:")
        print("  pip install -r requirements.txt")
        response = input("\nContinue anyway? (y/n): ")
        if response.lower() != 'y':
            return 1
    
    # Step 3: Check environment
    results['env'] = check_env_file()
    if not results['env']:
        print("\n⚠ Please configure your .env file with Google Workspace credentials")
        print("See .env.example for template")
        response = input("\nContinue to next steps? (y/n): ")
        if response.lower() != 'y':
            return 1
    
    # Step 4: Check Django
    results['django'] = check_django_setup()
    if not results['django']:
        print("\n❌ Django setup failed. Please check your configuration")
        return 1
    
    # Step 5: Run migrations
    if results['django']:
        results['migrations'] = run_migrations()
        if not results['migrations']:
            print("\n⚠ Migrations failed. You may need to run them manually")
    
    # Step 6: Verify config
    if results['env']:
        verify_result = verify_config()
        if verify_result is False:
            print("\n⚠ Configuration verification failed")
    
    # Summary
    print_header("Setup Summary")
    
    print("Automated steps:")
    for step, result in results.items():
        status = "[OK] PASS" if result else "[X] FAIL"
        print(f"  {status}: {step}")
    
    print("\n" + "=" * 70)
    print_manual_steps()
    
    print("\n" + "=" * 70)
    print("Next Steps:")
    print("1. Complete manual steps in Google Cloud Console (see above)")
    print("2. Configure .env file with OAuth credentials")
    print("3. Run: python manage.py verify_google_workspace_config")
    print("4. Test OAuth: python manage.py test_google_workspace_oauth --user-id=1")
    print("5. Test APIs: python manage.py test_google_workspace_api --user-id=1 --service=all")
    print("=" * 70 + "\n")
    
    return 0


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

