#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys
from pathlib import Path


def main():
    """Run administrative tasks."""
    # Ensure module packages (website, rems, afms) are importable after relocation under /modules
    # NOTE: integration-layer/service is NOT added to avoid conflicts with modules/rems/core
    project_root = Path(__file__).resolve().parent
    modules_root = project_root / "modules"
    sys.path.insert(0, str(modules_root / "website"))
    sys.path.insert(0, str(modules_root / "rems"))
    sys.path.insert(0, str(modules_root / "afms"))
    # integration-layer/service is NOT added - it's a separate Django project

    # Default to website settings; override with DJANGO_SETTINGS_MODULE per module
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "marketing_site.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
