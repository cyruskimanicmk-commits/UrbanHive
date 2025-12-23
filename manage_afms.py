#!/usr/bin/env python
"""Django administrative utility for AFMS module."""
import os
import sys
from pathlib import Path


def main():
    project_root = Path(__file__).resolve().parent
    modules_root = project_root / "modules"
    sys.path.insert(0, str(modules_root / "afms"))
    sys.path.insert(0, str(modules_root / "website"))
    sys.path.insert(0, str(modules_root / "rems"))

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "afms.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
