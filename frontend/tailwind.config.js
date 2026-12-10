/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: {
        sans: ["'IBM Plex Sans'", "ui-sans-serif", "system-ui", "Segoe UI", "sans-serif"],
        display: ["'Space Grotesk'", "'IBM Plex Sans'", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["'IBM Plex Mono'", "ui-monospace", "Consolas", "monospace"],
      },
      colors: {
        // ScamTrail identity: ink + paper + one hazard-amber accent; red/amber/green reserved for verdicts.
        navy: { 950: "#0b0d11", 900: "#12151b", 800: "#1a1e26", 700: "#262b35" },
        ink: { DEFAULT: "#12151b", soft: "#2a2f39" },
        paper: { DEFAULT: "#f4f1ea", deep: "#ebe6db", line: "#d8d1c2" },
        trail: { DEFAULT: "#e8a317", deep: "#b97f0a", soft: "#fbe7b8" },
        alarm: "#c8372d",
        safe: "#1e7a55",
        brand: { purple: "#b97f0a", violet: "#e8a317", blue: "#8a5d07", cyan: "#f0c050" },
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(18,21,27,.12)",
      },
      keyframes: {
        "fade-up": { "0%": { opacity: 0, transform: "translateY(8px)" }, "100%": { opacity: 1, transform: "none" } },
        shimmer: { "100%": { transform: "translateX(100%)" } },
        float: { "0%,100%": { transform: "translateY(0)" }, "50%": { transform: "translateY(-4px)" } },
        "pop-in": { "0%": { opacity: 0, transform: "translateY(6px) scale(.98)" }, "100%": { opacity: 1, transform: "none" } },
        pulse_ring: { "0%": { boxShadow: "0 0 0 0 rgba(232,163,23,.55)" }, "100%": { boxShadow: "0 0 0 10px rgba(232,163,23,0)" } },
      },
      animation: {
        "fade-up": "fade-up .45s ease-out both",
        float: "float 6s ease-in-out infinite",
        "pop-in": "pop-in .35s cubic-bezier(.2,.7,.2,1) both",
        ring: "pulse_ring 1.4s ease-out infinite",
      },
    },
  },
  plugins: [],
};
