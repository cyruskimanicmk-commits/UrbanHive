 'use client'

import {
  AlertTriangle,
  BadgeDollarSign,
  CreditCard,
  Handshake,
  LineChart,
  Mail,
  ShieldCheck,
  Users,
} from 'lucide-react'

import { RecordPage, useStageGates } from '@urbanhive/design-system'
import { KpiTile } from '@/components/design-system'

const KPI_DATA = [
  {
    label: 'Active Leads',
    value: '1,284',
    deltaLabel: '+8% vs last week',
    trend: 'up' as const,
    icon: <Users />,
  },
  {
    label: 'Reservations',
    value: '312',
    deltaLabel: '+21 in last 7d',
    trend: 'up' as const,
    icon: <Handshake />,
  },
  {
    label: 'Cleared Deposits',
    value: 'KES 184M',
    deltaLabel: '92% of target',
    trend: 'neutral' as const,
    icon: <CreditCard />,
  },
  {
    label: 'Reconciliation Backlog',
    value: '18 items',
    deltaLabel: '↓ 5 vs yesterday',
    trend: 'down' as const,
    icon: <BadgeDollarSign />,
  },
]

const DRILL_TILES = [
  {
    title: 'Lead Funnel',
    body: '41% moving from discovery → qualified, 23 leads pending consent confirmation.',
    cta: 'Open Leads Inbox',
    badge: 'Sales',
  },
  {
    title: 'Marketing Efficiency',
    body: 'KES 2.1M spend with 4.6x ROAS on gated creatives linked to AFMS conversions.',
    cta: 'View Campaigns',
    badge: 'Marketing',
  },
  {
    title: 'Finance Handoff',
    body: '12 deals awaiting cleared final payment before transfer workflow can complete.',
    cta: 'See Deal Readiness',
    badge: 'Finance',
  },
]

const APPROVALS = [
  {
    title: 'Deal Upgrade – DEAL-40921',
    state: 'Pending Review',
    detail: 'Payment schedule change requires Admin1 + Admin2',
    time: '5 min ago',
  },
  {
    title: 'Refund – RECEIPT-98112',
    state: 'Draft',
    detail: 'Awaiting supporting docs',
    time: '32 min ago',
  },
]

const TRANSFER_BLOCKERS = [
  {
    deal: 'DEAL-37210',
    issue: 'Missing KYC documents',
    owner: 'Sales Ops',
    blocker: 'Document Pack',
  },
  {
    deal: 'DEAL-35544',
    issue: 'Final payment not cleared',
    owner: 'Finance',
    blocker: 'AFMS',
  },
  {
    deal: 'DEAL-34781',
    issue: 'Survey discrepancy',
    owner: 'Projects',
    blocker: 'Inventory',
  },
]

export default function UnifiedDashboardPage() {
  const stageGate = useStageGates({
    current: 'Approved',
    allow: ['Dispatch updates', 'Admin trace'],
    requiredNextStep: 'Monitor outbox',
  })

  const tabs = [
    {
      id: 'overview',
      label: 'Overview',
      content: (
        <>
          <section className="kpi-grid">
            {KPI_DATA.map(tile => (
              <KpiTile
                key={tile.label}
                label={tile.label}
                value={tile.value}
                deltaLabel={tile.deltaLabel}
                trend={tile.trend}
                icon={tile.icon}
              />
            ))}
          </section>

          <section className="panel-grid section-spacing">
            <article className="card">
              <div className="card__header">
                <div>
                  <h3 className="card__title">Drill Down Tiles</h3>
                  <p className="card__subtitle">
                    Click through for filtered queues with preserved context & shared IDs.
                  </p>
                </div>
              </div>
              <div className="grid-auto">
                {DRILL_TILES.map(tile => (
                  <div key={tile.title} className="card card--compact">
                    <span
                      className={`badge badge--${
                        tile.badge === 'Sales'
                          ? 'ops'
                          : tile.badge === 'Marketing'
                            ? 'marketing'
                            : 'finance'
                      }`}
                    >
                      {tile.badge}
                    </span>
                    <h4 className="card__title">{tile.title}</h4>
                    <p className="card__subtitle">{tile.body}</p>
                    <button className="btn btn--ghost fit-content">{tile.cta}</button>
                  </div>
                ))}
              </div>
            </article>

            <article className="card">
              <div className="card__header">
                <div>
                  <h3 className="card__title">Approvals & Dual Control</h3>
                  <p className="card__subtitle">
                    Draft → Pending Review → Approved → Executed → Rolled Back
                  </p>
                </div>
                <span className="status-badge status-badge--info">Action Required</span>
              </div>
              <ul className="list list--bordered">
                {APPROVALS.map(item => (
                  <li key={item.title} className="list__item">
                    <div className="flex flex-between">
                      <div>
                        <p className="list__value">{item.title}</p>
                        <p className="card__subtitle">{item.detail}</p>
                      </div>
                      <div className="text-right">
                        <span className="pill pill--info">{item.state}</span>
                        <p className="card__subtitle">{item.time}</p>
                      </div>
                    </div>
                  </li>
                ))}
              </ul>
              <div className="card__footer">
                <span>Admin1 + Admin2 signatures enforced</span>
                <button className="btn btn--ghost">Open Approvals Inbox</button>
              </div>
            </article>

            <article className="card">
              <div className="card__header">
                <div>
                  <h3 className="card__title">Transfer Blockers</h3>
                  <p className="card__subtitle">
                    Deal health merges KYC, AFMS milestones, tasks, and docs.
                  </p>
                </div>
                <AlertTriangle color="var(--color-warning)" />
              </div>
              <table className="table table--compact">
                <thead>
                  <tr>
                    <th>Deal</th>
                    <th>Issue</th>
                    <th>Owner</th>
                    <th>Gate</th>
                  </tr>
                </thead>
                <tbody>
                  {TRANSFER_BLOCKERS.map(row => (
                    <tr key={row.deal}>
                      <td>{row.deal}</td>
                      <td>{row.issue}</td>
                      <td>{row.owner}</td>
                      <td>
                        <span className="pill pill--warning">{row.blocker}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </article>

            <article className="card">
              <div className="card__header">
                <div>
                  <h3 className="card__title">Role Specific Views</h3>
                  <p className="card__subtitle">
                    Sales, Marketing, Finance each focus on their narrative slice.
                  </p>
                </div>
                <LineChart />
              </div>
              <div className="grid-two">
                <div className="card">
                  <h4 className="card__title">Sales Pipeline</h4>
                  <p className="card__subtitle">
                    152 in Discovery • 298 Qualified • 74 Pending Reservation
                  </p>
                  <div className="timeline">
                    <div className="timeline__item">
                      <div className="timeline__marker" />
                      <div className="timeline__content">
                        <strong>Site Visits</strong>
                        <p className="card__subtitle">
                          32 scheduled this week with route optimization + consent checks.
                        </p>
                      </div>
                    </div>
                    <div className="timeline__item">
                      <div className="timeline__marker" />
                      <div className="timeline__content">
                        <strong>Consent & Preferences</strong>
                        <p className="card__subtitle">
                          Consent surfaces synced to marketing + AFMS with channel restrictions.
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
                <div className="card">
                  <h4 className="card__title">Marketing Orchestration</h4>
                  <p className="card__subtitle">
                    UTM/click IDs join with AFMS receipts to verify conversions.
                  </p>
                  <div className="timeline">
                    <div className="timeline__item">
                      <div className="timeline__marker" />
                      <div className="timeline__content">
                        <strong>Audience Governance</strong>
                        <p className="card__subtitle">
                          Consent-safe, SoD enforced for exports, masked PII for non-admin roles.
                        </p>
                      </div>
                    </div>
                    <div className="timeline__item">
                      <div className="timeline__marker" />
                      <div className="timeline__content">
                        <strong>Offline Outbox</strong>
                        <p className="card__subtitle">
                          Cross-module queue with idempotent keys and retries per connector.
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </article>
          </section>
        </>
      ),
    },
  ]

  const actions = [
    {
      id: 'admin-trace',
      label: 'Admin Trace',
      onClick: () => {},
    },
    {
      id: 'dispatch-updates',
      label: 'Dispatch Updates',
      onClick: () => {},
    },
  ]

  return (
    <RecordPage
      title="Unified Narrative"
      subtitle="Lead → Deal → Payment Schedule → Receipt → Journal → Reports"
      facts={[
        { label: 'Leads', value: '1,284' },
        { label: 'Deals', value: '312' },
        { label: 'Receipts', value: 'KES 184M' },
        { label: 'Backlog', value: '18 items' },
      ]}
      stageGate={stageGate}
      actions={actions}
      tabs={tabs}
      timeline={null}
    />
  )
}
