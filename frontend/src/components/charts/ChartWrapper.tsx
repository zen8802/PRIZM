import React, { useRef, useCallback, useState } from 'react'
import { Download } from 'lucide-react'

interface Props {
  title: string
  subtitle?: string
  insight?: string
  dataNote?: string
  children: React.ReactNode
  annotations?: any[]
}

export function ChartWrapper({ title, subtitle, insight, dataNote, children, annotations }: Props) {
  const chartRef = useRef<HTMLDivElement>(null)
  const [exporting, setExporting] = useState(false)

  const handleExport = useCallback(async () => {
    if (!chartRef.current) return
    setExporting(true)
    try {
      const svgEl = chartRef.current.querySelector('svg')
      if (svgEl) {
        const svgData = new XMLSerializer().serializeToString(svgEl)
        const canvas = document.createElement('canvas')
        const ctx = canvas.getContext('2d')
        const img = new Image()
        const blob = new Blob([svgData], { type: 'image/svg+xml;charset=utf-8' })
        const url = URL.createObjectURL(blob)
        img.onload = () => {
          canvas.width = img.width * 2
          canvas.height = img.height * 2
          ctx!.scale(2, 2)
          ctx!.fillStyle = '#ffffff'
          ctx!.fillRect(0, 0, canvas.width, canvas.height)
          ctx!.drawImage(img, 0, 0)
          URL.revokeObjectURL(url)
          const link = document.createElement('a')
          link.download = `${title.replace(/\s+/g, '_').toLowerCase()}.png`
          link.href = canvas.toDataURL('image/png')
          link.click()
          setExporting(false)
        }
        img.src = url
      } else { setExporting(false) }
    } catch { setExporting(false) }
  }, [title])

  return (
    <div className="bg-white rounded-card border border-edge shadow-card overflow-hidden">
      <div className="flex items-start justify-between px-6 pt-5 pb-2">
        <div className="flex-1 min-w-0">
          <h3 className="text-[15px] font-semibold text-ink leading-snug">{title}</h3>
          {subtitle && <p className="text-[13px] text-ink-secondary mt-0.5 leading-relaxed">{subtitle}</p>}
          {insight && <p className="text-[13px] text-accent mt-1">{insight}</p>}
        </div>
        <button onClick={handleExport} disabled={exporting} className="p-1.5 rounded hover:bg-surface-subtle transition-colors text-ink-tertiary hover:text-ink shrink-0 ml-3" title="Export PNG">
          <Download className="w-4 h-4" />
        </button>
      </div>

      <div ref={chartRef} className="px-3 pb-2">{children}</div>

      {annotations && annotations.length > 0 && (
        <div className="px-6 pb-3 border-t border-edge pt-2 space-y-1">
          {annotations.map((ann: any, i: number) => (
            <div key={i} className="flex items-start gap-2 text-[11px]">
              <span className="shrink-0 mt-1 w-1.5 h-1.5 rounded-full" style={{ backgroundColor: ann.color || '#2563EB' }} />
              <span className="text-ink-secondary"><span className="font-medium text-ink">{ann.agent}:</span> {ann.text}</span>
            </div>
          ))}
        </div>
      )}

      {dataNote && (
        <div className="px-6 pb-4 flex items-center justify-between">
          <p className="text-[10px] text-ink-tertiary">{dataNote}</p>
          <p className="text-[10px] text-ink-placeholder">PRIZM</p>
        </div>
      )}
    </div>
  )
}
