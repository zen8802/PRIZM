import React, { useState, useEffect, useRef } from 'react'

interface Props {
  stage: string
  currentAgent: string | null
  currentMessage: string | null
  agentCount: number
  filename: string | null
  errors: string[]
}

const PIPELINE = [
  { key: 'profiling', label: 'Statistical Profiling', est: 3 },
  { key: 'cartographer', label: 'Cartographer', est: 8 },
  { key: 'architect', label: 'Architect', est: 12 },
  { key: 'debate', label: 'Optimist & Pessimist', est: 10 },
  { key: 'statistician', label: 'Statistician', est: 12 },
  { key: 'devils_advocate', label: "Devil's Advocate", est: 8 },
  { key: 'storyteller', label: 'Storyteller', est: 12 },
]

const TOTAL_EST = PIPELINE.reduce((s, p) => s + p.est, 0)

export function PrizmLoader({ stage, currentAgent, currentMessage, agentCount, filename, errors }: Props) {
  const [elapsed, setElapsed] = useState(0)
  const [stepStart, setStepStart] = useState(Date.now())
  const prevActive = useRef<string | null>(null)

  useEffect(() => {
    const start = Date.now()
    const t = setInterval(() => setElapsed(Math.floor((Date.now() - start) / 1000)), 200)
    return () => clearInterval(t)
  }, [])

  const activeKey = currentAgent === 'optimist' || currentAgent === 'pessimist' ? 'debate' : currentAgent || (stage === 'profiling' ? 'profiling' : null)

  useEffect(() => {
    if (activeKey !== prevActive.current) { prevActive.current = activeKey; setStepStart(Date.now()) }
  }, [activeKey])

  const stepDone = (key: string) => {
    if (key === 'profiling') return stage !== 'profiling' && (agentCount > 0 || stage === 'complete' || currentAgent != null)
    const thresholds: Record<string, number> = { cartographer: 1, architect: 2, debate: 4, statistician: 5, devils_advocate: 6, storyteller: 7 }
    return agentCount >= (thresholds[key] || 999)
  }

  // Smooth progress
  let pct = 0
  let cursor = 0
  for (const step of PIPELINE) {
    const w = (step.est / TOTAL_EST) * 100
    if (stepDone(step.key)) { pct = cursor + w }
    else if (step.key === activeKey) {
      const sec = (Date.now() - stepStart) / 1000
      const progress = 1 - Math.exp(-sec / (step.est * 0.6))
      pct = cursor + w * Math.min(progress, 0.85)
    }
    cursor += w
  }
  pct = Math.min(99, Math.round(pct))

  return (
    <div className="flex-1 flex items-center justify-center">
      <div className="max-w-md w-full px-8 space-y-8">
        <div className="text-center space-y-4">
          <div className="inline-flex items-center justify-center w-12 h-12 rounded-full border-2 border-accent/20">
            <div className="w-5 h-5 border-2 border-accent border-t-transparent rounded-full animate-spin" />
          </div>
          <div>
            <p className="text-display text-ink tabular-nums">{pct}%</p>
            <p className="text-body text-ink-secondary mt-1">{currentMessage || 'Starting analysis...'}</p>
          </div>
          <div className="w-full h-1 bg-surface-subtle rounded-full overflow-hidden">
            <div className="h-full bg-accent rounded-full" style={{ width: `${pct}%`, transition: 'width 0.4s ease-out' }} />
          </div>
        </div>

        <div className="space-y-1">
          {PIPELINE.map((step) => {
            const done = stepDone(step.key)
            const active = step.key === activeKey
            return (
              <div key={step.key} className={`flex items-center gap-3 px-3 py-2 rounded-md transition-all duration-150 ${active ? 'bg-accent-light' : ''} ${!done && !active ? 'opacity-40' : ''}`}>
                <div className="w-4 h-4 flex items-center justify-center shrink-0">
                  {done ? (
                    <svg className="w-3.5 h-3.5 text-accent" viewBox="0 0 20 20" fill="currentColor"><path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" /></svg>
                  ) : active ? (
                    <div className="w-2 h-2 rounded-full bg-accent animate-pulse-subtle" />
                  ) : (
                    <div className="w-1.5 h-1.5 rounded-full bg-edge-strong" />
                  )}
                </div>
                <span className={`text-small ${active ? 'text-accent font-medium' : done ? 'text-ink-secondary' : 'text-ink-tertiary'}`}>{step.label}</span>
                {active && <div className="ml-auto w-3 h-3 border border-accent border-t-transparent rounded-full animate-spin" />}
              </div>
            )
          })}
        </div>

        <p className="text-center text-small text-ink-tertiary">{elapsed}s{agentCount > 0 && ` · ${agentCount}/7 agents`}</p>

        {errors.length > 0 && errors.map((err, i) => (
          <p key={i} className="text-small text-status-danger bg-red-50 rounded-md px-3 py-2">{err}</p>
        ))}
      </div>
    </div>
  )
}
