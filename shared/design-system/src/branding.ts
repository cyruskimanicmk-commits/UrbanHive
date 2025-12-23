'use client'

import path from 'path'
import fs from 'fs'
import crypto from 'crypto'

import brandJson from '../../../assets/brand/brand.json'

export type BrandTokens = typeof brandJson

const BRAND_ROOT = path.resolve(__dirname, '..', '..', '..', 'assets', 'brand')

export function getBrandTokens(): BrandTokens {
  return brandJson
}

type Theme = 'light' | 'dark' | 'mono'
type Usage = 'default' | 'print' | 'mark' | 'wordmark'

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
