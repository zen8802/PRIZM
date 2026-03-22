/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        surface: {
          primary: '#FAFAFA',
          card: '#FFFFFF',
          subtle: '#F4F4F5',
          hover: '#F0F0F2',
        },
        edge: {
          DEFAULT: '#E4E4E7',
          strong: '#D4D4D8',
        },
        ink: {
          DEFAULT: '#09090B',
          secondary: '#71717A',
          tertiary: '#A1A1AA',
          placeholder: '#D4D4D8',
        },
        accent: {
          DEFAULT: '#2563EB',
          hover: '#1D4ED8',
          light: '#EFF6FF',
          subtle: '#DBEAFE',
        },
        agent: {
          cartographer: '#7C3AED',
          optimist: '#059669',
          pessimist: '#DC2626',
          statistician: '#2563EB',
          devils_advocate: '#D97706',
          storyteller: '#09090B',
          architect: '#7C3AED',
        },
        status: {
          success: '#059669',
          warning: '#D97706',
          danger: '#DC2626',
        },
      },
      fontFamily: {
        sans: ['Geist', 'DM Sans', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
        mono: ['Geist Mono', 'JetBrains Mono', 'monospace'],
      },
      fontSize: {
        display: ['28px', { lineHeight: '1.2', fontWeight: '700', letterSpacing: '-0.02em' }],
        heading: ['18px', { lineHeight: '1.4', fontWeight: '600', letterSpacing: '-0.01em' }],
        subheading: ['14px', { lineHeight: '1.5', fontWeight: '500' }],
        body: ['14px', { lineHeight: '1.6', fontWeight: '400', letterSpacing: '0.01em' }],
        small: ['12px', { lineHeight: '1.5', fontWeight: '400', letterSpacing: '0.02em' }],
        mono: ['13px', { lineHeight: '1.5', fontWeight: '400' }],
      },
      boxShadow: {
        card: '0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04)',
        elevated: '0 4px 12px rgba(0,0,0,0.08), 0 1px 3px rgba(0,0,0,0.06)',
      },
      borderRadius: {
        card: '8px',
      },
    },
  },
  plugins: [],
}
