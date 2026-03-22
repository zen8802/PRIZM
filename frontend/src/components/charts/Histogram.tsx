import React from 'react'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Line, ComposedChart, ReferenceLine,
} from 'recharts'
import { CHART_COLORS, THEME, formatNumber } from './theme'

interface Props {
  spec: {
    column: string
    x_label?: string
    y_label?: string
    bars: { bin_start: number; bin_end: number; bin_center: number; count: number; tooltip?: string }[]
    kde: { x: number; y: number }[]
    stats: { mean: number; median: number; std: number; skewness: number; n: number }
    mean_line?: number
    median_line?: number
  }
}

export function Histogram({ spec }: Props) {
  const data = spec.bars.map(bar => {
    const kdeMatch = spec.kde?.find(k => Math.abs(k.x - bar.bin_center) < (bar.bin_end - bar.bin_start))
    return {
      x: bar.bin_center,
      count: bar.count,
      kde: kdeMatch?.y ?? null,
      tooltip: bar.tooltip,
    }
  })

  const CustomTooltip = ({ active, payload }: any) => {
    if (!active || !payload?.length) return null
    const d = payload[0]?.payload
    if (d?.tooltip) {
      return (
        <div className="bg-white border border-edge rounded-lg px-3 py-2 text-[11px] shadow-elevated max-w-xs">
          {d.tooltip.split('\n').map((line: string, i: number) => (
            <p key={i} className={i === 0 ? 'font-medium text-ink mb-0.5' : 'text-ink-secondary'}>{line}</p>
          ))}
        </div>
      )
    }
    return null
  }

  return (
    <div>
      <ResponsiveContainer width="100%" height={280}>
        <ComposedChart data={data} margin={{ top: 5, right: 20, bottom: 25, left: 10 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={THEME.grid} vertical={false} />
          <XAxis
            dataKey="x"
            tick={{ fill: THEME.axis, fontSize: 10 }}
            tickLine={{ stroke: THEME.grid }}
            axisLine={{ stroke: THEME.grid }}
            tickFormatter={(v) => formatNumber(v)}
            label={spec.x_label ? { value: spec.x_label, position: 'insideBottom', offset: -10, style: { fill: THEME.axis, fontSize: 10 } } : undefined}
          />
          <YAxis
            tick={{ fill: THEME.axis, fontSize: 10 }}
            tickLine={{ stroke: THEME.grid }}
            axisLine={{ stroke: THEME.grid }}
            width={50}
            label={spec.y_label ? { value: spec.y_label, angle: -90, position: 'insideLeft', offset: 10, style: { fill: THEME.axis, fontSize: 10 } } : undefined}
          />
          <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(0,0,0,0.03)' }} />

          <Bar dataKey="count" fill={CHART_COLORS[0]} fillOpacity={0.7} radius={[2, 2, 0, 0]} />

          {spec.kde && spec.kde.length > 0 && (
            <Line type="monotone" dataKey="kde" stroke={CHART_COLORS[1]} strokeWidth={2} dot={false} connectNulls />
          )}

          {/* Mean reference line */}
          {spec.mean_line != null && (
            <ReferenceLine
              x={spec.mean_line}
              stroke="#f59e0b"
              strokeDasharray="6 3"
              strokeWidth={1.5}
              label={{ value: `Mean: ${formatNumber(spec.mean_line)}`, position: 'top', style: { fill: '#f59e0b', fontSize: 9 } }}
            />
          )}

          {/* Median reference line */}
          {spec.median_line != null && (
            <ReferenceLine
              x={spec.median_line}
              stroke="#22c55e"
              strokeDasharray="3 3"
              strokeWidth={1.5}
              label={{ value: `Median: ${formatNumber(spec.median_line)}`, position: 'top', style: { fill: '#22c55e', fontSize: 9 } }}
            />
          )}
        </ComposedChart>
      </ResponsiveContainer>

      <div className="flex items-center justify-center gap-5 mt-1 text-[10px] text-ink-secondary">
        <span className="flex items-center gap-1">
          <span className="w-3 h-0.5 inline-block" style={{ borderTop: '2px dashed #f59e0b' }} />
          Mean: {formatNumber(spec.stats.mean)}
        </span>
        <span className="flex items-center gap-1">
          <span className="w-3 h-0.5 inline-block" style={{ borderTop: '2px dashed #22c55e' }} />
          Median: {formatNumber(spec.stats.median)}
        </span>
        <span>Std: {formatNumber(spec.stats.std)}</span>
        <span>Skew: {spec.stats.skewness.toFixed(2)}</span>
        <span>n={spec.stats.n.toLocaleString()}</span>
      </div>
    </div>
  )
}
