"""
AFMS-facing branding helpers that delegate to shared branding package.
Ensure desktop/offline bundles reference these instead of copying assets.
"""
from pathlib import Path

from shared.branding import branding_version, get_logo_binary, get_logo_variant, brand_tokens

ASSETS_ROOT = Path(__file__).resolve().parents[1] / "assets" / "brand"

__all__ = [
    "branding_version",
    "get_logo_binary",
    "get_logo_variant",
    "brand_tokens",
    "ASSETS_ROOT",
]
