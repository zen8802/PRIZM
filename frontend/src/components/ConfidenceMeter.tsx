import React from 'react'

interface Props { value: number; color?: string }

export function ConfidenceMeter({ value, color = '#2563EB' }: Props) {
  const clamped = Math.max(0, Math.min(100, value))
  return (
    <div className="flex items-center gap-1.5">
      <div className="w-12 h-1 bg-surface-subtle rounded-full overflow-hidden">
        <div className="h-full rounded-full animate-confidence" style={{ width: `${clamped}%`, backgroundColor: color }} />
      </div>
      <span className="text-[10px] text-ink-tertiary font-mono w-6 text-right">{clamped}</span>
    </div>
  )
}
