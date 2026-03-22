import React from 'react'
import {
  KPICards, LineChart, CorrelationHeatmap, Histogram,
  ScatterPlot, BarChart, BoxPlot, FunnelChart, Treemap,
  FeatureImportance, ChartWrapper,
} from './charts'

interface Props {
  visualizations: any[]
  activeIndex: number
  onChangeIndex: (i: number) => void
}

const CHART_RENDERERS: Record<string, React.FC<{ spec: any }>> = {
  kpi_cards: KPICards,
  line_chart: LineChart,
  annotated_line: LineChart,
  multi_series_line: LineChart,
  histogram: Histogram,
  distribution: Histogram,
  correlation_heatmap: CorrelationHeatmap,
  heatmap: CorrelationHeatmap,
  scatter: ScatterPlot,
  scatter_plot: ScatterPlot,
  bubble: ScatterPlot,
  bar_chart: BarChart,
  grouped_bar: BarChart,
  stacked_bar: BarChart,
  horizontal_bar: BarChart,
  box_plot: BoxPlot,
  violin: BoxPlot,
  funnel: FunnelChart,
  treemap: Treemap,
  feature_importance: FeatureImportance,
}

export function GraphCanvas({ visualizations, activeIndex, onChangeIndex }: Props) {
  if (!visualizations.length) {
    return (
      <div className="flex items-center justify-center py-16">
        <div className="text-center space-y-3">
          <div className="inline-flex items-center justify-center w-10 h-10 rounded-full border-2 border-edge">
            <div className="w-4 h-4 border-2 border-accent border-t-transparent rounded-full animate-spin" />
          </div>
          <p className="text-small text-ink-secondary">Generating charts...</p>
          <p className="text-[11px] text-ink-tertiary">The Architect is designing visualizations based on the analysis</p>
        </div>
      </div>
    )
  }

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Chart type tabs */}
      <ChartTabs
        visualizations={visualizations}
        activeIndex={activeIndex}
        onChangeIndex={onChangeIndex}
      />

      {/* Chart content */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {activeIndex === -1 ? (
          // Dashboard mode: show all charts
          visualizations.map((viz, i) => (
            <ChartCard key={i} spec={viz} />
          ))
        ) : (
          // Single chart mode
          <ChartCard spec={visualizations[activeIndex]} />
        )}
      </div>
    </div>
  )
}

function ChartTabs({ visualizations, activeIndex, onChangeIndex }: {
  visualizations: any[]
  activeIndex: number
  onChangeIndex: (i: number) => void
}) {
  return (
    <div className="flex items-center gap-1 px-4 py-2 border-b border-prizm-border bg-prizm-bg overflow-x-auto">
      <button
        onClick={() => onChangeIndex(-1)}
        className={`
          px-3 py-1.5 rounded text-xs whitespace-nowrap transition
          ${activeIndex === -1
            ? 'bg-prizm-accent/20 text-prizm-accent border border-prizm-accent/30'
            : 'text-prizm-muted hover:text-prizm-text hover:bg-prizm-panel border border-transparent'
          }
        `}
      >
        All Charts
      </button>
      {visualizations.map((viz, i) => (
        <button
          key={i}
          onClick={() => onChangeIndex(i)}
          className={`
            px-3 py-1.5 rounded text-xs whitespace-nowrap transition
            ${i === activeIndex
              ? 'bg-prizm-accent/20 text-prizm-accent border border-prizm-accent/30'
              : 'text-prizm-muted hover:text-prizm-text hover:bg-prizm-panel border border-transparent'
            }
          `}
        >
          {viz.title || viz.type?.replace(/_/g, ' ') || `Chart ${i + 1}`}
        </button>
      ))}
    </div>
  )
}

function ChartCard({ spec }: { spec: any }) {
  if (spec.error) {
    return (
      <ChartWrapper title={spec.title || 'Chart'} subtitle={`Error: ${spec.error}`} dataNote={spec.data_note}>
        <div className="h-40 flex items-center justify-center text-prizm-muted text-sm">
          Could not generate this chart
        </div>
      </ChartWrapper>
    )
  }

  const Renderer = CHART_RENDERERS[spec.type]

  if (!Renderer) {
    return (
      <ChartWrapper title={spec.title || spec.type} subtitle={`Chart type "${spec.type}" not yet supported`} dataNote={spec.data_note}>
        <pre className="text-[10px] text-prizm-muted p-4 max-h-40 overflow-auto">
          {JSON.stringify(spec, null, 2).slice(0, 500)}
        </pre>
      </ChartWrapper>
    )
  }

  // KPI cards don't need the wrapper
  if (spec.type === 'kpi_cards') {
    return (
      <ChartWrapper
        title={spec.title || 'Key Metrics'}
        subtitle={spec.subtitle}
        insight={spec.insight_hypothesis}
        dataNote={spec.data_note}
        annotations={spec.agent_annotations}
      >
        <Renderer spec={spec} />
      </ChartWrapper>
    )
  }

  return (
    <ChartWrapper
      title={spec.title || spec.type?.replace(/_/g, ' ')}
      subtitle={spec.subtitle}
      insight={spec.insight_hypothesis}
      dataNote={spec.data_note}
      annotations={spec.agent_annotations}
    >
      <Renderer spec={spec} />
    </ChartWrapper>
  )
}
