import React, { useState, useEffect } from 'react'
import { ChevronDown, ChevronUp, AlertTriangle, Key, Hash, BarChart3, Binary, Calendar, Percent, Tag } from 'lucide-react'

interface Variable {
  name: string
  semantic_type: string
  pandas_dtype: string
  sample_values: string
  key_stat: string
  notes: string
  n_unique: number
  n_missing: number
  missing_pct: number
}

interface Props {
  sessionId: string
}

const TYPE_CONFIG: Record<string, { icon: React.ReactNode; label: string; color: string }> = {
  identifier: { icon: <Key className="w-3 h-3" />, label: 'Identifier', color: '#A1A1AA' },
  binary: { icon: <Binary className="w-3 h-3" />, label: 'Binary', color: '#7C3AED' },
  categorical_nominal: { icon: <Tag className="w-3 h-3" />, label: 'Categorical', color: '#0891B2' },
  categorical_ordinal: { icon: <BarChart3 className="w-3 h-3" />, label: 'Ordinal', color: '#2563EB' },
  continuous: { icon: <Hash className="w-3 h-3" />, label: 'Continuous', color: '#059669' },
  count: { icon: <Hash className="w-3 h-3" />, label: 'Count', color: '#059669' },
  percentage: { icon: <Percent className="w-3 h-3" />, label: 'Percentage', color: '#D97706' },
  temporal: { icon: <Calendar className="w-3 h-3" />, label: 'Temporal', color: '#DC2626' },
}

export function VariablesPanel({ sessionId }: Props) {
  const [data, setData] = useState<{
    variables: Variable[]
    preview: Record<string, any>[]
    n_rows: number
    n_cols: number
    columns: string[]
  } | null>(null)
  const [expanded, setExpanded] = useState(true)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!sessionId) return
    setLoading(true)
    fetch(`/api/session/${sessionId}/variables`)
      .then(r => r.ok ? r.json() : null)
      .then(d => { setData(d); setLoading(false) })
      .catch(() => setLoading(false))
  }, [sessionId])

  if (loading) {
    return (
      <div className="bg-white rounded-card border border-edge shadow-card p-6 mb-6">
        <div className="flex items-center gap-3">
          <div className="w-4 h-4 border-2 border-accent border-t-transparent rounded-full animate-spin" />
          <span className="text-small text-ink-secondary">Loading dataset overview...</span>
        </div>
      </div>
    )
  }

  if (!data) return null

  return (
    <div className="bg-white rounded-card border border-edge shadow-card mb-6 overflow-hidden">
      {/* Header */}
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between px-6 py-4 hover:bg-surface-subtle transition-colors"
      >
        <div className="flex items-center gap-3">
          <h3 className="text-subheading text-ink">Dataset Variables</h3>
          <span className="px-2 py-0.5 bg-surface-subtle rounded text-[11px] text-ink-secondary font-mono">
            {data.n_rows.toLocaleString()} rows × {data.n_cols} columns
          </span>
        </div>
        {expanded ? <ChevronUp className="w-4 h-4 text-ink-tertiary" /> : <ChevronDown className="w-4 h-4 text-ink-tertiary" />}
      </button>

      {expanded && (
        <div className="animate-fade-in">
          {/* Variables table */}
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="border-t border-b border-edge bg-surface-subtle">
                  <th className="px-6 py-2 text-[10px] font-semibold text-ink-tertiary uppercase tracking-wider">Variable</th>
                  <th className="px-4 py-2 text-[10px] font-semibold text-ink-tertiary uppercase tracking-wider">Type</th>
                  <th className="px-4 py-2 text-[10px] font-semibold text-ink-tertiary uppercase tracking-wider">Sample Values</th>
                  <th className="px-4 py-2 text-[10px] font-semibold text-ink-tertiary uppercase tracking-wider">Key Stat</th>
                  <th className="px-4 py-2 text-[10px] font-semibold text-ink-tertiary uppercase tracking-wider">Notes</th>
                </tr>
              </thead>
              <tbody>
                {data.variables.map((v, i) => {
                  const cfg = TYPE_CONFIG[v.semantic_type] || TYPE_CONFIG.continuous
                  const isExcluded = v.semantic_type === 'identifier'
                  return (
                    <tr
                      key={v.name}
                      className={`border-b border-edge last:border-0 ${isExcluded ? 'opacity-50' : ''} ${i % 2 === 1 ? 'bg-surface-subtle/50' : ''}`}
                    >
                      <td className="px-6 py-2.5">
                        <span className={`text-small font-medium ${isExcluded ? 'text-ink-tertiary line-through' : 'text-ink'}`}>
                          {v.name}
                        </span>
                      </td>
                      <td className="px-4 py-2.5">
                        <span
                          className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-medium"
                          style={{ backgroundColor: cfg.color + '15', color: cfg.color }}
                        >
                          {cfg.icon}
                          {cfg.label}
                        </span>
                      </td>
                      <td className="px-4 py-2.5">
                        <span className="text-small text-ink-secondary font-mono truncate block max-w-[200px]" title={v.sample_values}>
                          {v.sample_values}
                        </span>
                      </td>
                      <td className="px-4 py-2.5">
                        <span className="text-small text-ink-secondary">{v.key_stat}</span>
                      </td>
                      <td className="px-4 py-2.5">
                        {v.missing_pct > 40 ? (
                          <span className="inline-flex items-center gap-1 text-[11px] text-status-danger">
                            <AlertTriangle className="w-3 h-3" />
                            {v.missing_pct}% missing — unreliable
                          </span>
                        ) : v.missing_pct > 5 ? (
                          <span className="inline-flex items-center gap-1 text-[11px] text-status-warning">
                            <AlertTriangle className="w-3 h-3" />
                            {v.missing_pct}% missing
                          </span>
                        ) : v.notes ? (
                          <span className="text-[11px] text-ink-tertiary">{v.notes}</span>
                        ) : null}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          {/* Data Preview */}
          {data.preview.length > 0 && (
            <div className="border-t border-edge">
              <div className="px-6 py-2 bg-surface-subtle">
                <p className="text-[10px] text-ink-tertiary font-medium uppercase tracking-wider">
                  Data Preview — first {data.preview.length} of {data.n_rows.toLocaleString()} rows
                </p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left">
                  <thead>
                    <tr className="border-b border-edge">
                      {data.columns.map(col => (
                        <th key={col} className="px-4 py-2 text-[10px] font-semibold text-ink-tertiary uppercase tracking-wider whitespace-nowrap">
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {data.preview.map((row, i) => (
                      <tr key={i} className={`border-b border-edge last:border-0 ${i % 2 === 1 ? 'bg-surface-subtle/50' : ''}`}>
                        {data.columns.map(col => {
                          const val = row[col]
                          const isNum = typeof val === 'number'
                          const display = val == null ? '—' : String(val).length > 30 ? String(val).slice(0, 30) + '...' : String(val)
                          return (
                            <td
                              key={col}
                              className={`px-4 py-1.5 text-small whitespace-nowrap ${isNum ? 'text-right font-mono text-ink' : 'text-ink-secondary'}`}
                              title={val != null ? String(val) : undefined}
                            >
                              {val == null ? <span className="text-ink-placeholder">null</span> : display}
                            </td>
                          )
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}
