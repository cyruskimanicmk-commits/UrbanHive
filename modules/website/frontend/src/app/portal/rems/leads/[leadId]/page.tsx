import { Calendar, Mail, PhoneCall, ShieldQuestion } from 'lucide-react'

import { RecordPage, useRBAC, useStageGates } from '@urbanhive/design-system'
import { DUAL_CONTROL, RBAC_RULES } from '@/constants/rbac'

const attribution = [
  { label: 'Campaign', value: 'Counties Sunrise 2025' },
  { label: 'Ad Set', value: 'Nairobi North Lookalikes' },
  { label: 'Landing Variant', value: 'Variant B – Map hero' },
  { label: 'UTM Source', value: 'meta' },
  { label: 'Click ID', value: 'META-CLK-9823121' },
]

const preferences = [
  { label: 'Consent Status', value: 'Granted (Email + SMS)' },
  { label: 'Preferred Channel', value: 'WhatsApp' },
  { label: 'Counties of Interest', value: 'Kiambu, Machakos' },
  { label: 'Budget Band', value: 'KES 8M – 15M' },
]

const engagementTimeline = [
  {
    title: 'Landing Page Visit',
    detail: 'Submitted lead form with consent and preferred visit date.',
    meta: 'Dec 18 • 10:14 AM',
  },
  {
    title: 'AI Insight',
    detail: 'High intent score (0.82). Recommended next action: send curated plot pack.',
    meta: 'Dec 18 • 10:16 AM',
  },
  {
    title: 'Call Attempt – Sales',
    detail: 'Contacted via WhatsApp, scheduled follow-up call.',
    meta: 'Dec 18 • 12:04 PM',
  },
]

const conversionStages = [
  { label: 'Discovery', state: 'Complete', stateClass: 'status-badge--success' },
  { label: 'Qualified', state: 'Pending Review', stateClass: 'status-badge--warning' },
  { label: 'Reservation', state: 'Locked', stateClass: 'status-badge--info' },
  { label: 'Deal', state: 'Not Started', stateClass: 'status-badge--danger' },
]

export default function LeadProfilePage() {
  const scopes = ['rems.*', 'marketing.*']
  const rbac = useRBAC(scopes, { rules: RBAC_RULES, dualControl: DUAL_CONTROL })

  const stageGate = useStageGates({
    current: 'Pending Approval',
    allow: ['Send recap', 'Log outreach'],
    disabledReason: 'Awaiting manager approval to publish to projects',
    requiredNextStep: 'Manager approval',
    requiresDualControl: rbac.requiresDualControl({ resource: 'rems.lead', action: 'publish' }),
  })

  const tabs = [
    {
      id: 'details',
      label: 'Details',
      content: (
        <div className="grid-four">
          {attribution.map(item => (
            <div key={item.label} className="fact fact--card">
              <p className="fact__label">{item.label}</p>
              <p className="fact__value">{item.value}</p>
            </div>
          ))}
          {preferences.map(item => (
            <div key={item.label} className="fact fact--card">
              <p className="fact__label">{item.label}</p>
              <p className="fact__value">{item.value}</p>
            </div>
          ))}
        </div>
      ),
    },
    {
      id: 'timeline',
      label: 'Timeline',
      content: (
        <div className="timeline">
          {engagementTimeline.map(item => (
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
      ),
    },
    {
      id: 'attachments',
      label: 'Attachments',
      content: <p className="text-muted">No attachments uploaded yet.</p>,
    },
    {
      id: 'audit',
      label: 'Audit',
      content: <p className="text-muted">Immutable audit log will render here.</p>,
    },
  ]

  const actions = [
    {
      id: 'send-recap',
      label: 'Send recap',
      onClick: () => {},
      disabled: !rbac.can({ resource: 'rems.lead', action: 'view' }),
    },
    { id: 'log-outreach', label: 'Log outreach', onClick: () => {} },
    {
      id: 'request-compliance',
      label: 'Request compliance review',
      onClick: () => {},
      disabled: !rbac.can({ resource: 'rems.lead', action: 'publish' }),
      requiresDualControl: rbac.requiresDualControl({ resource: 'rems.lead', action: 'publish' }),
    },
  ]

  return (
    <RecordPage
      title="LEAD-98231 · Ava Mwangi"
      subtitle="Lead Profile"
      facts={[
        { label: 'Campaign', value: 'Counties Sunrise 2025' },
        { label: 'Preferred Channel', value: 'WhatsApp' },
        { label: 'Consent', value: 'Email + SMS' },
        { label: 'Counties of Interest', value: 'Kiambu, Machakos' },
      ]}
      stageGate={stageGate}
      actions={actions}
      tabs={tabs}
      timeline={
        <div className="timeline">
          {engagementTimeline.map(item => (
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
      }
      audit={<p className="text-muted">Audit events stream from integration layer.</p>}
      syncState={{ status: 'synced', lastSync: '2m ago', offlineCount: 0 }}
    />
  )
}
