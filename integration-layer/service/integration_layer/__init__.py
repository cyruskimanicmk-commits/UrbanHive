"""
Shim package so imports like `integration_layer.core` resolve to local modules.
"""
from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
SERVICE_ROOT = PACKAGE_DIR.parent

# Ensure submodule discovery looks in this shim directory and the service root where modules live.
__path__ = [str(PACKAGE_DIR), str(SERVICE_ROOT)]
