'use client'

import type { RBACRule } from '@urbanhive/design-system'

export const RBAC_RULES: RBACRule[] = [
  { resource: 'nav.dashboard', action: 'view', scopes: ['*', 'rems.*', 'marketing.*', 'afms.*'] },
  { resource: 'rems.lead', action: 'view', scopes: ['rems.*', 'rems.lead.read'] },
  { resource: 'rems.deal', action: 'view', scopes: ['rems.*', 'rems.deal.read'] },
  { resource: 'rems.deal', action: 'prepare-transfer', scopes: ['rems.*', 'rems.deal.transfer'] },
  { resource: 'rems.deal', action: 'request-compliance', scopes: ['rems.*', 'compliance.review'] },
  { resource: 'rems.plot', action: 'view', scopes: ['rems.*', 'rems.plot.read'] },
  { resource: 'rems.plot', action: 'publish', scopes: ['rems.*', 'rems.plot.publish'] },
  { resource: 'afms.reconciliation', action: 'view', scopes: ['afms.*', 'finance.*'] },
  { resource: 'afms.invoice', action: 'view', scopes: ['afms.*', 'finance.invoice.read'] },
  { resource: 'afms.invoice', action: 'post', scopes: ['afms.*', 'finance.invoice.post'] },
  { resource: 'afms.receipt', action: 'view', scopes: ['afms.*', 'finance.receipt.read'] },
  { resource: 'afms.receipt', action: 'mark-cleared', scopes: ['afms.*', 'finance.receipt.mark'] },
  { resource: 'afms.journal', action: 'view', scopes: ['afms.*', 'finance.journal.read'] },
  { resource: 'afms.journal', action: 'post', scopes: ['afms.*', 'finance.journal.post'] },
]

export const DUAL_CONTROL = [
  { resource: 'rems.deal', action: 'prepare-transfer' },
  { resource: 'rems.deal', action: 'request-compliance' },
  { resource: 'rems.plot', action: 'publish' },
  { resource: 'afms.invoice', action: 'post' },
  { resource: 'afms.receipt', action: 'mark-cleared' },
  { resource: 'afms.journal', action: 'post' },
]

export const NAV_RBAC: Record<string, { resource: string; action: string }> = {
  '/portal': { resource: 'nav.dashboard', action: 'view' },
  '/portal/rems/leads/LEAD-98231': { resource: 'rems.lead', action: 'view' },
  '/portal/rems/deals/DEAL-40921': { resource: 'rems.deal', action: 'view' },
  '/portal/rems/plots': { resource: 'rems.plot', action: 'view' },
  '/portal/marketing/campaigns': { resource: 'nav.dashboard', action: 'view' },
  '/portal/afms/reconciliation': { resource: 'afms.reconciliation', action: 'view' },
  '/portal/afms/invoices/INV-22011': { resource: 'afms.invoice', action: 'view' },
  '/portal/afms/receipts/REC-88211': { resource: 'afms.receipt', action: 'view' },
  '/portal/afms/journals/JRNL-55410': { resource: 'afms.journal', action: 'view' },
  '/portal/reports': { resource: 'nav.dashboard', action: 'view' },
  '/portal/outbox': { resource: 'nav.dashboard', action: 'view' },
  '/portal/admin/observability': { resource: 'nav.dashboard', action: 'view' },
}
