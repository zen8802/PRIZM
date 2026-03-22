import React from 'react'
import {
  ScatterChart, Scatter, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ZAxis, Legend, ReferenceLine,
} from 'recharts'
import { CHART_COLORS, THEME, formatNumber } from './theme'

interface Props {
  spec: {
    x_col: string
    y_col: string
    x_label?: string
    y_label?: string
    color_col?: string
    points: { x: number; y: number; color?: string; size?: number; tooltip?: string }[]
    regression: {
      slope: number
      intercept: number
      r_squared: number
      p_value: number
      line_start: { x: number; y: number }
      line_end: { x: number; y: number }
    }
    n_points: number
  }
}

export function ScatterPlot({ spec }: Props) {
  const { points, regression, x_label, y_label } = spec

  const hasColorGroups = points.some(p => typeof p.color === 'string')
  let groups: Record<string, typeof points> = {}
  if (hasColorGroups) {
    for (const p of points) {
      const key = String(p.color || 'default')
      if (!groups[key]) groups[key] = []
      groups[key].push(p)
    }
  } else {
    groups = { default: points }
  }
  const groupNames = Object.keys(groups)

  const CustomTooltip = ({ active, payload }: any) => {
    if (!active || !payload?.length) return null
    const p = payload[0]?.payload
    if (p?.tooltip) {
      return (
        <div className="bg-white border border-edge rounded-lg px-3 py-2 text-[11px] shadow-elevated max-w-xs">
          {p.tooltip.split('\n').map((line: string, i: number) => (
            <p key={i} className={i === 0 ? 'font-medium text-ink mb-0.5' : 'text-ink-secondary'}>{line}</p>
          ))}
        </div>
      )
    }
    return null
  }

  return (
    <div>
      <ResponsiveContainer width="100%" height={320}>
        <ScatterChart margin={{ top: 5, right: 20, bottom: 30, left: 10 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={THEME.grid} />
          <XAxis
            type="number"
            dataKey="x"
            tick={{ fill: THEME.axis, fontSize: 10 }}
            tickLine={{ stroke: THEME.grid }}
            axisLine={{ stroke: THEME.grid }}
            tickFormatter={(v) => formatNumber(v)}
            label={x_label ? { value: x_label, position: 'insideBottom', offset: -15, style: { fill: THEME.textSecondary, fontSize: 10 } } : undefined}
          />
          <YAxis
            type="number"
            dataKey="y"
            tick={{ fill: THEME.axis, fontSize: 10 }}
            tickLine={{ stroke: THEME.grid }}
            axisLine={{ stroke: THEME.grid }}
            width={55}
            tickFormatter={(v) => formatNumber(v)}
            label={y_label ? { value: y_label, angle: -90, position: 'insideLeft', offset: 10, style: { fill: THEME.textSecondary, fontSize: 10 } } : undefined}
          />
          <ZAxis range={[20, 20]} />
          <Tooltip content={<CustomTooltip />} />
          {groupNames.length > 1 && <Legend wrapperStyle={{ fontSize: 11 }} />}

          {groupNames.map((name, i) => (
            <Scatter
              key={name}
              name={name === 'default' ? spec.y_col : name}
              data={groups[name]}
              fill={CHART_COLORS[i % CHART_COLORS.length]}
              fillOpacity={0.6}
            />
          ))}
        </ScatterChart>
      </ResponsiveContainer>

      {regression && (
        <div className="flex items-center justify-center gap-4 mt-1 text-[10px] text-ink-secondary">
          <span className="font-medium">R² = {regression.r_squared.toFixed(4)}</span>
          <span>p {regression.p_value < 0.001 ? '< 0.001' : `= ${regression.p_value.toFixed(4)}`}</span>
          <span>y = {regression.slope.toFixed(3)}x + {regression.intercept.toFixed(2)}</span>
          <span>n = {spec.n_points.toLocaleString()}</span>
        </div>
      )}
    </div>
  )
}
