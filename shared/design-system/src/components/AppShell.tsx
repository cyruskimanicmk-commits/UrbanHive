// @ts-nocheck
'use client'

import React, { Fragment, type ReactNode } from 'react'
import clsx from 'clsx'

import type { NavSection, SyncState, UserIdentity } from '../types'
import { SyncStatusPill } from './SyncStatusPill'

type AppShellProps = {
  navSections: NavSection[]
  children: ReactNode
  user?: UserIdentity
  syncState?: SyncState
  /**
   * Current path used to mark active nav. Provide from router (e.g., Next.js usePathname()).
   */
  currentPath?: string
  /**
   * Optional render prop to use framework-specific Link (e.g., Next.js Link).
   */
  renderLink?: (href: string, content: ReactNode, className?: string) => ReactNode
}

const defaultUser: UserIdentity = {
  name: 'User',
  role: 'Member',
  scopes: [],
}

const defaultSync: SyncState = {
  status: 'synced',
  lastSync: '2m ago',
  offlineCount: 0,
}

export function AppShell({
  navSections,
  children,
  user = defaultUser,
  syncState = defaultSync,
  currentPath = '/',
  renderLink,
}: AppShellProps) {
  const scopes = user.scopes ?? []
  const logoUrl = '/api/branding/logo?theme=light&usage=mark'
  const wordmarkUrl = '/api/branding/logo?theme=light&usage=wordmark'

  const LinkRenderer =
    renderLink ??
    ((href: string, content: ReactNode, className?: string) => (
      <a href={href} className={className}>
        {content}
      </a>
    ))

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar__brand">
          <img className="brand-mark" src={logoUrl} alt="UrbanHive mark" height={40} width={40} loading="lazy" />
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
            item.scopes?.length ? item.scopes.some(scope => scopes.includes(scope)) : true,
          )
          if (!visibleItems.length) {
            return <Fragment key={section.label} />
          }

          return (
            <div className="nav-section" key={section.label}>
              <span className="nav-section__label">{section.label}</span>
              {visibleItems.map(item => {
                const isActive = item.href === '/' ? currentPath === item.href : currentPath.startsWith(item.href)
                return (
                  <Fragment key={item.label}>
                    {LinkRenderer(
                      item.href,
                      <div className={clsx('nav-link', isActive && 'nav-link--active')}>
                        {item.icon}
                        <span>{item.label}</span>
                        {item.badge && <span className="badge badge--ops">{item.badge}</span>}
                      </div>,
                    )}
                  </Fragment>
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
                <input type="search" placeholder="Search listings, leads, deals, receipts..." className="search-input__field" />
              </div>
            </label>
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
              <span className="status-badge status-badge--warning">{syncState.offlineCount} queued actions</span>
            ) : (
              <span className="status-badge status-badge--success">No pending actions</span>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
