'use client'

import clsx from 'clsx'

export type AISuggestion = {
  id: string
  channel: string
  summary: string
  dataScope: string
  risk: 'low' | 'medium' | 'high'
  requiresApproval: boolean
  status: 'draft' | 'pending' | 'approved'
}

export type AILedgerEntry = {
  id: string
  action: string
  status: 'Pending Admin' | 'Awaiting User' | 'Approved' | 'Rejected'
  tier: 'tier_1' | 'tier_2' | 'tier_3'
  actor: string
  timestamp: string
}

export type AIDrawerContext = {
  entityLabel: string
  scopes: string[]
  lastAudit: string
  channels: string[]
}

type Props = {
  context: AIDrawerContext
  suggestions: AISuggestion[]
  ledgerEntries: AILedgerEntry[]
}

const riskBadge: Record<AISuggestion['risk'], string> = {
  low: 'pill pill--success',
  medium: 'pill pill--warning',
  high: 'pill pill--critical',
}

const ledgerTone: Record<AILedgerEntry['status'], string> = {
  'Pending Admin': 'pill pill--warning',
  'Awaiting User': 'pill pill--info',
  Approved: 'pill pill--success',
  Rejected: 'pill pill--critical',
}

export function AIAssistantDrawer({ context, suggestions, ledgerEntries }: Props) {
  return (
    <section className="card drawer" aria-label="AI assistant oversight">
      <div className="card__header">
        <div>
          <h3 className="card__title">AI Assistant · {context.entityLabel}</h3>
          <p className="card__subtitle">
            Scoped access: {context.scopes.join(', ')} · Channels:{' '}
            {context.channels.join(', ')}
          </p>
        </div>
        <div className="stack-sm align-end">
          <span className="badge badge--marketing">Governed</span>
          <small className="meta-text">Last audit {context.lastAudit}</small>
        </div>
      </div>

      <div className="drawer__section">
        <h4 className="card__title">Drafts & Suggested Actions</h4>
        <ul className="list list--bordered">
          {suggestions.map(suggestion => (
            <li key={suggestion.id} className="list__item">
              <div className="flex flex-between flex-wrap">
                <div>
                  <p className="list__label">
                    {suggestion.channel} · {suggestion.id}
                  </p>
                  <p className="list__value">{suggestion.summary}</p>
                </div>
                <div className="stack-sm align-end">
                  <span className={riskBadge[suggestion.risk]}>
                    {suggestion.requiresApproval ? 'Needs Approval' : 'Scoped'}
                  </span>
                  <small className="meta-text">{suggestion.dataScope}</small>
                </div>
              </div>
              <div className="flex flex-gap-sm mt-2">
                <button className="btn btn--ghost">Inspect prompt</button>
                <button className="btn btn--ghost">Approve & queue</button>
                <button className="btn btn--ghost">Request edits</button>
              </div>
            </li>
          ))}
        </ul>
      </div>

      <div className="drawer__section">
        <h4 className="card__title">AI Action Ledger</h4>
        <div className="timeline timeline--dense">
          {ledgerEntries.map(entry => (
            <div key={entry.id} className="timeline__item">
              <div className="timeline__marker" aria-hidden />
              <div className="timeline__content">
                <div className="flex flex-between">
                  <strong>{entry.action}</strong>
                  <span className={clsx('pill', ledgerTone[entry.status])}>
                    {entry.status}
                  </span>
                </div>
                <p className="card__subtitle">
                  Tier {entry.tier.replace('tier_', '').toUpperCase()} · {entry.actor}
                </p>
                <small className="meta-text">{entry.timestamp}</small>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}
