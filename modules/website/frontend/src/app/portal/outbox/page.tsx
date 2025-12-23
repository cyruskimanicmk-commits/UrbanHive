'use client'

import { AlertTriangle, CheckCircle2, Clock3, RefreshCcw, XCircle } from 'lucide-react'

import { RecordPage, useStageGates } from '@urbanhive/design-system'

const outboxItems = [
  {
    id: 'OUTBOX-1190',
    action: 'Bulk price update (12 plots)',
    state: 'Queued',
    attempts: 0,
    owner: 'Ops Automation',
    payload: 'plots:12 price:+5%',
    tone: 'pill--info',
  },
  {
    id: 'OUTBOX-1189',
    action: 'Archive plots after transfer',
    state: 'Failed',
    attempts: 2,
    owner: 'Projects',
    payload: 'plots:4 state:archived',
    tone: 'pill--critical',
  },
  {
    id: 'OUTBOX-1188',
    action: 'Dispatch campaign recap email',
    state: 'Queued',
    attempts: 1,
    owner: 'Marketing',
    payload: 'campaign:Counties Sunrise',
    tone: 'pill--info',
  },
]

export default function OutboxPage() {
  const stageGate = useStageGates({
    current: 'Pending Approval',
    allow: ['Retry all', 'Inspect payloads'],
    requiredNextStep: 'Connector health check',
  })

  const actions = [
    { id: 'retry-all', label: 'Retry all', onClick: () => {} },
    { id: 'inspect', label: 'Inspect payloads', onClick: () => {} },
  ]

  const tabs = [
    {
      id: 'queue',
      label: 'Queued Actions',
      content: (
        <section className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Queued Actions</h3>
              <p className="card__subtitle">Idempotent outbox with retries and cancel controls.</p>
            </div>
            <span className="pill pill--info">Shared</span>
          </div>
          <ul className="list list--bordered">
            {outboxItems.map(item => (
              <li key={item.id} className="list__item">
                <div className="flex flex-between">
                  <div>
                    <p className="list__label">{item.id}</p>
                    <p className="list__value">{item.action}</p>
                    <p className="card__subtitle">Owner: {item.owner}</p>
                  </div>
                  <span className={`pill ${item.tone}`}>{item.state}</span>
                </div>
                <p className="card__subtitle">Payload: {item.payload}</p>
                <div className="flex flex-gap-sm">
                  <button className="btn btn--ghost">
                    <Clock3 size={14} />
                    Inspect payload
                  </button>
                  <button className="btn btn--ghost">
                    <RefreshCcw size={14} />
                    Retry
                  </button>
                  <button className="btn btn--ghost">
                    <XCircle size={14} />
                    Cancel
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </section>
      ),
    },
    {
      id: 'health',
      label: 'Sync & Health',
      content: (
        <>
          <section className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Recent Syncs</h3>
                <p className="card__subtitle">Cross-module replay outcomes.</p>
              </div>
            </div>
            <div className="grid-auto">
              <div className="card card--compact">
                <p className="list__label">Marketing</p>
                <p className="list__value">4 queued · 1 failed · 0 blocked</p>
                <p className="card__subtitle">Campaign exports, creative approvals.</p>
              </div>
              <div className="card card--compact">
                <p className="list__label">REMS</p>
                <p className="list__value">2 queued · 0 failed</p>
                <p className="card__subtitle">Bulk plot updates and reservations.</p>
              </div>
              <div className="card card--compact">
                <p className="list__label">AFMS</p>
                <p className="list__value">0 queued · 0 failed</p>
                <p className="card__subtitle">Journal posts gate on approvals.</p>
              </div>
            </div>
          </section>

          <section className="split">
            <article className="card">
              <div className="card__header">
                <div>
                  <h3 className="card__title">Conflicts</h3>
                  <p className="card__subtitle">Field-level diffs with dual approval on merges.</p>
                </div>
              </div>
              <ul className="list list--bordered">
                <li className="list__item">
                  <div className="flex flex-between">
                    <p className="list__label">PLOT-19 · County mismatch</p>
                    <span className="pill pill--warning">Needs decision</span>
                  </div>
                  <p className="card__subtitle">
                    Local edit: Nairobi · Server: Kiambu. Requires Admin + Ops approval.
                  </p>
                  <div className="flex flex-gap-sm">
                    <button className="btn btn--ghost">Accept server</button>
                    <button className="btn btn--ghost">Propose override</button>
                  </div>
                </li>
              </ul>
            </article>

            <article className="card">
              <div className="card__header">
                <div>
                  <h3 className="card__title">Connector Health</h3>
                  <p className="card__subtitle">Retries, dead-letter signals, and last success times.</p>
                </div>
              </div>
              <div className="stack-md">
                <div className="status-row">
                  <CheckCircle2 color="var(--color-success)" size={16} />
                  <div>
                    <p className="list__label">Meta connector</p>
                    <p className="card__subtitle">Healthy · last sync 4m ago</p>
                  </div>
                </div>
                <div className="status-row">
                  <AlertTriangle color="var(--color-warning)" size={16} />
                  <div>
                    <p className="list__label">SMS gateway</p>
                    <p className="card__subtitle">1 retry in progress · DLQ empty</p>
                  </div>
                </div>
              </div>
            </article>
          </section>
        </>
      ),
    },
  ]

  return (
    <RecordPage
      title="Outbox"
      subtitle="Offline & Replay"
      facts={[
        { label: 'Queued', value: '3 actions' },
        { label: 'Failed', value: '1 action' },
        { label: 'Modules', value: 'Marketing · REMS · AFMS' },
        { label: 'Mode', value: 'Offline-first' },
      ]}
      stageGate={stageGate}
      actions={actions}
      tabs={tabs}
      timeline={
        <div className="alert-banner">
          <AlertTriangle size={16} />
          Offline-first: actions retry automatically when integration layer confirms idempotency.
        </div>
      }
      audit={null}
      syncState={{ status: 'synced', lastSync: '2m ago', offlineCount: 3 }}
    />
  )
}
