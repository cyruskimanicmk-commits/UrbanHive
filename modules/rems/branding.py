"""
REMS-facing branding helpers that delegate to shared branding package.
Used by desktop UI and marketing workflows to avoid asset drift.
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
