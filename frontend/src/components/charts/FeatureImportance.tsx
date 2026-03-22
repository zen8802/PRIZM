import React from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Cell,
} from 'recharts'
import { CHART_COLORS, THEME, formatNumber } from './theme'

interface Props {
  spec: {
    target: string
    bars: { feature: string; feature_raw: string; importance: number }[]
    r2_score?: number
    x_label?: string
    y_label?: string
  }
}

export function FeatureImportance({ spec }: Props) {
  const { bars } = spec
  if (!bars || bars.length === 0) return null

  const maxImportance = Math.max(...bars.map(b => b.importance))
  const chartHeight = Math.max(260, bars.length * 32 + 60)

  return (
    <div>
      <ResponsiveContainer width="100%" height={chartHeight}>
        <BarChart
          data={bars}
          layout="vertical"
          margin={{ top: 5, right: 30, bottom: 5, left: 10 }}
        >
          <CartesianGrid strokeDasharray="3 3" stroke={THEME.grid} horizontal={false} />
          <XAxis
            type="number"
            tick={{ fill: THEME.axis, fontSize: 10 }}
            tickFormatter={(v) => v.toFixed(2)}
            domain={[0, 'auto']}
            label={spec.x_label ? { value: spec.x_label, position: 'insideBottom', offset: -5, style: { fill: THEME.axis, fontSize: 10 } } : undefined}
          />
          <YAxis
            type="category"
            dataKey="feature"
            tick={{ fill: THEME.text, fontSize: 11 }}
            width={Math.min(140, Math.max(80, Math.max(...bars.map(b => b.feature.length)) * 7))}
            interval={0}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: THEME.tooltip.bg,
              border: `1px solid ${THEME.tooltip.border}`,
              borderRadius: 8,
              fontSize: 12,
              color: THEME.tooltip.text,
              boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
            }}
            formatter={(value: number) => [`${(value * 100).toFixed(1)}%`, 'Importance']}
            cursor={{ fill: 'rgba(0,0,0,0.03)' }}
          />
          <Bar dataKey="importance" radius={[0, 4, 4, 0]}>
            {bars.map((bar, i) => (
              <Cell
                key={i}
                fill={i === 0 ? CHART_COLORS[0] : '#D4D4D8'}
                fillOpacity={i === 0 ? 0.9 : 0.5 + (bar.importance / maxImportance) * 0.4}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>

      {spec.r2_score != null && (
        <div className="flex items-center justify-center gap-4 mt-1 text-[10px] text-ink-tertiary">
          <span>Model R² = {spec.r2_score.toFixed(3)}</span>
          <span>Target: {spec.target}</span>
        </div>
      )}
    </div>
  )
}
