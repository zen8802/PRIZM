import React from 'react'
import type { AppStage } from '../App'

interface Props {
  stage: AppStage
  currentAgent: string | null
  currentMessage: string | null
  totalCost: number
  totalTime: number
  agentCount: number
  errors: string[]
}

// Status is now integrated into the top navigation bar
export function StatusBar(_props: Props) {
  return null
}
