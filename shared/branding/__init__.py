"""
Shared branding helpers to provide a single source of truth for logo assets and tokens.
All modules should import from here instead of copying logo files.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Optional

ROOT = Path(__file__).resolve().parents[1]
ASSETS_ROOT = ROOT / "assets" / "brand"


class BrandingError(RuntimeError):
    """Raised when branding assets are missing or invalid."""


@dataclass(frozen=True)
class BrandTokens:
    name: str
    version: str
    colors: dict
    safe_space: dict
    minimum_sizes: dict
    typography: dict
    usage_notes: list


def _load_brand_json() -> BrandTokens:
    config_path = ASSETS_ROOT / "brand.json"
    if not config_path.exists():
        raise BrandingError(f"Brand config missing at {config_path}")
    with config_path.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return BrandTokens(
        name=data.get("name", "Unknown"),
        version=data.get("version", "0.0.0"),
        colors=data.get("colors", {}),
        safe_space=data.get("safeSpace", {}),
        minimum_sizes=data.get("minimumSizes", {}),
        typography=data.get("typography", {}),
        usage_notes=data.get("usageNotes", []),
    )


def brand_tokens() -> BrandTokens:
    """
    Return canonical brand tokens (colors, typography, spacing).
    """
    return _load_brand_json()


def get_logo_variant(
    theme: Literal["light", "dark", "mono"] = "dark",
    usage: Literal["default", "print", "mark", "wordmark"] = "default",
) -> Path:
    """
    Return a Path to the correct logo variant based on theme and usage.
    Consumers should serve or bundle the returned path rather than copying assets.
    """
    if usage == "print":
        return ASSETS_ROOT / "logo-print.pdf"
    if usage == "mark":
        return ASSETS_ROOT / "logo-mark.svg"
    if usage == "wordmark":
        return ASSETS_ROOT / "logo-wordmark.svg"

    if theme == "light":
        return ASSETS_ROOT / "logo-inverse.svg"
    if theme == "mono":
        return ASSETS_ROOT / "logo-monochrome.svg"
    return ASSETS_ROOT / "logo-primary.svg"


def get_logo_binary(
    format: Literal["svg", "pdf"] = "svg",
    size: Optional[int] = None,
) -> bytes:
    """
    Return binary contents for the requested logo format.
    `size` is reserved for future generated sizes (PNG, ICO) and is ignored for SVG/PDF.
    """
    if format == "pdf":
        logo_path = ASSETS_ROOT / "logo-print.pdf"
    else:
        logo_path = ASSETS_ROOT / "logo-primary.svg"

    if not logo_path.exists():
        raise BrandingError(f"Logo not found at {logo_path}")
    return logo_path.read_bytes()


def branding_version() -> str:
    """
    Expose a single branding version string to stamp into builds and reports.
    """
    return brand_tokens().version
