import React from 'react'
import {
  BarChart as RBarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, ReferenceLine, Cell,
} from 'recharts'
import { CHART_COLORS, THEME, formatNumber } from './theme'

interface Props {
  spec: {
    x_col: string
    y_col: string
    x_label?: string
    y_label?: string
    bars: Record<string, any>[]
    series_keys: string[]
    orientation?: string
    agg?: string
    average_line?: number
    average_label?: string
    total_n?: number
    n_categories?: number
  }
}

const HIGHLIGHT_COLOR = '#2563EB'
const DEFAULT_COLOR = '#D4D4D8'

export function BarChart({ spec }: Props) {
  const { bars, series_keys, orientation, x_label, y_label, average_line, average_label, total_n } = spec
  const isHorizontal = orientation === 'horizontal'
  const isSingleSeries = series_keys.length === 1 && series_keys[0] === 'value'
  const hasHighlight = bars.some(b => b.is_top)

  // Dynamic height: at least 28px per bar for horizontal
  const chartHeight = isHorizontal
    ? Math.max(280, bars.length * 32 + 60)
    : Math.max(260, 280)

  const CustomTooltip = ({ active, payload, label }: any) => {
    if (!active || !payload?.length) return null
    const bar = bars.find(b => b.category === label)
    if (bar?.tooltip) {
      return (
        <div className="bg-white border border-edge rounded-lg px-3 py-2 text-[11px] shadow-elevated max-w-xs">
          {bar.tooltip.split('\n').map((line: string, i: number) => (
            <p key={i} className={i === 0 ? 'font-medium text-ink mb-0.5' : 'text-ink-secondary'}>{line}</p>
          ))}
        </div>
      )
    }
    return (
      <div className="bg-white border border-edge rounded-lg px-3 py-2 text-[11px] shadow-elevated">
        <p className="font-medium text-ink">{label}</p>
        {payload.map((p: any, i: number) => (
          <p key={i} className="text-ink-secondary">{p.name}: {formatNumber(p.value)}</p>
        ))}
      </div>
    )
  }

  return (
    <ResponsiveContainer width="100%" height={chartHeight}>
      <RBarChart
        data={bars}
        layout={isHorizontal ? 'vertical' : 'horizontal'}
        margin={{ top: 5, right: 30, bottom: isHorizontal ? 5 : 40, left: isHorizontal ? 10 : 10 }}
      >
        <CartesianGrid strokeDasharray="3 3" stroke={THEME.grid} horizontal={!isHorizontal} vertical={isHorizontal} />

        {isHorizontal ? (
          <>
            <XAxis
              type="number"
              tick={{ fill: THEME.axis, fontSize: 10 }}
              tickFormatter={formatNumber}
              label={y_label ? { value: y_label, position: 'insideBottom', offset: -5, style: { fill: THEME.axis, fontSize: 10 } } : undefined}
            />
            <YAxis
              type="category"
              dataKey="category"
              tick={{ fill: THEME.text, fontSize: 10 }}
              width={Math.min(140, Math.max(60, Math.max(...bars.map(b => (b.category || '').length)) * 7))}
              interval={0}
            />
          </>
        ) : (
          <>
            <XAxis
              dataKey="category"
              tick={{ fill: THEME.text, fontSize: 10 }}
              tickLine={{ stroke: THEME.grid }}
              interval={0}
              angle={bars.length > 6 ? -45 : 0}
              textAnchor={bars.length > 6 ? 'end' : 'middle'}
              height={bars.length > 6 ? 70 : 35}
              label={x_label ? { value: x_label, position: 'insideBottom', offset: bars.length > 6 ? -15 : -5, style: { fill: THEME.axis, fontSize: 10 } } : undefined}
            />
            <YAxis
              tick={{ fill: THEME.axis, fontSize: 10 }}
              tickLine={{ stroke: THEME.grid }}
              width={55}
              tickFormatter={formatNumber}
              label={y_label ? { value: y_label, angle: -90, position: 'insideLeft', offset: 10, style: { fill: THEME.axis, fontSize: 10 } } : undefined}
            />
          </>
        )}

        <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(0,0,0,0.03)' }} />

        {series_keys.length > 1 && <Legend wrapperStyle={{ fontSize: 11 }} />}

        {/* Average reference line */}
        {average_line != null && (
          isHorizontal ? (
            <ReferenceLine
              x={average_line}
              stroke="#f59e0b"
              strokeDasharray="4 4"
              strokeWidth={1.5}
              label={{ value: average_label || `Avg: ${formatNumber(average_line)}`, position: 'top', style: { fill: '#f59e0b', fontSize: 9 } }}
            />
          ) : (
            <ReferenceLine
              y={average_line}
              stroke="#f59e0b"
              strokeDasharray="4 4"
              strokeWidth={1.5}
              label={{ value: average_label || `Avg: ${formatNumber(average_line)}`, position: 'right', style: { fill: '#f59e0b', fontSize: 9 } }}
            />
          )
        )}

        {isSingleSeries ? (
          <Bar dataKey="value" radius={isHorizontal ? [0, 3, 3, 0] : [3, 3, 0, 0]}>
            {bars.map((bar, i) => (
              <Cell
                key={i}
                fill={hasHighlight ? (bar.is_top ? HIGHLIGHT_COLOR : DEFAULT_COLOR) : CHART_COLORS[0]}
                fillOpacity={hasHighlight ? (bar.is_top ? 0.9 : 0.4) : 0.8}
              />
            ))}
          </Bar>
        ) : (
          series_keys.map((key, i) => (
            <Bar
              key={key}
              dataKey={key}
              fill={CHART_COLORS[i % CHART_COLORS.length]}
              radius={[3, 3, 0, 0]}
              fillOpacity={0.85}
            />
          ))
        )}
      </RBarChart>
    </ResponsiveContainer>
  )
}
