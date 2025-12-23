import sys
import os
from pathlib import Path

# Add paths
project_root = Path(__file__).resolve().parent
modules_root = project_root / "modules"
sys.path.insert(0, str(modules_root))
sys.path.insert(0, str(project_root / "integration-layer" / "service"))

# Set Django settings
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rems.settings")

# Try to import Django and check app registry
try:
    import django
    from django.conf import settings
    
    # Configure settings without database connection
    settings.configure(
        INSTALLED_APPS=settings.INSTALLED_APPS,
        SECRET_KEY='test-key',
        DEBUG=True,
        USE_TZ=True,
    )
    
    django.setup()
    
    from django.apps import apps
    print("âœ… Django apps loaded successfully!")
    print(f"âœ… Total apps: {len(apps.get_app_configs())}")
    print("âœ… No AppRegistryNotReady errors!")
    
except Exception as e:
    print(f"âŒ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
