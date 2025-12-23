'use client'

import clsx from 'clsx'
import type { ReactNode } from 'react'

type Trend = 'up' | 'down' | 'neutral'

type Props = {
  label: string
  value: string
  deltaLabel?: string
  trend?: Trend
  icon?: ReactNode
  badge?: string
}

const trendClass: Record<Trend, string> = {
  up: 'status-badge status-badge--success',
  down: 'status-badge status-badge--danger',
  neutral: 'status-badge status-badge--info',
}

export function KpiTile({
  label,
  value,
  deltaLabel,
  trend = 'neutral',
  icon,
  badge,
}: Props) {
  return (
    <article className="card">
      <div className="card__header">
        <div>
          <p className="card__subtitle">{label}</p>
          <p className="kpi-card__value">{value}</p>
        </div>
        <div className="stack-sm align-end">
          {icon}
          {badge && <span className="badge badge--ops">{badge}</span>}
        </div>
      </div>
      {deltaLabel && (
        <p className={clsx('kpi-card__delta', trendClass[trend as Trend])}>
          {trend === 'up' && '▲'} {trend === 'down' && '▼'} {deltaLabel}
        </p>
      )}
    </article>
  )
}
