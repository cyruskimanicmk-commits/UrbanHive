 'use client'

import {
  AlertTriangle,
  Download,
  Filter,
  Layers,
  MapPin,
  Shield,
  UploadCloud,
} from 'lucide-react'

import { RecordPage, useRBAC, useStageGates } from '@urbanhive/design-system'
import { DUAL_CONTROL, RBAC_RULES } from '@/constants/rbac'

const inventoryFilters = [
  'County: Kiambu',
  'Sub County: Ruiru East',
  'Project: Ridgeview',
  'State: Available',
]

const inventoryRows = [
  {
    plotId: 'PLOT-18',
    project: 'Ridgeview Kiambu',
    county: 'Kiambu',
    status: 'Available',
    statusClass: 'status-badge--success',
    area: '0.25 Ha',
    price: 'KES 21M',
    coordinates: '1.2361° S, 36.8932° E',
  },
  {
    plotId: 'PLOT-19',
    project: 'Ridgeview Kiambu',
    county: 'Kiambu',
    status: 'Reserved',
    statusClass: 'status-badge--warning',
    area: '0.22 Ha',
    price: 'KES 18M',
    coordinates: '1.2365° S, 36.8938° E',
  },
  {
    plotId: 'PLOT-04',
    project: 'Makutano Heights',
    county: 'Machakos',
    status: 'Locked',
    statusClass: 'status-badge--info',
    area: '0.30 Ha',
    price: 'KES 25M',
    coordinates: '1.5001° S, 37.2650° E',
  },
  {
    plotId: 'PLOT-07',
    project: 'Makutano Heights',
    county: 'Machakos',
    status: 'Sold',
    statusClass: 'status-badge--danger',
    area: '0.32 Ha',
    price: 'KES 28M',
    coordinates: '1.5012° S, 37.2654° E',
  },
]

const stateBadges = [
  { label: 'Draft', tone: 'status-badge--info', description: 'Awaiting QA review' },
  { label: 'Available', tone: 'status-badge--success', description: 'Ready for marketing' },
  { label: 'Reserved', tone: 'status-badge--warning', description: 'Pending payment milestones' },
  { label: 'Locked', tone: 'status-badge--info', description: 'Blocked by compliance' },
  { label: 'Sold', tone: 'status-badge--danger', description: 'Removed from listing surfaces' },
]

const bulkQueue = [
  {
    id: 'OUTBOX-1190',
    action: 'Bulk price update (12 plots)',
    state: 'Queued',
    owner: 'Ops Automation',
    retries: 0,
  },
  {
    id: 'OUTBOX-1189',
    action: 'Archive plots after transfer',
    state: 'Failed',
    owner: 'Projects',
    retries: 2,
  },
]

export default function PlotInventoryPage() {
  const scopes = ['rems.*']
  const rbac = useRBAC(scopes, { rules: RBAC_RULES, dualControl: DUAL_CONTROL })

  const stageGate = useStageGates({
    current: 'Draft',
    allow: ['Publish inventory', 'Lock plots'],
    disabledReason: 'Pending QA review',
    requiredNextStep: 'Listing QA',
    requiresDualControl: rbac.requiresDualControl({ resource: 'rems.plot', action: 'publish' }),
  })

  const actions = [
    {
      id: 'advanced-filters',
      label: 'Advanced filters',
      onClick: () => {},
      disabled: false,
    },
    {
      id: 'bulk-import',
      label: 'Bulk import',
      onClick: () => {},
      disabled: !rbac.can({ resource: 'rems.plot', action: 'publish' }),
      requiresDualControl: rbac.requiresDualControl({ resource: 'rems.plot', action: 'publish' }),
    },
    {
      id: 'approve-publishing',
      label: 'Approve publishing',
      onClick: () => {},
      disabled: !rbac.can({ resource: 'rems.plot', action: 'publish' }),
      requiresDualControl: rbac.requiresDualControl({ resource: 'rems.plot', action: 'publish' }),
    },
  ]

  const tabs = [
    {
      id: 'map',
      label: 'Map & Filters',
      content: (
        <section className="split">
          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Map View</h3>
                <p className="card__subtitle">
                  Project overlays with Google reference pins and offline-ready tiles.
                </p>
              </div>
              <button className="btn btn--ghost">
                <MapPin size={16} />
                Open in Maps
              </button>
            </div>
            <div className="map-placeholder">Ridgeview · 24 plots</div>
          </article>

          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Filters & State Machine</h3>
                <p className="card__subtitle">
                  Progressive disclosure per role. Admin sees every gate + guardrail.
                </p>
              </div>
            </div>
            <div className="stack-md">
              <div className="filters">
                {inventoryFilters.map(filter => (
                  <span key={filter} className="chip">
                    {filter}
                  </span>
                ))}
              </div>
              <div className="grid-three">
                {stateBadges.map(badge => (
                  <div key={badge.label} className="card card--compact">
                    <span className={`status-badge ${badge.tone}`}>{badge.label}</span>
                    <p className="card__subtitle">{badge.description}</p>
                  </div>
                ))}
              </div>
            </div>
          </article>
        </section>
      ),
    },
    {
      id: 'table',
      label: 'Inventory Table',
      content: (
        <section className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Inventory Table</h3>
              <p className="card__subtitle">Real-time listing of plots with shared IDs for drill downs.</p>
            </div>
            <div className="table__actions">
              <button className="btn btn--ghost">
                <Download size={16} />
                Export CSV
              </button>
              <button className="btn btn--ghost">
                <Layers size={16} />
                Toggle columns
              </button>
            </div>
          </div>
          <table className="table">
            <thead>
              <tr>
                <th>Plot ID</th>
                <th>Project</th>
                <th>County</th>
                <th>Status</th>
                <th>Area</th>
                <th>Price</th>
                <th>Coordinates</th>
              </tr>
            </thead>
            <tbody>
              {inventoryRows.map(row => (
                <tr key={row.plotId}>
                  <td>{row.plotId}</td>
                  <td>{row.project}</td>
                  <td>{row.county}</td>
                  <td>
                    <span className={`status-badge ${row.statusClass}`}>{row.status}</span>
                  </td>
                  <td>{row.area}</td>
                  <td>{row.price}</td>
                  <td>{row.coordinates}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      ),
    },
    {
      id: 'integrity',
      label: 'Queue & Integrity',
      content: (
        <section className="split">
          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Bulk Actions Queue</h3>
                <p className="card__subtitle">Offline-first outbox with retries, approvals, and cancel controls.</p>
              </div>
            </div>
            <ul className="list list--bordered">
              {bulkQueue.map(item => (
                <li key={item.id} className="list__item">
                  <div className="flex flex-between">
                    <div>
                      <p className="list__label">{item.id}</p>
                      <p className="list__value">{item.action}</p>
                    </div>
                    <span className="pill pill--info">{item.state}</span>
                  </div>
                  <p className="card__subtitle">
                    Owner: {item.owner} · Retries {item.retries}
                  </p>
                  <div className="flex flex-gap-sm">
                    <button className="btn btn--ghost">Review payload</button>
                    <button className="btn btn--ghost">Retry</button>
                    <button className="btn btn--ghost">Cancel</button>
                  </div>
                </li>
              ))}
            </ul>
          </article>

          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Data Integrity</h3>
                <p className="card__subtitle">
                  Conflict detection compares local vs remote values with approvals on merges.
                </p>
              </div>
              <AlertTriangle color="var(--color-warning)" />
            </div>
            <div className="stack-md">
              <div className="card card--compact">
                <p className="list__label">Conflict</p>
                <p className="list__value">PLOT-19 · County mismatch</p>
                <p className="card__subtitle">
                  Local edit set to Nairobi. Server source remains Kiambu. Requires dual approval to override.
                </p>
                <div className="flex flex-gap-sm">
                  <button className="btn btn--ghost">Accept server</button>
                  <button className="btn btn--ghost">Propose override</button>
                </div>
              </div>
              <div className="card card--compact">
                <p className="list__label">Offline status</p>
                <p className="list__value">
                  4 queued updates · <span className="pill pill--info">Queued</span>
                </p>
                <p className="card__subtitle">
                  Outbox will auto sync when integration layer confirms idempotent keys.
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
      title="Parcel & Plot Intelligence"
      subtitle="Plot Inventory"
      facts={[
        { label: 'Project', value: 'Ridgeview Kiambu' },
        { label: 'County', value: 'Kiambu' },
        { label: 'State', value: 'Draft' },
        { label: 'Coverage', value: '24 plots' },
      ]}
      stageGate={stageGate}
      actions={actions}
      tabs={tabs}
      timeline={
        <div className="timeline">
          {bulkQueue.map(item => (
            <div key={item.id} className="timeline__item">
              <div className="timeline__marker" />
              <div className="timeline__content">
                <div className="flex flex-between">
                  <strong>{item.action}</strong>
                  <span className="pill pill--info">{item.state}</span>
                </div>
                <p className="card__subtitle">Owner: {item.owner}</p>
              </div>
            </div>
          ))}
        </div>
      }
      audit={
        <div className="alert-banner">
          <Shield size={16} />
          Publishing requests require dual control and QA checks before listing surfaces update.
        </div>
      }
      syncState={{ status: 'synced', lastSync: '2m ago', offlineCount: 0 }}
    />
  )
}
