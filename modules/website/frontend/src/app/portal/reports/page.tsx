 'use client'

import {
  BarChart2,
  FileSpreadsheet,
  PieChart,
  Printer,
  ShieldCheck,
  Zap,
} from 'lucide-react'

import { RecordPage, useStageGates } from '@urbanhive/design-system'

const reportCategories = [
  {
    heading: 'Sales & Pipeline',
    reports: [
      'Sales performance by county',
      'Lead → Deal conversion funnel',
      'Reservation velocity & aging',
    ],
  },
  {
    heading: 'Profitability & Cash',
    reports: [
      'Project profitability',
      'Cleared vs pending milestones',
      'Cash flow & arrears outlook',
    ],
  },
  {
    heading: 'Commissions & Expenses',
    reports: [
      'Commission statements',
      'Expense linkage to procurement',
      'Vendor exposure',
    ],
  },
  {
    heading: 'Marketing Performance',
    reports: [
      'Campaign ROI (AFMS confirmed)',
      'Channel attribution',
      'Content calendar adherence',
    ],
  },
]

const drillHierarchy = [
  { level: 'Report Line', detail: 'Sales by county' },
  { level: 'Journal', detail: 'JRNL-55410' },
  { level: 'Receipt', detail: 'REC-88211' },
  { level: 'Statement Line', detail: 'STMT-00991' },
  { level: 'Evidence Pack', detail: 'Docs bundle · signed' },
]

const exports = [
  {
    id: 'EXPORT-1221',
    report: 'Profitability by Project',
    status: 'Pending Approval',
    tone: 'status-badge--warning',
    owner: 'Finance Ops',
  },
  {
    id: 'EXPORT-1220',
    report: 'Marketing ROI (Confirmed conversions)',
    status: 'Completed',
    tone: 'status-badge--success',
    owner: 'Marketing Analytics',
  },
]

const observability = [
  { label: 'Connector health', value: 'All green', tone: 'status-badge--success' },
  { label: 'DLQ backlog', value: '2 events · Investigate', tone: 'status-badge--warning' },
  { label: 'Report build jobs', value: '4 processing · 12 ready', tone: 'status-badge--info' },
]

export default function ReportsHubPage() {
  const stageGate = useStageGates({
    current: 'Approved',
    allow: ['Print view', 'Schedule delivery', 'Request export'],
    requiredNextStep: 'Review exports',
  })

  const actions = [
    { id: 'print', label: 'Print current view', onClick: () => {} },
    { id: 'schedule', label: 'Schedule delivery', onClick: () => {} },
    { id: 'export', label: 'Request export', onClick: () => {} },
  ]

  const tabs = [
    {
      id: 'catalog',
      label: 'Report Catalog',
      content: (
        <section className="grid-two">
          {reportCategories.map(category => (
            <article key={category.heading} className="card">
              <div className="card__header">
                <div>
                  <h3 className="card__title">{category.heading}</h3>
                  <p className="card__subtitle">RBAC ensures only permitted modules surface here.</p>
                </div>
                <PieChart size={18} />
              </div>
              <ul className="list">
                {category.reports.map(report => (
                  <li key={report}>
                    <p className="list__value">{report}</p>
                    <button className="btn btn--ghost">Open</button>
                  </li>
                ))}
              </ul>
            </article>
          ))}
        </section>
      ),
    },
    {
      id: 'drill',
      label: 'Drill & Exports',
      content: (
        <section className="split">
          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Drill-down Journey</h3>
                <p className="card__subtitle">
                  Lead → Deal → Payment → Journal → Evidence. No broken navigation.
                </p>
              </div>
              <FileSpreadsheet />
            </div>
            <div className="timeline timeline--dense">
              {drillHierarchy.map(step => (
                <div key={step.level} className="timeline__item">
                  <div className="timeline__marker" />
                  <div className="timeline__content">
                    <strong>{step.level}</strong>
                    <p className="card__subtitle">{step.detail}</p>
                  </div>
                </div>
              ))}
            </div>
          </article>

          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Controlled Exports</h3>
                <p className="card__subtitle">Watermarks, logs, and step-up verification.</p>
              </div>
              <BarChart2 />
            </div>
            <ul className="list list--bordered">
              {exports.map(item => (
                <li key={item.id} className="list__item">
                  <div className="flex flex-between">
                    <div>
                      <p className="list__label">{item.id}</p>
                      <p className="list__value">{item.report}</p>
                    </div>
                    <span className={`status-badge ${item.tone}`}>{item.status}</span>
                  </div>
                  <p className="card__subtitle">Owner: {item.owner}</p>
                  <div className="flex flex-gap-sm">
                    <button className="btn btn--ghost">View audit trail</button>
                    <button className="btn btn--ghost">Approve</button>
                  </div>
                </li>
              ))}
            </ul>
          </article>
        </section>
      ),
    },
    {
      id: 'observability',
      label: 'Observability',
      content: (
        <section className="split">
          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Observability</h3>
                <p className="card__subtitle">Admins see connector health and job progress.</p>
              </div>
            </div>
            <ul className="list">
              {observability.map(item => (
                <li key={item.label}>
                  <p className="list__label">{item.label}</p>
                  <p className="list__value">
                    {item.value} ·{' '}
                    <span className={`status-badge ${item.tone}`}>{item.tone.replace('status-badge--', '')}</span>
                  </p>
                </li>
              ))}
            </ul>
          </article>

          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Evidence Packs</h3>
                <p className="card__subtitle">Zip bundles with trails of documents + signatures.</p>
              </div>
              <button className="btn btn--ghost">
                <Printer size={16} />
                Prepare pack
              </button>
            </div>
            <div className="stack-md">
              <div className="card card--compact">
                <p className="list__label">Evidence Pack</p>
                <p className="list__value">EVP-1299 · Ridgeview Transfer</p>
                <p className="card__subtitle">
                  Contains registration docs, KRA certs, signed contracts, and AFMS confirmations.
                </p>
                <div className="flex flex-gap-sm">
                  <button className="btn btn--ghost">View</button>
                  <button className="btn btn--ghost">Download</button>
                </div>
              </div>
              <div className="card card--compact">
                <p className="list__label">AI Ledger</p>
                <p className="list__value">3 proposed summaries · 1 approved</p>
                <p className="card__subtitle">
                  AI proposals logged per record, with data scope and approvals.
                </p>
              </div>
            </div>
          </article>
        </section>
      ),
    },
  ]

  return (
    <RecordPage
      title="Unified Analytics → Finance Integrity → Drill-down Evidence"
      subtitle="Reports Hub"
      facts={[
        { label: 'Categories', value: reportCategories.length },
        { label: 'Exports Pending', value: exports.filter(e => e.status === 'Pending Approval').length },
        { label: 'Observability', value: 'All green' },
        { label: 'Evidence Packs', value: 'EVP-1299 ready' },
      ]}
      stageGate={stageGate}
      actions={actions}
      tabs={tabs}
      timeline={null}
      audit={null}
      syncState={{ status: 'synced', lastSync: '6m ago', offlineCount: 0 }}
    />
  )
}
