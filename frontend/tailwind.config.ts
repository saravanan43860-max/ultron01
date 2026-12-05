import type { Config } from "tailwindcss";
// Palette: gunmetal surfaces, bone text, ember signal (Ultron's red-orange core), oxide for secondary data.
export default {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        hull: "#12161C", plate: "#1A2028", seam: "#2A323D", bone: "#E7E3DA",
        dim: "#8C95A1", ember: "#F0542D", oxide: "#5FA8A0",
      },
      fontFamily: { display: ["var(--font-display)", "sans-serif"], body: ["var(--font-body)", "sans-serif"] },
    },
  },
} satisfies Config;
