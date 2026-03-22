import React, { useState } from 'react'
import { ChevronDown, ChevronUp } from 'lucide-react'

interface Props { report: Record<string, any> }

export function InsightReport({ report }: Props) {
  const [expanded, setExpanded] = useState(true)
  if (!report || report.error) return null

  return (
    <div className="p-4 border-t border-edge">
      <button onClick={() => setExpanded(!expanded)} className="flex items-center justify-between w-full mb-3">
        <p className="text-[11px] font-medium text-ink-tertiary uppercase tracking-wider">PRIZM Verdict</p>
        {expanded ? <ChevronUp className="w-3.5 h-3.5 text-ink-tertiary" /> : <ChevronDown className="w-3.5 h-3.5 text-ink-tertiary" />}
      </button>

      {expanded && (
        <div className="space-y-3 animate-fade-in">
          {report.executive_summary && (
            <div className="p-3 rounded-md bg-surface-subtle border-l-[3px] border-ink">
              <p className="text-[11px] text-ink-tertiary uppercase tracking-wider mb-1">Summary</p>
              <p className="text-subheading text-ink leading-relaxed">{report.executive_summary}</p>
            </div>
          )}

          {report.situation && <Section title="Situation">{report.situation}</Section>}
          {report.complication && <Section title="Complication">{report.complication}</Section>}
          {report.resolution && <Section title="Resolution">{report.resolution}</Section>}

          {report.key_insights?.length > 0 && (
            <div>
              <p className="text-small font-medium text-ink mb-1.5">Key Insights</p>
              {report.key_insights.map((ins: any, i: number) => (
                <div key={i} className="flex items-start gap-2 mb-1.5">
                  <div className={`w-1.5 h-1.5 rounded-full mt-1.5 shrink-0 ${
                    ins.confidence >= 70 ? 'bg-status-success' : ins.confidence >= 40 ? 'bg-status-warning' : 'bg-status-danger'
                  }`} />
                  <p className="text-small text-ink-secondary">{ins.insight} <span className="text-ink-tertiary">({ins.confidence}%)</span></p>
                </div>
              ))}
            </div>
          )}

          {report.recommendations?.length > 0 && (
            <div>
              <p className="text-small font-medium text-ink mb-1.5">Recommendations</p>
              {report.recommendations.map((rec: string, i: number) => (
                <p key={i} className="text-small text-ink-secondary mb-1">→ {rec}</p>
              ))}
            </div>
          )}

          {report.prizm_verdict && (
            <div className="p-3 rounded-md bg-surface-subtle border-l-[3px] border-ink">
              <p className="text-[11px] text-ink-tertiary uppercase tracking-widest mb-1">Final Verdict</p>
              <p className="text-body text-ink leading-relaxed">{report.prizm_verdict}</p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div className="pl-3 border-l-2 border-edge">
      <p className="text-[10px] text-ink-tertiary uppercase tracking-wider mb-0.5">{title}</p>
      <p className="text-small text-ink-secondary leading-relaxed">{children}</p>
    </div>
  )
}
