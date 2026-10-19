/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        background: '#0a0a0a',
        surface: '#121212',
        surfaceHighlight: '#1e1e1e',
        primaryText: '#f5f5f5',
        secondaryText: '#a3a3a3',
        border: '#2a2a2a',
        subtle: '#181818',
        // High-end UI means avoiding loud semantic colors where possible,
        // but we still need subtle semantic indicators for finance.
        positive: '#22c55e', // Subtle green
        negative: '#ef4444', // Subtle red
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}
