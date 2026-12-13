/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#0A0B0E",
          900: "#111318",
          850: "#161922",
          800: "#1D212D",
          700: "#282D3D",
        },
        bone: {
          50: "#F6F5F0",
          200: "#D5D2C8",
          400: "#9A978D",
        },
        signal: {
          green: "#22C55E",
          amber: "#F59E0B",
          red: "#EF4444",
        },
      },
      fontFamily: {
        serif: ['"Instrument Serif"', '"Fraunces"', "Georgia", "serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "SFMono-Regular", "monospace"],
        sans: ['"Inter"', "system-ui", "-apple-system", "sans-serif"],
      },
    },
  },
  plugins: [],
};
