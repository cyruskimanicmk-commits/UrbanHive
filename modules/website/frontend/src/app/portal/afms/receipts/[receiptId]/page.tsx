'use client'

import { BadgeCheck, ShieldCheck, Wallet } from 'lucide-react'

import { RecordPage, useRBAC, useStageGates } from '@urbanhive/design-system'
import { DUAL_CONTROL, RBAC_RULES } from '@/constants/rbac'

const receiptFacts = [
  { label: 'Receipt', value: 'REC-88211' },
  { label: 'Customer', value: 'CUST-2190 · Ava Mwangi' },
  { label: 'Invoice', value: 'INV-22011' },
  { label: 'Amount', value: 'KES 4,200,000' },
  { label: 'Method', value: 'Bank Transfer · KCB Corporate' },
]

const applications = [
  { line: 'Deposit 20%', applied: 'KES 4,200,000', status: 'Reconciled', tone: 'status-badge--success' },
]

const timeline = [
  { title: 'Receipt created', detail: 'Captured from KCB feed', meta: 'Dec 12 · Actor: Finance Bot' },
  { title: 'Journal posted', detail: 'JRNL-55410 linked to receipt', meta: 'Dec 13 · Actor: AFMS' },
  { title: 'Reconciled', detail: 'Bank statement line STMT-00991 matched', meta: 'Dec 13 · Actor: Finance Ops' },
]

export default function ReceiptRecordPage() {
  const scopes = ['afms.*']
  const rbac = useRBAC(scopes, { rules: RBAC_RULES, dualControl: DUAL_CONTROL })

  const stageGate = useStageGates({
    current: 'Reconciled',
    allow: ['Mark cleared', 'Reassign'],
    requiredNextStep: 'Post to GL',
    requiresDualControl: rbac.requiresDualControl({ resource: 'afms.receipt', action: 'mark-cleared' }),
  })

  const actions = [
    {
      id: 'mark-cleared',
      label: 'Mark cleared',
      onClick: () => {},
      disabled: !rbac.can({ resource: 'afms.receipt', action: 'mark-cleared' }),
      requiresDualControl: rbac.requiresDualControl({ resource: 'afms.receipt', action: 'mark-cleared' }),
    },
    {
      id: 'reassign',
      label: 'Reassign receipt',
      onClick: () => {},
      disabled: !rbac.can({ resource: 'afms.receipt', action: 'mark-cleared' }),
    },
  ]

  const tabs = [
    {
      id: 'applications',
      label: 'Applications',
      content: (
        <div className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Applications</h3>
              <p className="card__subtitle">Applied to schedule lines with idempotent references.</p>
            </div>
            <BadgeCheck />
          </div>
          <table className="table table--compact">
            <thead>
              <tr>
                <th>Line</th>
                <th>Applied</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {applications.map(item => (
                <tr key={item.line}>
                  <td>{item.line}</td>
                  <td>{item.applied}</td>
                  <td>
                    <span className={`status-badge ${item.tone}`}>{item.status}</span>
                  </td>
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
      title="REC-88211 · Deal 40921"
      subtitle="Receipt"
      facts={receiptFacts}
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
          Dual-control required for cleared status and GL postings.
        </div>
      }
      syncState={{ status: 'synced', lastSync: '4m ago', offlineCount: 0 }}
    />
  )
}
