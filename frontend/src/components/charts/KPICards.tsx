import React from 'react'
import { CHART_COLORS } from './theme'

interface KPICard {
  column: string
  display_name?: string
  semantic_type?: string
  value: number | string
  formatted_value: string
  main_label?: string
  context_line?: string
  insights?: string[]
  mini_histogram?: number[]
  footer?: string
  count?: number
  missing?: number
}

interface Props {
  spec: { cards: KPICard[] }
}

export function KPICards({ spec }: Props) {
  const cards = spec.cards || []

  return (
    <div className="grid grid-cols-2 lg:grid-cols-3 gap-3 p-2">
      {cards.map((card, i) => (
        <div
          key={card.column}
          className="bg-surface-subtle rounded-lg border border-edge p-3.5 space-y-2"
        >
          {/* Header: metric name + sample size */}
          <div className="flex items-center justify-between">
            <p className="text-[11px] text-ink-secondary font-medium uppercase tracking-wider truncate">
              {card.display_name || card.column.replace(/_/g, ' ')}
            </p>
          </div>

          {/* Main number */}
          <div>
            <span className="text-[22px] font-bold text-ink tabular-nums font-mono leading-none">
              {card.formatted_value}
            </span>
            {card.main_label && (
              <span className="text-[10px] text-ink-tertiary ml-1.5">{card.main_label}</span>
            )}
          </div>

          {/* Context line */}
          {card.context_line && (
            <p className="text-[11px] text-ink-secondary leading-snug">{card.context_line}</p>
          )}

          {/* Mini histogram */}
          {card.mini_histogram && card.mini_histogram.length > 0 && (
            <MiniHistogram data={card.mini_histogram} color={CHART_COLORS[i % CHART_COLORS.length]} />
          )}

          {/* Contextual insights */}
          {card.insights && card.insights.length > 0 && (
            <div className="space-y-0.5">
              {card.insights.map((insight, j) => (
                <p key={j} className="text-[10px] text-ink-secondary leading-snug">
                  {insight}
                </p>
              ))}
            </div>
          )}

          {/* Footer */}
          {card.footer && (
            <p className="text-[9px] text-ink-tertiary pt-1 border-t border-edge">{card.footer}</p>
          )}
        </div>
      ))}
    </div>
  )
}

function MiniHistogram({ data, color }: { data: number[]; color: string }) {
  const n = data.length
  if (n === 0) return null
  const barWidth = 100 / n
  const height = 32

  return (
    <svg width="100%" height={height} viewBox={`0 0 100 ${height}`} preserveAspectRatio="none" className="opacity-40">
      {data.map((v, i) => {
        const barH = Math.max(1, v * (height - 2))
        return (
          <rect
            key={i}
            x={i * barWidth + 0.5}
            y={height - barH}
            width={Math.max(barWidth - 1, 1)}
            height={barH}
            fill={color}
            rx={0.5}
          />
        )
      })}
    </svg>
  )
}
