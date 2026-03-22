import React from 'react'
import {
  LineChart as RLineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, Area, ComposedChart, ResponsiveContainer,
} from 'recharts'
import { CHART_COLORS, THEME } from './theme'

interface Props {
  spec: {
    x_col: string
    y_cols: string[]
    data: Record<string, any>[]
    confidence_bands?: Record<string, { upper: (number | null)[]; lower: (number | null)[] }>
    show_confidence?: boolean
  }
}

export function LineChart({ spec }: Props) {
  const { x_col, y_cols, data, confidence_bands, show_confidence } = spec

  // Merge confidence band data into main data array
  const chartData = data.map((d, i) => {
    const point: Record<string, any> = { ...d }
    if (show_confidence && confidence_bands) {
      for (const col of y_cols) {
        const band = confidence_bands[col]
        if (band) {
          point[`${col}_upper`] = band.upper[i]
          point[`${col}_lower`] = band.lower[i]
        }
      }
    }
    return point
  })

  return (
    <ResponsiveContainer width="100%" height={300}>
      <ComposedChart data={chartData} margin={{ top: 5, right: 20, bottom: 5, left: 10 }}>
        <CartesianGrid strokeDasharray="3 3" stroke={THEME.grid} />
        <XAxis
          dataKey="x"
          tick={{ fill: THEME.axis, fontSize: 10 }}
          tickLine={{ stroke: THEME.grid }}
          axisLine={{ stroke: THEME.grid }}
          interval="preserveStartEnd"
        />
        <YAxis
          tick={{ fill: THEME.axis, fontSize: 10 }}
          tickLine={{ stroke: THEME.grid }}
          axisLine={{ stroke: THEME.grid }}
          width={55}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: THEME.tooltip.bg,
            border: `1px solid ${THEME.tooltip.border}`,
            borderRadius: 8,
            fontSize: 11,
            color: THEME.tooltip.text,
            boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -2px rgba(0,0,0,0.1)',
          }}
        />
        <Legend
          wrapperStyle={{ fontSize: 11, color: THEME.textSecondary }}
        />

        {/* Confidence bands (rendered as Area behind lines) */}
        {show_confidence && y_cols.map((col, i) => {
          if (!confidence_bands?.[col]) return null
          return (
            <Area
              key={`band_${col}`}
              dataKey={`${col}_upper`}
              stroke="none"
              fill={CHART_COLORS[i % CHART_COLORS.length]}
              fillOpacity={0.1}
              baseValue="dataMin"
              connectNulls={false}
              legendType="none"
              isAnimationActive={false}
            />
          )
        })}

        {/* Lines */}
        {y_cols.map((col, i) => (
          <Line
            key={col}
            type="monotone"
            dataKey={col}
            stroke={CHART_COLORS[i % CHART_COLORS.length]}
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, strokeWidth: 0 }}
            connectNulls
          />
        ))}
      </ComposedChart>
    </ResponsiveContainer>
  )
}
