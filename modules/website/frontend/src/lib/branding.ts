import fs from 'node:fs'
import path from 'node:path'
import crypto from 'node:crypto'

type Theme = 'light' | 'dark' | 'mono'
type Usage = 'default' | 'print' | 'mark' | 'wordmark'

const BRAND_ROOT = path.resolve(process.cwd(), '..', '..', '..', 'assets', 'brand')

export type BrandTokens = {
  name: string
  version: string
  colors: Record<string, string>
  safeSpace: Record<string, string | number>
  minimumSizes: Record<string, string>
  typography: Record<string, string | number>
  usageNotes: string[]
}

export function readBrandTokens(): BrandTokens {
  const file = path.join(BRAND_ROOT, 'brand.json')
  const raw = fs.readFileSync(file, 'utf-8')
  return JSON.parse(raw)
}

export function getLogoPath(theme: Theme = 'dark', usage: Usage = 'default', format: 'svg' | 'pdf' = 'svg') {
  if (usage === 'print' || format === 'pdf') return path.join(BRAND_ROOT, 'logo-print.pdf')
  if (usage === 'mark') return path.join(BRAND_ROOT, 'logo-mark.svg')
  if (usage === 'wordmark') return path.join(BRAND_ROOT, 'logo-wordmark.svg')
  if (theme === 'light') return path.join(BRAND_ROOT, 'logo-inverse.svg')
  if (theme === 'mono') return path.join(BRAND_ROOT, 'logo-monochrome.svg')
  return path.join(BRAND_ROOT, 'logo-primary.svg')
}

export function readLogo(theme: Theme, usage: Usage, format: 'svg' | 'pdf') {
  const logoPath = getLogoPath(theme, usage, format)
  const data = fs.readFileSync(logoPath)
  const etag = crypto.createHash('sha256').update(data).digest('hex')
  const contentType = format === 'pdf' ? 'application/pdf' : 'image/svg+xml'
  return { data, etag, contentType }
}
