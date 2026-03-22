import React, { useState, useCallback } from 'react'
import { DataUpload } from './components/DataUpload'
import { GraphCanvas } from './components/GraphCanvas'
import { DebatePanel } from './components/DebatePanel'
import { InsightReport } from './components/InsightReport'
import { StatusBar } from './components/StatusBar'
import { VariablesPanel } from './components/VariablesPanel'
import { PrizmLoader } from './components/PrizmLoader'
import { useWebSocket } from './hooks/useWebSocket'
import { usePrismSession } from './hooks/usePrismSession'

export type AppStage = 'upload' | 'profiling' | 'analyzing' | 'complete' | 'no_api_key'

export interface AgentOutput {
  agent: string
  output: Record<string, any>
  timestamp: number
}

export interface SessionState {
  sessionId: string | null
  stage: AppStage
  filename: string | null
  shape: [number, number] | null
  profile: Record<string, any> | null
  agentOutputs: AgentOutput[]
  visualizations: any[]
  report: Record<string, any> | null
  totalCost: number
  totalTime: number
  currentAgent: string | null
  currentMessage: string | null
  errors: string[]
}

const initialState: SessionState = {
  sessionId: null,
  stage: 'upload',
  filename: null,
  shape: null,
  profile: null,
  agentOutputs: [],
  visualizations: [],
  report: null,
  totalCost: 0,
  totalTime: 0,
  currentAgent: null,
  currentMessage: null,
  errors: [],
}

export default function App() {
  const [state, setState] = useState<SessionState>(initialState)
  const [activeVizIndex, setActiveVizIndex] = useState(-1)

  const handleMessage = useCallback((msg: any) => {
    setState(prev => {
      const next = { ...prev }
      switch (msg.stage) {
        case 'profiling':
          next.stage = 'profiling'
          next.currentMessage = msg.message || 'Profiling data...'
          break
        case 'profiled':
          next.profile = msg.profile
          next.currentMessage = 'Profile complete'
          break
        case 'no_api_key':
          next.profile = msg.profile
          next.stage = 'no_api_key'
          next.currentAgent = null
          next.currentMessage = msg.message || 'No API key — showing profile only'
          break
        case 'cartographer_running':
        case 'architect_running':
        case 'debate_running':
        case 'statistician_running':
        case 'devils_advocate_running':
        case 'storyteller_running':
          next.stage = 'analyzing'
          next.currentAgent = msg.stage.replace('_running', '')
          next.currentMessage = msg.message
          break
        case 'cartographer_done':
          next.agentOutputs = [...prev.agentOutputs, { agent: 'cartographer', output: msg.output, timestamp: Date.now() }]
          break
        case 'architect_done':
          next.agentOutputs = [...prev.agentOutputs, { agent: 'architect', output: msg.output, timestamp: Date.now() }]
          break
        case 'debate_done':
          next.agentOutputs = [
            ...prev.agentOutputs,
            { agent: 'optimist', output: msg.optimist, timestamp: Date.now() },
            { agent: 'pessimist', output: msg.pessimist, timestamp: Date.now() },
          ]
          break
        case 'statistician_done':
          next.agentOutputs = [...prev.agentOutputs, { agent: 'statistician', output: msg.output, timestamp: Date.now() }]
          break
        case 'devils_advocate_done':
          next.agentOutputs = [...prev.agentOutputs, { agent: 'devils_advocate', output: msg.output, timestamp: Date.now() }]
          break
        case 'storyteller_done':
          next.agentOutputs = [...prev.agentOutputs, { agent: 'storyteller', output: msg.output, timestamp: Date.now() }]
          next.report = msg.output
          break
        case 'generating_charts':
          next.currentAgent = null
          next.currentMessage = msg.message || 'Generating charts...'
          break
        case 'visualizations_ready':
          next.visualizations = msg.specs || []
          next.stage = 'complete'
          break
        case 'complete':
          next.stage = 'complete'
          if (msg.report) next.report = msg.report
          next.totalCost = msg.total_cost || 0
          next.totalTime = msg.total_time || 0
          next.currentAgent = null
          next.currentMessage = 'Analysis complete'
          break
        case 'error':
          next.errors = [...prev.errors, msg.message]
          break
      }
      return next
    })
  }, [])

  const { connect } = useWebSocket(handleMessage)
  const { upload, startAnalysis, loadDemo } = usePrismSession()

  const handleUpload = async (file: File) => {
    const result = await upload(file)
    if (result) {
      setState(prev => ({
        ...prev,
        sessionId: result.session_id,
        filename: result.filename,
        shape: result.shape as [number, number],
        stage: 'upload',
      }))
      connect(result.session_id)
      await startAnalysis(result.session_id)
      setState(prev => ({ ...prev, stage: 'profiling' }))
    }
  }

  const handleLoadDemo = async (name: string) => {
    const result = await loadDemo(name)
    if (result) {
      setState(prev => ({
        ...prev,
        sessionId: result.session_id,
        filename: result.filename,
        shape: result.shape as [number, number],
      }))
      if (result.precomputed) {
        setState(prev => ({
          ...prev,
          stage: 'complete',
          profile: result.precomputed.profile,
          agentOutputs: Object.entries(result.precomputed)
            .filter(([k]) => !['profile', 'visualizations', 'total_cost', 'total_time'].includes(k))
            .map(([agent, output]) => ({ agent, output: output as Record<string, any>, timestamp: Date.now() })),
          visualizations: result.precomputed.visualizations || [],
          report: result.precomputed.storyteller,
          totalCost: result.precomputed.total_cost || 0,
          totalTime: result.precomputed.total_time || 0,
          currentMessage: 'Demo loaded',
        }))
      } else {
        connect(result.session_id)
        await startAnalysis(result.session_id)
        setState(prev => ({ ...prev, stage: 'profiling' }))
      }
    }
  }

  const handleReset = () => setState(initialState)

  const isLoading = (state.stage === 'profiling' || state.stage === 'analyzing') && state.agentOutputs.length === 0 && state.visualizations.length === 0
  const hasResults = state.agentOutputs.length > 0 || state.visualizations.length > 0 || state.stage === 'complete'

  return (
    <div className="h-screen flex flex-col bg-surface-primary">
      {/* ── Top Nav ── */}
      <nav className="h-12 flex items-center justify-between px-5 bg-surface-card border-b border-edge shrink-0">
        <div className="flex items-center gap-2.5">
          <span className="text-[15px] font-semibold tracking-[-0.03em] text-ink">PRIZM</span>
          {state.filename && (
            <>
              <span className="text-ink-tertiary">/</span>
              <span className="text-small text-ink-secondary">{state.filename}</span>
              {state.shape && (
                <span className="text-small text-ink-tertiary ml-1">
                  {state.shape[0].toLocaleString()} × {state.shape[1]}
                </span>
              )}
            </>
          )}
        </div>

        {/* Pipeline steps */}
        {state.sessionId && (
          <PipelineSteps
            agentCount={state.agentOutputs.length}
            currentAgent={state.currentAgent}
            stage={state.stage}
          />
        )}

        <div className="flex items-center gap-2">
          {state.totalCost > 0 && (
            <span className="px-2 py-0.5 bg-surface-subtle rounded text-mono text-ink-secondary">
              ~${state.totalCost.toFixed(2)}
            </span>
          )}
          {state.sessionId && (
            <button
              onClick={handleReset}
              className="px-3 py-1.5 text-small text-ink-secondary hover:text-ink hover:bg-surface-subtle rounded transition-colors"
            >
              New analysis
            </button>
          )}
        </div>
      </nav>

      {/* ── Main Content ── */}
      {!state.sessionId ? (
        <DataUpload onUpload={handleUpload} onLoadDemo={handleLoadDemo} />
      ) : isLoading ? (
        <PrizmLoader
          stage={state.stage}
          currentAgent={state.currentAgent}
          currentMessage={state.currentMessage}
          agentCount={state.agentOutputs.length}
          filename={state.filename}
          errors={state.errors}
        />
      ) : state.stage === 'no_api_key' ? (
        <NoApiKeyScreen
          profile={state.profile}
          filename={state.filename}
          shape={state.shape}
          onReset={handleReset}
        />
      ) : (
        <div className="flex-1 flex overflow-hidden">
          {/* Left Panel — Chart Navigator */}
          <aside className="w-[260px] border-r border-edge bg-surface-card overflow-y-auto shrink-0">
            <LeftPanel
              visualizations={state.visualizations}
              activeIndex={activeVizIndex}
              onSelect={setActiveVizIndex}
              agentOutputs={state.agentOutputs}
              filename={state.filename}
              shape={state.shape}
            />
          </aside>

          {/* Center — Charts */}
          <main className="flex-1 overflow-y-auto bg-surface-primary min-w-0">
            <div className="max-w-[960px] mx-auto p-6">
              {/* Dataset Variables Panel */}
              {state.sessionId && (
                <VariablesPanel sessionId={state.sessionId} />
              )}
              {/* Dataset headline from Cartographer */}
              {(() => {
                const carto = state.agentOutputs.find(a => a.agent === 'cartographer')
                const headline = carto?.output?.dataset_headline
                const narrative = carto?.output?.analysis_narrative
                if (!headline && !narrative) return null
                return (
                  <div className="mb-5">
                    {headline && <p className="text-subheading text-ink leading-relaxed">{headline}</p>}
                    {narrative && <p className="text-small text-ink-secondary mt-1 leading-relaxed">{narrative}</p>}
                  </div>
                )
              })()}
              <GraphCanvas
                visualizations={state.visualizations}
                activeIndex={activeVizIndex}
                onChangeIndex={setActiveVizIndex}
              />
            </div>
          </main>

          {/* Right Panel — Agent Debate */}
          <aside className="w-[320px] border-l border-edge bg-surface-card overflow-y-auto shrink-0">
            <DebatePanel
              agentOutputs={state.agentOutputs}
              currentAgent={state.currentAgent}
            />
            {state.report && <InsightReport report={state.report} />}
          </aside>
        </div>
      )}
    </div>
  )
}

/* ── Pipeline Steps (top nav) ── */
function PipelineSteps({ agentCount, currentAgent, stage }: {
  agentCount: number; currentAgent: string | null; stage: AppStage
}) {
  const steps = [
    { key: 'profiling', label: 'Profile' },
    { key: 'cartographer', label: 'Map' },
    { key: 'architect', label: 'Design' },
    { key: 'debate', label: 'Debate' },
    { key: 'statistician', label: 'Validate' },
    { key: 'devils_advocate', label: 'Challenge' },
    { key: 'storyteller', label: 'Report' },
  ]

  const isDone = (key: string) => {
    if (key === 'profiling') return stage !== 'profiling' && (agentCount > 0 || stage === 'complete')
    if (key === 'cartographer') return agentCount >= 1
    if (key === 'architect') return agentCount >= 2
    if (key === 'debate') return agentCount >= 4
    if (key === 'statistician') return agentCount >= 5
    if (key === 'devils_advocate') return agentCount >= 6
    if (key === 'storyteller') return agentCount >= 7
    return false
  }

  const isActive = (key: string) => {
    if (key === 'profiling') return stage === 'profiling'
    if (key === 'debate') return currentAgent === 'optimist' || currentAgent === 'pessimist'
    return currentAgent === key
  }

  return (
    <div className="hidden md:flex items-center gap-1">
      {steps.map((step, i) => (
        <React.Fragment key={step.key}>
          {i > 0 && <div className="w-4 h-px bg-edge" />}
          <div className="flex items-center gap-1.5" title={step.label}>
            <div className={`w-2 h-2 rounded-full transition-all duration-200 ${
              isDone(step.key) ? 'bg-accent' :
              isActive(step.key) ? 'bg-accent/40 ring-2 ring-accent/30 animate-pulse-subtle' :
              'bg-edge-strong'
            }`} />
            <span className={`text-[10px] tracking-wide ${
              isDone(step.key) ? 'text-accent font-medium' :
              isActive(step.key) ? 'text-accent' :
              'text-ink-tertiary'
            }`}>
              {step.label}
            </span>
          </div>
        </React.Fragment>
      ))}
    </div>
  )
}

/* ── Left Panel ── */
function LeftPanel({ visualizations, activeIndex, onSelect, agentOutputs, filename, shape }: {
  visualizations: any[]; activeIndex: number; onSelect: (i: number) => void;
  agentOutputs: any[]; filename: string | null; shape: [number, number] | null;
}) {
  return (
    <div className="py-4">
      {/* Dataset info */}
      <div className="px-4 pb-4 border-b border-edge">
        <p className="text-small text-ink-secondary font-medium">{filename}</p>
        {shape && (
          <p className="text-small text-ink-tertiary mt-0.5">
            {shape[0].toLocaleString()} rows · {shape[1]} columns
          </p>
        )}
      </div>

      {/* Charts list */}
      {visualizations.length > 0 && (
        <div className="py-3">
          <p className="px-4 text-[11px] font-medium text-ink-tertiary uppercase tracking-wider mb-2">Charts</p>
          <button
            onClick={() => onSelect(-1)}
            className={`w-full text-left px-4 py-2 text-small transition-colors ${
              activeIndex === -1 ? 'bg-accent-light text-accent font-medium border-l-2 border-accent' : 'text-ink-secondary hover:bg-surface-subtle'
            }`}
          >
            All charts
          </button>
          {visualizations.map((viz, i) => (
            <button
              key={i}
              onClick={() => onSelect(i)}
              className={`w-full text-left px-4 py-2 text-small transition-colors truncate ${
                i === activeIndex ? 'bg-accent-light text-accent font-medium border-l-2 border-accent' : 'text-ink-secondary hover:bg-surface-subtle'
              }`}
            >
              {viz.title || viz.type?.replace(/_/g, ' ') || `Chart ${i + 1}`}
            </button>
          ))}
        </div>
      )}

      {/* Agent findings summary */}
      {agentOutputs.length > 0 && (
        <div className="py-3 border-t border-edge">
          <p className="px-4 text-[11px] font-medium text-ink-tertiary uppercase tracking-wider mb-2">Agents</p>
          {agentOutputs.map((ao, i) => (
            <div key={i} className="flex items-center gap-2 px-4 py-1.5 text-small text-ink-secondary">
              <div className="w-1.5 h-1.5 rounded-full shrink-0" style={{
                backgroundColor: ({
                  cartographer: '#7C3AED', architect: '#7C3AED', optimist: '#059669',
                  pessimist: '#DC2626', statistician: '#2563EB', devils_advocate: '#D97706', storyteller: '#09090B',
                } as any)[ao.agent] || '#71717A'
              }} />
              <span className="truncate capitalize">{ao.agent.replace(/_/g, ' ')}</span>
              <span className="ml-auto text-[10px] text-ink-tertiary">
                {ao.output?.error ? '\u2717' : '\u2713'}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

/* ── No API Key Screen ── */
function NoApiKeyScreen({ profile, filename, shape, onReset }: {
  profile: Record<string, any> | null; filename: string | null; shape: [number, number] | null; onReset: () => void;
}) {
  return (
    <div className="flex-1 flex items-center justify-center p-8">
      <div className="max-w-lg w-full space-y-6">
        <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-emerald-50 text-status-success text-small font-medium">
          <svg className="w-3.5 h-3.5" viewBox="0 0 20 20" fill="currentColor">
            <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
          </svg>
          Profiling complete
        </div>

        <div>
          <h2 className="text-heading text-ink">{filename}</h2>
          {shape && <p className="text-body text-ink-secondary mt-1">{shape[0].toLocaleString()} rows × {shape[1]} columns</p>}
          <p className="text-body text-ink-secondary mt-3">
            Data profiled successfully. Add your Anthropic API key to unlock the 7 AI agents.
          </p>
        </div>

        <div className="bg-surface-card rounded-card border border-edge p-5 space-y-3">
          <p className="text-[11px] text-ink-tertiary uppercase tracking-wider font-medium">Setup</p>
          <p className="text-body text-ink-secondary">Set environment variable before starting the server:</p>
          <code className="block bg-surface-subtle rounded-lg px-3 py-2 text-mono text-accent">
            {navigator.platform.includes('Win') ? 'set ANTHROPIC_API_KEY=sk-ant-...' : 'export ANTHROPIC_API_KEY=sk-ant-...'}
          </code>
          <p className="text-small text-ink-tertiary">Or create a .env file in the project root. Then restart the backend.</p>
        </div>

        <button onClick={onReset} className="px-4 py-2 text-small text-ink-secondary border border-edge rounded-card hover:bg-surface-subtle transition-colors">
          ← Back to upload
        </button>
      </div>
    </div>
  )
}
