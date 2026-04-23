/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#0b1020",
          900: "#111936",
          800: "#1a2447",
          700: "#253064",
        },
        accent: {
          500: "#6366f1",
          400: "#818cf8",
        },
        mint: {
          500: "#10b981",
        },
        rose: {
          500: "#f43f5e",
        },
      },
      fontFamily: {
        sans: [
          "Inter",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "Roboto",
          "sans-serif",
        ],
      },
      boxShadow: {
        card: "0 4px 24px -8px rgba(15, 23, 42, 0.15)",
      },
    },
  },
  plugins: [],
};
