import React from 'react'
import { CHART_COLORS, THEME, formatNumber } from './theme'

interface Box {
  label: string
  min: number
  q1: number
  median: number
  q3: number
  max: number
  mean: number
  outliers: number[]
  n: number
}

interface Props {
  spec: {
    column: string
    group_col?: string
    boxes: Box[]
  }
}

export function BoxPlot({ spec }: Props) {
  const { boxes } = spec
  if (boxes.length === 0) return <p className="text-xs text-ink-secondary p-4">No data</p>

  const allVals = boxes.flatMap(b => [b.min, b.max, ...b.outliers])
  const globalMin = Math.min(...allVals)
  const globalMax = Math.max(...allVals)
  const range = globalMax - globalMin || 1

  const chartWidth = 500
  const chartHeight = boxes.length * 50 + 40
  const plotLeft = 100
  const plotRight = chartWidth - 20
  const plotWidth = plotRight - plotLeft

  const scale = (v: number) => plotLeft + ((v - globalMin) / range) * plotWidth

  return (
    <div className="overflow-x-auto py-2">
      <svg width="100%" viewBox={`0 0 ${chartWidth} ${chartHeight}`} className="block">
        {/* Grid lines */}
        {Array.from({ length: 5 }).map((_, i) => {
          const val = globalMin + (range * i) / 4
          const x = scale(val)
          return (
            <g key={i}>
              <line x1={x} y1={20} x2={x} y2={chartHeight - 15} stroke={THEME.grid} strokeWidth={1} />
              <text x={x} y={chartHeight - 2} textAnchor="middle" fill={THEME.axis} fontSize={9}>
                {formatNumber(val)}
              </text>
            </g>
          )
        })}

        {/* Boxes */}
        {boxes.map((box, i) => {
          const cy = 35 + i * 50
          const boxHeight = 24
          const color = CHART_COLORS[i % CHART_COLORS.length]

          return (
            <g key={box.label}>
              {/* Label */}
              <text x={plotLeft - 8} y={cy + 4} textAnchor="end" fill={THEME.text} fontSize={10}>
                {box.label}
              </text>

              {/* Whisker line */}
              <line x1={scale(box.min)} y1={cy} x2={scale(box.max)} y2={cy}
                stroke={color} strokeWidth={1.5} />

              {/* Whisker caps */}
              <line x1={scale(box.min)} y1={cy - 6} x2={scale(box.min)} y2={cy + 6}
                stroke={color} strokeWidth={1.5} />
              <line x1={scale(box.max)} y1={cy - 6} x2={scale(box.max)} y2={cy + 6}
                stroke={color} strokeWidth={1.5} />

              {/* Box */}
              <rect
                x={scale(box.q1)} y={cy - boxHeight / 2}
                width={scale(box.q3) - scale(box.q1)} height={boxHeight}
                fill={color} fillOpacity={0.2}
                stroke={color} strokeWidth={1.5}
                rx={2}
              />

              {/* Median line */}
              <line
                x1={scale(box.median)} y1={cy - boxHeight / 2}
                x2={scale(box.median)} y2={cy + boxHeight / 2}
                stroke={color} strokeWidth={2.5}
              />

              {/* Mean dot */}
              <circle cx={scale(box.mean)} cy={cy} r={2.5} fill={THEME.card} stroke={color} strokeWidth={1} />

              {/* Outliers */}
              {box.outliers.map((o, j) => (
                <circle key={j} cx={scale(o)} cy={cy} r={2} fill={color} fillOpacity={0.5} />
              ))}

              {/* N label */}
              <text x={plotRight + 5} y={cy + 3} fill={THEME.axis} fontSize={8}>
                n={box.n}
              </text>
            </g>
          )
        })}
      </svg>
    </div>
  )
}
