 'use client'

import {
  ArrowUpDown,
  Banknote,
  CheckCircle2,
  Download,
  FolderSymlink,
  RefreshCcw,
  ShieldCheck,
  UploadCloud,
} from 'lucide-react'

import { RecordPage, useStageGates } from '@urbanhive/design-system'
import { AIAssistantDrawer } from '@/components/portal'

const filters = ['Cashbook: KCB Corporate', 'Period: Dec 2025', 'Currency: KES']

const statementLines = [
  {
    id: 'STMT-00991',
    date: 'Dec 18',
    description: 'Customer deposit',
    amount: 'KES 1,200,000',
    status: 'Unmatched',
    tone: 'status-badge--warning',
  },
  {
    id: 'STMT-00992',
    date: 'Dec 18',
    description: 'Mpesa settlement',
    amount: 'KES 540,000',
    status: 'Proposed match',
    tone: 'status-badge--info',
  },
  {
    id: 'STMT-00993',
    date: 'Dec 17',
    description: 'Cleared final payment',
    amount: 'KES 4,200,000',
    status: 'Posted',
    tone: 'status-badge--success',
  },
]

const matchProposals = [
  {
    proposalId: 'MP-8821',
    receipt: 'REC-88211',
    confidence: '0.94',
    status: 'Pending Approval',
    tone: 'pill--warning',
  },
  {
    proposalId: 'MP-8822',
    receipt: 'REC-88212',
    confidence: '0.87',
    status: 'Auto-match',
    tone: 'pill--info',
  },
]

const adjustments = [
  {
    id: 'ADJ-991',
    reason: 'Bank charges',
    amount: 'KES 12,000',
    status: 'Draft',
    tone: 'status-badge--info',
  },
  {
    id: 'ADJ-992',
    reason: 'Reclassification',
    amount: 'KES 58,000',
    status: 'Awaiting Finance',
    tone: 'status-badge--warning',
  },
]

const journalPreview = [
  { line: 'Cashbook Control', debit: 'KES 1,200,000', credit: '–' },
  { line: 'Deposits Received', debit: '–', credit: 'KES 1,200,000' },
]

const syncQueue = [
  {
    id: 'SYNC-1201',
    action: 'Import bank statement CSV',
    status: 'Queued',
    tone: 'pill--info',
    owner: 'Finance Bot',
  },
  {
    id: 'SYNC-1200',
    action: 'MPesa connector retry',
    status: 'Failed',
    tone: 'pill--critical',
    owner: 'Finance Ops',
  },
]

export default function FinanceReconciliationPage() {
  const stageGate = useStageGates({
    current: 'Posted',
    allow: ['Refresh feeds', 'Import statement', 'Step-up & post'],
    requiredNextStep: 'Match & reconcile',
  })

  const actions = [
    { id: 'refresh', label: 'Refresh feeds', onClick: () => {} },
    { id: 'import', label: 'Import statement', onClick: () => {} },
    { id: 'post', label: 'Step-up & post', onClick: () => {} },
  ]

  const tabs = [
    {
      id: 'statement',
      label: 'Statement Lines',
      content: (
        <section className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Statement Lines</h3>
              <p className="card__subtitle">Debounced search with fast filters and offline cache.</p>
            </div>
            <div className="filters">
              {filters.map(filter => (
                <span key={filter} className="chip">
                  {filter}
                </span>
              ))}
            </div>
          </div>
          <table className="table table--compact">
            <thead>
              <tr>
                <th>Line ID</th>
                <th>Date</th>
                <th>Description</th>
                <th>Amount</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {statementLines.map(line => (
                <tr key={line.id}>
                  <td>{line.id}</td>
                  <td>{line.date}</td>
                  <td>{line.description}</td>
                  <td>{line.amount}</td>
                  <td>
                    <span className={`status-badge ${line.tone}`}>{line.status}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      ),
    },
    {
      id: 'matching',
      label: 'Matching & Adjustments',
      content: (
        <section className="split">
          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Match Proposals</h3>
                <p className="card__subtitle">Idempotent proposals with RBAC-controlled acceptance.</p>
              </div>
            </div>
            <ul className="list list--bordered">
              {matchProposals.map(proposal => (
                <li key={proposal.proposalId} className="list__item">
                  <div className="flex flex-between">
                    <div>
                      <p className="list__label">{proposal.proposalId}</p>
                      <p className="list__value">Receipt {proposal.receipt}</p>
                    </div>
                    <span className={`pill ${proposal.tone}`}>{proposal.status}</span>
                  </div>
                  <p className="card__subtitle">Confidence {proposal.confidence}</p>
                  <div className="flex flex-gap-sm">
                    <button className="btn btn--ghost">Approve</button>
                    <button className="btn btn--ghost">Reject</button>
                  </div>
                </li>
              ))}
            </ul>
          </article>

          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Manual Adjustments</h3>
                <p className="card__subtitle">Requires attachments, reason codes, and approvals.</p>
              </div>
            </div>
            <ul className="list list--bordered">
              {adjustments.map(adj => (
                <li key={adj.id} className="list__item">
                  <div className="flex flex-between">
                    <div>
                      <p className="list__label">{adj.id}</p>
                      <p className="list__value">{adj.reason}</p>
                    </div>
                    <span className={`status-badge ${adj.tone}`}>{adj.status}</span>
                  </div>
                  <p className="card__subtitle">{adj.amount}</p>
                  <div className="flex flex-gap-sm">
                    <button className="btn btn--ghost">Attach evidence</button>
                    <button className="btn btn--ghost">Submit</button>
                  </div>
                </li>
              ))}
            </ul>
          </article>
        </section>
      ),
    },
    {
      id: 'period',
      label: 'Period & Journal',
      content: (
        <section className="split">
          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Period Status</h3>
                <p className="card__subtitle">Open periods enforce cut-offs and prevent back-dating.</p>
              </div>
              <CheckCircle2 color="var(--color-success)" />
            </div>
            <ul className="list">
              <li>
                <p className="list__label">Current Period</p>
                <p className="list__value">
                  Dec 2025 · <span className="pill pill--info">Open</span>
                </p>
              </li>
              <li>
                <p className="list__label">Back-dated attempts</p>
                <p className="list__value">0 blocked · compliance notified</p>
              </li>
              <li>
                <p className="list__label">Pending Close Tasks</p>
                <p className="list__value">3 tasks · 2 approvals remaining</p>
              </li>
            </ul>
          </article>

          <article className="card">
            <div className="card__header">
              <div>
                <h3 className="card__title">Journal Preview</h3>
                <p className="card__subtitle">Immutable audit summary before posting.</p>
              </div>
              <button className="btn btn--ghost">
                <Banknote size={16} />
                View ledger
              </button>
            </div>
            <table className="table table--compact">
              <thead>
                <tr>
                  <th>Line</th>
                  <th>Debit</th>
                  <th>Credit</th>
                </tr>
              </thead>
              <tbody>
                {journalPreview.map(line => (
                  <tr key={line.line}>
                    <td>{line.line}</td>
                    <td>{line.debit}</td>
                    <td>{line.credit}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </article>
        </section>
      ),
    },
    {
      id: 'health',
      label: 'Connector Health',
      content: (
        <section className="card">
          <div className="card__header">
            <div>
              <h3 className="card__title">Connector Health & Outbox</h3>
              <p className="card__subtitle">Offline-first queue with safe replay and observability.</p>
            </div>
            <button className="btn btn--ghost">
              <Download size={16} />
              Export logs
            </button>
          </div>
          <table className="table table--compact">
            <thead>
              <tr>
                <th>ID</th>
                <th>Action</th>
                <th>Status</th>
                <th>Owner</th>
              </tr>
            </thead>
            <tbody>
              {syncQueue.map(item => (
                <tr key={item.id}>
                  <td>{item.id}</td>
                  <td>{item.action}</td>
                  <td>
                    <span className={`pill ${item.tone}`}>{item.status}</span>
                  </td>
                  <td>{item.owner}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      ),
    },
  ]

  return (
    <RecordPage
      title="Receipt Posting & Journal Integrity"
      subtitle="Finance Posting & Reconciliation"
      facts={[
        { label: 'Period', value: 'Dec 2025' },
        { label: 'Cashbook', value: 'KCB Corporate' },
        { label: 'Currency', value: 'KES' },
        { label: 'Queue', value: '2 pending' },
      ]}
      stageGate={stageGate}
      actions={actions}
      tabs={tabs}
      timeline={
        <AIAssistantDrawer
          context={{
            entityLabel: 'AFMS posting & reconciliation',
            scopes: ['afms.*', 'marketing.read'],
            lastAudit: '12m ago',
            channels: ['Email', 'SMS', 'Export'],
          }}
          suggestions={[
            {
              id: 'AI-DRAFT-401',
              channel: 'Email',
              summary: 'Drafted reconciliation summary for Ops with AFMS receipt links.',
              dataScope: 'afms.read, reports.read',
              risk: 'medium',
              requiresApproval: true,
              status: 'pending',
            },
          ]}
          ledgerEntries={[
            {
              id: 'LED-AFMS-18',
              action: 'Suggested auto-match acceptance',
              status: 'Awaiting User',
              tier: 'tier_2',
              actor: 'Finance Bot',
              timestamp: 'Today · 10:02',
            },
          ]}
        />
      }
      audit={null}
      syncState={{ status: 'synced', lastSync: '4m ago', offlineCount: 0 }}
    />
  )
}
