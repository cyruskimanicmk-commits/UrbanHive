'use client'

import { Fragment, type ReactNode } from 'react'
import Link from 'next/link'
import { usePathname } from 'next/navigation'
import clsx from 'clsx'
import {
  Command,
  Bell,
  Shield,
  RefreshCcw,
  Search,
  Zap,
  CircleDot,
} from 'lucide-react'

import type { NavSection } from './types'
import { SyncStatusPill } from './SyncStatusPill'

type AppShellProps = {
  navSections: NavSection[]
  children: ReactNode
  user?: {
    name: string
    role: string
    scopes?: string[]
  }
  syncState?: {
    status: 'local' | 'queued' | 'synced' | 'failed'
    lastSync?: string
    offlineCount?: number
  }
}

const defaultSync = {
  status: 'synced' as const,
  lastSync: '2m ago',
  offlineCount: 0,
}

export function AppShell({
  navSections,
  children,
  user = {
    name: 'Ava Njoroge',
    role: 'Ops Lead',
    scopes: ['rems.*', 'marketing.read', 'reports.read'],
  },
  syncState = defaultSync,
}: AppShellProps) {
  const pathname = usePathname()
  const scopes = user.scopes ?? []
  const logoUrl = '/api/branding/logo?theme=light&usage=mark'
  const wordmarkUrl = '/api/branding/logo?theme=light&usage=wordmark'

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar__brand">
          <img
            className="brand-mark"
            src={logoUrl}
            alt="UrbanHive mark"
            height={40}
            width={40}
            loading="lazy"
          />
          <img
            className="brand-wordmark"
            src={wordmarkUrl}
            alt="UrbanHive wordmark"
            height={32}
            width={140}
            loading="lazy"
          />
        </div>
        {navSections.map(section => {
          const visibleItems = section.items.filter(item =>
            item.scopes?.length
              ? item.scopes.some(scope => scopes.includes(scope))
              : true
          )
          if (!visibleItems.length) {
            return <Fragment key={section.label} />
          }

          return (
            <div className="nav-section" key={section.label}>
              <span className="nav-section__label">{section.label}</span>
              {visibleItems.map(item => {
                const isActive =
                  item.href === '/portal'
                    ? pathname === item.href
                    : pathname.startsWith(item.href)
                return (
                  <Link
                    key={item.label}
                    href={item.href}
                    className={clsx('nav-link', isActive && 'nav-link--active')}
                  >
                    {item.icon}
                    <span>{item.label}</span>
                    {item.badge && (
                      <span className="badge badge--ops">{item.badge}</span>
                    )}
                  </Link>
                )
              })}
            </div>
          )
        })}
      </aside>

      <div className="app-shell__content">
        <header className="top-bar">
          <div className="stack-sm">
            <div className="page-heading__eyebrow">Lead → Deal → Cash</div>
            <h2 className="heading-reset">Integration Fabric</h2>
          </div>
          <div className="top-bar__actions">
            <label className="search-input" aria-label="Global search">
              <div className="search-input__inner">
                <Search size={16} />
                <input
                  type="search"
                  placeholder="Search listings, leads, deals, receipts..."
                  className="search-input__field"
                />
                <span className="kbd">⌘K</span>
              </div>
            </label>
            <button className="pill-button" aria-label="Command Palette">
              <Command size={16} />
            </button>
            <button className="pill-button" aria-label="Notifications">
              <Bell size={16} />
            </button>
            <button className="pill-button" aria-label="Shield center">
              <Shield size={16} />
            </button>
            <div className="user-chip">
              <span>{user.name}</span>
              <small className="text-muted">{user.role}</small>
            </div>
          </div>
        </header>

        <main className="app-shell__body">{children}</main>

        <div className="sync-status-bar">
          <div className="flex flex-center flex-gap-lg">
            <SyncStatusPill status={syncState.status} />
            <span className="text-muted">Last sync {syncState.lastSync}</span>
            {syncState.offlineCount ? (
              <span className="status-badge status-badge--warning">
                {syncState.offlineCount} queued actions
              </span>
            ) : (
              <span className="status-badge status-badge--success">
                No pending actions
              </span>
            )}
          </div>
          <div className="flex flex-gap-md">
            <button className="pill-button pill-button--icon">
              <RefreshCcw size={14} />
              Retry sync
            </button>
            <Link href="/portal/outbox" className="pill-button pill-button--icon">
              <CircleDot size={14} />
              View outbox
            </Link>
            <button className="pill-button pill-button--icon">
              <Zap size={14} />
              Observability
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
