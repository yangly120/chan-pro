/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{vue,js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        up: '#dc2626',
        down: '#059669',
      },
    },
  },
  plugins: [],
};
