import { NextResponse } from 'next/server'
import { readLogo } from '@/lib/branding'

export const runtime = 'nodejs'

export async function GET(request: Request) {
  const { searchParams } = new URL(request.url)
  const theme = (searchParams.get('theme') ?? 'dark') as 'light' | 'dark' | 'mono'
  const usage = (searchParams.get('usage') ?? 'default') as
    | 'default'
    | 'print'
    | 'mark'
    | 'wordmark'
  const format = (searchParams.get('format') ?? 'svg') as 'svg' | 'pdf'

  const { data, etag, contentType } = readLogo(theme, usage, format)

  return new NextResponse(data, {
    status: 200,
    headers: {
      'Content-Type': contentType,
      ETag: etag,
      'Cache-Control': 'public, max-age=31536000, immutable',
    },
  })
}
