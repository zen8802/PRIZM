import React from 'react'
import { Treemap as RTreemap, ResponsiveContainer, Tooltip } from 'recharts'
import { CHART_COLORS, THEME } from './theme'

interface Props {
  spec: {
    nodes: { name: string; value: number; percentage: number }[]
    total: number
  }
}

export function Treemap({ spec }: Props) {
  const data = spec.nodes.map((n, i) => ({
    name: n.name,
    size: n.value,
    percentage: n.percentage,
    fill: CHART_COLORS[i % CHART_COLORS.length],
  }))

  const treeData = [{ name: 'root', children: data }]

  return (
    <ResponsiveContainer width="100%" height={280}>
      <RTreemap
        data={treeData}
        dataKey="size"
        aspectRatio={4 / 3}
        stroke={THEME.card}
        content={<CustomTreemapCell />}
      >
        <Tooltip
          contentStyle={{
            backgroundColor: THEME.tooltip.bg,
            border: `1px solid ${THEME.tooltip.border}`,
            borderRadius: 8,
            fontSize: 11,
            color: THEME.tooltip.text,
            boxShadow: '0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -2px rgba(0,0,0,0.1)',
          }}
          formatter={(value: number) => [value.toLocaleString(), 'Value']}
        />
      </RTreemap>
    </ResponsiveContainer>
  )
}

function CustomTreemapCell(props: any) {
  const { x, y, width, height, name, fill, percentage } = props
  if (width < 4 || height < 4) return null

  return (
    <g>
      <rect x={x} y={y} width={width} height={height} fill={fill} fillOpacity={0.8} rx={3} />
      {width > 40 && height > 25 && (
        <>
          <text x={x + 6} y={y + 14} fill="#fff" fontSize={10} fontWeight={600}>
            {name?.length > width / 7 ? name.slice(0, Math.floor(width / 7)) + '\u2026' : name}
          </text>
          {height > 35 && (
            <text x={x + 6} y={y + 26} fill="rgba(255,255,255,0.7)" fontSize={9}>
              {percentage}%
            </text>
          )}
        </>
      )}
    </g>
  )
}
