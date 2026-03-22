import React, { useMemo } from 'react'

interface Cell {
  row: string
  col: string
  value: number
  row_idx: number
  col_idx: number
}

interface Props {
  spec: {
    columns: string[]
    cells: Cell[]
    n_rows: number
  }
}

function correlationColor(value: number): string {
  const abs = Math.abs(value)
  if (value > 0) {
    const r = 220
    const g = Math.round(220 - abs * 160)
    const b = Math.round(220 - abs * 180)
    return `rgb(${r},${g},${b})`
  } else {
    const r = Math.round(220 - abs * 180)
    const g = Math.round(220 - abs * 160)
    const b = 220
    return `rgb(${r},${g},${b})`
  }
}

export function CorrelationHeatmap({ spec }: Props) {
  const { columns, cells } = spec
  const n = columns.length

  // Find the longest label to size things properly
  const maxLabelLen = Math.max(...columns.map(c => c.length))
  const labelSpace = Math.max(90, Math.min(160, maxLabelLen * 8))
  const cellSize = Math.min(44, Math.max(24, 420 / n))
  const topLabelHeight = Math.max(80, Math.min(140, maxLabelLen * 6))

  const cellMap = useMemo(() => {
    const map: Record<string, Cell> = {}
    for (const cell of cells) {
      map[`${cell.row_idx}-${cell.col_idx}`] = cell
    }
    return map
  }, [cells])

  // SVG dimensions
  const gridWidth = n * cellSize
  const svgWidth = labelSpace + gridWidth + 20
  const svgHeight = topLabelHeight + n * cellSize + 40

  return (
    <div className="overflow-x-auto py-2">
      <svg
        width="100%"
        viewBox={`0 0 ${svgWidth} ${svgHeight}`}
        className="block mx-auto"
        style={{ maxHeight: 600 }}
      >
        {/* Column labels (top, rotated -45deg) */}
        {columns.map((col, i) => {
          const x = labelSpace + i * cellSize + cellSize / 2
          const y = topLabelHeight - 6
          return (
            <text
              key={`col-${i}`}
              x={x}
              y={y}
              textAnchor="start"
              fill="#71717A"
              fontSize={Math.min(11, cellSize * 0.35 + 4)}
              transform={`rotate(-45, ${x}, ${y})`}
            >
              {col}
            </text>
          )
        })}

        {/* Row labels (left) */}
        {columns.map((col, i) => {
          const y = topLabelHeight + i * cellSize + cellSize / 2 + 3
          return (
            <text
              key={`row-${i}`}
              x={labelSpace - 8}
              y={y}
              textAnchor="end"
              fill="#71717A"
              fontSize={Math.min(11, cellSize * 0.35 + 4)}
            >
              {col}
            </text>
          )
        })}

        {/* Cells */}
        {columns.map((rowCol, ri) =>
          columns.map((colCol, ci) => {
            const cell = cellMap[`${ri}-${ci}`]
            const value = cell?.value ?? 0
            const isDiag = ri === ci
            const x = labelSpace + ci * cellSize
            const y = topLabelHeight + ri * cellSize

            return (
              <g key={`${ri}-${ci}`}>
                <rect
                  x={x + 0.5}
                  y={y + 0.5}
                  width={cellSize - 1}
                  height={cellSize - 1}
                  fill={isDiag ? '#F4F4F5' : correlationColor(value)}
                  rx={2}
                />
                {/* Value text inside cell */}
                {cellSize >= 28 && !isDiag && (
                  <text
                    x={x + cellSize / 2}
                    y={y + cellSize / 2 + 3}
                    textAnchor="middle"
                    fill={Math.abs(value) > 0.55 ? '#ffffff' : '#1e293b'}
                    fontSize={Math.min(9, cellSize * 0.28)}
                    fontWeight={500}
                  >
                    {value.toFixed(2)}
                  </text>
                )}
                {/* Hover target (invisible rect with tooltip via title) */}
                <rect
                  x={x}
                  y={y}
                  width={cellSize}
                  height={cellSize}
                  fill="transparent"
                  className="cursor-pointer"
                >
                  <title>{`${rowCol} \u00d7 ${colCol}\nr = ${value.toFixed(4)}`}</title>
                </rect>
              </g>
            )
          })
        )}

        {/* Color legend */}
        {(() => {
          const legWidth = 140
          const legX = labelSpace + gridWidth / 2 - legWidth / 2
          const legY = topLabelHeight + n * cellSize + 12
          const steps = 24
          const stepW = legWidth / steps

          return (
            <g>
              <text x={legX - 14} y={legY + 9} fill="#A1A1AA" fontSize={9} textAnchor="end">-1</text>
              {Array.from({ length: steps }).map((_, i) => {
                const val = -1 + (i / (steps - 1)) * 2
                return (
                  <rect
                    key={i}
                    x={legX + i * stepW}
                    y={legY}
                    width={stepW + 0.5}
                    height={10}
                    fill={correlationColor(val)}
                    rx={i === 0 ? 2 : i === steps - 1 ? 2 : 0}
                  />
                )
              })}
              <text x={legX + legWidth + 8} y={legY + 9} fill="#A1A1AA" fontSize={9}>+1</text>
            </g>
          )
        })()}
      </svg>
    </div>
  )
}
