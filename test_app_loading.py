import sys
import os
from pathlib import Path

# Add paths
project_root = Path(__file__).resolve().parent
modules_root = project_root / "modules"
sys.path.insert(0, str(modules_root))
sys.path.insert(0, str(project_root / "integration-layer" / "service"))

# Temporarily modify settings to use SQLite
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rems.settings")

# Import and modify settings before Django setup
import django
from django.conf import settings

# Override database to SQLite for testing
original_db = settings.DATABASES.copy()
settings.DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

try:
    django.setup()
    from django.apps import apps
    print("SUCCESS: Django apps loaded without AppRegistryNotReady errors!")
    print(f"Total apps loaded: {len(apps.get_app_configs())}")
    print("The shared_audit lazy loading fix is working correctly!")
except Exception as e:
    print(f"ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)