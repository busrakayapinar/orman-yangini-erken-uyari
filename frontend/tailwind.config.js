/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        ogm: {
          forest: "#0f3d2e",
          emerald: "#166534",
          amber: "#d97706",
          ember: "#dc2626",
        },
      },
    },
  },
  plugins: [],
};
