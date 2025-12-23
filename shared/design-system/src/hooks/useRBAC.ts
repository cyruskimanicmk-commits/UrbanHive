'use client'

import type { RBACRule } from '../types'

type CanInput = {
  resource: string
  action: string
}

type DualControlInput = {
  action: string
  resource: string
}

type UseRBACOptions = {
  rules: RBACRule[]
  dualControl?: Array<{ action: string; resource: string }>
}

export function useRBAC(userScopes: string[] = [], options: UseRBACOptions) {
  const scopes = userScopes ?? []
  const { rules, dualControl = [] } = options

  function requiredScopes(resource: string, action: string) {
    return (
      rules.find(rule => rule.resource === resource && rule.action === action)?.scopes ?? []
    )
  }

  function can({ resource, action }: CanInput) {
    const required = requiredScopes(resource, action)
    if (!required.length) return true
    return required.some(scope => scopes.includes(scope) || scopes.includes('*'))
  }

  function requiresDualControl({ action, resource }: DualControlInput) {
    return (
      dualControl.some(entry => entry.action === action && entry.resource === resource) ||
      rules.some(rule => rule.resource === resource && rule.action === action && rule.requiresDualControl)
    )
  }

  return { can, requiresDualControl }
}
