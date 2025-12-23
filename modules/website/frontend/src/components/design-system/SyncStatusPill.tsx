'use client'

type SyncStatus = 'local' | 'queued' | 'synced' | 'failed'

const STATUS_COPY: Record<SyncStatus, { label: string; tone: string }> = {
  local: { label: 'Local Draft', tone: 'pill--warning' },
  queued: { label: 'Queued', tone: 'pill--info' },
  synced: { label: 'Synced', tone: 'pill--info' },
  failed: { label: 'Failed', tone: 'pill--critical' },
}

type Props = {
  status: SyncStatus
}

export function SyncStatusPill({ status }: Props) {
  const tone = STATUS_COPY[status]

  return (
    <span className={`pill ${tone.tone}`} aria-live="polite">
      {tone.label}
    </span>
  )
}
