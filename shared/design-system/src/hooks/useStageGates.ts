'use client'

import type { StageGate, StageGateState } from '../types'

type Input = {
  current: StageGate
  allow?: string[]
  disabledReason?: string
  requiredNextStep?: string
  requiresDualControl?: boolean
}

export function useStageGates(input: Input): StageGateState {
  const { current, allow = [], disabledReason, requiredNextStep, requiresDualControl } = input

  return {
    current,
    allowedActions: allow,
    disabledReason,
    requiredNextStep,
    requiresDualControl,
  }
}
