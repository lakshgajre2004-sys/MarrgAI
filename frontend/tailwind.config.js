/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Background layers (match index.css --bg-0 through --bg-3)
        'bg-0':  'var(--bg-0)',
        'bg-1':  'var(--bg-1)',
        'bg-2':  'var(--bg-2)',
        'bg-3':  'var(--bg-3)',
        // Text hierarchy
        'text-1': 'var(--text-1)',
        'text-2': 'var(--text-2)',
        'text-3': 'var(--text-3)',
        // Border
        border:   'var(--border)',
        // Accent colours
        blue:     'var(--blue)',
        green:    'var(--green)',
        amber:    'var(--amber)',
        red:      'var(--red)',
        purple:   'var(--purple)',
        orange:   'var(--orange)',
      },
      fontFamily: {
        sans: ['Inter', 'sans-serif'],
      },
      backdropBlur: {
        xs: '2px',
      },
    },
  },
  plugins: [],
}
