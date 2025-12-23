import {
  LayoutDashboard,
  Users,
  Handshake,
  Map,
  WalletCards,
  FileText,
  ActivitySquare,
} from 'lucide-react'

import type { NavSection } from '@/components/design-system/types'

export const NAV_SECTIONS: NavSection[] = [
  {
    label: 'Journey',
    items: [
      {
        label: 'Unified Dashboard',
        href: '/portal',
        icon: <LayoutDashboard size={16} />,
      },
      {
        label: 'Lead Profile',
        href: '/portal/rems/leads/LEAD-98231',
        icon: <Users size={16} />,
        badge: 'Live',
        scopes: ['rems.*'],
      },
      {
        label: 'Deal Workspace',
        href: '/portal/rems/deals/DEAL-40921',
        icon: <Handshake size={16} />,
        scopes: ['rems.*'],
      },
    ],
  },
  {
    label: 'Marketing',
    items: [
      {
        label: 'Campaigns & Attribution',
        href: '/portal/marketing/campaigns',
        icon: <ActivitySquare size={16} />,
        scopes: ['marketing.*'],
      },
    ],
  },
  {
    label: 'Inventory',
    items: [
      {
        label: 'Plot Inventory',
        href: '/portal/rems/plots',
        icon: <Map size={16} />,
        scopes: ['rems.*'],
      },
    ],
  },
  {
    label: 'Finance',
    items: [
      {
        label: 'Posting & Reconciliation',
        href: '/portal/afms/reconciliation',
        icon: <WalletCards size={16} />,
        scopes: ['afms.*', 'finance.*'],
      },
      {
        label: 'Invoice',
        href: '/portal/afms/invoices/INV-22011',
        icon: <WalletCards size={16} />,
        scopes: ['afms.*', 'finance.invoice.read'],
      },
      {
        label: 'Receipt',
        href: '/portal/afms/receipts/REC-88211',
        icon: <WalletCards size={16} />,
        scopes: ['afms.*', 'finance.receipt.read'],
      },
      {
        label: 'Journal',
        href: '/portal/afms/journals/JRNL-55410',
        icon: <WalletCards size={16} />,
        scopes: ['afms.*', 'finance.journal.read'],
      },
    ],
  },
  {
    label: 'Intelligence',
    items: [
      {
        label: 'Reports Hub',
        href: '/portal/reports',
        icon: <FileText size={16} />,
      },
      {
        label: 'Outbox',
        href: '/portal/outbox',
        icon: <ActivitySquare size={16} />,
      },
      {
        label: 'Observability',
        href: '/portal/admin/observability',
        icon: <ActivitySquare size={16} />,
        scopes: ['admin.*'],
      },
    ],
  },
]
