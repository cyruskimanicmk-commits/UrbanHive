'use client'

import {
  ActivitySquare,
  BarChart3,
  Clock4,
  Layers,
  Mail,
  Megaphone,
  PieChart,
  ShieldCheck,
  Target,
  UploadCloud,
} from 'lucide-react'

import { RecordPage, useStageGates } from '@urbanhive/design-system'
import { KpiTile } from '@/components/design-system'
import { AIAssistantDrawer } from '@/components/portal'

const kpis = [
  {
    label: 'Budget Burn',
    value: 'KES 2.1M',
    deltaLabel: 'Cleared receipts KES 2.4M',
    trend: 'up' as const,
    icon: <BarChart3 />,
  },
  {
    label: 'ROAS (AFMS-confirmed)',
    value: '4.6x',
    deltaLabel: '↑ 0.3 vs last week',
    trend: 'up' as const,
    icon: <PieChart />,
  },
  {
    label: 'Attributable Deals',
    value: '38',
    deltaLabel: 'KES 18.2M receipts cleared',
    trend: 'up' as const,
    icon: <Target />,
  },
  {
    label: 'Offline Outbox',
    value: '6 queued',
    deltaLabel: '2 retries · 0 blocked',
    trend: 'neutral' as const,
    icon: <Clock4 />,
  },
]

const campaigns = [
  {
    name: 'Counties Sunrise 2025',
    budget: 'KES 1.2M',
    spend: 'KES 740k',
    roas: '4.8x',
    receipts: 'KES 3.5M',
    state: 'Active',
  },
  {
    name: 'Diaspora Gated Leads',
    budget: 'KES 500k',
    spend: 'KES 280k',
    roas: '3.9x',
    receipts: 'KES 1.1M',
    state: 'Active',
  },
  {
    name: 'Google Search – Kiambu',
    budget: 'KES 800k',
    spend: 'KES 620k',
    roas: '4.2x',
    receipts: 'KES 2.3M',
    state: 'Paused',
  },
]

const adSets = [
  {
    name: 'Nairobi North Lookalikes',
    audience: 'Consent-safe · CRM seed (10k)',
    budget: 'KES 320k',
    conversions: '12 receipts',
    guardrail: 'Scoped to marketing.*',
  },
  {
    name: 'Machakos Interest Stack',
    audience: 'Geo fenced + income band',
    budget: 'KES 210k',
    conversions: '8 receipts',
    guardrail: 'PII masked for non-admin',
  },
]

const creatives = [
  {
    title: 'Variant B – Map hero',
    channel: 'Meta · Carousel',
    status: 'Approved',
    copy: '“Book a guided visit in Kiambu. 0% surprises, all docs upfront.”',
  },
  {
    title: 'Variant C – Testimonial',
    channel: 'YouTube · 30s',
    status: 'Pending Admin',
    copy: '“Hear how Ridgeview buyers closed with AFMS-backed receipts.”',
  },
]

const attributionTimeline = [
  {
    title: 'Impression → Click',
    detail: 'META-CLK-9823121 attributed to LEAD-98231',
    meta: '10:14 AM · Public site',
  },
  {
    title: 'Qualified → Reservation',
    detail: 'AI recommended curated plot pack · step-up enforced',
    meta: '10:16 AM · REMS',
  },
  {
    title: 'Receipt Cleared',
    detail: 'AFMS receipt REC-88211 matched to campaign via click ID',
    meta: '11:02 AM · AFMS',
  },
]

const aiSuggestions = [
  {
    id: 'AI-DRAFT-219',
    channel: 'Meta SMS',
    summary: 'Drafted re-engagement SMS for stalled reservations with AFMS receipt links.',
    dataScope: 'marketing.leads.read, afms.receipts.read',
    risk: 'medium' as const,
    requiresApproval: true,
    status: 'pending' as const,
  },
  {
    id: 'AI-DRAFT-220',
    channel: 'Ad copy',
    summary: 'Headline variants constrained to brand guide and consented audiences.',
    dataScope: 'marketing.assets.read',
    risk: 'low' as const,
    requiresApproval: false,
    status: 'draft' as const,
  },
]

const aiLedger = [
  {
    id: 'LED-1001',
    action: 'Campaign budget change proposal',
    status: 'Pending Admin' as const,
    tier: 'tier_3' as const,
    actor: 'AI Assistant',
    timestamp: 'Today · 11:32',
  },
  {
    id: 'LED-1000',
    action: 'Ad copy draft approved',
    status: 'Approved' as const,
    tier: 'tier_2' as const,
    actor: 'Marketing Admin',
    timestamp: 'Today · 09:14',
  },
]

export default function CampaignsAttributionPage() {
  const stageGate = useStageGates({
    current: 'Approved',
    allow: ['Import plan', 'Admin approval hub'],
  })

  const tabs = [
    {
      id: 'campaigns',
      label: 'Campaigns',
      content: (
        <section className="panel-grid section-spacing">
          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Campaigns</h3>
                <p className="card__subtitle">Budget burn vs AFMS-cleared receipts with ROAS.</p>
              </div>
              <button className="btn btn--ghost">
                <Megaphone size={16} />
                New campaign
              </button>
            </div>
            <table className="table table--compact">
              <thead>
                <tr>
                  <th>Name</th>
                  <th>Budget</th>
                  <th>Spend</th>
                  <th>ROAS</th>
                  <th>AFMS Receipts</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {campaigns.map(row => (
                  <tr key={row.name}>
                    <td>{row.name}</td>
                    <td>{row.budget}</td>
                    <td>{row.spend}</td>
                    <td>{row.roas}</td>
                    <td>{row.receipts}</td>
                    <td>
                      <span className="status-badge status-badge--info">{row.state}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </article>

          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Ad Sets & Audiences</h3>
                <p className="card__subtitle">
                  Consent-safe segments with scoped visibility and UTM/click ID continuity.
                </p>
              </div>
              <button className="btn btn--ghost">
                <Layers size={16} />
                Audience library
              </button>
            </div>
            <ul className="list list--bordered">
              {adSets.map(set => (
                <li key={set.name} className="list__item">
                  <div className="flex flex-between">
                    <div>
                      <p className="list__label">{set.name}</p>
                      <p className="list__value">{set.audience}</p>
                    </div>
                    <span className="pill pill--info">Budget {set.budget}</span>
                  </div>
                </li>
              ))}
            </ul>
          </article>

          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Creatives</h3>
                <p className="card__subtitle">Brand-safe, consent-safe variants aligned to approvals.</p>
              </div>
              <button className="btn btn--ghost">
                <ActivitySquare size={16} />
                Open library
              </button>
            </div>
            <ul className="list list--bordered">
              {creatives.map(item => (
                <li key={item.title} className="list__item">
                  <div className="flex flex-between">
                    <div>
                      <p className="list__label">{item.title}</p>
                      <p className="list__value">{item.channel}</p>
                    </div>
                    <span className="status-badge status-badge--info">{item.status}</span>
                  </div>
                  <p className="card__subtitle">{item.copy}</p>
                </li>
              ))}
            </ul>
          </article>

          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Attribution Timeline</h3>
                <p className="card__subtitle">Cross-system trace across public site, REMS, and AFMS.</p>
              </div>
              <button className="btn btn--ghost">
                <BarChart3 size={16} />
                Export report
              </button>
            </div>
            <div className="timeline">
              {attributionTimeline.map(item => (
                <div key={item.title} className="timeline__item">
                  <div className="timeline__marker" />
                  <div className="timeline__content">
                    <div className="flex flex-between">
                      <strong>{item.title}</strong>
                      <span className="meta-text">{item.meta}</span>
                    </div>
                    <p className="card__subtitle">{item.detail}</p>
                  </div>
                </div>
              ))}
            </div>
          </article>
        </section>
      ),
    },
  ]

  const actions = [
    {
      id: 'import-plan',
      label: 'Import plan',
      onClick: () => {},
    },
    {
      id: 'share-summary',
      label: 'Share summary',
      onClick: () => {},
    },
    {
      id: 'admin-approval',
      label: 'Admin approval hub',
      onClick: () => {},
    },
  ]

  return (
    <RecordPage
      title="Campaigns, Attribution & AFMS Conversions"
      subtitle="Marketing Orchestration"
      facts={[
        { label: 'Budget Burn', value: 'KES 2.1M' },
        { label: 'ROAS (AFMS-confirmed)', value: '4.6x' },
        { label: 'Attributable Deals', value: '38' },
        { label: 'Offline Outbox', value: '6 queued' },
      ]}
      stageGate={stageGate}
      actions={actions}
      tabs={tabs}
      timeline={
        <section className="kpi-grid">
          {kpis.map(tile => (
            <KpiTile key={tile.label} {...tile} badge="Marketing" />
          ))}
        </section>
      }
      audit={
        <AIAssistantDrawer
          context={{
            entityLabel: 'AFMS posting & reconciliation',
            scopes: ['afms.*', 'marketing.read'],
            lastAudit: '12m ago',
            channels: ['Email', 'SMS', 'Export'],
          }}
          suggestions={aiSuggestions}
          ledgerEntries={aiLedger}
        />
      }
      syncState={{ status: 'synced', lastSync: '5m ago', offlineCount: 0 }}
    />
  )
}
