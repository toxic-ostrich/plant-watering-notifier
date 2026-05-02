/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        moss: { 50: '#f0f5f0', 100: '#dce8dc', 200: '#b8d1b8', 400: '#6fa06f', 600: '#3d7a3d', 800: '#1e4d1e' },
        soil: { 50: '#faf5f0', 100: '#f0e6d6', 200: '#e0ccad', 400: '#b8945a', 600: '#8a6d3b', 800: '#5c4a2a' },
        rain: { 50: '#f0f5fa', 100: '#d6e5f5', 200: '#adcbeb', 400: '#5a94cc', 600: '#3b6e9e' },
      },
      fontFamily: {
        display: ['"DM Serif Display"', 'serif'],
        body: ['"DM Sans"', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
