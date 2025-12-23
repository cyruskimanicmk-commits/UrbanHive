import {
  AlertTriangle,
  CalendarCheck,
  CheckCircle2,
  ClipboardList,
  FileCheck,
  Files,
  ShieldCheck,
  UploadCloud,
} from 'lucide-react'

import { RecordPage, useRBAC, useStageGates } from '@urbanhive/design-system'
import { DUAL_CONTROL, RBAC_RULES } from '@/constants/rbac'

const reservationSummary = [
  { label: 'Deal ID', value: 'DEAL-40921' },
  { label: 'Plot', value: 'Plot 18 · Ridgeview Kiambu' },
  { label: 'Customer', value: 'Ava Mwangi · CUST-2190' },
  { label: 'Reservation Date', value: 'Dec 12, 2025' },
  { label: 'Sales Owner', value: 'David Okello' },
]

const paymentSchedule = [
  {
    milestone: 'Deposit 20%',
    due: 'Dec 20',
    status: 'Cleared',
    statusClass: 'status-badge--success',
    amount: 'KES 4.2M',
  },
  {
    milestone: 'Installment 1',
    due: 'Jan 25',
    status: 'Pending AFMS confirmation',
    statusClass: 'status-badge--warning',
    amount: 'KES 2.1M',
  },
  {
    milestone: 'Final Payment',
    due: 'Mar 15',
    status: 'Scheduled',
    statusClass: 'status-badge--info',
    amount: 'KES 4.2M',
  },
]

const documentsChecklist = [
  { label: 'Reservation Agreement', state: 'Complete', tone: 'status-badge--success' },
  { label: 'KYC Pack', state: 'Pending', tone: 'status-badge--warning' },
  { label: 'Transfer Pack', state: 'Awaiting Finance', tone: 'status-badge--info' },
  { label: 'Digital Signatures', state: 'Scheduled', tone: 'status-badge--info' },
]

const taskApprovals = [
  {
    title: 'Deal Health Review',
    owner: 'Sales Manager',
    state: 'Pending Review',
    tone: 'pill--warning',
    detail: 'Requires Admin step-up for payment plan edit',
  },
  {
    title: 'Transfer Workflow',
    owner: 'Projects',
    state: 'Draft',
    tone: 'pill--info',
    detail: 'Document pack incomplete',
  },
  {
    title: 'Finance Snapshot',
    owner: 'AFMS',
    state: 'Locked',
    tone: 'pill--critical',
    detail: 'Final payment cannot post before diary cut-off',
  },
]

const auditTimeline = [
  {
    title: 'Payment Schedule Requested',
    detail: 'Integration layer issued AFMS task with idempotency key DEAL-40921-PMT-1.',
    meta: 'Dec 12 • 11:34 AM · Actor: Ava Njoroge',
  },
  {
    title: 'AFMS Cleared Deposit',
    detail: 'Receipt REC-88211 matched to statement line STMT-00991.',
    meta: 'Dec 13 • 09:18 AM · Actor: Finance Bot',
  },
  {
    title: 'Transfer Blocker Raised',
    detail: 'Missing KYC doc flagged. Dual approval required before override.',
    meta: 'Dec 15 • 08:45 PM · Actor: Compliance',
  },
]

export default function DealWorkspacePage() {
  const scopes = ['rems.*', 'afms.*']
  const rbac = useRBAC(scopes, { rules: RBAC_RULES, dualControl: DUAL_CONTROL })

  const stageGate = useStageGates({
    current: 'Pending Approval',
    allow: ['Prepare transfer', 'Request compliance review'],
    disabledReason: 'Awaiting finance lock',
    requiredNextStep: 'Finance snapshot',
    requiresDualControl: rbac.requiresDualControl({ resource: 'rems.deal', action: 'prepare-transfer' }),
  })

  const actions = [
    {
      id: 'step-up',
      label: 'Step-up audit',
      onClick: () => {},
      disabled: !rbac.can({ resource: 'rems.deal', action: 'request-compliance' }),
      requiresDualControl: rbac.requiresDualControl({ resource: 'rems.deal', action: 'request-compliance' }),
    },
    {
      id: 'prepare-transfer',
      label: 'Prepare transfer',
      onClick: () => {},
      disabled: !rbac.can({ resource: 'rems.deal', action: 'prepare-transfer' }),
      requiresDualControl: rbac.requiresDualControl({ resource: 'rems.deal', action: 'prepare-transfer' }),
    },
    {
      id: 'request-change',
      label: 'Request schedule change',
      onClick: () => {},
      disabled: !rbac.can({ resource: 'rems.deal', action: 'prepare-transfer' }),
    },
  ]

  const tabs = [
    {
      id: 'summary',
      label: 'Summary',
      content: (
        <section className="split">
          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Reservation Summary</h3>
                <p className="card__subtitle">
                  All IDs remain shareable for deep links (ListingId, PlotId, DealId, CustomerId).
                </p>
              </div>
            </div>
            <ul className="list">
              {reservationSummary.map(item => (
                <li key={item.label}>
                  <p className="list__label">{item.label}</p>
                  <p className="list__value">{item.value}</p>
                </li>
              ))}
            </ul>
          </article>

          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Deal Health</h3>
                <p className="card__subtitle">
                  Combines arrears risk, documents, stalled tasks, and transfer blockers.
                </p>
              </div>
              <span className="pill pill--warning">Moderate risk</span>
            </div>
            <ul className="list">
              <li>
                <p className="list__label">Arrears Risk</p>
                <p className="list__value">
                  0 days overdue · <span className="badge badge--finance">Healthy</span>
                </p>
              </li>
              <li>
                <p className="list__label">Documents</p>
                <p className="list__value">1 blocker (KYC outstanding)</p>
              </li>
              <li>
                <p className="list__label">Tasks</p>
                <p className="list__value">2 pending approvals</p>
              </li>
            </ul>
          </article>
        </section>
      ),
    },
    {
      id: 'payments',
      label: 'Payment Plan',
      content: (
        <section className="split">
          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Payment Schedule</h3>
                <p className="card__subtitle">Write actions flow via integration layer with idempotency + audit.</p>
              </div>
              <button className="btn btn--ghost" disabled={!rbac.can({ resource: 'rems.deal', action: 'prepare-transfer' })}>
                <UploadCloud size={16} />
                Request change
              </button>
            </div>
            <table className="table table--compact">
              <thead>
                <tr>
                  <th>Milestone</th>
                  <th>Due</th>
                  <th>Status</th>
                  <th>Amount</th>
                </tr>
              </thead>
              <tbody>
                {paymentSchedule.map(row => (
                  <tr key={row.milestone}>
                    <td>{row.milestone}</td>
                    <td>{row.due}</td>
                    <td>
                      <span className={`status-badge ${row.statusClass}`}>{row.status}</span>
                    </td>
                    <td>{row.amount}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </article>

          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Finance Snapshot</h3>
                <p className="card__subtitle">AFMS authoritative data, no ledger edits allowed from REMS surface.</p>
              </div>
              <CheckCircle2 color="var(--color-success)" />
            </div>
            <ul className="list">
              <li>
                <p className="list__label">Cleared Amount</p>
                <p className="list__value">KES 4.2M</p>
              </li>
              <li>
                <p className="list__label">Outstanding</p>
                <p className="list__value">
                  KES 6.3M · <span className="pill pill--warning">Awaiting AFMS</span>
                </p>
              </li>
              <li>
                <p className="list__label">Journal Links</p>
                <p className="list__value">JRNL-55410 · JRNL-55411</p>
              </li>
            </ul>
          </article>
        </section>
      ),
    },
    {
      id: 'documents',
      label: 'Docs & Tasks',
      content: (
        <section className="split">
          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Document Checklist</h3>
                <p className="card__subtitle">Enforced gate rules before transfer completion.</p>
              </div>
              <FileCheck />
            </div>
            <div className="grid-auto">
              {documentsChecklist.map(doc => (
                <div key={doc.label} className="card card--compact">
                  <p className="list__label">{doc.label}</p>
                  <span className={`status-badge ${doc.tone}`}>{doc.state}</span>
                </div>
              ))}
            </div>
          </article>

          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Tasks & Approvals</h3>
                <p className="card__subtitle">Dual control enforced for spend changes, refunds, and token rotation.</p>
              </div>
              <ClipboardList />
            </div>
            <ul className="list list--bordered">
              {taskApprovals.map(task => (
                <li key={task.title} className="list__item">
                  <div className="list__value">{task.title}</div>
                  <p className="card__subtitle">{task.detail}</p>
                  <div className="flex flex-between">
                    <span className="card__subtitle">{task.owner}</span>
                    <span className={`pill ${task.tone}`}>{task.state}</span>
                  </div>
                </li>
              ))}
            </ul>
          </article>
        </section>
      ),
    },
  ]

  return (
    <RecordPage
      title="DEAL-40921 · Plot 18 Ridgeview"
      subtitle="Deal Workspace"
      facts={reservationSummary.map(item => ({ label: item.label, value: item.value }))}
      stageGate={stageGate}
      actions={actions}
      tabs={tabs}
      timeline={
        <div className="timeline timeline--dense">
          {auditTimeline.map(item => (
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
          <AlertTriangle size={16} />
          Transfer cannot finalize until AFMS confirms cleared final payment and documents reach 100%.
        </div>
      }
      syncState={{ status: 'synced', lastSync: '2m ago', offlineCount: 0 }}
    />
  )
}
