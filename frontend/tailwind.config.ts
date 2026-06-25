/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        // Phoenix Design System
        phoenix: {
          bg:       '#0D0D0F',
          surface:  '#1A1A1F',
          border:   '#2A2A35',
          accent:   '#FF6B35',
          amber:    '#FFB347',
          text:     '#F0F0F5',
          muted:    '#8888A0',
          success:  '#4ADE80',
          error:    '#F87171',
          blue:     '#60A5FA',
          purple:   '#A78BFA',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      animation: {
        'cursor-blink': 'blink 1s step-end infinite',
        'fade-in': 'fadeIn 0.2s ease-out',
        'slide-up': 'slideUp 0.2s ease-out',
        'pulse-glow': 'pulseGlow 2s ease-in-out infinite',
      },
      keyframes: {
        blink: { '0%, 100%': { opacity: 1 }, '50%': { opacity: 0 } },
        fadeIn: { from: { opacity: 0 }, to: { opacity: 1 } },
        slideUp: { from: { opacity: 0, transform: 'translateY(8px)' }, to: { opacity: 1, transform: 'translateY(0)' } },
        pulseGlow: {
          '0%, 100%': { boxShadow: '0 0 4px rgba(255, 107, 53, 0.3)' },
          '50%': { boxShadow: '0 0 16px rgba(255, 107, 53, 0.6)' },
        },
      },
    },
  },
  plugins: [],
}
