import React from 'react'

const AGENT_COLORS: Record<string, string> = {
  cartographer: '#7C3AED',
  architect: '#7C3AED',
  optimist: '#059669',
  pessimist: '#DC2626',
  statistician: '#2563EB',
  devils_advocate: '#D97706',
  storyteller: '#09090B',
}

export function AgentAvatar({ agent }: { agent: string }) {
  const color = AGENT_COLORS[agent] || '#71717A'
  return (
    <div className="w-2 h-2 rounded-full shrink-0" style={{ backgroundColor: color }} />
  )
}
