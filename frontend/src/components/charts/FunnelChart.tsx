import React from 'react'
import { CHART_COLORS, THEME, formatNumber } from './theme'

interface Step {
  stage: string
  column: string
  count: number
  percentage: number
  conversion_rate?: number
}

interface Props {
  spec: {
    steps: Step[]
    total: number
  }
}

export function FunnelChart({ spec }: Props) {
  const { steps, total } = spec
  if (steps.length === 0) return null

  const maxCount = Math.max(...steps.map(s => s.count))

  return (
    <div className="space-y-1.5 p-2">
      {steps.map((step, i) => {
        const widthPct = (step.count / maxCount) * 100
        const color = CHART_COLORS[i % CHART_COLORS.length]

        return (
          <div key={step.stage} className="space-y-0.5">
            {/* Conversion rate between steps */}
            {i > 0 && step.conversion_rate != null && (
              <div className="flex items-center gap-2 pl-2 text-[10px] text-ink-secondary">
                <span>&darr; {step.conversion_rate}% conversion</span>
              </div>
            )}

            <div className="flex items-center gap-3">
              {/* Stage label */}
              <div className="w-32 shrink-0 text-right">
                <p className="text-xs font-medium text-ink truncate">{step.stage}</p>
              </div>

              {/* Bar */}
              <div className="flex-1 relative">
                <div className="h-8 rounded relative overflow-hidden bg-surface-subtle">
                  <div
                    className="h-full rounded transition-all duration-500"
                    style={{
                      width: `${widthPct}%`,
                      backgroundColor: color,
                      opacity: 0.8,
                    }}
                  />
                </div>
              </div>

              {/* Count + pct */}
              <div className="w-24 shrink-0 text-right">
                <span className="text-xs font-medium text-ink tabular-nums">
                  {step.count.toLocaleString()}
                </span>
                <span className="text-[10px] text-ink-secondary ml-1">
                  ({step.percentage}%)
                </span>
              </div>
            </div>
          </div>
        )
      })}
    </div>
  )
}
