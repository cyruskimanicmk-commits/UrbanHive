'use client'

import { FileText, ShieldCheck, Wallet } from 'lucide-react'

import { RecordPage, useRBAC, useStageGates } from '@urbanhive/design-system'
import { DUAL_CONTROL, RBAC_RULES } from '@/constants/rbac'

const invoiceFacts = [
  { label: 'Invoice', value: 'INV-22011' },
  { label: 'Customer', value: 'CUST-2190 · Ava Mwangi' },
  { label: 'Deal', value: 'DEAL-40921' },
  { label: 'Amount', value: 'KES 10,500,000' },
]

const lines = [
  { line: 'Deposit 20%', amount: 'KES 4,200,000', status: 'Posted', tone: 'status-badge--success' },
  { line: 'Installment 1', amount: 'KES 2,100,000', status: 'Pending', tone: 'status-badge--warning' },
  { line: 'Final Payment', amount: 'KES 4,200,000', status: 'Scheduled', tone: 'status-badge--info' },
]

const timeline = [
  { title: 'Invoice created', detail: 'Generated from payment schedule', meta: 'Dec 12 · Actor: Sales Ops' },
  { title: 'Deposit posted', detail: 'AFMS journal JRNL-55410 linked', meta: 'Dec 13 · Actor: Finance Bot' },
]

export default function InvoiceRecordPage() {
  const scopes = ['afms.*']
  const rbac = useRBAC(scopes, { rules: RBAC_RULES, dualControl: DUAL_CONTROL })

  const stageGate = useStageGates({
    current: 'Posted',
    allow: ['Request void', 'Trigger receipt'],
    requiredNextStep: 'Installment clearance',
    requiresDualControl: rbac.requiresDualControl({ resource: 'afms.invoice', action: 'post' }),
  })

  const actions = [
    {
      id: 'post',
      label: 'Post invoice',
      onClick: () => {},
      disabled: !rbac.can({ resource: 'afms.invoice', action: 'post' }),
      requiresDualControl: rbac.requiresDualControl({ resource: 'afms.invoice', action: 'post' }),
    },
    {
      id: 'void',
      label: 'Request void',
      onClick: () => {},
      disabled: !rbac.can({ resource: 'afms.invoice', action: 'post' }),
      requiresDualControl: rbac.requiresDualControl({ resource: 'afms.invoice', action: 'post' }),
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
              <h3 className="card__title">Invoice Lines</h3>
              <p className="card__subtitle">Immutable lines synced from REMS schedule.</p>
            </div>
            <FileText />
          </div>
          <table className="table table--compact">
            <thead>
              <tr>
                <th>Line</th>
                <th>Amount</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {lines.map(line => (
                <tr key={line.line}>
                  <td>{line.line}</td>
                  <td>{line.amount}</td>
                  <td>
                    <span className={`status-badge ${line.tone}`}>{line.status}</span>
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
      title="INV-22011 · Deal 40921"
      subtitle="Invoice"
      facts={invoiceFacts}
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
          Dual-control required for postings and voids.
        </div>
      }
      syncState={{ status: 'synced', lastSync: '5m ago', offlineCount: 0 }}
    />
  )
}
