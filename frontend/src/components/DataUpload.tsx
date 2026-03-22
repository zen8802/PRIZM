import React, { useState, useCallback, useRef } from 'react'
import { Upload, Database } from 'lucide-react'

interface Props {
  onUpload: (file: File) => void
  onLoadDemo: (name: string) => void
}

const DEMOS = [
  { name: 'titanic', label: 'Titanic Survival' },
  { name: 'nba_stats', label: 'NBA Player Stats' },
  { name: 'sp500_returns', label: 'S&P 500 Returns' },
  { name: 'ecommerce_funnel', label: 'E-commerce Funnel' },
]

export function DataUpload({ onUpload, onLoadDemo }: Props) {
  const [isDragging, setIsDragging] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
    const file = e.dataTransfer.files[0]
    if (file) { setIsLoading(true); onUpload(file) }
  }, [onUpload])

  const handleFileSelect = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) { setIsLoading(true); onUpload(file) }
  }, [onUpload])

  return (
    <div className="flex-1 flex items-center justify-center p-8">
      <div className="max-w-lg w-full space-y-8">
        <div className="text-center space-y-2">
          <h1 className="text-display text-ink">PRIZM</h1>
          <p className="text-body text-ink-secondary">
            Feed it data. Watch AI scientists argue about what it means.
          </p>
        </div>

        <div
          onDragOver={(e) => { e.preventDefault(); setIsDragging(true) }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`
            relative border-2 border-dashed rounded-xl p-14 text-center cursor-pointer
            transition-all duration-150
            ${isDragging ? 'border-accent bg-accent-light' : 'border-edge hover:border-edge-strong hover:bg-surface-subtle'}
            ${isLoading ? 'opacity-50 pointer-events-none' : ''}
          `}
        >
          <input ref={fileInputRef} type="file" accept=".csv,.json,.xlsx,.xls,.parquet" onChange={handleFileSelect} className="hidden" />
          <Upload className="w-10 h-10 mx-auto mb-4 text-ink-placeholder" strokeWidth={1.5} />
          <p className="text-subheading text-ink">Drop your data file here</p>
          <p className="text-small text-ink-tertiary mt-2">CSV, Excel, JSON, or Parquet — up to 50MB</p>
          {isLoading && (
            <div className="absolute inset-0 flex items-center justify-center bg-surface-card/80 rounded-xl">
              <div className="flex items-center gap-2">
                <div className="w-4 h-4 border-2 border-accent border-t-transparent rounded-full animate-spin" />
                <span className="text-small text-accent font-medium">Processing...</span>
              </div>
            </div>
          )}
        </div>

        <div className="flex items-center justify-center gap-2 flex-wrap">
          <span className="text-small text-ink-tertiary mr-1">Try:</span>
          {DEMOS.map(demo => (
            <button
              key={demo.name}
              onClick={() => { setIsLoading(true); onLoadDemo(demo.name) }}
              disabled={isLoading}
              className="px-3 py-1.5 text-small text-ink-secondary border border-edge rounded-full
                hover:border-edge-strong hover:bg-surface-subtle transition-colors"
            >
              {demo.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
