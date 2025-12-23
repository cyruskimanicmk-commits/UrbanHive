'use client'

import type { ReactNode } from 'react'

export type NavItem = {
  label: string
  href: string
  icon?: ReactNode
  badge?: string
  scopes?: string[]
}

export type NavSection = {
  label: string
  items: NavItem[]
}

export type SyncState = {
  status: 'local' | 'queued' | 'synced' | 'failed'
  lastSync?: string
  offlineCount?: number
}

export type UserIdentity = {
  name: string
  role: string
  scopes?: string[]
}

export type StageGate =
  | 'Draft'
  | 'Pending Approval'
  | 'Approved'
  | 'Published'
  | 'Deposit Cleared'
  | 'Final Payment Cleared'
  | 'Transfer Completed'
  | 'Posted'
  | 'Reconciled'
  | 'Void Requested'
  | 'Voided'

export type StageGateState = {
  current: StageGate
  allowedActions: string[]
  disabledReason?: string
  requiredNextStep?: string
  requiresDualControl?: boolean
}

export type RecordAction = {
  id: string
  label: string
  onClick?: () => void
  disabled?: boolean
  disabledReason?: string
  requiresDualControl?: boolean
}

export type RecordTab = {
  id: string
  label: string
  content: ReactNode
}

export type RBACRule = {
  resource: string
  action: string
  scopes: string[]
  requiresDualControl?: boolean
}
