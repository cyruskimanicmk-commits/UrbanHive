# UrbanHive Brand Assets (Single Source of Truth)

## Scope
This folder contains the **only** approved master brand assets. All modules (Website, REMS, AFMS, Integration Layer, marketing) must import from here via the shared `branding` package. No copies should exist elsewhere in the repo.

## Files
- `logo-primary.svg` — default on dark backgrounds
- `logo-inverse.svg` — for light backgrounds
- `logo-monochrome.svg` — single-color/emboss/fax
- `logo-mark.svg` — standalone mark
- `logo-wordmark.svg` — wordmark only
- `logo-print.pdf` — print-ready (CMYK-safe) master
- `brand.json` — name, colors, safe space, min sizes, typography

Generated outputs (PNGs, favicons, app icons, social previews) must live under `assets/generated/` and are rebuilt from these masters. Do not hand-edit generated files.

## Usage rules
1) Do not modify colors, proportions, or clear space. See `brand.json` for guidance.
2) Use the inverse logo on light backgrounds, primary on dark. Monochrome only for constrained production.
3) Maintain at least 25% of logo height as clear space.
4) Minimum sizes: 18mm print, 120px screen, 32px favicon, 24px mark.
5) All embeds must reference the shared `branding` package exports (`getLogoVariant`, `getLogoBinary`, `brandTokens`).

## Governance
- Only Admin 1 and Admin 2 may replace master files.
- Updates must bump the branding version in `brand.json` and regenerate outputs into `assets/generated/`.
- CI enforces: no stray logo copies outside `assets/brand`; generated files must match current SVG hash.
