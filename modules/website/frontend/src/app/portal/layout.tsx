'use client'

import { usePathname } from 'next/navigation'
import type { ReactNode } from 'react'

import { AppShell, useRBAC } from '@urbanhive/design-system'
import { NAV_SECTIONS } from '@/constants/navigation'
import { NAV_RBAC, RBAC_RULES, DUAL_CONTROL } from '@/constants/rbac'

type PortalLayoutProps = {
  children: ReactNode
}

export default function PortalLayout({ children }: PortalLayoutProps) {
  const pathname = usePathname()
  const user = {
    name: 'Ava Njoroge',
    role: 'Unified Admin',
    scopes: ['rems.*', 'marketing.*', 'afms.*', 'reports.*', 'admin.*'],
  }

  const rbac = useRBAC(user.scopes, { rules: RBAC_RULES, dualControl: DUAL_CONTROL })

  const filteredNav = NAV_SECTIONS.map(section => ({
    ...section,
    items: section.items.filter(item => {
      const policy = NAV_RBAC[item.href]
      return policy ? rbac.can(policy) : true
    }),
  }))

  return (
    <AppShell
      navSections={filteredNav}
      currentPath={pathname}
      user={user}
      syncState={{
        status: 'synced',
        lastSync: '2m ago',
        offlineCount: 0,
      }}
    >
      {children}
    </AppShell>
  )
}
