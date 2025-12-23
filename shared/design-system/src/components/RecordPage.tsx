// @ts-nocheck
'use client'

import type { ReactNode } from 'react'

import type { RecordAction, RecordTab, StageGateState } from '../types'
import { SyncStatusPill } from './SyncStatusPill'

type Props = {
  title: string
  subtitle?: string
  facts?: Array<{ label: string; value: ReactNode }>
  stageGate: StageGateState
  actions?: RecordAction[]
  tabs: RecordTab[]
  timeline?: ReactNode
  audit?: ReactNode
  syncState?: {
    status: 'local' | 'queued' | 'synced' | 'failed'
    lastSync?: string
    offlineCount?: number
  }
}

export function RecordPage({
  title,
  subtitle,
  facts = [],
  stageGate,
  actions = [],
  tabs,
  timeline,
  audit,
  syncState,
}: Props) {
  return (
    <div className="record-page">
      <header className="record-page__header">
        <div>
          <p className="eyebrow">{subtitle}</p>
          <h1>{title}</h1>
          <div className="fact-grid">
            {facts.map(fact => (
              <div key={fact.label} className="fact">
                <span className="fact__label">{fact.label}</span>
                <span className="fact__value">{fact.value}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="record-page__actions">
          <div className="stage-gate">
            <span className="badge">{stageGate.current}</span>
            {stageGate.disabledReason && (
              <span className="hint">
                Disabled: {stageGate.disabledReason} {stageGate.requiredNextStep && `· Next: ${stageGate.requiredNextStep}`}
              </span>
            )}
          </div>
          <div className="actions-bar">
            {actions.map(action => (
              <button
                key={action.id}
                type="button"
                className="pill-button"
                disabled={action.disabled}
                title={action.disabledReason}
                onClick={action.onClick}
              >
                {action.label}
                {action.requiresDualControl && <span className="badge badge--ops">Dual</span>}
              </button>
            ))}
          </div>
          {syncState && (
            <div className="sync-inline">
              <SyncStatusPill status={syncState.status} />
              <small>{syncState.lastSync}</small>
            </div>
          )}
        </div>
      </header>

      <div className="record-page__body">
        <div className="tabs">
          {tabs.map(tab => (
            <section key={tab.id} className="tab-panel">
              <h3>{tab.label}</h3>
              {tab.content}
            </section>
          ))}
        </div>
        <aside className="record-page__rail">
          {timeline}
          {audit}
        </aside>
      </div>
    </div>
  )
}
