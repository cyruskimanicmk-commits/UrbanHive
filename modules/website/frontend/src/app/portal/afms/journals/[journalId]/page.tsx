'use client'

import { FileSearch, ShieldCheck, Wallet } from 'lucide-react'

import { RecordPage, useRBAC, useStageGates } from '@urbanhive/design-system'
import { DUAL_CONTROL, RBAC_RULES } from '@/constants/rbac'

const journalFacts = [
  { label: 'Journal', value: 'JRNL-55410' },
  { label: 'Type', value: 'Receipt' },
  { label: 'Source', value: 'REC-88211' },
  { label: 'Status', value: 'Posted' },
]

const lines = [
  { account: 'Cashbook Control', debit: 'KES 4,200,000', credit: '–' },
  { account: 'Accounts Receivable', debit: '–', credit: 'KES 4,200,000' },
]

const timeline = [
  { title: 'Journal created', detail: 'Posted from receipt REC-88211', meta: 'Dec 13 · Actor: Finance Bot' },
  { title: 'Reconciled', detail: 'Matched to statement STMT-00991', meta: 'Dec 13 · Actor: Finance Ops' },
]

export default function JournalRecordPage() {
  const scopes = ['afms.*']
  const rbac = useRBAC(scopes, { rules: RBAC_RULES, dualControl: DUAL_CONTROL })

  const stageGate = useStageGates({
    current: 'Posted',
    allow: ['Reverse', 'Repost'],
    requiredNextStep: 'Reconciliation check',
    requiresDualControl: rbac.requiresDualControl({ resource: 'afms.journal', action: 'post' }),
  })

  const actions = [
    {
      id: 'post',
      label: 'Post journal',
      onClick: () => {},
      disabled: !rbac.can({ resource: 'afms.journal', action: 'post' }),
      requiresDualControl: rbac.requiresDualControl({ resource: 'afms.journal', action: 'post' }),
    },
    {
      id: 'reverse',
      label: 'Reverse',
      onClick: () => {},
      disabled: !rbac.can({ resource: 'afms.journal', action: 'post' }),
    },
  ]

  const tabs = [
    {
      id: 'lines',
      label: 'Lines',
      content: (
        <div className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Journal Lines</h3>
              <p className="card__subtitle">Balanced entries with dimensions enforced.</p>
            </div>
            <Wallet />
          </div>
          <table className="table table--compact">
            <thead>
              <tr>
                <th>Account</th>
                <th>Debit</th>
                <th>Credit</th>
              </tr>
            </thead>
            <tbody>
              {lines.map(line => (
                <tr key={line.account}>
                  <td>{line.account}</td>
                  <td>{line.debit}</td>
                  <td>{line.credit}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ),
    },
    {
      id: 'audit',
      label: 'Audit',
      content: <p className="text-muted">Immutable audit log will render here.</p>,
    },
  ]

  return (
    <RecordPage
      title="JRNL-55410 · Receipt"
      subtitle="Journal"
      facts={journalFacts}
      stageGate={stageGate}
      actions={actions}
      tabs={tabs}
      timeline={
        <div className="timeline">
          {timeline.map(item => (
            <div key={item.title} className="timeline__item">
              <div className="timeline__marker" />
              <div className="timeline__content">
                <strong>{item.title}</strong>
                <p className="card__subtitle">{item.detail}</p>
                <small className="meta-text">{item.meta}</small>
              </div>
            </div>
          ))}
        </div>
      }
      audit={
        <div className="alert-banner">
          <ShieldCheck size={16} />
          Dual-control required for posting and reversals.
        </div>
      }
      syncState={{ status: 'synced', lastSync: '3m ago', offlineCount: 0 }}
    />
  )
}
