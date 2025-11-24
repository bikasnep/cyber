/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'cyber-black': '#050505',
        'cyber-gray': '#1a1a1a',
        'neon-red': '#ff003c',
        'neon-blue': '#00f3ff',
      }
    },
  },
  plugins: [],
}
