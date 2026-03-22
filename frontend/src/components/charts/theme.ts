export const CHART_COLORS = [
  '#2563EB', '#7C3AED', '#059669', '#D97706', '#DC2626',
  '#0891B2', '#65A30D', '#9333EA', '#EA580C', '#0284C7',
]

export const ANNOTATION_COLORS = {
  optimist: '#059669',
  pessimist: '#DC2626',
  statistician: '#2563EB',
  devils_advocate: '#D97706',
  cartographer: '#7C3AED',
  architect: '#7C3AED',
  storyteller: '#09090B',
}

export const THEME = {
  bg: 'transparent',
  card: '#FFFFFF',
  text: '#09090B',
  textSecondary: '#71717A',
  textTertiary: '#A1A1AA',
  grid: '#F4F4F5',
  axis: '#A1A1AA',
  border: '#E4E4E7',
  tooltip: { bg: '#FFFFFF', border: '#E4E4E7', text: '#09090B', secondary: '#71717A' },
}

export function formatNumber(val: number): string {
  const abs = Math.abs(val)
  if (abs >= 1_000_000_000) return `${(val / 1_000_000_000).toFixed(1)}B`
  if (abs >= 1_000_000) return `${(val / 1_000_000).toFixed(1)}M`
  if (abs >= 1_000) return `${val.toLocaleString('en-US', { maximumFractionDigits: 0 })}`
  if (abs < 1 && abs > 0) return val.toFixed(3)
  if (Number.isInteger(val)) return val.toLocaleString()
  return val.toFixed(1)
}
