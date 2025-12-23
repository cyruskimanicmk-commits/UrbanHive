#!/usr/bin/env python
"""Django administrative utility for REMS module."""
import os
import sys
from pathlib import Path


def main():
    project_root = Path(__file__).resolve().parent
    modules_root = project_root / "modules"
    # Add modules root to path so we can import rems.settings, website.settings, etc.
    sys.path.insert(0, str(modules_root))
    sys.path.insert(0, str(project_root / "integration-layer" / "service"))
    # Also add individual module paths for backwards compatibility
    sys.path.insert(0, str(modules_root / "rems"))
    sys.path.insert(0, str(modules_root / "website"))
    sys.path.insert(0, str(modules_root / "afms"))

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rems.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
