import React from 'react'

const AGENT_META: Record<string, { color: string; label: string }> = {
  cartographer: { color: '#7C3AED', label: 'Cartographer' },
  architect: { color: '#7C3AED', label: 'Architect' },
  optimist: { color: '#059669', label: 'Optimist' },
  pessimist: { color: '#DC2626', label: 'Pessimist' },
  statistician: { color: '#2563EB', label: 'Statistician' },
  devils_advocate: { color: '#D97706', label: "Devil's Advocate" },
  storyteller: { color: '#09090B', label: 'Storyteller' },
}

interface AgentOutput {
  agent: string
  output: Record<string, any>
  timestamp: number
}

interface Props {
  agentOutputs: AgentOutput[]
  currentAgent: string | null
}

export function DebatePanel({ agentOutputs, currentAgent }: Props) {
  return (
    <div className="p-4 space-y-3">
      <p className="text-[11px] font-medium text-ink-tertiary uppercase tracking-wider">Analysis</p>

      {agentOutputs.map((ao, i) => (
        <AgentCard key={`${ao.agent}-${i}`} agent={ao.agent} output={ao.output} index={i} />
      ))}

      {currentAgent && (
        <div className="rounded-md border border-edge bg-accent-light p-3 animate-fade-in"
          style={{ borderLeftWidth: 3, borderLeftColor: AGENT_META[currentAgent]?.color || '#71717A' }}>
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full animate-pulse-subtle" style={{ backgroundColor: AGENT_META[currentAgent]?.color }} />
            <span className="text-small font-medium text-ink">{AGENT_META[currentAgent]?.label || currentAgent}</span>
            <span className="ml-auto text-[10px] px-1.5 py-0.5 rounded bg-accent-light text-accent font-medium">Analyzing...</span>
          </div>
        </div>
      )}

      {agentOutputs.length === 0 && !currentAgent && (
        <p className="text-small text-ink-tertiary text-center py-8">
          Agent analysis will appear here
        </p>
      )}
    </div>
  )
}

function AgentCard({ agent, output, index }: { agent: string; output: Record<string, any>; index: number }) {
  const meta = AGENT_META[agent] || { color: '#71717A', label: agent }

  if (output.error) {
    return (
      <div className="rounded-md border border-edge p-3 animate-fade-in stagger-item"
        style={{ borderLeftWidth: 3, borderLeftColor: '#DC2626', animationDelay: `${index * 60}ms` }}>
        <div className="flex items-center gap-2 mb-1">
          <div className="w-2 h-2 rounded-full bg-status-danger" />
          <span className="text-small font-medium text-ink">{meta.label}</span>
          <span className="ml-auto text-[10px] px-1.5 py-0.5 rounded bg-red-50 text-status-danger">Error</span>
        </div>
        <p className="text-small text-status-danger">{output.error}</p>
      </div>
    )
  }

  return (
    <div className="rounded-md border border-edge bg-surface-card p-3 animate-fade-in stagger-item"
      style={{ borderLeftWidth: 3, borderLeftColor: meta.color, animationDelay: `${index * 60}ms` }}>
      <div className="flex items-center gap-2 mb-2">
        <div className="w-2 h-2 rounded-full" style={{ backgroundColor: meta.color }} />
        <span className="text-small font-medium text-ink">{meta.label}</span>
        <span className="ml-auto text-[10px] px-1.5 py-0.5 rounded bg-surface-subtle text-ink-secondary">Complete</span>
        {output._agent_meta?.cost_estimate != null && (
          <span className="text-[10px] text-ink-tertiary font-mono">
            ${output._agent_meta.cost_estimate.toFixed(4)}
          </span>
        )}
      </div>
      <AgentContent agent={agent} output={output} />
      {/* Confidence bar */}
      {output.overall_data_reliability != null && (
        <div className="mt-2 h-1 rounded-full bg-surface-subtle overflow-hidden">
          <div className="h-full rounded-full animate-confidence" style={{ width: `${output.overall_data_reliability}%`, backgroundColor: meta.color }} />
        </div>
      )}
    </div>
  )
}

function AgentContent({ agent, output }: { agent: string; output: Record<string, any> }) {
  switch (agent) {
    case 'cartographer':
      return (
        <div className="space-y-2">
          {/* Headline */}
          {output.dataset_headline && (
            <p className="text-small font-medium text-ink leading-relaxed">{output.dataset_headline}</p>
          )}
          {/* Domain */}
          {output.domain_detail && (
            <p className="text-small text-ink-secondary leading-relaxed">{output.domain_detail}</p>
          )}
          {/* Fallback for old format */}
          {!output.domain_detail && output.domain && (
            <p className="text-small text-ink-secondary"><span className="text-ink font-medium">Domain:</span> {output.domain}</p>
          )}
          {!output.domain_detail && output.dataset_summary && (
            <p className="text-small text-ink-secondary leading-relaxed">{output.dataset_summary}</p>
          )}
          {/* Segments */}
          {output.natural_segments?.length > 0 && (
            <div className="space-y-1">
              <p className="text-[10px] text-ink-tertiary uppercase tracking-wider font-medium">Segments</p>
              {output.natural_segments.map((seg: any, i: number) => (
                <p key={i} className="text-small text-ink-secondary">
                  <span className="font-medium text-ink">{seg.name}</span>
                  <span className="text-ink-tertiary"> ({seg.approximate_size})</span>
                  {seg.description && <span> — {seg.description}</span>}
                </p>
              ))}
            </div>
          )}
          {/* Key questions */}
          {output.interesting_questions?.slice(0, 3).map((q: any, i: number) => (
            <p key={i} className="text-small text-ink-secondary">• {q.question || q}</p>
          ))}
          {/* Surprising findings */}
          {output.surprising_findings?.slice(0, 2).map((f: string, i: number) => (
            <p key={`s${i}`} className="text-[11px] text-ink-secondary italic border-l-2 border-accent pl-2">{f}</p>
          ))}
          {/* Fallback for old format patterns */}
          {!output.interesting_questions && output.interesting_patterns?.slice(0, 3).map((p: any, i: number) => (
            <p key={i} className="text-small text-ink-secondary">• {p.pattern}</p>
          ))}
        </div>
      )
    case 'architect':
      return (
        <div className="space-y-1.5">
          <p className="text-small text-ink-secondary">Designed {output.visualizations?.length || 0} charts</p>
          {output.visualizations?.slice(0, 3).map((v: any, i: number) => (
            <p key={i} className="text-small text-ink-secondary">• {v.title || v.type}</p>
          ))}
        </div>
      )
    case 'optimist':
      return (
        <div className="space-y-1.5">
          {output.headline && <p className="text-small font-medium text-status-success">{output.headline}</p>}
          {output.key_findings?.slice(0, 3).map((f: any, i: number) => (
            <p key={i} className="text-small text-ink-secondary">• {f.finding} <span className="text-ink-tertiary">({f.confidence}%)</span></p>
          ))}
        </div>
      )
    case 'pessimist':
      return (
        <div className="space-y-1.5">
          {output.headline && <p className="text-small font-medium text-status-danger">{output.headline}</p>}
          {output.red_flags?.slice(0, 3).map((f: any, i: number) => (
            <p key={i} className="text-small text-ink-secondary">
              <span className={`text-[10px] font-medium mr-1 ${f.severity === 'critical' || f.severity === 'high' ? 'text-status-danger' : 'text-status-warning'}`}>
                {f.severity}
              </span>
              {f.flag}
            </p>
          ))}
        </div>
      )
    case 'statistician':
      return (
        <div className="space-y-1.5">
          {output.validated_claims?.slice(0, 4).map((c: any, i: number) => (
            <div key={i} className="flex items-start gap-2">
              <span className={`text-small shrink-0 mt-0.5 ${c.verdict === 'valid' ? 'text-status-success' : c.verdict === 'invalid' ? 'text-status-danger' : 'text-status-warning'}`}>
                {c.verdict === 'valid' ? '✓' : c.verdict === 'invalid' ? '✗' : '?'}
              </span>
              <span className={`text-small text-ink-secondary ${c.verdict === 'invalid' ? 'animate-strikethru opacity-60' : ''}`}>
                {c.claim}
                {c.p_value != null && <span className="text-ink-tertiary ml-1">(p={c.p_value})</span>}
              </span>
            </div>
          ))}
        </div>
      )
    case 'devils_advocate':
      return (
        <div className="space-y-1.5">
          {output.fundamental_challenges?.slice(0, 2).map((c: string, i: number) => (
            <p key={i} className="text-small text-status-warning">• {c}</p>
          ))}
          {output.the_uncomfortable_truth && (
            <p className="text-small text-ink-secondary italic border-l-2 border-status-warning pl-2">{output.the_uncomfortable_truth}</p>
          )}
        </div>
      )
    case 'storyteller':
      return (
        <div>
          {output.executive_summary && <p className="text-small text-ink leading-relaxed">{output.executive_summary}</p>}
        </div>
      )
    default:
      return <pre className="text-[10px] text-ink-tertiary overflow-x-auto max-h-24">{JSON.stringify(output, null, 2).slice(0, 300)}</pre>
  }
}
